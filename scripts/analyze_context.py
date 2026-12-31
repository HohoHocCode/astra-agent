"""Inspect selection reasons for one native CPU lookup, without a grader or raw code."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.context_builder import byte_count
from astra.context_builder_v2 import brief
from astra.protocol import AstraError
from astra.repo_provider import PROJECTS
from astra.repo_sources import load_project
from astra.retrieval_router import Router


def explain(project, query, arm, detail=False):
    trace = {}
    router = Router(project.index, query)
    report = brief(project, router, arm, trace=trace)
    ctx = report["context"]
    chosen = {(p, n) for p, n, _, _, _ in trace["choices"]}
    visible = {(r["path"], n) for r in ctx["evidence"] for s in r["snippets"]
               for n in range(s["start"], s["end"] + 1)}
    result = dict(builder=report["builder"], source=project.identity(), arm=arm,
                  ranked=report["ranked"], intents=trace["intents"], units=trace["candidates"],
                  matched=trace["scored"], evidence_bytes=ctx["bytes"], status=ctx["status"],
                  packet_bytes=byte_count(report) + 1, clipped=ctx["scan_clipped"],
                  choices=[dict(path=p, line=n, score=value, signals=signals, variant=i)
                           for p, n, value, signals, i in trace["choices"]])
    if detail:
        for row in trace["statements"]:
            p, a, b = row["path"], row["start"], row["end"]
            row["decision"] = (
                "focus" if (p, a) in chosen else
                "included" if all((p, i) in visible for i in range(a, b + 1)) else
                "budget" if (p, a) in trace["budget"] else
                "low_priority" if row["score"] else "no_signal")
        result["statements"] = trace["statements"]
    return result


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("project", choices=PROJECTS)
    cmd.add_argument("question")
    cmd.add_argument("--arm", choices=("graph", "bm25"), default="graph")
    cmd.add_argument("--detail", action="store_true")
    args = cmd.parse_args()
    try:
        print(json.dumps(explain(load_project(args.project), args.question, args.arm, args.detail),
                         indent=2))
        return 0
    except (AstraError, OSError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError)
                          else "local_io"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
