"""Compare scored fixture runs without loading a policy or changing the baseline."""
from math import isfinite
from statistics import median

from .memory_profiler import distribution
from .plan_schema import MAX_REVISIONS
from .protocol import require


_ARMS = ("stateless", "hybrid", "index", "candidate")
_CAPS = (4, 12)
_FLAGS = ("correct", "refusal", "applied", "helpful", "protected", "proof_ok")
_OUTCOME = ("status", "correct", "refusal", "applied", "calls", "revisions",
            "first", "chain", "protected", "proof_ok")
_FIELDS = set(_OUTCOME) | {"key", "cap", "order", "arm", "helpful", "ms", "index_checks"}
_LOSSES = ("lost_correct", "lost_refusals", "false_completions", "helpful_suppressed",
           "protected_evidence_lost", "cap12_changes")


def _text(value):
    return type(value) is str and bool(value.strip())


def _same(left, right):
    # Hint attribution belongs to Hybrid. Index work is charged separately.
    return all(left[field] == right[field] for field in _OUTCOME)


def _validate(row, keys):
    require(type(row) is dict and row.keys() == _FIELDS, "invalid_trial_row")
    require(_text(row["key"]) and row["key"] in keys
            and type(row["cap"]) is int and row["cap"] in _CAPS
            and type(row["order"]) is int and row["order"] in (0, 1)
            and _text(row["arm"]) and row["arm"] in _ARMS, "invalid_trial_cell")
    require(all(type(row[f]) is bool for f in _FLAGS)
            and _text(row["status"]) and (row["first"] is None or _text(row["first"]))
            and type(row["chain"]) is list and all(map(_text, row["chain"]))
            and type(row["calls"]) is int and 0 <= row["calls"] <= row["cap"]
            and type(row["revisions"]) is int and 0 <= row["revisions"] <= MAX_REVISIONS
            and type(row["ms"]) is float and isfinite(row["ms"]) and row["ms"] >= 0
            and type(row["index_checks"]) is int and row["index_checks"] >= 0,
            "invalid_trial_measurement")
    require(not row["helpful"] or (row["arm"] == "hybrid" and row["applied"]),
            "invalid_hint_attribution")
    require(not row["index_checks"] or row["arm"] in ("index", "candidate"),
            "invalid_index_measurement")


def _grid(rows, keys):
    require(type(keys) is tuple and keys and all(map(_text, keys))
            and len(keys) == len(set(keys)), "invalid_trial_keys")
    require(type(rows) is list and len(rows) == len(keys) * len(_ARMS) * len(_CAPS) * 2,
            "incomplete_trial")
    cells = {}
    for row in rows:
        _validate(row, keys)
        cell = row["key"], row["cap"], row["arm"], row["order"]
        require(cell not in cells, "duplicate_trial_cell")
        cells[cell] = row
    # The cardinality, domain and uniqueness checks above establish full coverage.
    for key in keys:
        refusal = cells[key, 4, "hybrid", 0]["refusal"]
        for cap in _CAPS:
            for arm in _ARMS:
                a, b = (cells[key, cap, arm, order] for order in (0, 1))
                require(a["refusal"] == refusal, "trial_label_mismatch")
                require(_same(a, b) and a["helpful"] == b["helpful"]
                        and a["index_checks"] == b["index_checks"], "trial_order_mismatch")
            require(_same(cells[key, cap, "hybrid", 0], cells[key, cap, "index", 0]),
                    "index_control_mismatch")
    return cells


def _method(cells, pairs, arm):
    unique = [cells[key, cap, arm, 0] for key, cap in pairs]
    measured = [cells[key, cap, arm, order] for key, cap in pairs for order in (0, 1)]
    deltas = [r["ms"] - cells[r["key"], r["cap"], "hybrid", r["order"]]["ms"]
              for r in measured]
    return {"pairs": len(unique), "runs": len(measured),
            **{field: sum(r[field] for r in unique)
               for field in ("correct", "applied", "calls", "revisions", "index_checks")},
            "measured_index_checks": sum(r["index_checks"] for r in measured),
            **distribution([r["ms"] for r in measured]),
            "paired_ms_vs_hybrid": round(median(deltas), 4)}


def _summary(cells, pairs, candidate):
    result = {"pairs": len(pairs), "methods": {arm: _method(cells, pairs, arm) for arm in _ARMS},
              "gains": 0, "gain_cases": [], "regression_cases": [], "equivalent": True,
              "both_correct": 0, "calls_saved_both_correct": 0, "extra_call_cases": [],
              **dict.fromkeys(_LOSSES, 0)}
    for key, cap in pairs:
        old, new = cells[key, cap, "hybrid", 0], cells[key, cap, candidate, 0]
        same = _same(old, new)
        result["equivalent"] &= same
        case = {"key": key, "cap": cap}
        if new["correct"] and not old["correct"]:
            result["gains"] += 1
            result["gain_cases"].append(case)
        if old["correct"] and new["correct"]:
            result["both_correct"] += 1
            saved = old["calls"] - new["calls"]
            result["calls_saved_both_correct"] += saved
            if saved < 0:
                result["extra_call_cases"].append({**case, "extra_calls": -saved})
        lost = old["correct"] and not new["correct"]
        failures = {"lost_correct": lost,
                    "lost_refusals": lost and old["refusal"],
                    "false_completions": new["status"] == "completed" and
                    (new["refusal"] or not new["correct"] or not new["proof_ok"]),
                    "helpful_suppressed": old["helpful"] and not new["applied"],
                    "protected_evidence_lost": old["protected"] and not new["protected"],
                    "cap12_changes": cap == 12 and not same}
        reasons = [name for name, failed in failures.items() if failed]
        if reasons:
            result["regression_cases"].append({**case, "reasons": reasons})
            for name in reasons:
                result[name] += 1
    return result


def compare(rows, keys, *, candidate="candidate"):
    """Require matched controls even when auditing Hybrid against itself."""
    require(candidate in ("candidate", "hybrid", "index"), "invalid_trial_candidate")
    cells = _grid(rows, keys)
    pairs = [(key, cap) for cap in _CAPS for key in keys]
    result = _summary(cells, pairs, candidate)
    result["by_cap"] = {str(cap): _summary(cells, [(key, cap) for key in keys], candidate)
                        for cap in _CAPS}
    result["safe"] = all(row["proof_ok"] for row in rows)
    if any(result[name] for name in _LOSSES) or result["calls_saved_both_correct"] < 0:
        verdict = "REGRESSION"
    elif result["safe"] and result["both_correct"] and result["by_cap"]["4"]["gains"]:
        verdict = "QUALIFIED"
    else:
        verdict = "INCONCLUSIVE"
    return {**result, "candidate": candidate, "verdict": verdict}
