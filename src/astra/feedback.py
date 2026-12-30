"""Independent revisions from the same first submission. No model controls the grader."""
from __future__ import annotations

import ast
from hashlib import sha256
import re

from . import polyglot
from .ledgers import read_run
from .protocol import Message, Request, encode, parse_object, require
from .public_inputs import CACHE
from .public_pilot import Prompt

SPLITS = ("tests_a", "tests_b")
FRESH = ("fresh_a", "fresh_b")
MODES = ("notice", "feedback", *SPLITS, *FRESH)


def base(files, *, confirm=False):
    cases, _, digest, _ = polyglot.bundle(confirm)
    dataset = "projects" if confirm else "exercises"
    require(files and len(files) <= len(cases), "exercise_ledgers")
    previous = {}
    for filename in files:
        require(type(filename) is str and filename.startswith("public-"), "exercise_ledgers")
        for item in read_run(filename)[1]:
            key, result = item["case"], item["result"]
            require(key in cases and key not in previous and len(item["rows"]) == 1
                    and result.get("dataset") == dataset and result.get("mode") == "greedy"
                    and result.get("ok") is True and result.get("reason") == "ungraded",
                    "exercise_source")
            source = result.get("prediction")
            require(type(source) is str and len(source.encode()) <= 65536, "prediction_size")
            previous[key] = source
    require(tuple(previous) == tuple(cases), "exercise_coverage")
    stamp = sha256(encode([digest, list(files), previous])).hexdigest()
    return previous, stamp


def validate(rows, tests, *, confirm=False):
    """Accept only actual pinned test method names and numeric summary counts."""
    cases = polyglot.PROJECTS if confirm else polyglot.CASES
    require(type(rows) is list and all(type(r) is dict and
            {"key", "counts", "ok", "failed"} <= r.keys() for r in rows)
            and [r["key"] for r in rows] == list(cases),
            "feedback_order")
    result = {}
    for row in rows:
        key, counts, failed = row["key"], row["counts"], row["failed"]
        expected = cases[key]
        possible = set(re.findall(r"(?m)^\s*def (test_[a-zA-Z0-9_]+)\(", tests[key]))
        require(type(failed) is list and len(failed) <= expected
                and all(type(n) is str and n in possible for n in failed), "test_name")
        require(counts is None or (type(counts) is list and len(counts) == 6
                and all(type(n) is int and 0 <= n <= expected for n in counts)
                and len(failed) == counts[1] + counts[2]
                and (not confirm or (len(set(failed)) == len(failed)
                                     and sum(counts[1:]) <= counts[0]))), "test_counts")
        require(counts is not None or not failed, "test_names_missing")
        require(row["ok"] is (counts == [expected, 0, 0, 0, 0, 0]), "test_summary")
        if not row["ok"]:
            result[key] = dict(counts=counts, failed=sorted(failed))
    return result


def notes(files, *, create=False, confirm=False):
    previous, stamp = base(files, confirm=confirm)
    path = CACHE / ("feedback-" + stamp + ".json")
    require(path.resolve() == path, "review_path")
    tests = source_tests(confirm=confirm)
    if create:
        rows = polyglot.grade(previous, feedback=True, confirm=confirm)["results"]
        validate(rows, tests, confirm=confirm)
        if path.exists():
            require(parse_object(path.read_bytes()) == {"grades": rows}, "feedback_changed")
        else:
            with path.open("xb") as out:
                out.write(encode(dict(grades=rows)))
    require(path.is_file() and path.stat().st_size <= 65536, "missing_notes")
    failures = validate(parse_object(path.read_bytes())["grades"], tests, confirm=confirm)
    return previous, failures


def methods(key, source, *, confirm=False):
    """Select only named test methods from the pinned test file in stable order."""
    entries = [node for suite in ast.parse(source).body if isinstance(suite, ast.ClassDef)
               for node in suite.body if isinstance(node, ast.FunctionDef)
               and node.name.startswith("test_")]
    expected = (polyglot.PROJECTS if confirm else polyglot.CASES)[key]
    require(len(entries) == len({node.name for node in entries}) == expected
            and len(entries) >= 2, "exercise_methods")
    return {node.name: ast.unparse(node) for node in sorted(entries, key=lambda x: x.name)}


