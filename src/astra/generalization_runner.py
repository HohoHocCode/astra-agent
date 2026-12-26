"""CPU-only transfer study. This runner has no policy installation path."""
from time import perf_counter

from .experiment_registry import CANDIDATE
from .generalization_audit import Audit, cold_check, quality
from .generalization_decision import evaluate
from .generalization_fixture import ALL, DEV, CHECK
from .generalization_history import observation, prepare, summarize
from .generalization_registry import (BASE, CAPS, GUARDS, HISTORIES, POLICIES, bundle, inputs,
                                      overview, preflight)
from .protocol import AstraError, require
from .sandbox_runner import _resources, calibration
from .sandbox_transport import batch
from .sandbox_workspace import Sandbox
from .winjob import acquire_lease, close


def schedule(keys, order):
    """Bound each invocation to 16 projects and reverse the entire sequence."""
    require(keys in (ALL, DEV) and type(order) is int and order in (0, 1), "unregistered_grid")
    blocks = []
    for subset in ((DEV, CHECK) if keys == ALL else (DEV,)):
        for history in HISTORIES:
            for policy, arms in ((None, BASE), (CANDIDATE, POLICIES)):
                cells = [(key, cap, arm) for key in subset for cap in CAPS for arm in arms]
                blocks.append((history, policy, cells[::-1] if order else cells))
    return blocks[::-1] if order else blocks


def collect(box, bank, audit, keys):
    grading_ms = 0
    for order in (0, 1):
        for history, policy, cells in schedule(keys, order):
            _resources()
            jobs = [(observation(audit.items[k], bank[k], history, order, arm), cap, arm)
                    for k, cap, arm in cells]
            packets = batch(box, jobs, policy)
            start = perf_counter()
            for (key, cap, arm), (raw, mask) in zip(cells, packets, strict=True):
                audit.add(key, cap, order, arm, history, raw, mask)
            grading_ms += (perf_counter()-start)*1000
            del packets
    return grading_ms


def _run(operation):
    preflight()
    keys = ALL if operation in ("evaluate", "report") else DEV
    start = perf_counter()
    control = calibration() if operation != "history" else None
    ready = perf_counter()
    original = bundle()
    items = inputs(keys)
    splits = {"dev": DEV}
    if keys == ALL:
        splits.update(check=CHECK, all=ALL)
    with Sandbox(*original) as box:
        bank = prepare(items, box.state)
        cold_check(items, bank)
        require(box.verify(), "generalization_integrity")
        report = {"scope": "all" if keys == ALL else "dev", "primary_runs": 0,
                  "learning": {tag: summarize(bank, group) for tag, group in splits.items()}}
        prepared = perf_counter()
        if control:
            audit = Audit(items)
            grading_ms = collect(box, bank, audit, keys)
            audit.check_sources(bank)
            rows = list(audit.rows.values())
            decision = evaluate(rows, keys)
            for h, blocks in decision["histories"].items():
                for tag, result in blocks.items():
                    group = splits.get(tag, keys)
                    for cap, part in result["by_cap"].items():
                        correct = part["methods"]["hybrid"]["correct"]
                        part["regression_rate"] = part["lost_correct"]/correct if correct else None
                        for arm, method in part["methods"].items():
                            method.update(quality(rows, group, h, int(cap), arm))
            metrics = {h: {tag: audit.summary(group, h) for tag, group in splits.items()}
                       for h in HISTORIES}
            masks = len(audit.masks)
            total = "all" if keys == ALL else "dev"
            require(masks == sum(m[total]["masked_runs"] for m in metrics.values()),
                    "mask_count_mismatch")
            report.update(decision, primary_runs=len(rows), distinct_cells=len(rows)//2,
                          masked_runs=masks, routes=metrics, calibration=control,
                          batch_grading_ms=round(grading_ms, 3))
        require(box.verify() and bundle() == original, "generalization_integrity")
        graded = perf_counter()
        box.rollback()
    require(box.cleanup_verified and box.rollback_verified and bundle() == original,
            "generalization_integrity")
    end = perf_counter()
    timers = dict(calibration=ready-start, preparation=prepared-ready,
                  execution_and_audit=graded-prepared, rollback_cleanup=end-graded, total=end-start)
    return {**GUARDS, **report, "verified": True, "cleanup_verified": box.cleanup_verified,
            "rollback_verified": box.rollback_verified, "workspace": box.record(),
            "timing_ms": {name: round(ms*1000, 3) for name, ms in timers.items()}}


def dispatch(operation):
    require(operation in ("overview", "preflight", "preview", "history", "ablation",
                          "evaluate", "reliability", "report"), "unknown_generalization_action")
    if operation == "overview":
        return overview()
    try:
        if operation == "preflight":
            return preflight()
        if operation == "preview":
            return {**preflight(), "cold_runs": len(ALL), "orders": 2,
                    "batches": sum(len(schedule(ALL, i)) for i in (0, 1)),
                    "setup_and_masks_separate": True}
        _resources()
        lease = acquire_lease()
        try:
            if operation == "reliability":
                from .generalization_reliability import drills
                return {**GUARDS, "verified": True, **drills()}
            return _run(operation)
        finally:
            close(lease)
    except (AstraError, OSError) as error:
        return {**GUARDS, "verified": False, "verdict": "INVALID_EXPERIMENT",
                "reason": error.code if isinstance(error, AstraError) else "os_error"}


def markdown(report):
    lines = ["# X01 transfer study", "", f"**{report['verdict']}**", "",
             "Synthetic projects only. Human review required. No automatic changes.", ""]
    if not report.get("verified", True):
        return "\n".join([*lines, f"Stopped with `{report['reason']}`."])
    lines.extend([f"Primary investigations {report['primary_runs']}. "
                  f"Cleanup verified {report['cleanup_verified']}.",
                  f"New correct check answers with seeded history {report['controlled_check_gains']}. "
                  f"With learned history {report['learned_check_gains']}."])
    if "histories" in report:
        lines.extend(["", "| History | Check cap | Stateless | Hybrid | Index | X01 | Original | Hint |",
                      "| --- | --- | --- | --- | --- | --- | --- | --- |"])
        for name, hist in report["histories"].items():
            for cap, part in hist["check"]["by_cap"].items():
                scores = [f"{part['methods'][arm]['correct']}/{part['pairs']}"
                          for arm in BASE + POLICIES]
                lines.append(f"| {name} | {cap} | " + " | ".join(scores) + " |")
        seen = report["learning"]["check"]
        routes = report["routes"]["learned"]["check"]
        lines += ["", f"Learned routes in {seen['with_route']}/{seen['cold_runs']} check projects. "
                  f"X01 intervened {routes['interventions']} times across both budgets.",
                  f"Masked controls {report['masked_runs']}. See JSON for overhead and coverage."]
    return "\n".join(lines)
