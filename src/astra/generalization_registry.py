"""Closed inputs for the independent Y evaluation, separate from X01 admission."""
from hashlib import sha256

from .experiment_registry import CANDIDATE
from .generalization_fixture import ALL, DEV, CHECK, family, sample
from .memory_schema import digest
from .protocol import require
from .sandbox_runner import _resources
from .sandbox_transport import material, _load

BASELINE = "6e301787eac55b79047824f2c755b24cea8f7555"
HISTORIES = ("controlled", "learned")
CAPS = (4, 12)
BASE = ("stateless", "hybrid")
POLICIES = ("index", "candidate", "original_only", "hint_only")
ARMS = BASE + POLICIES
GUARDS = {"model_loaded": False, "automatic_changes": 0, "private_store": False,
          "review_required": True}


def split_guard(keys):
    require(type(keys) is tuple and keys in (DEV, ALL), "invalid_generalization_keys")
    require(len(DEV) == len(CHECK) == 16 and len(ALL) == len(set(ALL)) == 32
            and set(DEV).isdisjoint(CHECK) and set(DEV + CHECK) == set(ALL)
            and all({family(k) for k in subset} == {family(k) for k in ALL}
                    and len({family(k) for k in subset}) == 8 for subset in (DEV, CHECK)),
            "invalid_generalization_split")


def inputs(keys):
    split_guard(keys)
    items = {k: sample(k) for k in keys}
    require(all(set(v) == {"project", "files", "query", "route", "seed"}
                for v in items.values()), "unexpected_fixture_field")
    for field in ("project", "files"):
        require(len({digest(d[field]) for d in items.values()}) == len(keys),
                "duplicate_fixture_origin")
    return items


def bundle():
    sources, changes, grading = material()
    # X01's original source pin covers the 31 planner modules, not its adapter.
    require(sha256(sources["worker.py"]).hexdigest() ==
            ("6c35485495adf5208f41e721ed3c346e"
             "6b3c221ca3ee5dab98c0c9c614e66bd2")
            and sha256(changes["src/astra/candidate_strategy.py"]).hexdigest() ==
            ("59e44aff3c1e7295861ca664e4bc6d96"
             "02c5428842ef14f353620456aeda243e"), "x01_adapter_mismatch")
    sources["src/astra/sandbox_worker.py"] = sources["worker.py"]
    sources["worker.py"] = _load("generalization_worker")
    changes["src/astra/generalization_arms.py"] = _load("generalization_arms")
    for name in ("fixture", "labels", "check", "check_labels", "registry", "history",
                 "decision", "audit"):
        module = "generalization_" + name
        grading[module + ".py"] = _load(module)
    return sources, changes, grading


def overview():
    split_guard(ALL)
    return {**GUARDS, "verified": True, "baseline": BASELINE, "candidate": CANDIDATE,
            "histories": list(HISTORIES), "arms": list(ARMS), "caps": list(CAPS),
            "projects": len(ALL), "dev": len(DEV), "check": len(CHECK),
            "planned_primary_runs": len(ALL)*len(HISTORIES)*len(ARMS)*len(CAPS)*2,
            "qualification": {"minimum_learned_check_gains": 2, "minimum_families": 2,
                              "cap12_changes_allowed": 0, "losses_allowed": 0}}


def preflight():
    _resources()
    sources, extra, grading = bundle()
    require(len(sources) == 33 and len(extra) == 2 and not any(
        name.split("/")[-1] in grading for name in sources | extra), "oracle_in_worker")
    return {**overview(), "job_limit_mib": 200, "minimum_free_mib": 512,
            "worker_files": len(sources), "candidate_files": len(extra),
            "grader_files": len(grading), "dry_run": True}
