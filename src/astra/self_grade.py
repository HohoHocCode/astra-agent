"""Independent, bounded function checks for the Astra repair pilot."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from .protocol import encode, require
from .self_guest import wrapped
from .self_tasks import TASKS, manifest, snapshots
from .wasm_grade import WORKER, run_guest

# Written from the known one-site edits, before any model generations.
# Bits 0-1 correspond to visible checks and 2-5 to undisclosed checks.
START = {"T01": "100010", "T02": "010101", "T03": "111111",
         "T04": "010011", "T05": "011010", "T06": "010110"}
KEEP = "KEEP"


def version():
    base = Path(__file__).resolve().parent
    parts = [manifest()]
    for name in ("self_tasks.py", "self_guest.py", "self_grade.py", "self_study.py",
                 "task_analyzer.py", "wasm_grade.py", "public_inputs.py"):
        parts.append((base / name).read_text("utf-8"))
    parts.append(WORKER.read_text("utf-8"))
    return sha256(encode(parts)).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":"))


def evaluate(submissions, *, hidden=False):
    """Never import, parse or execute the submitted program in this interpreter."""
    require(submissions and set(submissions) <= TASKS.keys(), "function_scope")
    known = snapshots()
    rows, results = [], {}
    for key, response in submissions.items():
        spec = TASKS[key]
        tests = spec.visible + (spec.hidden if hidden else ())
        starter = known[key][1]
        source = starter if response == KEEP else response
        require(type(source) is str and len(source.encode()) <= 16384, "proposal_size")
        if not source.strip():
            results[key] = dict(bits="0" * len(tests), reason="incomplete")
            continue
        rows.append(dict(key=key, operation="function_checks", entry="_probe", visible=len(spec.visible),
                         candidate=wrapped(source, starter, spec.name),
                         inputs=[[a] for a, _ in tests], expected=[canonical(b) for _, b in tests]))
    if rows:
        grades = run_guest(rows)["results"]
        require([g["key"] for g in grades] == [r["key"] for r in rows], "grade_order")
        for g, row in zip(grades, rows, strict=True):
            flags = g["outcomes"]
            require(type(flags) is list and len(flags) == len(row["inputs"])
                    and all(type(x) is bool for x in flags)
                    and (g["reason"] == "correct") == all(flags), "function_checks")
            results[g["key"]] = dict(bits="".join("1" if b else "0" for b in flags),
                                     reason=g["reason"])
    return {key: results[key] for key in submissions}


def controls():
    """Test both sides of each mutation plus unchanged behavior, using fixed answers."""
    sources = snapshots()
    clean = evaluate({k: v[0] for k, v in sources.items()}, hidden=True)
    initial = evaluate(dict.fromkeys(sources, KEEP), hidden=True)
    expected = {k: "1" * (len(spec.visible) + len(spec.hidden)) for k, spec in TASKS.items()}
    require({k: r["bits"] for k, r in clean.items()} == expected, "reference_changed")
    require({k: r["bits"] for k, r in initial.items()} == START, "initial_changed")
    require(all((spec.mutation is None) == (START[k] == expected[k]) for k, spec in TASKS.items()),
            "control_changed")
    return dict(study=version(), tasks=len(TASKS), reference_checks=sum(map(len, expected.values())),
                starter_checks=sum(v.count("1") for v in START.values()),
                starter_solved=sum(START[k] == expected[k] for k in TASKS))


def negative_controls():
    """A visible-only answer and two out-of-scope edits must never pass all checks."""
    source = snapshots()
    partial = "def byte_count(value):\n    return 3 if value == 'a' else 4\n"
    extra = source["T02"][0] + "\ndef extra():\n    return 1\n"
    changed = source["T03"][0].replace("catalog, ref):", "catalog, ref, arg=1):", 1)
    result = evaluate({"T01": partial, "T02": extra, "T03": changed}, hidden=True)
    require(result["T01"]["bits"] == "110000" and result["T01"]["reason"] == "mismatch",
            "split_control")
    require(all(result[k]["bits"] == "000000" and result[k]["reason"] == "ValueError"
                for k in ("T02", "T03")), "scope_control")
    return 3


def summarize(submissions, grades):
    require(list(submissions) == list(grades) == list(TASKS), "function_coverage")
    results = []
    for key, spec in TASKS.items():
        before, after = START[key], grades[key]["bits"]
        n = len(spec.visible)
        require(len(after) == len(before) and set(after) <= set("01"), "function_checks")
        gains = sum(a == "0" and b == "1" for a, b in zip(before, after, strict=True))
        losses = sum(a == "1" and b == "0" for a, b in zip(before, after, strict=True))
        kept = submissions[key] == KEEP
        solved = "0" not in after and kept == (spec.mutation is None)
        results.append(dict(key=key, kept=kept, solved=solved, visible=after[:n].count("1"),
                            hidden=after[n:].count("1"), gained=gains, lost=losses,
                            reason=grades[key]["reason"]))
    solved = sum(r["solved"] for r in results)
    lost = sum(r["lost"] for r in results)
    correct_keep = all(r["solved"] for r in results if TASKS[r["key"]].mutation is None)
    return dict(tasks=len(results), solved=solved, lost=lost, unchanged_control=correct_keep,
                eligible=solved >= 4 and lost == 0 and correct_keep,
                visible=sum(r["visible"] for r in results), hidden=sum(r["hidden"] for r in results),
                results=results)
