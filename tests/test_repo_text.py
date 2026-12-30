"""No local tokenizer, public archive or optional installer required in CI."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from astra.protocol import AstraError
from astra.repo_benchmark import evaluate
from astra.repo_profiles import replay
from astra.repo_samples import fixture
from astra.repo_text import counts, read_text, save_text


class TextAccountingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = patch("astra.repo_text.ROOT", Path(temp.name).resolve())
        root.start()
        self.addCleanup(root.stop)

    def test_recording_does_not_change_scores(self):
        raw = {}
        report = evaluate(fixture(), "dev", detail=True, samples=raw)
        self.assertEqual(len(raw), 24)
        for arm, rows in report["details"].items():
            for row in rows:
                text = raw[arm + "." + row["key"]]
                self.assertEqual(len(text.encode()), row["packet_bytes"])
                self.assertTrue(row["prompt_fits"])
                self.assertNotIn("anchors", json.loads(text))

    def test_count_preserves_digest_without_exposing_data(self):
        meta = save_text({"case.before": "nội dung mẫu\n"})
        out = counts(meta["sample"], len)
        self.assertEqual(out["sha256"], meta["sha256"])
        self.assertEqual(out["raw_bpe_tokens"]["case.before"], len("nội dung mẫu\n"))
        self.assertFalse(out["model_usage_measured"])
        self.assertNotIn("nội dung", str(out))

    def test_replay_all_budgets_only_after_exact_micro_match(self):
        raw, project = {}, fixture()
        primary = evaluate(project, "dev", samples=raw)
        report = replay(project, "dev", raw)
        self.assertEqual(report["provider_calls"], 0)
        for arm, results in report["results"].items():
            self.assertEqual(set(results), {"micro", "compact", "standard"})
            self.assertEqual(results["micro"]["credited"],
                             primary["results"][arm]["evidence_complete"])
            self.assertEqual(results["micro"]["oversized"], 0)
        key = next(iter(raw))
        raw[key] += "\n"
        with self.assertRaisesRegex(AstraError, "sample_mismatch"):
            replay(project, "dev", raw)
        raw.pop(key)
        with self.assertRaisesRegex(AstraError, "unpaired_trials"):
            replay(project, "dev", raw)

    def test_replay_requires_all_original_ranking_signals(self):
        raw, project = {}, fixture()
        evaluate(project, "dev", samples=raw)
        key = next(iter(raw))
        data = json.loads(raw[key])
        data["context"]["evidence"].pop()
        raw[key] = json.dumps(data)
        with self.assertRaisesRegex(AstraError, "missing_rank_signals"):
            replay(project, "dev", raw)

    def test_no_path_or_unstructured_input(self):
        for key in ("../x.json", "A" * 16, "a" * 17):
            with self.assertRaisesRegex(AstraError, "invalid_sample"):
                read_text(key)
        meta = save_text({"a": {}})
        with self.assertRaisesRegex(AstraError, "invalid_sample"):
            read_text(meta["sample"])
