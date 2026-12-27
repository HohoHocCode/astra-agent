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
PRIMARY = ".docs/instructions.md"
APPENDIX = ".docs/instructions.append.md"


def fetch():
    """Download only 23 named files at a fixed revision. Verify the entire bundle."""
    from urllib.request import urlopen

    if PACKAGE.exists():
        load()
        return
    require(CACHE.resolve() == CACHE, "cache_path")
    CACHE.mkdir(parents=True, exist_ok=True)
    result = {}
    for key in CASES:
        module = key.replace("-", "_")
        pieces = [PRIMARY, ".meta/example.py", module + ".py", module + "_test.py"]
        if key in ("grade-school", "phone-number", "simple-linked-list"):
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
    require(hashlib.sha256(source).hexdigest() == SHA, "exercise_version")
    with PACKAGE.open("xb") as f:
        f.write(source)


def load():
    require(PACKAGE.resolve() == PACKAGE and PACKAGE.is_file()
            and PACKAGE.stat().st_size == 46598, "exercise_assets")
    raw = PACKAGE.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SHA, "exercise_version")
    return json.loads(raw)


def prompts():
    rows = load()
    tasks = []
    for key in CASES:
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


def grade(predictions=None, *, feedback=False):
    items = load()
    rows = []
    for name in (CASES if predictions is None else predictions):
        require(name in CASES, "exercise_key")
        pkg = items[name]
        module = name.replace("-", "_")
        candidate = pkg[module + ".py"] if predictions is None else predictions[name]
        require(isinstance(candidate, str) and len(candidate.encode()) <= 65536,
                "prediction_size")
        rows.append(dict(key=name, candidate=candidate, reference=pkg[".meta/example.py"],
                         entry=module, tests=pkg[module + "_test.py"], expected=CASES[name],
                         feedback=feedback))
    result = run_guest(rows)["results"]
    require([r["key"] for r in result] == [r["key"] for r in rows], "grade_order")
    if predictions is None:
        require(not any(r["ok"] for r in result), "starter_passed")
    return dict(method="Python project tests in WASI", pilot=True,
                starter_controls=predictions is None, solved=sum(r["ok"] for r in result),
                tasks=len(result), results=result)
