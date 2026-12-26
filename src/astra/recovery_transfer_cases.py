"""Independent probes and one Dev-only transfer study per smoke invocation."""
from collections import Counter
from itertools import product
import json

from .plan_schema import CONTEXT, MAX_REVISIONS, TOOL_BYTES
from .protocol import AstraError, require
from .recovery_transfer_coverage import ratio
from .recovery_transfer_failures import CODES, classify, indicators, witnesses
from .recovery_transfer_fixture import DEV, family, group
from .recovery_transfer_registry import ARMS, BATCH, CAPS, overview, preview, schedule
from .recovery_transfer_runner import run

_NAMES = (
    "registered_dev", "distinct_cohorts", "study_design", "cold_start", "serial_preview",
    "complete_orders", "reversed_pass", "bounded_batches", "partial_rejected", "permuted_rejected",
    "undefined_rate", "protected_witness", "indirect_escape", "unclassified", "multiple_causes",
    "dev_only", "trial_count", "paired_cells", "index_control", "budget_bounds",
    "bounded_funnel", "funnel_rates", "classified_effects", "precision", "missed_recoveries",
    "failure_count", "unique_failures", "failure_codes", "code_counts", "same_cap_witnesses",
    "bounded_peak", "read_counts", "probe_counts", "joint_costs", "gain_costs",
    "outcome_rates", "gains_balance", "cap_four_parity", "paired_timing", "savings",
    "cohort_pairs", "cohort_outcomes", "cap_coverage", "cohort_costs", "cohort_failures",
    "strict_json", "dev_verdict", "verified_study", "verified_rollback", "manual_review",
)
_SPLITS = ("all", "dev", "mixed_dev", "stress_dev")


def _registry(n):
    spec = overview()
    if n == 381:
        return tuple(spec["development"]) == DEV and len(set(DEV)) == len(DEV) == 16
    if n == 382:
        families = {g: {family(k) for k in DEV if group(k) == g} for g in ("mixed", "stress")}
        return (Counter(map(group, DEV)) == {"mixed": 8, "stress": 8}
                and not families["mixed"] & families["stress"])
    if n == 383:
        return (spec["arms"] == ["adaptive", "shallow", "budget", "index", "r01"]
                and spec["caps"] == [4, 6, 12] and spec["orders"] == 2)
    if n == 384:
        return (spec["history"] == "cold" and spec["synthetic"] is True
                and spec["private_store"] is False and spec["model_loaded"] is False)
    plan = preview()
    return (plan["dry_run"] is True and plan["job_limit_mib"] == 200
            and plan["parallel_workers"] == 1 and plan["dev_batches"] == len(list(schedule(DEV))))


def _schedule(n):
    if n in (389, 390):
        try:
            list(schedule(DEV[:-1] if n == 389 else DEV[::-1]))
        except AstraError as exc:
            return exc.code == "unregistered_transfer_split"
        return False
    batches = list(schedule(DEV))
    cells = [(order, arm, k, cap) for order, arm, batch in batches for k, cap in batch]
    if n == 386:
        return Counter(cells) == Counter(product((0, 1), ARMS, DEV, CAPS))
    if n == 387:
        forward = [cell[1:] for cell in cells if cell[0] == 0]
        reverse = [cell[1:] for cell in cells if cell[0] == 1]
        return bool(forward) and forward == reverse[::-1]
    return all(0 < len(batch) <= BATCH and len(batch) == len(set(batch))
               for _, _, batch in batches)


def _diagnosis(n):
    if n == 391:
        return ratio(0, 0) is None and ratio(0, 3) == 0 and ratio(1, 4) == 0.25
    if n == 393:
        point = dict(feasible=True, step="other", retained=["root"], next="a", hop=1)
        decision = dict(eligible=True, points=[point], chosen="chosen", checks=2,
                        edges=[False, False], remaining_calls=3)
        paths = [["start", "a", "b", "c"]]
        flags = indicators([decision], {"root": "start"}, paths, None)
        return flags == dict(indirect=True, middle=False, ambiguous=False)
    pair = {arm: dict(correct=True, status="completed", protected=arm != "budget")
            for arm in ("adaptive", "shallow", "budget")}
    pair["shallow"]["status"] = "insufficient_evidence"
    if n == 392:
        return witnesses(pair) == ["adaptive"]
    pair["adaptive"]["correct"] = n == 395
    pair["r01"] = dict(key="probe", cap=6, correct=False, reason="CALL_LIMIT" if n == 395 else None)
    facts = {"adaptive": {"choices": ["a"]}, "r01": dict(choices=["b"], indirect=False,
             middle=False, ambiguous=False, changed=n == 395)}
    case = classify(pair, facts)
    if n == 394:
        return case["codes"] == ["F10"] and not case["preventable"]
    return set(case["codes"]) == {"F01", "F06", "F08"} and case["preventable"]


