"""Decide transfer from scored Y trials. This module never executes or installs a policy."""
from .protocol import require
from .regression_detection import compare


_HISTORIES = ("controlled", "learned")
_REFERENCES = ("stateless", "hybrid", "index")
_VARIANTS = ("candidate", "original_only", "hint_only")
_ARMS = _REFERENCES + _VARIANTS


def _separate(rows, keys):
    expected = len(keys) * len(_HISTORIES) * len(_ARMS) * 2 * 2
    require(type(rows) is list and len(rows) == expected, "incomplete_trial")
    result = {name: [] for name in _HISTORIES}
    for record in rows:
        require(type(record) is dict, "invalid_trial_row")
        history, arm = record.get("history"), record.get("arm")
        require(type(history) is str and history in _HISTORIES
                and type(arm) is str and arm in _ARMS
                and type(record.get("key")) is str and record["key"] in keys,
                "invalid_trial_cell")
        require(record.get("proof_ok") is True, "invalid_generalization_proof")
        result[history].append({k: v for k, v in record.items() if k != "history"})
    return result


def _stateless(rows):
    return {(r["key"], r["cap"], r["order"]): {k: v for k, v in r.items() if k != "ms"}
            for r in rows if r["arm"] == "stateless"}


def _ablation(cells, pairs):
    result = {}
    for arm in _ARMS:
        selected = [cells[k, cap, arm] for k, cap in pairs]
        baseline = [cells[k, cap, "hybrid"] for k, cap in pairs]
        candidate = [cells[k, cap, "candidate"] for k, cap in pairs]
        result[arm] = {
            "accuracy": sum(r["correct"] for r in selected) / len(pairs),
            "lost_correct": sum(h["correct"] and not r["correct"]
                                for h, r in zip(baseline, selected)),
            "first_changed": sum(c["first"] != r["first"]
                                 for c, r in zip(candidate, selected)),
            "suppressed": sum(h["applied"] and not r["applied"]
                              for h, r in zip(baseline, selected)),
            "helpful_suppressed": sum(h["helpful"] and not r["applied"]
                                      for h, r in zip(baseline, selected)),
        }
    return result


def _block(rows, keys):
    # Validate each experimental arm against the same three controls using
    # the frozen four-arm detector. Only X01 contributes to the adoption gate.
    references = [r for r in rows if r["arm"] in _REFERENCES]

    def paired(variant):
        selected = [dict(r, arm="candidate") for r in rows if r["arm"] == variant]
        return compare(references + selected, keys)

    report = paired("candidate")
    for arm in ("original_only", "hint_only"):
        other = paired(arm)
        report["methods"][arm] = other["methods"]["candidate"]
        for cap, block in report["by_cap"].items():
            block["methods"][arm] = other["by_cap"][cap]["methods"]["candidate"]
    cells = {(r["key"], r["cap"], r["arm"]): r for r in rows if not r["order"]}
    pairs = [(key, cap) for cap in (4, 12) for key in keys]
    report["ablation"] = _ablation(cells, pairs)
    for cap, block in report["by_cap"].items():
        block["ablation"] = _ablation(cells, [(k, int(cap)) for k in keys])
    return report


def _gap(splits):
    return {cap: {arm: round(100 * (dev["ablation"][arm]["accuracy"] -
                                   splits["check"]["by_cap"][cap]["ablation"][arm]["accuracy"]), 4)
                  for arm in _ARMS}
            for cap, dev in splits["dev"]["by_cap"].items()}


def evaluate(rows, keys):
    """Compare a complete development grid or a complete development and check grid."""
    from .generalization_fixture import ALL, CHECK, DEV, family

    require(type(keys) is tuple and keys in (DEV, ALL), "invalid_generalization_keys")
    groups = _separate(rows, keys)
    histories, gap = {}, {}
    for name, records in groups.items():
        splits = {"all": _block(records, keys)}
        if keys == ALL:
            for part, subset in (("dev", DEV), ("check", CHECK)):
                splits[part] = _block([r for r in records if r["key"] in subset], subset)
            gap[name] = _gap(splits)
        else:
            splits["dev"] = splits["all"]
        histories[name] = splits
    require(_stateless(groups["controlled"]) == _stateless(groups["learned"]),
            "stateless_history_mismatch")

    learned, controlled = [], []
    if keys == ALL:
        learned = histories["learned"]["check"]["by_cap"]["4"]["gain_cases"]
        controlled = histories["controlled"]["check"]["by_cap"]["4"]["gain_cases"]
    families = sorted({family(case["key"]) for case in learned})
    if any(block["verdict"] == "REGRESSION"
           for splits in histories.values() for block in splits.values()):
        verdict = "REGRESSION"
    elif len(learned) >= 2 and len(families) >= 2:
        verdict = "GENERALIZATION_SUPPORTED"
    elif learned:
        verdict = "LIMITED_GENERALIZATION"
    elif controlled:
        verdict = "STRESS_ONLY"
    else:
        verdict = "INCONCLUSIVE"
    return {"verdict": verdict, "histories": histories, "gap_pp": gap,
            "learned_check_gains": len(learned), "learned_gain_families": families,
            "controlled_check_gains": len(controlled)}
