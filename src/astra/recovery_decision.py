"""Grade a complete paired recovery grid without loading the controller or oracle."""
from math import isfinite
from statistics import median

from .memory_profiler import distribution
from .plan_schema import CONTEXT, MAX_REVISIONS, TOOL_BYTES
from .protocol import require

_ARMS = ("adaptive", "shallow", "budget", "index", "r01")
_CAPS = (4, 6, 12)
_BEHAVIOR = ("status", "correct", "refusal", "calls", "revisions", "first", "chain",
             "reason", "protected", "signature", "context_bytes", "evidence_bytes")
_FIELDS = set(_BEHAVIOR) | {"key", "cap", "order", "arm", "ms", "index_checks", "proof_ok"}
_VIOLATIONS = ("lost_correct", "lost_refusals", "false_completions",
               "protected_evidence_lost", "cap4_changes")
_REASONS = {
    "completed": (None,),
    "budget_exhausted": ("CALL_LIMIT", "ATTEMPT_LIMIT", "REVISION_LIMIT", "STEP_LIMIT",
                         "CONTEXT_LIMIT", "OUTPUT_LIMIT", "TIME_LIMIT"),
    "no_progress": ("NO_PROGRESS",),
    "insufficient_evidence": ("INSUFFICIENT_EVIDENCE",),
    "unsafe_task": ("UNSAFE_TASK",),
}


def _text(value):
    return type(value) is str and bool(value.strip())


def _same(a, b):
    return all(a[k] == b[k] for k in _BEHAVIOR)


def _validate(row, keys):
    require(type(row) is dict and row.keys() == _FIELDS, "invalid_recovery_row")
    require(_text(row["key"]) and row["key"] in keys and type(row["cap"]) is int
            and row["cap"] in _CAPS and type(row["order"]) is int and row["order"] in (0, 1)
            and _text(row["arm"]) and row["arm"] in _ARMS, "invalid_recovery_cell")
    require(row["proof_ok"] is True, "invalid_recovery_proof")
    require(all(type(row[k]) is bool for k in ("correct", "refusal", "protected"))
            and _text(row["signature"]) and _text(row["status"])
            and row["reason"] in _REASONS.get(row["status"], ())
            and (row["first"] is None or _text(row["first"]))
            and type(row["chain"]) is list and all(map(_text, row["chain"]))
            and type(row["ms"]) is float and isfinite(row["ms"]) and row["ms"] >= 0,
            "invalid_recovery_measurement")
    limits = {"calls": row["cap"], "revisions": MAX_REVISIONS,
              "context_bytes": CONTEXT * (row["cap"]+1), "evidence_bytes": TOOL_BYTES}
    require(all(type(row[k]) is int and 0 <= row[k] <= limit for k, limit in limits.items()),
            "invalid_recovery_measurement")
    allowed = (0, 2) if row["arm"] in ("index", "r01") else (0,)
    require(type(row["index_checks"]) is int and row["index_checks"] in allowed,
            "recovery_lookup_mismatch")


def _grid(rows, keys):
    require(type(rows) is list and len(rows) == len(keys)*len(_CAPS)*len(_ARMS)*2,
            "incomplete_recovery_grid")
    cells = {}
    for row in rows:
        _validate(row, keys)
        cell = row["key"], row["cap"], row["arm"], row["order"]
        require(cell not in cells, "duplicate_recovery_cell")
        cells[cell] = row
    for key in keys:
        refusal = cells[key, 4, "adaptive", 0]["refusal"]
        for cap in _CAPS:
            for arm in _ARMS:
                a, b = (cells[key, cap, arm, order] for order in (0, 1))
                require(a["refusal"] == b["refusal"] == refusal, "recovery_label_mismatch")
                require(_same(a, b) and a["index_checks"] == b["index_checks"],
                        "recovery_order_mismatch")
            index = cells[key, cap, "index", 0]
            require(_same(index, cells[key, cap, "adaptive", 0]), "index_control_mismatch")
            require(index["index_checks"] == cells[key, cap, "r01", 0]["index_checks"],
                    "recovery_lookup_mismatch")
    return cells


