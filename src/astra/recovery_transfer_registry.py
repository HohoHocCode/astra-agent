"""Protocol for independent G studies on the frozen 1.20 worker."""
from hashlib import sha256

from .protocol import require
from .sandbox_runner import _resources
from .sandbox_transport import _load, material

REVISION = "120c86633f56ecf3e4671d424241d1c96bc80919"
ARMS = ("adaptive", "shallow", "budget", "index", "r01")
CAPS = (4, 6, 12)
BATCH = 48
FLAGS = dict(verified=True, review_required=True, automatic_changes=0, private_store=False,
             model_loaded=False, planner_changed=False, synthetic=True)
FROZEN = """
recovery_controller recovery_diagnosis recovery_feasibility search_frontier
recovery_strategies recovery_worker recovery_decision recovery_evaluation sandbox_grader
planning_eval sandbox_transport sandbox_workspace sandbox_runner
""".split()
PIN = ("e33158d12af926a4969093e1db2d2c6d"
       "61f449a4b3491951d461e13d5cede593")


def fingerprint(parts):
    values = (name + "=" + sha256(content).hexdigest() for name, content in parts.items())
    return sha256("|".join(values).encode("ascii")).hexdigest()


def frozen():
    parts = {name: _load(name) for name in FROZEN}
    require(fingerprint(parts) == PIN, "recovery_transfer_baseline_changed")
    return parts


def bundle():
    sources, _, grading = material()
    base = frozen()
    sources["worker.py"] = base["recovery_worker"]
    for name in FROZEN[:4]:
        sources["src/astra/" + name + ".py"] = base[name]
    for name in FROZEN[6:]:
        grading[name + ".py"] = base[name]
    for suffix in ("registry", "fixture", "labels", "check", "check_labels", "grader", "decision",
                   "coverage", "failures", "metrics", "runner"):
        name = "recovery_transfer_" + suffix
        grading[name + ".py"] = _load(name)
    candidate = {"src/astra/recovery_strategies.py": base["recovery_strategies"]}
    return sources, candidate, grading


def overview():
    from .recovery_transfer_fixture import ALL, CHECK, DEV, MIXED, STRESS

    return dict(FLAGS, revision=REVISION, policy_pin=PIN, arms=list(ARMS), caps=list(CAPS),
                development=list(DEV), check_projects=len(CHECK), orders=2,
                cohorts={name: {"dev": len(set(keys) & set(DEV)),
                                "check": len(set(keys) & set(CHECK))}
                         for name, keys in (("mixed", MIXED), ("stress", STRESS))},
                history="cold", planned_trials=len(ALL)*30, planned_parity_checks=len(ALL)*3)


def preflight():
    _resources()
    sources, extra, grading = bundle()
    return dict(overview(), job_limit_mib=200, sources=len(sources)-1,
                candidate_files=len(extra), grader_files=len(grading), dry_run=True)


def schedule(keys):
    """Second pass reverses arm, batch, project and cap order together."""
    from .recovery_transfer_fixture import ALL, DEV

    require(type(keys) is tuple and keys in (DEV, ALL), "unregistered_transfer_split")
    cells = [(key, cap) for key in keys for cap in CAPS]
    for order in (0, 1):
        if order:
            cells.reverse()
        for arm in (reversed(ARMS) if order else ARMS):
            for i in range(0, len(cells), BATCH):
                yield order, arm, cells[i:i+BATCH]


def preview():
    from .recovery_transfer_fixture import ALL, DEV

    return dict(overview(), batch_size=BATCH, dry_run=True,
                dev_batches=len(list(schedule(DEV))), full_batches=len(list(schedule(ALL))),
                job_limit_mib=200, parallel_workers=1)
