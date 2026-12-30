"""Two CLI rounds on temporary files. Scripted responses only, never a model score."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))

from astra import ledgers, self_grade, self_study
from astra.diagnostics import Snapshot, snapshot
from astra.protocol import CONTEXT, MODEL, Completion, Message, Usage
from astra.self_tasks import snapshots

WITH_WASI = __name__ == "__main__" and sys.argv[1:] == ["--with-wasi"]


def invoke(cli, *args):
    if WITH_WASI and args[0] in ("controls", "prepare", "score"):
        # Wait only in this opt-in rehearsal. The CLI checks the limits again.
        end = time.monotonic() + 180
        while True:
            state = snapshot()
            ram = state.available_gib or 0
            if (state.d_free_gib or 0) <= 15 or ram >= 3.05 or time.monotonic() >= end:
                break
            time.sleep(10)
        print(f"{args[0]} available_GiB={ram:.2f}", flush=True)
    out = io.StringIO()
    with patch.object(sys, "argv", ["fixture", *args]), redirect_stdout(out):
        code = cli["main"]()
    messages = [json.loads(s) for s in out.getvalue().splitlines()]
    if code:
        reason = next((m["error"] for m in messages if "error" in m), "unknown")
        raise AssertionError(f"Unexpected CLI status {code} for {args[0]} ({reason})")
    return messages


class Scripted:
    """Only used with temporary RUNS and CACHE. LiveBackend is never constructed."""
    def __init__(self, replies):
        self.replies = iter(replies)
        self.screen = dict(candidate=True, synthetic=True)
        self.events, self.rows = [], []
        self.ready = dict(model=MODEL, context=CONTEXT, authenticated=True,
                          startup_including_checks_s=1, unkeyed_status=401)

    def preflight(self):
        pass

    start = cancel = wait_for_cpu = preflight

    def stream(self, request, callback):
        answer = next(self.replies)
        self.rows.append(dict(key="turn" + str(len(self.rows) + 1), wall_s=1, total_s=2,
                              trim=dict(status="ok"), prompt=40, cached=2, generated=20))
        return Completion(Message("assistant", answer), "stop", Usage(40, 20))

    def shutdown(self):
        guard = dict(peak_vram_mib=1, peak_temp_c=1, min_avail_phys_gib=2,
                     min_commit_margin_gib=8, min_c_free_gib=16)
        self.release = dict(clean=True, turns=len(self.rows), cross_checked=True, guard=guard)


class SelfFlow(unittest.TestCase):
    def test_from_controls_through_split_retry_and_local_diff(self):
        with patch.object(sys, "path", sys.path.copy()):
            live = runpy.run_path(str(ROOT / "scripts/live.py"))
            grade = runpy.run_path(str(ROOT / "scripts/self_study.py"))
        source = snapshots()
        failures = [k for k, (a, b) in source.items() if a != b]
        batches = iter([["KEEP"] * len(source), [source[k][0] for k in failures[:2]],
                        [source[k][0] for k in failures[2:]]])
        if not WITH_WASI:
            self.enterContext(patch.dict(grade["execute"].__globals__, snapshot=lambda: Snapshot(4, 8, 20)))
            self.enterContext(patch.object(self_study, "controls", return_value=dict(
                study=self_study.version(), tasks=6, reference_checks=36, starter_checks=20,
                starter_solved=1)))
            self.enterContext(patch.object(self_study, "negative_controls", return_value=3))

            def fake_worker(rows):
                result = []
                for row in rows:
                    key = row["key"]
                    fixed = repr(source[key][0].strip()) in row["candidate"]
                    bits = "111111" if fixed else self_grade.START[key]
                    flags = [v == "1" for v in bits[:len(row["inputs"])]]
                    result.append(dict(key=key, outcomes=flags, reason="correct" if all(flags)
                                       else "mismatch"))
                return dict(results=result)
            self.enterContext(patch.object(self_grade, "run_guest", side_effect=fake_worker))

        def generate(*args):
            messages = invoke(live, "improve", *args)
            return next(m["ledger"] for m in messages if "ledger" in m)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            with (patch.object(ledgers, "RUNS", root / "private" / "runs"),
                  patch.object(self_study, "CACHE", root),
                  patch.dict(live["execute"].__globals__, ROOT=root,
                             LiveBackend=lambda: Scripted(next(batches)))):
                self.assertEqual(invoke(grade, "controls")[0]["negative_controls"], 3)
                first = generate()
                self.assertEqual(invoke(grade, "prepare", first)[0]["revision_keys"], failures)
                retries = [generate("--retry", first, *(arg for k in group for arg in ("--case", k)))
                           for group in (failures[:2], failures[2:])]
                report = invoke(grade, "score", first, "--retry", *retries)[0]
                self.assertEqual(report["initial"]["solved"], 1)
                self.assertEqual(report["final"]["solved"], 6)
                self.assertEqual(report["retry_losses"], 0)
                self.assertFalse(report["applied"])
                self.assertEqual(report["recovered"], failures)
                doc = json.loads((root / report["local_report"]).read_bytes())
                self.assertEqual([k for k, value in doc["diffs"].items() if value], failures)
        self.assertFalse(root.exists())
        self.assertEqual(snapshots(), source)


if __name__ == "__main__":
    if WITH_WASI:
        print("Synthetic CLI rehearsal with fixed replies and real guest checks. No model scores.")
    unittest.main(argv=[sys.argv[0]])
