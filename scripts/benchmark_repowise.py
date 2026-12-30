"""Score verified source coverage. The default uses only the two CPU controls."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.context_builder import BUDGETS
from astra.protocol import AstraError
from astra.repo_benchmark import evaluate
from astra.repo_process import exclusive
from astra.repo_provider import PINS, PROJECTS
from astra.repo_sources import load_project, public_files
from astra.repo_tasks import validate_anchors
from astra.repo_text import save_text
from astra.repo_workspace import MODES, optional_adapter


def benchmark(args, samples=None):
    started = time.perf_counter()
    project = load_project(args.project)
    if args.project in PINS:
        validate_anchors(args.project, public_files(args.project))
    loaded = time.perf_counter()
    timing = {"source_and_anchor_ms": round(1000 * (loaded - started), 3)}
    if not args.external:
        report = evaluate(project, args.split, profile=args.profile, detail=args.detail, samples=samples)
        return dict(report, timing=timing)
    with exclusive() as cpu:
        admitted = time.perf_counter()
        provider, reason = optional_adapter(project, args.mode)
        if not provider:
            raise AstraError(reason)
        # Charge the status probe once per using arm. The first question can bypass R4.
        provider.status()
        session = time.perf_counter()
        timing["admission_ms"] = round((admitted - loaded) * 1000, 3)
        timing["provider_ready_ms"] = round((session - admitted) * 1000, 3)
        result = evaluate(project, args.split, profile=args.profile,
                          provider=provider, detail=args.detail, samples=samples)
        for row in result["results"].values():
            overhead = timing["provider_ready_ms"] if row["calls"] else 0
            row["including_ready_ms"] = round(row["attributed_ms"] + overhead, 3)
        return {**result, "provider_mode": args.mode, "admission_cpu_percent": cpu,
                "timing": timing, "projection": provider.transport.head}


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("project", choices=PROJECTS)
    cmd.add_argument("--split", choices=("dev", "check"), required=True)
    cmd.add_argument("--external", action="store_true")
    cmd.add_argument("--mode", choices=MODES, default="fast")
    cmd.add_argument("--profile", choices=tuple(BUDGETS), default="micro")
    cmd.add_argument("--detail", action="store_true")
    cmd.add_argument("--save-text", action="store_true",
                     help="Keep serialized brief samples in the private measurement directory")
    try:
        args = cmd.parse_args()
        samples = {} if args.save_text else None
        started = time.perf_counter()
        report = benchmark(args, samples)
        report["timing"]["batch_ms"] = round((time.perf_counter() - started) * 1000, 3)
        if samples is not None:
            report["text"] = save_text(samples)
        print(json.dumps(report, indent=2))
        return 0
    except (AstraError, OSError, UnicodeError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "local_io"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