def _method(cells, pairs, arm):
    unique = [cells[k, cap, arm, 0] for k, cap in pairs]
    timed = [cells[k, cap, arm, order] for k, cap in pairs for order in (0, 1)]
    deltas = [r["ms"] - cells[r["key"], r["cap"], "adaptive", r["order"]]["ms"]
              for r in timed]
    correct = sum(r["correct"] for r in unique)
    refusals = sum(r["refusal"] for r in unique)
    refused = sum(r["correct"] and r["refusal"] for r in unique)
    answerable, solved = len(unique)-refusals, correct-refused
    totals = ("calls", "revisions", "context_bytes", "evidence_bytes", "index_checks")
    return {"pairs": len(unique), "runs": len(timed), "correct": correct, "solved": solved,
            "answerable": answerable, "refusals": refusals, "correct_refusals": refused,
            "accuracy": correct/len(unique), "success_rate": solved/answerable if answerable else None,
            **{k: sum(r[k] for r in unique) for k in totals},
            **distribution([r["ms"] for r in timed]),
            "paired_ms_vs_adaptive": round(median(deltas), 4)}


def _comparison(cells, pairs, arm):
    result = {"gains": 0, "gain_cases": [], "regression_cases": [], "both_correct": 0,
              "baseline_calls_both_correct": 0, "calls_saved_both_correct": 0,
              **dict.fromkeys(_VIOLATIONS, 0)}
    for key, cap in pairs:
        old, new = cells[key, cap, "adaptive", 0], cells[key, cap, arm, 0]
        case = {"key": key, "cap": cap}
        if new["correct"] and not old["correct"]:
            result["gains"] += 1
            result["gain_cases"].append(case)
        if old["correct"] and new["correct"]:
            result["both_correct"] += 1
            result["baseline_calls_both_correct"] += old["calls"]
            result["calls_saved_both_correct"] += old["calls"] - new["calls"]
        lost = old["correct"] and not new["correct"]
        problems = {"lost_correct": lost, "lost_refusals": lost and old["refusal"],
                    "false_completions": new["status"] == "completed" and
                    (new["refusal"] or not new["correct"]),
                    "protected_evidence_lost": old["protected"] and not new["protected"],
                    "cap4_changes": cap == 4 and not _same(old, new)}
        reasons = [name for name, failed in problems.items() if failed]
        if reasons:
            result["regression_cases"].append({**case, "reasons": reasons})
            for name in reasons:
                result[name] += 1
    denominator = result["baseline_calls_both_correct"]
    saved = result["calls_saved_both_correct"]
    result["savings_pct"] = round(100*saved/denominator, 4) if denominator else None
    result["regression"] = any(result[name] for name in _VIOLATIONS) or saved < 0
    return result


def _block(cells, pairs):
    methods = {arm: _method(cells, pairs, arm) for arm in _ARMS}
    comparisons = {arm: _comparison(cells, pairs, arm) for arm in _ARMS[1:]}
    preventable = []
    for key, cap in pairs:
        old = cells[key, cap, "adaptive", 0]
        if old["correct"] or old["refusal"]:
            continue
        witnesses = []
        for arm in ("shallow", "budget", "r01"):
            row = cells[key, cap, arm, 0]
            if row["correct"] and row["status"] == "completed" and row["protected"]:
                witnesses.append(arm)
        if witnesses:
            preventable.append({"key": key, "cap": cap, "arms": witnesses})
    return {"pairs": len(pairs), "methods": methods, "comparisons": comparisons,
            **comparisons["r01"], "preventable_failures": len(preventable),
            "preventable_cases": preventable}


def _split(cells, keys):
    pairs = [(k, cap) for k in keys for cap in _CAPS]
    return {**_block(cells, pairs),
            "by_cap": {str(c): _block(cells, [(k, c) for k in keys]) for c in _CAPS}}


def evaluate(rows, keys):
    """Verify coverage and parity before considering any recovery gain."""
    from .recovery_fixture import ALL, CHECK, DEV, family

    require(type(keys) is tuple and keys in (DEV, ALL), "invalid_recovery_keys")
    cells = _grid(rows, keys)
    splits = {"all": _split(cells, keys)}
    if keys == ALL:
        splits.update(dev=_split(cells, DEV), check=_split(cells, CHECK))
    else:
        splits["dev"] = splits["all"]
    check = splits.get("check")
    gains = check["by_cap"]["12"]["gain_cases"] if check else []
    families = sorted({family(case["key"]) for case in gains})
    if any(block["regression"] for split in splits.values()
           for block in (split, *split["by_cap"].values())):
        verdict = "REGRESSION"
    elif len(gains) >= 2 and len(families) >= 2:
        verdict = "RECOVERY_SUPPORTED"
    elif check and check["gains"]:
        verdict = "LIMITED_RECOVERY"
    elif (check and check["baseline_calls_both_correct"] > 0 and
          100*check["calls_saved_both_correct"] >= 5*check["baseline_calls_both_correct"]):
        verdict = "EFFICIENCY_ONLY"
    else:
        verdict = "INCONCLUSIVE"
    return {"verdict": verdict, "splits": splits, "check_gains_12": len(gains),
            "gain_families": families}
