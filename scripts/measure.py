"""Run one sequential Windows check with a 200 MiB committed-memory job limit."""
import json
import runpy
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from astra.winjob import Job, peak_working_set_mib


def main():
    options = {"test": ["test"], "bench": ["bench"], "reliability": ["runtime", "reliability"],
               "retrieval": ["project", "evaluate"], "planning": ["plan", "evaluate"],
               "memory": ["memory", "evaluate"], "experience": ["experience", "evaluate"],
               "compare": ["experience", "compare"], "workload": ["experience", "workload"],
               "profile": ["experience", "profile"], "storage": ["experience", "storage"],
               "storage-workload": ["experience", "storage-workload"],
               "storage-reliability": ["experience", "reliability"],
               "retention": ["experience", "retention"], "quality": ["experience", "quality"],
               "timeline": ["experience", "timeline"], "lifecycle": ["experience", "lifecycle"],
               "quality-evaluate": ["experience", "quality-evaluate"],
               "selective": ["experience", "selective"], "session": ["experience", "session"]}
    for view in ("overview", "patterns", "causes", "proposals", "experiments", "evaluate"):
        options["analysis-" + view] = ["analysis", view]
    for view in ("list", "preflight", "preview", "run", "evaluate", "recovery", "report"):
        extra = ["--experiment", "X01"] if view in ("preview", "run", "report") else []
        options["sandbox-" + view] = ["sandbox", view, *extra]
    for view in ("overview", "preflight", "preview", "history", "ablation", "evaluate",
                 "reliability", "report"):
        options["generalization-" + view] = ["generalization", view]
    for view in ("overview", "preflight", "diagnose", "frontier", "simulate", "compare",
                 "evaluate", "reliability", "report"):
        task = ["--task", "Z01"] if view in ("diagnose", "frontier", "simulate") else []
        options["search-recovery-" + view] = ["search-recovery", view, *task]
    for view in ("overview", "preflight", "preview", "coverage", "compare", "failures",
                 "reliability", "evaluate", "report"):
        options["recovery-transfer-" + view] = ["recovery-transfer", view]
    for split in ("dev", "check"):
        for mode in ("planning", "memory"):
            options[f"routes-{mode}-{split}"] = ["routes", mode, "--split", split]
    if len(sys.argv) != 2 or sys.argv[1] not in options:
        raise SystemExit("Usage: python -I -B -S scripts/measure.py " + "|".join(options))
    command = sys.argv[1]
    job = Job(worker=False)
    try:
        job.assign()
        sys.argv = ["run.py", *options[command]]
        try:
            runpy.run_path(str(ROOT / "run.py"), run_name="__main__")
        finally:
            deadline = time.monotonic() + 1
            while job.active() > 1 and time.monotonic() < deadline:
                time.sleep(0.02)
            report = {"command": command, "job_peak_mib": job.peak_mib(),
                      "parent_peak_working_set_mib": peak_working_set_mib(),
                      "remaining_children": job.active() - 1, "limit_mib": 200}
            print(json.dumps(report), file=sys.stderr)
            if report["remaining_children"] != 0 or report["job_peak_mib"] >= 200:
                raise SystemExit("Resource check failed.")
    finally:
        job.close()


if __name__ == "__main__":
    main()