def _evaluation(n, report):
    splits = report["splits"]
    if n == 396:
        return (all(set(report[k]) == set(_SPLITS) for k in ("splits", "coverage", "failures", "costs"))
                and splits["all"] == splits["dev"])
    dev = splits["dev"]
    if n == 397:
        return (report["projects"] == 16 and report["trials"] == 480
                and sum(m["runs"] for m in dev["methods"].values()) == report["trials"])
    blocks = dev["by_cap"]
    if n == 398:
        return (set(blocks) == {"4", "6", "12"} and all(
            set(b["methods"]) == set(ARMS) and all(m["pairs"] == 16 and m["runs"] == 32
            for m in b["methods"].values()) for b in blocks.values()))
    if n == 399:
        for block in blocks.values():
            methods = block["methods"]
            index = methods["index"]
            metrics = ("correct", "calls", "revisions", "context_bytes", "evidence_bytes")
            if (index["index_checks"] != methods["r01"]["index_checks"]
                    or any(index[k] != methods["adaptive"][k] for k in metrics)):
                return False
        return report["parity_checks"] == 48
    return all(m["calls"] <= int(cap) * m["pairs"] and m["revisions"] <= MAX_REVISIONS * m["pairs"]
               and m["context_bytes"] <= CONTEXT * (int(cap) + 1) * m["pairs"]
               and m["evidence_bytes"] <= TOOL_BYTES * m["pairs"]
               for cap, block in blocks.items() for m in block["methods"].values())


def _coverage(n, report):
    for name, c in report["coverage"].items():
        block = report["splits"][name]
        if n == 405:
            if c["missed"] != report["failures"][name]["preventable"]:
                return False
            continue
        for cap, row in [(None, c), *c["by_cap"].items()]:
            metrics = block if cap is None else block["by_cap"][cap]
            if n == 401 and not (metrics["pairs"] == row["pairs"] >= row["dead"]
                                 >= row["opportunity"] >= row["eligible"] >= row["interventions"] >= 0):
                return False
            if n == 402 and any(row["rates"][k] != row[k] / row["pairs"]
                                for k in ("dead", "opportunity", "eligible", "interventions")):
                return False
            if n == 403:
                total = sum(row[k] for k in ("helpful", "harmful", "neutral"))
                if (total != row["interventions"] or row["helpful"] != metrics["gains"]
                        or row["harmful"] != metrics["lost_correct"]):
                    return False
            if n == 404 and row["precision"] != ratio(row["helpful"], row["interventions"]):
                return False
    return True


def _failures(n, report):
    for name, summary in report["failures"].items():
        cases = summary["cases"]
        if n == 406:
            block = report["splits"][name]
            correct = block["methods"]["r01"]["correct"]
            if len(cases) != summary["count"] or len(cases) + correct != block["pairs"]:
                return False
        if n == 407:
            pairs = {(c["key"], c["cap"]) for c in cases}
            if len(pairs) != len(cases) or any(k not in DEV or cap not in CAPS for k, cap in pairs):
                return False
        if n == 408 and any(not c["codes"] or not set(c["codes"]) <= CODES.keys()
                            or len(c["codes"]) != len(set(c["codes"])) for c in cases):
            return False
        if n == 409:
            counts = Counter(code for c in cases for code in c["codes"])
            if summary["counts"] != {code: counts[code] for code in CODES}:
                return False
        if n == 410:
            if summary["preventable"] != sum(bool(c["witnesses"]) for c in cases):
                return False
            if any(c["preventable"] != bool(c["witnesses"])
                   or not set(c["witnesses"]) <= {"adaptive", "shallow", "budget"} for c in cases):
                return False
    return True


def _costs(n, report):
    for name, costs in report["costs"].items():
        block = report["splits"][name]
        for arm in ARMS:
            cost, method = costs[arm], block["methods"][arm]
            if n == 411 and not 0 < cost["peak"] <= CONTEXT:
                return False
            if n == 412 and not (0 <= cost["reads"] <= method["calls"]
                                 and 0 <= cost["retries"] <= method["calls"]):
                return False
            if n == 413:
                # An ambiguous target still incurs a scan without any edge check.
                target = costs["index"]["scanned"] if arm in ("r01", "index") else 0
                if cost["scanned"] != target or target < 0 or (method["index_checks"] and not target):
                    return False
            if arm == "adaptive":
                continue
            comparison = block["comparisons"][arm]
            joint = cost["jointly_correct"]
            if n == 414 and (joint["pairs"] != comparison["both_correct"]
                             or joint["calls"] != -comparison["calls_saved_both_correct"]):
                return False
            if n == 415 and cost["new_correct"]["pairs"] != comparison["gains"]:
                return False
    return True


