"""Provision pinned inputs explicitly. Grade local predictions only after engine release."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from astra.diagnostics import snapshot
from astra.ledgers import read_run
from astra import feedback, polyglot, project_check
from astra.public_pair import paired
from astra.protocol import AstraError, require
from astra.public_inputs import PINS, acquire, checked
from astra.public_pilot import (
    EXTENDED, FUNCTIONS, IDS, SELECTION, bfcl_controls, grade_bfcl, name_controls, prompts, selection_controls,
)
from astra.wasm_grade import coverage, prepared, run_guest


def collect(name, files, *, review=False, checklist=False):
    require(not review or name in EXTENDED, "review_scope")
    require(not checklist or name in SELECTION, "checklist_scope")
    keys = (tuple(polyglot.PROJECTS) if name == "projects" else
            tuple(polyglot.CASES) if name == "exercises" else IDS[name])
    results = {}
    for filename in files:
        require(filename.startswith("public-"), "pilot_ledger")
        _, cases, _ = read_run(filename)
        for item in cases:
            key, info = item["case"], item["result"]
            require(key in keys and key not in results and len(item["rows"]) == 1
                    and info.get("ok") is True and info.get("reason") == "ungraded"
                    and "prediction" in info
                    and info.get("dataset") == name
                    and info.get("mode") == ("review" if review else "checklist" if checklist else "greedy"),
                    "pilot_record")
            results[key] = info["prediction"]
    require(tuple(results) in (keys[:1], keys), "pilot_coverage")
    return results


def capacity():
    state = snapshot()
    require((state.available_gib or 0) >= 3.0 and (state.d_free_gib or 0) > 15,
            "grading_pressure")


def execute(args):
    if args.action == "fetch-projects":
        polyglot.fetch(confirm=True)
        suites = feedback.source_tests(confirm=True)
        return {k: len(feedback.methods(k, suites[k], confirm=True)) for k in polyglot.PROJECTS}
    if args.action == "fetch":
        for name in PINS:
            acquire(name)
        polyglot.fetch()
    if args.action in ("fetch", "verify"):
        for name in PINS:
            checked(name)
        return {"assets": len(PINS) + 1, "exercises": len(polyglot.prompts()),
                "inputs": {k: len(prompts(k)) for k in IDS}, "bfcl_controls": bfcl_controls(),
                "selection_controls": selection_controls(), "name_controls": name_controls()}
    if args.action == "controls":
        capacity()
        return run_guest([], controls=True)
    if args.action in ("notes", "project-notes"):
        capacity()
        original, failed = feedback.notes(args.files, create=True, confirm=args.action == "project-notes")
        if args.action == "project-notes":
            return dict(initial_solved=len(original) - len(failed), failed=list(failed),
                        retries_per_policy=len(failed))
        return dict(failed={name: len(data["failed"]) for name, data in failed.items()})
    if args.action == "confirm":
        capacity()
        return project_check.compare(args.first, args.second)
    if args.action == "revision":
        capacity()
        return feedback.score(args.files)
    if args.action == "pair":
        capacity()
        return paired(args.dataset, args.greedy, args.review)
    if args.action == "contrast":
        capacity()
        return feedback.contrast(args.notice, args.tests_a, args.tests_b)
    if args.action == "redraft":
        capacity()
        return feedback.redraft(args.tests_a, args.tests_b, args.fresh_a, args.fresh_b)
    if args.action == "reference":
        capacity()
        name = args.dataset
        if name in ("exercises", "projects"):
            return polyglot.grade(confirm=name == "projects")
        rows = prepared(name, {key: "" for key in IDS[name]}, full_reference=args.full)
        results = run_guest(rows, reference=True)["results"]
        require([r["key"] for r in results] == list(IDS[name]), "grade_order")
        if not all(r["ok"] for r in results):
            return dict(dataset=name, reference_only=True, error="reference_failed",
                        failed=[r for r in results if not r["ok"]])
        check = coverage(rows, results)
        return {"dataset": name, "reference_only": True, "verified": check["fully_graded"],
                "partial_exclusions": check["partial_exclusions"],
                **{k: sum(r[k]["passed"] for r in results) for k in ("base", "plus")}}
    name = args.dataset
    predictions = collect(name, args.files, review=args.review, checklist=args.checklist)
    if name in ("exercises", "projects"):
        capacity()
        return polyglot.grade(predictions, confirm=name == "projects")
    if name in FUNCTIONS:
        bfcl_controls()
        name_controls()
        if name != "bfcl":
            selection_controls()
        results = [dict(key=key, **grade_bfcl(key, value, name)) for key, value in predictions.items()]
        method = ("Local no-call check using BFCL V4 inputs" if name == "irrelevance" else
                  "BFCL V4 Python AST, pinned checker with local model mapping")
    else:
        capacity()
        rows = prepared(name, predictions)
        results = run_guest(rows)["results"]
        method = "EvalPlus inputs, adapted comparison in CPython WASI"
    require([r["key"] for r in results] == list(predictions), "grade_order")
    scores = (coverage(rows, results) if name in EXTENDED else
              {"passed": sum(r["ok"] for r in results)})
    return {"dataset": name, "pilot": True, "method": method, "tasks": len(results),
            **({"mode": "review"} if args.review else {}),
            **({"mode": "checklist"} if args.checklist else {}),
            **scores, "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for cmd in ("fetch", "fetch-projects", "verify", "controls"):
        sub.add_parser(cmd)
    for cmd in ("notes", "project-notes", "revision"):
        sub.add_parser(cmd).add_argument("files", nargs="+", help="Released ledger basenames")
    confirm = sub.add_parser("confirm", help="Compare both retry waves on new projects")
    for arm in ("first", "second"):
        confirm.add_argument("--" + arm, nargs="+", required=True, help="Ordered retry basenames")
    pair = sub.add_parser("pair", help="Grade both complete extension runs and pair by ID")
    pair.add_argument("dataset", choices=tuple(EXTENDED))
    for arm in ("greedy", "review"):
        pair.add_argument("--" + arm, nargs="+", required=True, help="Released basenames in order")
    contrast = sub.add_parser("contrast", help="Grade both project test splits and their control")
    for arm in ("notice", "tests-a", "tests-b"):
        contrast.add_argument("--" + arm, nargs="+", required=True, help="Released retry basenames")
    redraft = sub.add_parser("redraft", help="Grade paired retries with and without prior code")
    for arm in ("tests-a", "tests-b", "fresh-a", "fresh-b"):
        redraft.add_argument("--" + arm, nargs="+", required=True, help="Released retry basenames")
    reference = sub.add_parser("reference")
    reference.add_argument("dataset", choices=("human", "mbpp", *EXTENDED, "exercises", "projects"))
    reference.add_argument("--full", action="store_true", help="Diagnose all reference inputs")
    grade = sub.add_parser("grade")
    grade.add_argument("dataset", choices=(*IDS, "exercises", "projects"))
    grade.add_argument("--review", action="store_true", help="Accept only boundary-review responses")
    grade.add_argument("--checklist", action="store_true", help="Accept only checklist responses")
    grade.add_argument("files", nargs="+", help="Basenames of released local ledgers, in order")
    args = parser.parse_args()
    try:
        result = execute(args)
        print(json.dumps(result))
        if result.get("error"):
            return 1
    except (AstraError, OSError, ValueError) as exc:
        print(json.dumps({"error": exc.code if isinstance(exc, AstraError) else type(exc).__name__}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
