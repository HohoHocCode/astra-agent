"""Provision pinned inputs explicitly. Grade local predictions only after engine release."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from astra.diagnostics import snapshot
from astra.ledgers import read_run
from astra import polyglot
from astra.protocol import AstraError, require
from astra.public_inputs import PINS, acquire, checked
from astra.public_pilot import FUNCTIONS, IDS, bfcl_controls, grade_bfcl, prompts, selection_controls
from astra.wasm_grade import prepared, run_guest


def collect(name, files):
    keys = tuple(polyglot.CASES) if name == "exercises" else IDS[name]
    results = {}
    for filename in files:
        require(filename.startswith("public-"), "pilot_ledger")
        _, cases, _ = read_run(filename)
        for item in cases:
            key, info = item["case"], item["result"]
            require(key in keys and key not in results and len(item["rows"]) == 1
                    and info.get("dataset") == name and info.get("mode") == "greedy",
                    "pilot_record")
            results[key] = info["prediction"]
    require(tuple(results) in (keys[:1], keys), "pilot_coverage")
    return results


def capacity():
    state = snapshot()
    require((state.available_gib or 0) >= 3.0 and (state.d_free_gib or 0) > 15,
            "grading_pressure")


def execute(args):
    if args.action == "fetch":
        for name in PINS:
            acquire(name)
        polyglot.fetch()
    if args.action in ("fetch", "verify"):
        for name in PINS:
            checked(name)
        return {"assets": len(PINS) + 1, "exercises": len(polyglot.prompts()),
                "inputs": {k: len(prompts(k)) for k in IDS}, "bfcl_controls": bfcl_controls(),
                "selection_controls": selection_controls()}
    if args.action == "controls":
        capacity()
        return run_guest([], controls=True)
    if args.action == "reference":
        capacity()
        name = args.dataset
        if name == "exercises":
            return polyglot.grade()
        rows = prepared(name, {key: "" for key in IDS[name]})
        for item in rows:
            item["candidate"] = item["reference"]
        results = run_guest(rows)["results"]
        require(all(r["ok"] for r in results), "reference_failed")
        return {"dataset": name, "reference_only": True, "verified": len(results),
                **{k: sum(r[k]["passed"] for r in results) for k in ("base", "plus")}}
    name = args.dataset
    predictions = collect(name, args.files)
    if name == "exercises":
        capacity()
        return polyglot.grade(predictions)
    if name in FUNCTIONS:
        bfcl_controls()
        if name != "bfcl":
            selection_controls()
        results = [dict(key=key, **grade_bfcl(key, value, name)) for key, value in predictions.items()]
        method = ("Local no-call check using BFCL V4 inputs" if name == "irrelevance" else
                  "BFCL V4 Python AST, pinned checker with local model mapping")
    else:
        capacity()
        results = run_guest(prepared(name, predictions))["results"]
        method = "EvalPlus inputs, adapted comparison in CPython WASI"
    require([r["key"] for r in results] == list(predictions), "grade_order")
    return {"dataset": name, "pilot": True, "method": method, "tasks": len(results),
            "passed": sum(r["ok"] for r in results), "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for cmd in ("fetch", "verify", "controls"):
        sub.add_parser(cmd)
    sub.add_parser("reference").add_argument("dataset", choices=("human", "mbpp", "exercises"))
    grade = sub.add_parser("grade")
    grade.add_argument("dataset", choices=(*IDS, "exercises"))
    grade.add_argument("files", nargs="+", help="Basenames of released local ledgers, in order")
    args = parser.parse_args()
    try:
        print(json.dumps(execute(args)))
    except (AstraError, OSError, ValueError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else type(exc).__name__}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
