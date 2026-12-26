"""Learned episodes and seeded faults have disjoint data paths."""
from copy import deepcopy
import json
from unittest import TestCase

from astra.generalization_arms import suppress
from astra.generalization_audit import cold_check
from astra.generalization_fixture import sample
from astra.generalization_history import bind, observation, prepare, summarize
from astra.generalization_worker import _restore, validate
from astra.memory_retrieval import retrieve
from astra.memory_schema import digest
from astra.memory_session import MemorySession
from astra.protocol import AstraError
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.sandbox_workspace import Sandbox
from astra.task_understanding import understand


class HistoryTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = {k: sample(k) for k in ("Y01", "Y09", "Y26", "Y29", "Y30")}
        with Sandbox({"fixture.py": b""}, {}, {}) as box:
            cls.bank = prepare(cls.items, box.state)
        assert box.cleanup_verified

    def packet(self, key, history, arm="hybrid"):
        data = observation(self.items[key], self.bank[key], history, 0, arm)
        validate(data, arm)
        return json.loads(json.dumps(data))

    def hints(self, data):
        goal = understand(data["query"])
        engine = Search(RepositoryIndex(data["files"]))
        with Sandbox({"fixture.py": b""}, {}, {}) as box:
            with MemorySession(box.state, "session") as session:
                epoch = _restore(session, data, engine, goal)
                with session.access() as db:
                    if db is None:
                        return ()
                    return retrieve(db, engine, goal, data["project"], "route",
                                    now=epoch+86400).hints

    def test_verified_setup(self):
        cold_check(self.items, self.bank)

    def test_denominator_includes_refusal(self):
        count = summarize(self.bank, tuple(self.items))
        self.assertEqual((count["cold_runs"], count["episodes"]), (5, 4))

    def test_success_without_revision(self):
        episode, _, report, _ = self.bank["Y01"]
        self.assertTrue(report["verified"])
        self.assertFalse(episode["lessons"])

    def test_recovered_route_was_read(self):
        episode, _, report, _ = self.bank["Y09"]
        self.assertTrue(report["verified"])
        self.assertGreater(episode["revisions"], 0)
        self.assertIn(("prefer_candidate", digest(report["chain"][0])),
                      [(r[1], r[2]) for r in episode["lessons"]])

    def test_no_unsafe_episode(self):
        self.assertIsNone(self.bank["Y30"][0])
        self.assertFalse(self.hints(self.packet("Y30", "learned")))

    def test_no_target_from_incomplete_answer(self):
        episode = self.bank["Y29"][0]
        self.assertEqual(episode["outcome"], "insufficient_evidence")
        self.assertFalse(episode["lessons"])

    def test_masked_project_has_no_injected_hint(self):
        self.assertTrue(self.hints(self.packet("Y01", "controlled")))
        self.assertFalse(self.hints(self.packet("Y01", "learned")))

    def test_real_recall_survives_transport(self):
        data = self.packet("Y09", "learned")
        self.assertNotIn("route", data)
        self.assertNotIn("seed", data)
        self.assertEqual(self.hints(data)[0]["target"], data["episode"]["lessons"][0][2])

    def test_stale_control_skipped(self):
        self.assertTrue(self.items["Y26"]["seed"])
        self.assertFalse(self.hints(self.packet("Y26", "controlled")))

    def test_stateless_receives_neither(self):
        for history in ("controlled", "learned"):
            data = self.packet("Y09", history, "stateless")
            self.assertEqual(data["source"], "empty")
            self.assertTrue(set(data).isdisjoint({"episode", "route", "seed"}))

    def test_tampered_strategy(self):
        stored = deepcopy(self.bank["Y09"])
        stored[0]["lessons"] = ()
        with self.assertRaisesRegex(AstraError, "altered_learning_episode"):
            observation(self.items["Y09"], stored, "learned", 1, "hybrid")

    def test_lost_training_episode(self):
        with self.assertRaisesRegex(AstraError, "missing_learning_episode"):
            bind(self.items["Y01"], None)

    def test_foreign_replay_rejected(self):
        data = self.packet("Y09", "learned")
        data["project"] = "changed"
        with self.assertRaisesRegex(AstraError, "learning_origin_mismatch"):
            self.hints(data)

    def test_changed_query_rejected(self):
        altered = dict(self.items["Y09"], query=self.items["Y01"]["query"])
        with self.assertRaisesRegex(AstraError, "learning_origin_mismatch"):
            bind(altered, self.bank["Y09"][0])

    def test_invalid_arm_history_mix(self):
        data = self.packet("Y01", "controlled")
        with self.assertRaisesRegex(AstraError, "invalid_worker_fields"):
            validate(data, "stateless")

    def test_prevent_annotation_leakage(self):
        data = self.packet("Y01", "learned")
        for field in ("key", "path", "answer", "label", "route", "family"):
            with self.assertRaisesRegex(AstraError, "invalid_worker_fields"):
                validate({**data, field: True}, "candidate")

    def test_single_edge_controls(self):
        for edge in (True, False):
            self.assertEqual(suppress("original_only", edge), edge)
            self.assertNotEqual(suppress("hint_only", edge), edge)

    def test_non_boolean_signal(self):
        with self.assertRaisesRegex(AstraError, "invalid_ablation"):
            suppress("hint_only", 0)
