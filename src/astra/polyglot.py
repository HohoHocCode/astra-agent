"""Small repository pilot from pinned Python practice exercises. No redistribution."""
from __future__ import annotations

import hashlib
import json

from .protocol import Message, Request, require
from .public_inputs import CACHE
from .public_pilot import Prompt
from .wasm_grade import run_guest

REV = "7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f"
PACKAGE = CACHE / "polyglot-inputs.json"
SHA = ("cf01e5fea6fbc2556191082080232d96"
       "3db60787c145a00d1b26ac8538227c9a")
CASES = {"grade-school": 20, "list-ops": 24, "phone-number": 21,
         "simple-linked-list": 20, "transpose": 12}
PROJECTS = {"bowling": 31, "dominoes": 13, "hangman": 7, "pig-latin": 22,
            "poker": 37, "tree-building": 13, "two-bucket": 9,
            "variable-length-quantity": 26, "wordy": 25, "zipper": 14}
PROJECT_PATH = CACHE / "polyglot-confirm.json"
PROJECT_SHA = ("a6228e88c718f37e3c313125f5d63b69"
               "0c701f0a56801ec2e8f43d12b36173b6")
PRIMARY = ".docs/instructions.md"
APPENDIX = ".docs/instructions.append.md"
EXTRA_DOCS = ("grade-school", "phone-number", "simple-linked-list", "bowling", "hangman",
              "tree-building", "two-bucket", "variable-length-quantity", "wordy")


def bundle(confirm):
    if confirm:
        return PROJECTS, PROJECT_PATH, PROJECT_SHA, 97558
    return CASES, PACKAGE, SHA, 46598


def fetch(*, confirm=False):
    """Download only the registered files at one fixed revision. Verify the entire bundle."""
    from urllib.request import urlopen

    cases, path, digest, size = bundle(confirm)
    if path.exists():
        load(confirm=confirm)
        return
    require(CACHE.resolve() == CACHE, "cache_path")
    CACHE.mkdir(parents=True, exist_ok=True)
    result = {}
    for key in cases:
        module = key.replace("-", "_")
        pieces = [PRIMARY, ".meta/example.py", module + ".py", module + "_test.py"]
        if key in EXTRA_DOCS:
            pieces.append(APPENDIX)
        result[key] = {}
        for piece in pieces:
            url = ("https://raw.githubusercontent.com/Aider-AI/polyglot-benchmark/"
                   f"{REV}/python/exercises/practice/{key}/{piece}")
            with urlopen(url, timeout=30) as res:
                body = res.read(32769)
                require(res.status == 200 and len(body) <= 32768, "exercise_asset")
            result[key][piece] = body.decode()
    source = json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    require(len(source) == size and hashlib.sha256(source).hexdigest() == digest, "exercise_version")
    with path.open("xb") as f:
        f.write(source)


def load(*, confirm=False):
    _, path, digest, size = bundle(confirm)
    require(path.resolve() == path and path.is_file()
            and path.stat().st_size == size, "exercise_assets")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, "exercise_version")
    return json.loads(raw)


def prompts(*, confirm=False):
    rows = load(confirm=confirm)
    tasks = []
    for key in (PROJECTS if confirm else CASES):
        data = rows[key]
        filename = key.replace("-", "_") + ".py"
        goal = data[PRIMARY] + "\n" + data.get(APPENDIX, "")
        instructions = ("Implement the Python module, preserving the public API. Return the entire "
                        "replacement file with imports. Output Python code only. No tests.")
        request = Request((Message("system", instructions),
                           Message("user", goal + "\nStarter file " + filename + "\n"
                                   + data[filename])), max_tokens=1536)
        tasks.append(Prompt(key, request))
    return tasks


def grade(predictions=None, *, feedback=False, confirm=False):
    items = load(confirm=confirm)
    cases = PROJECTS if confirm else CASES
    rows = []
    for name in (cases if predictions is None else predictions):
        require(name in cases, "exercise_key")
        pkg = items[name]
        module = name.replace("-", "_")
        candidate = pkg[module + ".py"] if predictions is None else predictions[name]
        require(isinstance(candidate, str) and len(candidate.encode()) <= 65536,
                "prediction_size")
        rows.append(dict(key=name, candidate=candidate, reference=pkg[".meta/example.py"],
                         entry=module, tests=pkg[module + "_test.py"], expected=cases[name],
                         feedback=feedback))
    result = run_guest(rows)["results"]
    require([r["key"] for r in result] == [r["key"] for r in rows], "grade_order")
    if predictions is None:
        require(not any(r["ok"] for r in result), "starter_passed")
    return dict(method="Python project tests in WASI", pilot=True,
                starter_controls=predictions is None, solved=sum(r["ok"] for r in result),
                tasks=len(result), results=result)
