"""Grade paired recovery transfer using the frozen recovery measurements."""
from .protocol import require
from .recovery_decision import _grid, _split


def _matches(cells, keys, opponent):
    """Count correctness differences once per Mixed Check project at twelve calls."""
    wins = losses = 0
    for key in keys:
        candidate = cells[key, 12, "r01", 0]["correct"]
        control = cells[key, 12, opponent, 0]["correct"]
        if candidate and not control:
            wins += 1
        elif control and not candidate:
            losses += 1
    return {"wins": wins, "losses": losses, "ties": len(keys) - wins - losses}


def _verdict(splits, gains, families, matches):
    if any(block["regression"] for split in splits.values()
           for block in (split, *split["by_cap"].values())):
        return "REGRESSION"
    if "check" not in splits:
        return "INCONCLUSIVE"
    if (len(gains) >= 3 and len(families) >= 2
            and all(match["wins"] > match["losses"] for match in matches.values())):
        return "GENERALIZATION_SUPPORTED"
    if splits["mixed_check"]["gains"]:
        return "LIMITED_GENERALIZATION"
    if splits["stress_check"]["gains"]:
        return "STRESS_ONLY"
    check = splits["check"]
    baseline = check["baseline_calls_both_correct"]
    if baseline > 0 and 100 * check["calls_saved_both_correct"] >= 5 * baseline:
        return "EFFICIENCY_ONLY"
    return "INCONCLUSIVE"


def evaluate(rows, keys):
    """Validate the registered Dev or full grid before scoring any transfer claim."""
    from .recovery_transfer_fixture import ALL, CHECK, DEV, family, group

    require(type(keys) is tuple and keys in (DEV, ALL), "invalid_recovery_keys")
    cells = _grid(rows, keys)
    splits = {"all": _split(cells, keys)}
    partitions = {"dev": DEV}
    if keys == ALL:
        partitions["check"] = CHECK
    mixed_check = ()
    for name, partition in partitions.items():
        splits[name] = splits["all"] if partition == keys else _split(cells, partition)
        for cohort in ("mixed", "stress"):
            subset = tuple(k for k in partition if group(k) == cohort)
            splits[f"{cohort}_{name}"] = _split(cells, subset)
            if name == "check" and cohort == "mixed":
                mixed_check = subset

    mixed = splits.get("mixed_check")
    gains = mixed["by_cap"]["12"]["gain_cases"] if mixed else []
    families = sorted({family(case["key"]) for case in gains})
    matches = {arm: _matches(cells, mixed_check, arm) for arm in ("shallow", "budget")}
    return {"verdict": _verdict(splits, gains, families, matches), "splits": splits,
            "mixed_gains_12": len(gains), "gain_families": families, "head_to_head": matches}