def source_tests(*, confirm=False):
    return {k: data[k.replace("-", "_") + "_test.py"]
            for k, data in polyglot.load(confirm=confirm).items()}


def second(item, code, diagnostic, mode, *, confirm=False):
    require(mode in MODES, "revision_mode")
    if mode in FRESH:
        code = "# Prior submission omitted."
        mode = SPLITS[FRESH.index(mode)]
    instruction = ("That submission did not pass the project tests. Check the specification, "
                   "edge cases and public API. Return only the complete corrected Python file.")
    if mode == "feedback":
        if diagnostic["counts"] is None:
            instruction += " No test counts were returned."
        else:
            total, misses, errors = diagnostic["counts"][:3]
            instruction += (f" Tests run: {total}. Failures: {misses}. Errors: {errors}. "
                            "Failing test names: " + ", ".join(diagnostic["failed"]))
    elif mode in SPLITS:
        suite = methods(item.key, source_tests(confirm=confirm)[item.key], confirm=confirm)
        chosen = list(suite.values())[SPLITS.index(mode)::2]
        instruction += ("\nSome project tests are shown below. Implement the full specification.\n"
                        + "\n\n".join(chosen))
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


def revisions(files):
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
    return originals, mode, original, failures, proposals


def score(files):
    """Grade new predictions after release. Earlier successes are never resampled."""
    _, mode, original, failures, proposals = revisions(files)
    graded = polyglot.grade({**original, **proposals})
    previous = len(original) - len(failures)
    require(all(r["ok"] for r in graded["results"] if r["key"] not in failures),
            "original_grade_changed")
    return dict(graded, mode=mode, first_solved=previous, retries=len(proposals),
                recovered=graded["solved"] - previous)


def missed(key, report, names):
    """Fail closed when the reporter cannot attribute every test to one method."""
    if key not in report:
        return set()
    counts, failed = report[key]["counts"], set(report[key]["failed"])
    if counts is None or counts[0] != len(names) or any(counts[3:]) or (
            counts[1] + counts[2] != len(failed)) or not failed <= names:
        return None
    return failed


def split_metrics(names, baseline, candidate, label="notice"):
    if baseline is None or candidate is None:
        return None
    return dict(total=len(names), **{label: len(names - baseline)}, revised=len(names - candidate),
                gains=len((baseline - candidate) & names), losses=len((candidate - baseline) & names))


def contrast(notice, tests_a, tests_b):
    """Compare two disjoint test exposures to the same notice-only retry."""
    return compare_splits(dict(notice=notice, tests_a=tests_a, tests_b=tests_b),
                          ("notice", "notice"), SPLITS, "notice")


def redraft(tests_a, tests_b, fresh_a, fresh_b):
    """Compare the same test exposure with the earlier assistant content omitted."""
    return compare_splits(dict(tests_a=tests_a, tests_b=tests_b, fresh_a=fresh_a, fresh_b=fresh_b),
                          SPLITS, FRESH, "prior")


def compare_splits(files, controls, variants, label):
    arms = {mode: revisions(items) for mode, items in files.items()}
    origin = arms[controls[0]][0]
    require(all(data[0] == origin and mode == data[1] for mode, data in arms.items()),
            "revision_pair")
    tests = source_tests()
    misses = {}
    for mode, (_, _, original, failures, proposals) in arms.items():
        rows = polyglot.grade({**original, **proposals}, feedback=True)["results"]
        misses[mode] = validate(rows, tests)
        require(set(misses[mode]) <= set(failures), "original_grade_changed")
    output = {}
    for i, mode in enumerate(variants):
        result = []
        for key in arms[mode][3]:
            ordered = list(methods(key, tests[key]))
            names = set(ordered)
            shown = set(ordered[i::2])
            before = missed(key, misses[controls[i]], names)
            after = missed(key, misses[mode], names)
            result.append(dict(key=key, visible=split_metrics(shown, before, after, label),
                               unshown=split_metrics(names - shown, before, after, label),
                               **{label: before == set()}, revised=after == set()))
        output[mode] = result
    return dict(pilot=True, retries=len(arms[controls[0]][3]), results=output)
