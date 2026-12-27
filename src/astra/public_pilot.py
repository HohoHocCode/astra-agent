"""Fixed public pilot. No hosted inference, no submission and no execution of model code."""
from __future__ import annotations

import ast
import copy
import gzip
import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from functools import lru_cache
from types import SimpleNamespace

from .protocol import Completion, Message, Request, parse_object, require
from .public_inputs import BFCL, HUMAN, MBPP, checked

BFCL_FILE = "bfcl_eval/data/BFCL_v4_simple_python.json"
IDS = {
    "bfcl": tuple(f"simple_python_{i}" for i in range(10)),
    "human": tuple(f"HumanEval/{i}" for i in range(10)),
    "mbpp": tuple(f"Mbpp/{i}" for i in (2, 3, 4, 6, 7, 8, 9, 11, 12, 14)),
}


def _unavailable(*args, **kwargs):
    raise ValueError("non-Python grader disabled")


@lru_cache(maxsize=1)
def _bfcl():
    """Load the actual pinned Python checker without installing unrelated model clients.

    Only the wheel whose entire byte digest matched is used as source. Keep upstream
    function bodies and supply its mapping for this local OpenAI-style client.
    """
    scope = dict(re=re, copy=copy, json=json, java_type_converter=_unavailable,
                 js_type_converter=_unavailable,
                 MODEL_CONFIG_MAPPING={"astra": SimpleNamespace(underscore_to_dot=True)})
    with zipfile.ZipFile(io.BytesIO(checked(BFCL))) as wheel:
        def load(path, include):
            source = ast.parse(wheel.read("bfcl_eval/" + path))
            source.body = [item for item in source.body if include(item)]
            exec(compile(source, path, "exec"), scope)

        load("constants/enums.py", lambda n: True)
        load("constants/type_mappings.py", lambda n: True)
        load("model_handler/utils.py", lambda n: isinstance(n, ast.FunctionDef)
             and n.name in ("_cast_to_openai_type", "convert_to_tool"))
        load("eval_checker/ast_eval/ast_checker.py",
             lambda n: not isinstance(n, (ast.Import, ast.ImportFrom)))
    return scope


def _lines(name, answers=False):
    if name == "bfcl":
        path = BFCL_FILE.replace("/data/", "/data/possible_answer/") if answers else BFCL_FILE
        with zipfile.ZipFile(io.BytesIO(checked(BFCL))) as wheel:
            lines = wheel.read(path).splitlines()
        require(len(lines) == 400, "bfcl_size")
    else:
        require(name in ("human", "mbpp"), "unknown_benchmark")
        data = checked(HUMAN if name == "human" else MBPP)
        lines = gzip.decompress(data).splitlines()
        require(len(lines) == (164 if name == "human" else 378), "evalplus_size")
    return lines


def records(name, answers=False):
    lines = _lines(name, answers)
    result = {}
    for index, key in enumerate(IDS[name]):
        data = json.loads(lines[index])
        require(data.get("id" if name == "bfcl" else "task_id") == key, "pilot_order")
        if not answers and name != "bfcl":
            data = {k: data[k] for k in ("prompt", "entry_point")}
        result[key] = data
    return result


@dataclass(frozen=True)
class Prompt:
    key: str
    request: Request = field(repr=False)


def prompts(name):
    result = []
    for key, obj in records(name).items():
        if name == "bfcl":
            lib = _bfcl()
            schema = lib["convert_to_tool"](obj["function"], lib["GORILLA_TO_OPENAPI"],
                                             lib["ModelStyle"].OPENAI_COMPLETIONS)
            require(len(obj["question"]) == 1, "single_turn")
            messages = tuple(Message(m["role"], m["content"]) for m in obj["question"][0])
            req = Request(messages, tuple(schema), 256, tool_choice="auto")
        else:
            guide = ("Return a complete Python solution including the function definition and "
                     "any imports. Output only Python code. Do not include examples or tests.")
            prompt = obj["prompt"] + "\nRequired function: " + obj["entry_point"]
            req = Request((Message("system", guide), Message("user", prompt)), max_tokens=768)
        result.append(Prompt(key, req))
    return tuple(result)


def prediction(name: str, reply: Completion):
    if name == "bfcl":
        return [{c.name: parse_object(c.arguments)} for c in reply.message.calls]
    if reply.finish != "stop" or reply.message.calls:
        return ""
    body = (reply.message.content or "").strip()
    match = re.fullmatch(r"```(?:python|py)?\s*\n(.+?)\n```", body, re.DOTALL)
    return match[1] if match else body


def grade_bfcl(key, calls):
    require(key in IDS["bfcl"] and isinstance(calls, list), "bad_prediction")
    require(all(isinstance(row, dict) and len(row) == 1
                and isinstance(next(iter(row.values())), dict) for row in calls),
            "bad_prediction")
    lib = _bfcl()
    item = records("bfcl")[key]
    truth = records("bfcl", answers=True)[key]
    result = lib["ast_checker"](item["function"], calls, truth["ground_truth"],
                                lib["Language"].PYTHON, "simple_python", "astra")
    return dict(ok=result["valid"], reason="correct" if result["valid"] else result["error_type"])


def bfcl_controls():
    """First use a hand-constructed example. Then perturb the function and argument keys."""
    good = {"calculate_triangle_area": {"base": 10, "height": 5, "unit": "units"}}
    key = IDS["bfcl"][0]
    checks = [grade_bfcl(key, [good])["ok"]]
    for bad in ([], [good, good], [{"wrong": {}}], [{"calculate_triangle_area": {}}],
                [{"calculate_triangle_area": {"base": 1, "height": 5, "unit": "units"}}]):
        checks.append(not grade_bfcl(key, bad)["ok"])
    require(all(checks), "grader_controls")
    return len(checks)
