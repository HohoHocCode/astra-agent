import unittest
from dataclasses import replace
from unittest.mock import patch

from astra.protocol import AstraError
from astra.supervisor import ACTIVE, IDLE, POLL_LIMIT, Signals, run_supervisor, simulate


class SupervisorTests(unittest.TestCase):
    def check_stop(self, reason, **changes):
        result = simulate(Signals(**changes))
        self.assertEqual(result["reason"], reason)
        self.assertTrue(result["cleanup_verified"])
        self.assertFalse(result["live_launch_permitted"])
        self.assertFalse(result["model_loaded"])
        self.assertEqual(result["events"][-1], "closed")
        return result

    def test_unowned_lock_never_released(self):
        for reason, signals in (("identity_mismatch", {"pins_ok": False}),
                                ("lock_busy", {"lock_available": False})):
            result = self.check_stop(reason, **signals)
            self.assertEqual(result["released"], [])
            self.assertNotIn("locked", result["events"])

    def test_both_preflights_required(self):
        for which, count in (("first", 1), ("second", 2)):
            for reason, change in [("preflight_incomplete", {"gpu_temp_c": None}),
                                   ("preflight_blocked", {"available_gib": 5.84}),
                                   ("preflight_blocked", {"port_free": False}),
                                   ("preflight_blocked", {"ac_connected": False})]:
                result = self.check_stop(reason, **{which: replace(IDLE, **change)})
                self.assertEqual(result["events"].count("preflight"), count)
                self.assertEqual(result["released"], ["lock"])
                self.assertNotIn("starting", result["events"])

    def test_bounded_readiness_and_no_foreign_listener_teardown(self):
        for signal in (None, True, POLL_LIMIT + 1):
            result = self.check_stop("startup_timeout", ready_on_poll=signal)
            self.assertEqual(result["events"].count("poll"), POLL_LIMIT)
            self.assertEqual(result["released"], ["job", "gpu", "key", "lock"])
        result = self.check_stop("foreign_listener", listener_owned=False)
        self.assertNotIn("listener", result["released"])
        self.assertNotIn("ready", result["events"])

    def test_unverified_backend_cannot_reach_ready(self):
        for reason, change in (("health_failed", {"health_ok": False}),
                               ("auth_failed", {"unauthenticated_status": 200}),
                               ("model_mismatch", {"model": "other"})):
            result = self.check_stop(reason, **change)
            self.assertNotIn("ready", result["events"])
            self.assertIn("stopping", result["events"])

    def test_continuous_monitor_and_boundary_values(self):
        ok = replace(ACTIVE, available_gib=1.60, c_free_gib=5.5, gpu_temp_c=81.99,
                     vram_used_mib=5179)
        self.check_stop("completed", samples=(ok,))
        for reason, change in (("power_lost", {"ac_connected": False}),
                               ("low_ram", {"available_gib": 1.59}),
                               ("low_disk", {"c_free_gib": 5.49}),
                               ("thermal_limit", {"gpu_temp_c": 82}),
                               ("vram_limit", {"vram_used_mib": 5180}),
                               ("telemetry_unavailable", {"gpu_temp_c": None}),
                               ("telemetry_unavailable", {"available_gib": float("nan")}),
                               ("telemetry_unavailable", {"vram_used_mib": False})):
            result = self.check_stop(reason, samples=(ok, replace(ok, **change), ok))
            self.assertEqual(result["events"].count("running"), 1)
            self.assertEqual(result["events"].count("monitor"), 2)
        self.check_stop("telemetry_unavailable", samples=())

    def test_lost_ownership_cannot_claim_listener_release(self):
        result = simulate(Signals(still_owned=False))
        self.assertEqual(result["reason"], "ownership_lost")
        self.assertNotIn("listener", result["released"])
        self.assertEqual(result["remaining"], ["listener", "lock"])
        self.assertFalse(result["cleanup_verified"])

    def test_cleanup_failure_prevents_success_and_keeps_lock(self):
        report = simulate(Signals(release_failures=("gpu",)))
        self.assertFalse(report["cleanup_verified"])
        self.assertEqual(report["remaining"], ["gpu", "lock"])
        self.assertEqual(report["events"][-1], "cleanup_failed")
        with patch("astra.supervisor.simulate", return_value=report):
            with self.assertRaisesRegex(AstraError, "lifecycle_mismatch"):
                run_supervisor()

    def test_verifier_checks_resource_release_and_live_boundary(self):
        for change, reason in [({"released": []}, "cleanup_mismatch"),
                               ({"live_launch_permitted": True}, "simulation_boundary")]:
            report = {**simulate(Signals()), **change}
            with patch("astra.supervisor.simulate", return_value=report):
                with self.assertRaisesRegex(AstraError, reason):
                    run_supervisor()
