"""One sequential Windows CPU experiment, with no model and no persistent store."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.protocol import require
from astra.route_combo import SIZE, evaluate
from astra.winjob import Job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=SIZE)
    args = parser.parse_args()
    job = Job(worker=False)
    try:
        job.assign()
        data = evaluate(args.split)
        data.update(job_peak_mib=job.peak_mib(), remaining_children=job.active() - 1)
        require(data["job_peak_mib"] < 200 and data["remaining_children"] == 0, "combo_job")
        print(json.dumps(data))
    finally:
        job.close()


if __name__ == "__main__":
    main()
