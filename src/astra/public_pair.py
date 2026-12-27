"""Pair the released extension predictions, keeping task quality separate from generation."""
from __future__ import annotations

from .ledgers import read_run
from .live_metrics import compare, metrics
from .protocol import require
from .public_pilot import EXTENDED, IDS
from .wasm_grade import coverage, prepared, run_guest


def samples(name, files, mode):
    require(name in EXTENDED and mode in ("greedy", "review"), "review_scope")
    cases = []
    for filename in files:
        require(filename.startswith("public-"), "pilot_ledger")
        for item in read_run(filename)[1]:
            record = item["result"]
            require(record.get("dataset") == name and record.get("mode") == mode and
                    record.get("ok") is True and record.get("reason") == "ungraded" and
                    type(record.get("prediction")) is str and len(item["rows"]) == 1,
                    "pilot_record")
            cases.append(item)
    require(tuple(item["case"] for item in cases) == IDS[name], "pilot_coverage")
    return cases


def evaluate(name, cases):
    predictions = {c["case"]: c["result"]["prediction"] for c in cases}
    rows = prepared(name, predictions)
    results = run_guest(rows)["results"]
    scores = coverage(rows, results)
    # Never use the generation marker as a task score. Exclude both halves
    # of any incomplete reference from the comparison, including its costs.
    complete = [dict(case=c["case"], rows=c["rows"], result=dict(ok=g["ok"]))
                for c, g in zip(cases, results, strict=True) if g["ok"] is not None]
    turns = [c["rows"][0] for c in cases]
    spend = {field: sum(r[field] for r in turns)
             for field in ("prompt", "cached", "generated", "total_s")}
    return complete, dict(**scores, results=results, graded_metrics=metrics(complete),
                          all_generated_cost=spend)


def paired(name, greedy, review):
    """Read both complete arms before the first WASI worker starts."""
    left = samples(name, greedy, "greedy")
    right = samples(name, review, "review")
    base, a = evaluate(name, left)
    alt, b = evaluate(name, right)
    require(a["partial_exclusions"] == b["partial_exclusions"] and
            all(x[k]["total"] == y[k]["total"]
                for x, y in zip(a["results"], b["results"], strict=True)
                for k in ("base", "plus")), "pilot_inputs")
    return dict(dataset=name, pilot=True, tasks=len(left), greedy=a, review=b,
                differences=compare(base, alt))
