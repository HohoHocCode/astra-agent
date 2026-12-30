"""Small independent controls for the navigation scorer and source provenance."""
from dataclasses import replace
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from astra.protocol import AstraError
from astra.repo_benchmark import evaluate, compare, grade
from astra.repo_evidence import packet
from astra.repo_process import isolated_env, admission
from astra.repo_provider import Observation
from astra.repo_samples import fixture
from astra.repo_tasks import Task
from astra.repo_workspace import verify_files, open_workspace, optional_adapter
from astra.retrieval_router import Router


class Fake:
    def __init__(self, project):
        self.index = project.index
        self.prompts = []

    def observe(self, prompt):
        self.prompts.append(prompt)
        return Observation(self.index.digest, prompt, (), "provider_degraded", 1, 5.0)


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.project = fixture()

    def test_offline_arms(self):
        report = evaluate(self.project, "dev")
        self.assertEqual(report["registered"], 12)
        self.assertEqual(list(report["results"]), ["graph", "bm25"])
        self.assertFalse(report["model"])

    def test_fallback_not_counted(self):
        fake = Fake(self.project)
        report = evaluate(self.project, "dev", provider=fake)
        self.assertEqual(len(fake.prompts), 12)
        self.assertTrue(all(type(q) is str for q in fake.prompts))
        for arm in ("repowise", "fusion"):
            row = report["results"][arm]
            self.assertEqual(row["fallbacks"]["provider_degraded"], 12)
            self.assertEqual(row["provider_ms"], 60)
            self.assertEqual(row["evidence_complete"], 0)
            self.assertEqual(row["recall_at_5"], 0)
            self.assertEqual(row["hit_at_1"], 0)
            self.assertGreaterEqual(row["attributed_ms"], row["provider_ms"])
            self.assertGreater(row["delivered_including_fallback"], 0)
            self.assertFalse(row["repeat_for_quality"])
        self.assertGreater(report["results"]["routed"]["direct"], 0)

    def test_interrupted_batch_never_valid(self):
        fake = Fake(self.project)
        original = fake.observe
        fake.observe = lambda q: replace(original(q), reason="memory_pressure")
        with self.assertRaisesRegex(AstraError, "batch_interrupted"):
            evaluate(self.project, "dev", provider=fake)
        self.assertEqual(len(fake.prompts), 1)

    def test_matching_path_alone_does_not_satisfy_anchor(self):
        task = Task("probe", "dev", "test", "find example", (("a", 3, "name"), ("b", 4, "test")))
        row = dict(spans=[("a", 1, 3), ("b", 1, 3)], paths=["a", "b"], fallback=False)
        result = grade(task, row)
        self.assertFalse(result["complete"])
        self.assertEqual(result["hits_1"], 1)
        self.assertEqual(result["hits_3"], 2)

    def test_missing_pair_is_not_a_win(self):
        with self.assertRaisesRegex(AstraError, "unpaired_trials"):
            compare({"graph": [], "bm25": []}, ("graph", "bm25"))

    def test_profile_switch_keeps_evidence_bound_to_the_source(self):
        router = Router(self.project.index, "Locate schedule_pear")
        for profile in ("micro", "compact", "standard"):
            self.assertEqual(packet(self.project, router, "graph", profile)["context"]["profile"],
                             profile)

    def test_provider_environment_has_no_user_credentials(self):
        with tempfile.TemporaryDirectory() as path, patch.dict(os.environ, {
                "SystemRoot": "Windows", "OPENAI_API_KEY": "inert",
                "CODEX_HOME": "old", "REPOWISE_PROVIDER": "other"}), patch(
                "astra.repo_process.shutil.which", return_value="git"):
            env = isolated_env(Path(path))
            self.assertNotIn("OPENAI_API_KEY", env)
            self.assertNotIn("REPOWISE_PROVIDER", env)
            self.assertEqual(env["CODEX_HOME"], path)
            self.assertEqual(env["REPOWISE_OFFLINE"], "1")
            self.assertEqual(env["REPOWISE_PARSE_WORKERS"], "1")

    def test_missing_provider_does_not_trigger_network(self):
        with patch("astra.repo_workspace.PYTHON") as binary:
            binary.is_file.return_value = False
            self.assertEqual(optional_adapter(self.project, "fast"), (None, "not_installed"))

    def test_reject_unknown_workspace(self):
        with self.assertRaisesRegex(AstraError, "unknown_project"):
            open_workspace(self.project, "../other")

    def test_detect_new_untracked_source_or_changed_content(self):
        with tempfile.TemporaryDirectory() as path:
            target = Path(path).resolve() / "repo"
            for name, value in self.project.index.files.items():
                dest = target / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(value.encode())
            verify_files(target, self.project.index)
            dest.write_bytes(b"pass")
            with self.assertRaisesRegex(AstraError, "projection_changed"):
                verify_files(target, self.project.index)
            (target / ".mcp.json").write_bytes(b"{}")
            with self.assertRaisesRegex(AstraError, "projection_changed"):
                verify_files(target, self.project.index)

    @unittest.skipUnless(sys.platform == "win32", "Windows host check")
    def test_host_gate_preserves_cpu_and_memory_limits(self):
        with patch("astra.repo_process.snapshot") as snap, patch(
                "astra.repo_process.time.sleep"), patch("astra.repo_process.idle_sample") as cpu:
            host = snap.return_value
            host.c_free_gib, host.d_free_gib = 12, 16
            host.available_gib = 2.99
            with self.assertRaisesRegex(AstraError, "memory_busy"):
                admission()
            host.available_gib = 3.1
            cpu.side_effect = [(0, 0, 0), (81, 80, 20)]
            with self.assertRaisesRegex(AstraError, "cpu_busy"):
                admission()
            cpu.side_effect = [(0, 0, 0), (83, 80, 20)]
            self.assertEqual(admission(), 17.0)
