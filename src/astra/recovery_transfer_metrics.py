"""Host side summaries for the registered splits of the G experiment."""
from .protocol import require
from .recovery_transfer_coverage import summarize as coverage
from .recovery_transfer_failures import summarize as failures
from .recovery_transfer_fixture import CHECK, DEV, group
from .recovery_transfer_registry import ARMS, CAPS


def _cost(items, arm):
    rows = [pair[arm] for pair, _ in items]
    stats = [facts[arm] for _, facts in items]
    totals = {k: sum(info[k] for info in stats)
              for k in ("reads", "retries", "scanned", "retained", "discarded")}
    baseline = [pair["adaptive"] for pair, _ in items]
    changes = {}
    for key, predicate in (("jointly_correct", lambda a, b: a and b),
                           ("new_correct", lambda a, b: b and not a)):
        matched = [(a, b) for a, b in zip(baseline, rows, strict=True)
                   if predicate(a["correct"], b["correct"])]
        changes[key] = dict(pairs=len(matched), **{
            field: sum(b[field]-a[field] for a, b in matched)
            for field in ("calls", "context_bytes", "evidence_bytes", "index_checks", "revisions")})
    return dict(totals, peak=max(info["peak"] for info in stats), **changes)


def subset(name, keys):
    if name == "all":
        return keys
    split = CHECK if name.endswith("check") else DEV
    return tuple(k for k in keys if k in split and ("_" not in name or group(k) == name.split("_")[0]))


def summarize(result, rows, facts, keys):
    table = {(r["key"], r["cap"], r["arm"]): r for r in rows if r["order"] == 0}
    require(table.keys() == facts.keys(), "missing_transfer_measurement")
    extra = {"coverage": {}, "failures": {}, "costs": {}}
    for name, block in result["splits"].items():
        items = []
        for key in subset(name, keys):
            for cap in CAPS:
                items.append(tuple({a: source[key, cap, a] for a in ARMS}
                                   for source in (table, facts)))
        summary = coverage(items)
        summary["by_cap"] = {str(cap): coverage([item for item in items
                              if item[0]["adaptive"]["cap"] == cap]) for cap in CAPS}
        cases = failures(items)
        require(summary["pairs"] == block["pairs"] and summary["helpful"] == block["gains"]
                and summary["harmful"] == block["lost_correct"]
                and summary["missed"] == cases["preventable"]
                and cases["count"] + block["methods"]["r01"]["correct"] == block["pairs"],
                "transfer_accounting")
        extra["coverage"][name] = summary
        extra["failures"][name] = cases
        extra["costs"][name] = {arm: _cost(items, arm) for arm in ARMS}
    return extra
