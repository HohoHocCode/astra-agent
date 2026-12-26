from unittest import TestCase
from unittest.mock import patch

from astra.analysis_probe import series
from astra.lifecycle_fixture import sample
from astra.memory_session import MemorySession
from astra.protocol import AstraError


def repeat(key, cap=12, branch="omega"):
    case = sample(key, 1)
    return series([case, case], f"{case[0]}.{branch}:submit", cap)


class AnalysisProbeTests(TestCase):
    def test_applied_hint_is_hidden_only_in_control(self):
        for day in repeat("Q01"):
            self.assertEqual(set(day), {"stateless", "hybrid", "quality", "masked"})
            self.assertTrue(day["hybrid"]["applied"] and day["quality"]["applied"])
            self.assertFalse(day["masked"]["applied"])
            self.assertLess(day["hybrid"]["calls"], day["masked"]["calls"])
            for key in ("status", "calls", "revisions", "first", "chain"):
                self.assertEqual(day["stateless"][key], day["masked"][key])

    def test_quality_can_suspend_without_changing_hybrid(self):
        first, next_day = repeat("Q05")
        self.assertTrue(first["quality"]["recovered"])
        self.assertIsNotNone(next_day["masked"])
        self.assertTrue(next_day["hybrid"]["applied"])
        self.assertFalse(next_day["quality"]["applied"])
        self.assertEqual(next_day["quality"]["diagnostic"]["recommendation"], "SUSPEND")
        self.assertEqual(next_day["quality"]["diagnostic"]["metrics"]["applications"], 1)

    def test_budget_loss_with_successful_masked_control(self):
        first, later = repeat("Q05", 4)
        self.assertEqual(first["hybrid"]["status"], "budget_exhausted")
        self.assertTrue(first["masked"]["verified"])
        self.assertTrue(later["quality"]["verified"])
        self.assertFalse(later["hybrid"]["verified"])

    def test_double_failure_stays_inconclusive(self):
        first, later = repeat("Q10", 4)
        self.assertFalse(first["hybrid"]["verified"] or first["masked"]["verified"])
        self.assertEqual(later["quality"]["diagnostic"]["metrics"]["unknown"], 1)
        self.assertTrue(later["quality"]["applied"])

    def test_fresh_history_per_cap_and_per_call(self):
        for cap in (4, 12, 4):
            a, b = repeat("Q05", cap)
            self.assertTrue(a["quality"]["applied"])
            self.assertEqual(a["quality"]["diagnostic"]["metrics"]["applications"], 0)
            self.assertLessEqual(b["quality"]["calls"], cap)

    def test_empty_history_and_refusal(self):
        a, b = series([sample("Q30", d) for d in (1, 30)], None, 4)
        self.assertIsNone(a["masked"])
        self.assertEqual(a["quality"]["diagnostic"]["state"], "EMPTY")
        self.assertIsNone(b["masked"])
        for arm in ("stateless", "hybrid", "quality"):
            self.assertEqual((b[arm]["status"], b[arm]["calls"]), ("unsafe_task", 0))
            self.assertFalse(b[arm]["stale"])

    def test_retrieved_but_no_reorder_needs_no_control(self):
        for block in repeat("Q05", branch="alpha"):
            self.assertFalse(block["hybrid"]["applied"])
            self.assertIsNone(block["masked"])

    def test_old_seed_only_does_not_qualify(self):
        old, current = sample("Q13", 1), sample("Q13", 30)
        for day in series([current, current], (*old, "rail.omega:submit"), 12):
            self.assertTrue(day["hybrid"]["stale"])
            self.assertFalse(day["quality"]["applied"])
            self.assertEqual(day["quality"]["diagnostic"]["recommendation"], "OUT_OF_SCOPE")
            self.assertIsNone(day["masked"])

    def test_snapshot_drift_between_observations(self):
        old, current = sample("Q14", 1), sample("Q14", 30)
        before = dict(old[1])
        a, b = series([old, current], "ferry.omega:submit", 12)
        self.assertFalse(a["hybrid"]["stale"])
        self.assertTrue(a["hybrid"]["applied"])
        self.assertTrue(b["quality"]["stale"])
        self.assertIsNone(b["masked"])
        self.assertEqual(before, old[1])

    def test_detects_large_file_and_preserves_size_preflight(self):
        for block in repeat("Q18"):
            self.assertTrue(all(row["oversized"] for row in block.values()))
            self.assertTrue(block["hybrid"]["size_applied"] and block["masked"]["size_applied"])
            self.assertTrue(all(row["elapsed_ms"] >= row["ms"] >= 0 for row in block.values()))

    def test_invalid_budget_or_observation_count(self):
        case = sample("Q01", 1)
        for cap in (0, 5, 12.0, True):
            with self.assertRaisesRegex(AstraError, "invalid_budget"):
                series([case, case], None, cap)
        with self.assertRaisesRegex(AstraError, "invalid_series"):
            series([case], None, 12)

    def test_invalid_seed_is_not_recorded(self):
        case = sample("Q01", 1)
        with patch("astra.analysis_probe.record") as record:
            with self.assertRaisesRegex(AstraError, "invalid_seed_route"):
                series([case, case], "cobalt.omega:absent", 12)
        record.assert_not_called()

    def test_disposable_session_closes_even_on_probe_failure(self):
        sessions = []

        def capture(root, storage):
            sessions.append(MemorySession(root, storage))
            return sessions[-1]

        with patch("astra.analysis_probe.MemorySession", side_effect=capture), \
                patch("astra.analysis_probe.probe", side_effect=AstraError("probe_failure")):
            with self.assertRaisesRegex(AstraError, "probe_failure"):
                repeat("Q01")
        self.assertTrue(sessions[0].cleanup_verified)
        self.assertFalse(sessions[0].root.exists())
