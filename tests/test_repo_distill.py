"""Faithfulness and reversibility of the optional log filter. No subprocess required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from astra.protocol import AstraError
from astra.repo_distill import PROBES, probe, score, transcript, unframe


class DistillTest(unittest.TestCase):
    def setUp(self):
        self.raw, self.code, self.markers = transcript("pytest")
        self.short = ("\r\n".join(self.markers) + "\r\n[repowise#0123456789ab: pytest]").encode()

    def check(self, data, status, recovered):
        return score(self.raw, self.code, self.markers, status, data, recovered)

    def test_all_cases_registered(self):
        self.assertEqual(len(PROBES), 8)
        for name in PROBES[:5]:
            raw, code, markers = transcript(name)
            self.assertTrue(all(m.encode() in raw for m in markers))
            self.assertEqual(code, int(name != "benchmark"))

    def test_lossless_and_smaller(self):
        result = self.check(self.short, 1, self.raw.replace(b"\n", b"\r\n"))
        self.assertTrue(result["eligible"])
        self.assertGreater(result["original_bytes"], result["rendered_bytes"])

    def test_unchanged_is_never_a_saving(self):
        result = self.check(self.raw, 1, None)
        self.assertTrue(result["reversible"])
        self.assertFalse(result["eligible"])

    def test_dropped_assertion_disqualifies_output(self):
        rendered = self.short.replace(b"AssertionError", b"Error")
        self.assertFalse(self.check(rendered, 1, self.raw)["eligible"])

    def test_wrong_exit_status_disqualifies_output(self):
        self.assertFalse(self.check(self.short, 0, self.raw)["eligible"])

    def test_recovery_must_reproduce_every_byte(self):
        for recovered in (None, self.raw[:-1], b"", self.raw + b"\n"):
            self.assertFalse(self.check(self.short, 1, recovered)["eligible"])

    def test_remove_only_the_cli_delimiter(self):
        self.assertEqual(unframe(b"end\r\n\r\n\r\n"), b"end\n\n")
        self.assertEqual(unframe(b"end\n"), b"end")
        self.assertEqual(unframe(b"\n"), b"")
        with self.assertRaisesRegex(AstraError, "distill_framing"):
            unframe(b"end")
        self.assertFalse(self.check(self.short, 1, unframe(self.raw))["eligible"])

    def test_reference_is_bound_to_one_exact_key(self):
        for text in (self.short * 2, self.short.replace(b"012345", b"../xyz")):
            self.assertFalse(self.check(text, 1, self.raw)["eligible"])

    def test_no_passthrough(self):
        with patch("astra.repo_distill.cli") as run:
            with self.assertRaisesRegex(AstraError, "unknown_transcript"):
                probe("git status")
            run.assert_not_called()

    def test_fixed_transcript_is_recovered_once(self):
        with tempfile.TemporaryDirectory() as temp, patch(
                "astra.repo_distill.ROOT", Path(temp).resolve()), patch(
                "astra.repo_distill.isolated_env", return_value={}), patch(
                "astra.repo_distill.cli", side_effect=[
                    (1, self.short + b"\n", 5), (0, self.raw + b"\n", 7)]) as run:
            result = probe("pytest")
            self.assertEqual(run.call_args_list[0].args[0], ("distill", "--", "emit.cmd"))
            self.assertEqual(run.call_args_list[1].args[0], ("expand", "0123456789ab"))
            self.assertEqual(result["peak_mib"], 7)
            self.assertTrue(result["eligible"])
            self.assertEqual(list(Path(temp).iterdir()), [])
