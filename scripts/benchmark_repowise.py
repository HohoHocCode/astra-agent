"""Score verified source coverage. The default uses only the two CPU controls."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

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
    project = load_project(args.project)
    if args.project in PINS:
        validate_anchors(args.project, public_files(args.project))
    if not args.external:
        return evaluate(project, args.split, profile=args.profile, detail=args.detail, samples=samples)
    with exclusive() as cpu:
        provider, reason = optional_adapter(project, args.mode)
        if not provider:
            raise AstraError(reason)
        result = evaluate(project, args.split, profile=args.profile,
                          provider=provider, detail=args.detail, samples=samples)
        return {**result, "provider_mode": args.mode, "admission_cpu_percent": cpu}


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
        report = benchmark(args, samples)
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
