"""Count a local registered sample with the matching BPE tables in an optional CPU job."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.protocol import AstraError, require
from astra.repo_process import exclusive
from astra.repo_text import counts, load_counter
from astra.winjob import Job


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("samples", nargs="+", help="IDs emitted by the explicit --save-text option")
    args = cmd.parse_args()
    try:
        require(len(args.samples) <= 16, "too_many_samples")
        with exclusive():
            job = Job(worker=False)
            try:
                job.assign()
                counter = load_counter()
                result = [counts(key, counter) for key in args.samples]
                require(job.active() == 1, "counter_cleanup")
                print(json.dumps(dict(samples=result, job_peak_mib=job.peak_mib()), indent=2))
            finally:
                job.close()
        return 0
    except (AstraError, OSError, MemoryError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else "local_io"}),
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
