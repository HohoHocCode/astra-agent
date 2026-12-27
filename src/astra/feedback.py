"""Two second attempts from the same public first submission. No model controls the grader."""
from __future__ import annotations

from hashlib import sha256
import re

from . import polyglot
from .ledgers import read_run
from .protocol import Message, Request, encode, parse_object, require
from .public_inputs import CACHE
from .public_pilot import Prompt

MODES = ("notice", "feedback")


def base(files):
    require(files and len(files) <= len(polyglot.CASES), "exercise_ledgers")
    previous = {}
    for filename in files:
        require(type(filename) is str and filename.startswith("public-"), "exercise_ledgers")
        for item in read_run(filename)[1]:
            key, result = item["case"], item["result"]
            require(key in polyglot.CASES and key not in previous and len(item["rows"]) == 1
                    and result.get("dataset") == "exercises" and result.get("mode") == "greedy",
                    "exercise_source")
            source = result.get("prediction")
            require(type(source) is str and len(source.encode()) <= 65536, "prediction_size")
            previous[key] = source
    require(tuple(previous) == tuple(polyglot.CASES), "exercise_coverage")
    stamp = sha256(encode([polyglot.SHA, list(files), previous])).hexdigest()
    return previous, stamp


def validate(rows, tests):
    """Accept only actual pinned test method names and numeric summary counts."""
    require(type(rows) is list and [r["key"] for r in rows] == list(polyglot.CASES),
            "feedback_order")
    result = {}
    for row in rows:
        key, counts, failed = row["key"], row["counts"], row["failed"]
        expected = polyglot.CASES[key]
        possible = set(re.findall(r"(?m)^\s*def (test_[a-zA-Z0-9_]+)\(", tests[key]))
        require(type(failed) is list and len(failed) <= expected
                and all(type(n) is str and n in possible for n in failed), "test_name")
        require(counts is None or (type(counts) is list and len(counts) == 6
                and all(type(n) is int and 0 <= n <= expected for n in counts)
                and len(failed) == counts[1] + counts[2]), "test_counts")
        require(counts is not None or not failed, "test_names_missing")
        require(row["ok"] is (counts == [expected, 0, 0, 0, 0, 0]), "test_summary")
        if not row["ok"]:
            result[key] = dict(counts=counts, failed=sorted(failed))
    return result


def notes(files, *, create=False):
    previous, stamp = base(files)
    path = CACHE / ("feedback-" + stamp + ".json")
    require(path.resolve() == path, "review_path")
    packages = polyglot.load()
    tests = {k: packages[k][k.replace("-", "_") + "_test.py"] for k in previous}
    if create:
        rows = polyglot.grade(previous, feedback=True)["results"]
        validate(rows, tests)
        if path.exists():
            require(parse_object(path.read_bytes()) == {"grades": rows}, "feedback_changed")
        else:
            with path.open("xb") as out:
                out.write(encode(dict(grades=rows)))
    require(path.is_file() and path.stat().st_size <= 65536, "missing_notes")
    failures = validate(parse_object(path.read_bytes())["grades"], tests)
    return previous, failures


def second(item, code, diagnostic, mode):
    require(mode in MODES, "revision_mode")
    instruction = ("That submission did not pass the project tests. Check the specification, "
                   "edge cases and public API. Return only the complete corrected Python file.")
    if mode == "feedback":
        if diagnostic["counts"] is None:
            instruction += " No test counts were returned."
        else:
            total, misses, errors = diagnostic["counts"][:3]
            instruction += (f" Tests run: {total}. Failures: {misses}. Errors: {errors}. "
                            "Failing test names: " + ", ".join(diagnostic["failed"]))
    history = item.request.messages + (
        Message("assistant", code if code.strip() else "# No complete solution returned."),
        Message("user", instruction))
    request = Request(history, max_tokens=item.request.max_tokens)
    require(len(encode(request.wire(True))) <= 65536, "context_limit")
    return Prompt(item.key, request)


def examples(files, mode, selected):
    previous, failures = notes(files)
    selection = selected or list(failures)
    require(selection and len(selection) == len(set(selection)) and set(selection) <= failures.keys(),
            "revision_scope")
    inputs = {p.key: p for p in polyglot.prompts()}
    return [second(inputs[k], previous[k], failures[k], mode) for k in selection]


def score(files):
    """Grade new predictions after release. Earlier successes are never resampled."""
    originals = mode = None
    proposals = {}
    for name in files:
        require(name.startswith("revise-"), "revision_ledger")
        for row in read_run(name)[1]:
            key, info = row["case"], row["result"]
            require(key in polyglot.CASES and key not in proposals and len(row["rows"]) == 1
                    and info.get("mode") in MODES and type(info.get("originals")) is list,
                    "revision_record")
            if originals is None:
                originals, mode = info["originals"], info["mode"]
            require(info["originals"] == originals and info["mode"] == mode, "mixed_revisions")
            proposals[key] = info["prediction"]
    original, failures = notes(originals)
    require(set(proposals) == set(failures), "revision_coverage")
    graded = polyglot.grade({**original, **proposals})
    previous = len(original) - len(failures)
    require(all(r["ok"] for r in graded["results"] if r["key"] not in failures),
            "original_grade_changed")
    return dict(graded, mode=mode, first_solved=previous, retries=len(proposals),
                recovered=graded["solved"] - previous)
