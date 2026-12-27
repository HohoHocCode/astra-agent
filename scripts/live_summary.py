"""Read only fully released runs and print aggregate data. Do not print predictions."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.ledgers import read_run
from astra.live_metrics import dist, metrics
from astra.protocol import CONTEXT, MODEL, AstraError, require
from astra.study_report import paired


def summary(files, control=None, variants=(), reuse_minimal=False):
    require(files and len(set(files)) == len(files), "duplicate_run")
    groups = {name.split("-")[0] for name in files}
    require(len(groups) == 1, "mixed_operations")
    operation = next(iter(groups))
    startup_times = []
    guards = []
    cases = []
    checked = 0
    for name in files:
        ready, results, release = read_run(name)
        require(ready["model"] == MODEL and ready["context"] == CONTEXT, "wrong_profile")
        startup_times.append(ready["startup_including_checks_s"])
        guards.append(release["guard"])
        checked += int(release["cross_checked"])
        cases += results
    if control or variants or reuse_minimal:
        require(operation == "study", "not_study")
        return paired(cases, control, variants, reuse_minimal=reuse_minimal)
    report = metrics(cases)
    if operation in ("public", "revise", "ask", "cycle"):
        report["completed"] = report.pop("success")
        report.pop("seconds_per_success")
    return dict(operation=operation, sessions=len(files), startup_s=dist(startup_times),
                cross_checked=checked, guard={
                    k: (min if k.startswith("min_") else max)(r[k] for r in guards)
                    for k in ("min_avail_phys_gib", "peak_vram_mib", "peak_temp_c",
                              "min_commit_margin_gib", "min_c_free_gib", "max_gap_s")},
                measurements=report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", help="Released ledger basenames for one operation")
    parser.add_argument("--control", help="Require paired coverage against this study arm")
    parser.add_argument("--variant", action="append", default=[], help="Candidate arm, repeatable")
    parser.add_argument("--reuse-minimal", action="store_true", help="Map P01 to identical ReAct")
    try:
        args = parser.parse_args()
        print(json.dumps(summary(args.files, args.control, args.variant, args.reuse_minimal), indent=2))
    except (AstraError, OSError, KeyError, TypeError, ValueError) as error:
        code = error.code if isinstance(error, AstraError) else "invalid_ledger"
        print(json.dumps({"error": code}))
        raise SystemExit(1)
