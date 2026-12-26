"""The host independently rechecks each live definition and each surviving edge."""
from .evidence import Catalog
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_fixture import sample
from .sandbox_labels import label


def grade(key, cap, order, arm, raw):
    data = sample(key)
    return grade_input(key, cap, order, arm, raw, data,
                       label(key, data["project"], data["query"]))


def grade_input(key, cap, order, arm, raw, data, expected_result):
    """Audit the same read and edge witnesses across registered fixture suites."""
    report = raw["report"]
    engine = Search(RepositoryIndex(data["files"]))
    audit(report, engine, cap)
    require(report["call_budget"] == cap and report["policy"] == "adaptive"
            and report["calls"] == len(report["observations"])
            and report["revisions"] == len(report["changes"]), "invalid_trial_trace")
    catalog = Catalog(engine)
    reads = [r for r in report["observations"] if r["action"] in ("read_scope", "read_symbol")]
    active = {(r["step"], r["arguments"]["ref"]) for r in reads if r["status"] == "ok"}
    for change in report["changes"]:
        active = {row for row in active if row[0] not in change["replaced"]}
    refs = set()
    for item in report["evidence"]:
        ref = item["ref"]
        require((item["step"], ref) in active and ref in catalog.rows, "unread_evidence")
        expected = {k: v for k, v in catalog.source(ref).items() if k != "text"}
        require(expected == {k: v for k, v in item.items() if k not in ("id", "step")},
                "invalid_trial_proof")
        refs.add(ref)
    retained = [(item["step"], item["ref"]) for item in report["evidence"]]
    require(len(retained) == len(active) and set(retained) == active, "missing_live_read")
    chain = report["chain"]
    require(bool(chain) == report["verified"] and set(chain) <= refs and
            report["links"] == [catalog.link(a, b) for a, b in zip(chain, chain[1:])],
            "invalid_trial_proof")
    status, paths = expected_result
    refusal = status != "completed"
    correct = report["status"] == status and (refusal or chain in paths)
    engine.index.assert_same(data["files"])
    first = reads[0]["arguments"]["ref"] if reads else None
    return dict(key=key, cap=cap, order=order, arm=arm, status=report["status"], correct=correct,
                refusal=refusal, applied=raw["applied"], calls=report["calls"],
                revisions=report["revisions"], first=first, chain=chain, ms=raw["ms"],
                index_checks=raw["index_checks"], helpful=False, protected=True, proof_ok=True)


def attribution(row, shadow):
    require(row["arm"] == "hybrid" and row["applied"] and not shadow["applied"]
            and all(row[k] == shadow[k] for k in ("key", "cap", "order", "arm")),
            "unmatched_control")
    if not row["correct"] and not shadow["correct"]:
        return "unknown"
    delta = (int(row["correct"]) - int(shadow["correct"]) or shadow["calls"] - row["calls"]
             or shadow["revisions"] - row["revisions"])
    return "helpful" if delta > 0 else "harmful" if delta < 0 else "neutral"


def score(packets):
    rows, effects, signals = [], {}, {}
    costs = {"masked_runs": 0, "masked_ms": 0.0, "index_ms": 0.0, "candidate_ms": 0.0,
             "index_scanned": 0, "candidate_scanned": 0}
    for key, cap, order, arm, raw, mask in packets:
        row = grade(key, cap, order, arm, raw)
        require((mask is not None) == (arm == "hybrid" and row["applied"]),
                "missing_matched_control")
        if arm in ("index", "candidate"):
            signal = raw["index_checks"], raw["scanned"]
            require(signals.setdefault((key, cap), signal) == signal, "signal_cost_mismatch")
            costs[arm + "_ms"] += raw["signal_ms"]
            costs[arm + "_scanned"] += raw["scanned"]
        if mask is not None:
            shadow = grade(key, cap, order, arm, mask)
            effect = attribution(row, shadow)
            row["helpful"] = effect == "helpful"
            costs["masked_runs"] += 1
            costs["masked_ms"] += shadow["ms"]
            signature = effect, shadow["first"], shadow["status"], shadow["calls"], shadow["chain"]
            require(effects.setdefault((key, cap), signature) == signature, "control_mismatch")
        rows.append(row)
    costs["harmful_prevented"] = sum(
        not row["applied"] and row["correct"] and
        effects.get((row["key"], row["cap"]), (None,))[0] == "harmful"
        for row in rows if row["arm"] == "candidate" and not row["order"])
    for event in ("harmful", "helpful", "neutral", "unknown"):
        costs[event] = sum(s[0] == event for s in effects.values())
    return rows, {k: round(v, 4) for k, v in costs.items()}
