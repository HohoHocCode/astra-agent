"""Astra 1.25 CPU evidence study on registered inputs. No network or model."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.context_benchmark import study
from astra.context_cases import registration
from astra.diagnostics import snapshot
from astra.protocol import AstraError, require
from astra.repo_process import exclusive
from astra.repo_text import load_counter, save_text
from astra.winjob import Job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("register", "synthetic", "dev", "check"))
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--controls", action="store_true", help="Only C0 on development inputs")
    parser.add_argument("--tokens", action="store_true", help="Requires the local raw BPE counter")
    parser.add_argument("--save-text", action="store_true", help="Keep private prompt samples")
    args = parser.parse_args()
    try:
        if args.split == "register":
            require(not (args.controls or args.detail or args.save_text or args.tokens),
                    "unexpected_option")
            print(json.dumps(registration(), indent=2))
            return 0
        with exclusive() as cpu:
            job = Job(worker=False)
            try:
                job.assign()
                low = float("inf")

                def guard():
                    nonlocal low
                    low = min(low, snapshot().available_gib or 0)
                    require(low >= 2, "memory_pressure")

                guard()
                start = time.perf_counter()
                counter = load_counter() if args.tokens else None
                report = study(args.split, guard, counter=counter, detail=args.detail,
                               controls=args.controls, save=save_text if args.save_text else None)
                require(job.active() == 1, "job_cleanup")
                report["host"] = dict(seconds=round(time.perf_counter() - start, 3),
                                      cpu_before=cpu, min_free_gib=round(low, 3),
                                      peak_mib=job.peak_mib(), remaining_children=job.active()-1)
                print(json.dumps(report, separators=(",", ":")))
            finally:
                job.close()
        return 0
    except (AstraError, MemoryError, OSError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError)
                          else "resource_error"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
