"""Offline controls, visible feedback and final checks for the six-function experiment."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra import self_study
from astra.diagnostics import snapshot
from astra.protocol import AstraError, require
from astra.self_tasks import TASKS, snapshots


def execute(args):
    if args.action == "inspect":
        pairs = snapshots()
        return dict(study=self_study.version(), functions=len(pairs),
                    mutations=sum(a != b for a, b in pairs.values()),
                    visible=sum(len(t.visible) for t in TASKS.values()),
                    unshown=sum(len(t.hidden) for t in TASKS.values()))
    state = snapshot()
    require((state.available_gib or 0) >= 3 and (state.d_free_gib or 0) > 15, "grading_pressure")
    if args.action == "controls":
        return self_study.verify_controls()
    if args.action == "prepare":
        return self_study.prepare(args.files)
    return self_study.score(args.files, args.retry)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("inspect")
    sub.add_parser("controls")
    sub.add_parser("prepare").add_argument("files", nargs="+")
    score = sub.add_parser("score")
    score.add_argument("files", nargs="+")
    score.add_argument("--retry", nargs="+", default=[])
    args = p.parse_args()
    try:
        print(json.dumps(execute(args)))
    except (AstraError, OSError, ValueError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else type(exc).__name__}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
