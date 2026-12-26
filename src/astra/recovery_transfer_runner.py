"""Sequential G batches. Never serialize answers, splits or project keys to a worker."""
from time import perf_counter

from .protocol import require
from .recovery_transfer_decision import evaluate
from .recovery_transfer_fixture import ALL, DEV, sample
from .recovery_transfer_grader import audit, grade
from .recovery_transfer_metrics import summarize
from .recovery_transfer_registry import (CAPS, FLAGS, PIN, bundle, fingerprint, schedule)
from .sandbox_runner import _resources
from .sandbox_transport import recovery_batch
from .sandbox_workspace import Sandbox
from .winjob import acquire_lease, close


def _remember(facts, row, info):
    key = row["key"], row["cap"], row["arm"]
    if row["order"] == 0:
        require(key not in facts, "duplicate_transfer_trial")
        facts[key] = info
    else:
        require(facts.get(key) == info, "transfer_trace_drift")
    if row["arm"] == "r01":
        index = facts[key[:2]+("index",)]
        require(info["signal"] == index["signal"], "transfer_probe_drift")


def _collect(box, keys):
    rows, facts = [], {}
    batches = parity = 0
    for order, arm, cells in schedule(keys):
        _resources()
        jobs = [(dict(sample(k), order=order), cap, arm) for k, cap in cells]
        packets = recovery_batch(box, jobs, arm)
        batches += 1
        require(len(packets) == len(cells), "missing_transfer_results")
        for (key, cap), (data, _, _), (raw, mask) in zip(cells, jobs, packets, strict=True):
            require(mask is None, "unexpected_transfer_mask")
            row, info = grade(key, cap, order, arm, data, raw)
            _remember(facts, row, info)
            rows.append(row)
            parity += raw["parity"]
        del packets
    require(parity == len(keys)*len(CAPS), "missing_transfer_replay")
    decision = evaluate(rows, keys)
    return dict(decision, **summarize(decision, rows, facts, keys), trials=len(rows),
                parity_checks=parity, projects=len(keys), batches=batches)


def run(keys):
    require(type(keys) is tuple and keys in (DEV, ALL), "unregistered_transfer_split")
    _resources()
    lease = acquire_lease()
    try:
        start = perf_counter()
        original = bundle()
        seal = fingerprint(original[2])
        if keys == ALL:
            from .recovery_transfer_seal import STUDY
            require(seal == STUDY, "transfer_protocol_changed")
        integrity = audit(keys)
        with Sandbox(*original) as box:
            try:
                result = _collect(box, keys)
                require(box.verify() and bundle() == original, "transfer_integrity")
            finally:
                box.rollback()
        require(box.cleanup_verified and box.rollback_verified and bundle() == original,
                "transfer_integrity")
        return dict(result, **FLAGS, policy_pin=PIN, study_pin=seal, audit=integrity,
                    workspace=box.record(), rollback_verified=True, cleanup_verified=True,
                    elapsed_ms=round((perf_counter()-start)*1000, 3))
    finally:
        close(lease)
