from contextvars import Context
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from astra.memory_profiler import PHASES, Profiler, distribution, span, timed
from astra.memory_store import connect
from astra.protocol import AstraError


def profile():
    # Each clock read advances by one millisecond, independent of machine speed.
    return Profiler(clock=count(step=1_000_000).__next__)


@timed("record")
def echo(value):
    return value


class MemoryProfilerTests(unittest.TestCase):
    def test_distribution_median_and_nearest_rank(self):
        self.assertEqual(distribution(list(range(20, 0, -1))), {"p50_ms": 10.5, "p95_ms": 19})
        self.assertEqual(distribution([0.123456]), {"p50_ms": 0.1235, "p95_ms": 0.1235})

    def test_exclusive_nested_intervals(self):
        with profile() as timer:
            with span("validation"), span("lookup"):
                self.assertEqual(echo(42), 42)
        data = timer.report()
        self.assertEqual((data["validation_ms"], data["lookup_ms"], data["record_ms"]),
                         (2, 2, 1))
        self.assertEqual((data["total_ms"], data["memory_ms"], data["other_ms"]), (7, 5, 2))

    def test_repeated_phase_counts_each_call_once(self):
        with profile() as timer:
            with span("record"):
                echo(1)
            echo(2)
        data = timer.report()
        self.assertEqual((data["records"], data["record_ms"], data["memory_ms"]), (3, 4, 4))

    def test_inactive_calls_do_not_change_finished_report(self):
        marker = object()
        self.assertIs(echo(marker), marker)
        with profile() as timer:
            pass
        before = timer.report()
        self.assertEqual((before["records"], before["memory_ms"]), (0, 0))
        with span("lookup"):
            self.assertIs(echo(value=marker), marker)
        self.assertEqual(timer.report(), before)

    def test_context_isolation(self):
        with profile() as timer:
            Context().run(echo, 1)
            echo(2)
        self.assertEqual(timer.report()["records"], 1)

    def test_measure_requires_its_own_active_profile(self):
        timer = profile()
        with self.assertRaisesRegex(AstraError, "^invalid_timer$"), timer.measure("record"):
            self.fail("inactive timer")
        with profile():
            with self.assertRaisesRegex(AstraError, "^invalid_timer$"), timer.measure("record"):
                self.fail("foreign timer")

    def test_reports_require_completion_and_profiles_are_single_use(self):
        with profile() as timer:
            with self.assertRaisesRegex(AstraError, "^unfinished_profile$"):
                timer.report()
        with self.assertRaisesRegex(AstraError, "^invalid_profile$"), timer:
            self.fail("profile reused")

    def test_rejected_nested_profile_preserves_outer_timer(self):
        with profile() as outer:
            with self.assertRaisesRegex(AstraError, "^invalid_profile$"), profile():
                self.fail("nested profile")
            echo(1)
        self.assertEqual(outer.report()["records"], 1)

    def test_exception_unwinds_spans_and_restores_context(self):
        @timed("record")
        def fail():
            raise ValueError("fixture")

        with self.assertRaisesRegex(ValueError, "^fixture$"), profile() as timer:
            with span("validation"):
                fail()
        data = timer.report()
        self.assertEqual((data["records"], data["record_ms"], data["validation_ms"]), (1, 1, 2))
        with profile() as fresh:
            echo(2)
        self.assertEqual(fresh.report()["records"], 1)

    def test_arbitrary_labels_rejected_without_echoing_input(self):
        with profile() as timer:
            with self.assertRaisesRegex(AstraError, "^invalid_timer$"), span("private-query"):
                self.fail("unregistered phase")
        self.assertEqual(timer.report()["memory_ms"], 0)

    def test_report_contains_only_numeric_metrics(self):
        with profile() as timer:
            echo({"query": "SELECT 'fixture'", "payload": "sample"})
        data = timer.report()
        expected = {name + "_ms" for name in PHASES}
        expected.update({"total_ms", "memory_ms", "other_ms", "connection_opens",
                         "connection_closes", "commits", "rollbacks", "records"})
        self.assertEqual(set(data), expected)
        self.assertTrue(all(type(value) in (int, float) for value in data.values()))

    def test_store_success_counts_initial_schema_and_write_commits(self):
        with TemporaryDirectory(prefix="astra-profile-") as temp, profile() as timer:
            with connect(Path(temp), write=True, create=True):
                pass
        data = timer.report()
        self.assertEqual((data["connection_opens"], data["connection_closes"]), (1, 1))
        self.assertEqual((data["commits"], data["rollbacks"]), (2, 0))
        for phase in ("path_check", "connection_open", "connection_setup", "schema_check",
                      "begin", "limits", "commit", "close"):
            self.assertGreater(data[phase + "_ms"], 0, phase)

    def test_store_failure_rolls_back_and_closes(self):
        with TemporaryDirectory(prefix="astra-profile-") as temp:
            root = Path(temp)
            with connect(root, write=True, create=True):
                pass
            with self.assertRaisesRegex(ValueError, "^abort$"), profile() as timer:
                with connect(root, write=True) as db:
                    db.execute("DELETE FROM metadata")
                    raise ValueError("abort")
            with connect(root) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM metadata").fetchone()[0], 1)
        data = timer.report()
        self.assertEqual((data["connection_opens"], data["connection_closes"]), (1, 1))
        self.assertEqual((data["commits"], data["rollbacks"], data["rollback_ms"]), (0, 1, 1))
