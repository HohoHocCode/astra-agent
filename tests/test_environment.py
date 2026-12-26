import unittest
from unittest.mock import patch

from astra.environment import assess, inspect
from astra.offline_package import portable
from astra.recovery_journal import VERSION
from astra.sessions import FORMAT


class OfflineReadinessTests(unittest.TestCase):
    def test_status_distinguishes_missing_and_unknown(self):
        ready = dict.fromkeys(("windows", "python", "stdlib", "source", "temporary", "process",
                               "loopback", "storage", "git"), True)
        self.assertEqual(assess(ready), "READY")
        for field in ("python", "source", "temporary", "loopback", "process"):
            self.assertEqual(assess({**ready, field: False}), "BLOCKED")
            self.assertEqual(assess({**ready, field: None}), "UNKNOWN")
        for field in ("git", "storage"):
            self.assertEqual(assess({**ready, field: False}), "DEGRADED")

    def test_missing_git_preserves_other_checks(self):
        with patch("astra.environment.shutil.which", return_value=None):
            result = inspect()
        self.assertEqual(result["status"], "DEGRADED")
        self.assertEqual(result["git_workflow"], "BLOCKED")
        self.assertTrue(result["checks"]["loopback"])
        self.assertFalse(result["live_launch_permitted"])

    def test_failed_worker_blocks_readiness(self):
        with patch("astra.environment.ProcessBackend", side_effect=OSError):
            self.assertEqual(inspect()["status"], "BLOCKED")

    def test_format_versions_match(self):
        self.assertEqual(portable.SCHEMAS["journal"], VERSION)
        self.assertEqual(portable.SCHEMAS["checkpoint"], FORMAT)