def _quality(n, report):
    dev = report["splits"]["dev"]
    methods = dev["methods"]
    if n == 416:
        return all(m["correct"] == m["solved"] + m["correct_refusals"]
                   and m["answerable"] + m["refusals"] == m["pairs"]
                   and m["accuracy"] == m["correct"] / m["pairs"] for m in methods.values())
    if n == 417:
        return all(methods[arm]["correct"] - methods["adaptive"]["correct"]
                   == c["gains"] - c["lost_correct"] for arm, c in dev["comparisons"].items())
    if n == 418:
        return dev["by_cap"]["4"]["cap4_changes"] == 0
    if n == 419:
        return (methods["adaptive"]["paired_ms_vs_adaptive"] == 0
                and all(0 <= m["p50_ms"] <= m["p95_ms"] for m in methods.values()))
    for s in report["splits"].values():
        baseline = s["baseline_calls_both_correct"]
        expected = round(100 * s["calls_saved_both_correct"] / baseline, 4) if baseline else None
        if s["savings_pct"] != expected:
            return False
    return True


def _partitions(n, report):
    names = ("mixed_dev", "stress_dev")
    dev, mixed, stress = (report["splits"][k] for k in ("dev", *names))
    if n == 421:
        return (dev["pairs"] == 48 and mixed["pairs"] == stress["pairs"] == 24
                and all(b["by_cap"][str(cap)]["pairs"] == 8 for cap in CAPS for b in (mixed, stress)))
    if n == 422:
        return all(dev["methods"][a][k] == mixed["methods"][a][k] + stress["methods"][a][k]
                   for a in ARMS for k in ("correct", "solved", "refusals", "correct_refusals", "calls"))
    if n == 423:
        return all(c[k] == sum(b[k] for b in c["by_cap"].values()) for c in report["coverage"].values()
                   for k in ("dead", "opportunity", "eligible", "interventions", "missed"))
    if n == 424:
        costs = report["costs"]
        return all(costs["dev"][a][k] == sum(costs[g][a][k] for g in names)
                   for a in ARMS for k in ("reads", "retries", "scanned", "retained", "discarded"))
    failures = report["failures"]
    return (failures["dev"]["count"] == sum(failures[g]["count"] for g in names)
            and all(group(c["key"]) + "_dev" == g for g in names for c in failures[g]["cases"]))


def _reporting(n, report):
    if n == 426:
        try:
            json.dumps(report, allow_nan=False)
        except (TypeError, ValueError):
            return False
        return True
    if n == 427:
        return (report["verdict"] in ("INCONCLUSIVE", "REGRESSION")
                and report["mixed_gains_12"] == 0 and not report["gain_families"]
                and all(not any(m.values()) for m in report["head_to_head"].values()))
    if n == 428:
        audit = report["audit"]
        return (report["verified"] is True and report["cleanup_verified"] is True
                and audit["projects"] == audit["snapshots"] == len(DEV)
                and 0 < audit["structures"] <= len(DEV)
                and all(k in DEV for cluster in audit["similar"] for k in cluster))
    if n == 429:
        return report["rollback_verified"] is True
    return (report["review_required"] is True and report["automatic_changes"] == 0
            and report["model_loaded"] is False and report["private_store"] is False)


_GROUPS = (("registry", _registry), ("schedule", _schedule), ("diagnosis", _diagnosis),
           ("evaluation", _evaluation), ("coverage", _coverage), ("failures", _failures),
           ("costs", _costs), ("quality", _quality), ("partitions", _partitions),
           ("reporting", _reporting))


def _dev(cache):
    if not cache:
        try:
            cache["report"] = run(DEV)
        except AstraError as exc:
            cache["error"] = exc.code
        except OSError:
            cache["error"] = "local_io"
    if "error" in cache:
        raise AstraError(cache["error"])
    report = cache["report"]
    require(report.get("cleanup_verified") is True, "recovery_transfer_cleanup")
    return report


def bench_row(key, cache=None):
    n = int(key[1:])
    require(381 <= n <= 430, "unknown_task")
    section, check = _GROUPS[(n - 381) // 5]
    name = _NAMES[n - 381]
    passed = check(n) if n < 396 else check(n, _dev({} if cache is None else cache))
    require(passed, "recovery_transfer_regression")
    return {"kind": "recovery_transfer", "group": section, "steps": None, "calls": None,
            "peak_request_bytes": None, "outcome": name, "statuses": [name],
            "cleanup_verified": True, "model_loaded": False, "review_required": True,
            "automatic_changes": 0, "private_store": False}
