"""One count per cold project and cap. Use first-order runs for quality."""
from .protocol import require
from .recovery_transfer_failures import witnesses


def ratio(count, total):
    require(type(count) is int and type(total) is int and 0 <= count <= total,
            "bad_transfer_ratio")
    return count/total if total else None


def summarize(items):
    out = dict(pairs=len(items), dead=0, opportunity=0, eligible=0, interventions=0,
               helpful=0, harmful=0, neutral=0, missed=0, recovered=0, tied_edges=0)
    for pair, facts in items:
        old, new, info = pair["adaptive"], pair["r01"], facts["r01"]
        require(info["dead"] >= info["opportunity"] >= info["eligible"] >= info["changed"],
                "bad_transfer_funnel")
        for name in ("dead", "opportunity", "eligible"):
            out[name] += info[name]
        out["recovered"] += info["dead"] and new["correct"] and not new["refusal"]
        out["tied_edges"] += bool(info["signal"] and info["signal"][-1] == [True, True])
        if info["changed"]:
            out["interventions"] += 1
            effect = int(new["correct"]) - int(old["correct"])
            out[{1: "helpful", 0: "neutral", -1: "harmful"}[effect]] += 1
        else:
            require(old["signature"] == new["signature"], "unexplained_transfer_change")
        out["missed"] += not new["correct"] and bool(witnesses(pair))
    out["rates"] = {name: ratio(out[name], out["pairs"])
                    for name in ("dead", "opportunity", "eligible", "interventions")}
    out["precision"] = ratio(out["helpful"], out["interventions"])
    return out
