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

BFCL_FILE = "bfcl_eval/data/BFCL_v4_{}.json"
SELECTION = ("multiple", "parallel", "parallel_multiple", "irrelevance")
FUNCTIONS = ("bfcl", *SELECTION)
EVAL_GAPS = {
    "human": (13, 21, 29, 36, 44, 52, 60, 67, 75, 83, 90, 98, 106, 113, 121, 129, 137, 144, 152, 160),
    "mbpp": (61, 84, 103, 129, 167, 242, 267, 287, 389, 419, 445, 470, 564, 588, 608, 633, 732, 754, 777, 799),
}
EXTENDED = {f"{name}_{label}": (name, parity)
            for name in EVAL_GAPS for parity, label in enumerate(("a", "b"))}
IDS = {
    "bfcl": tuple(f"simple_python_{i}" for i in range(10)),
    "human": tuple(f"HumanEval/{i}" for i in range(10)),
    "mbpp": tuple(f"Mbpp/{i}" for i in (2, 3, 4, 6, 7, 8, 9, 11, 12, 14)),
    **{key: tuple(f"{key}_{i}" for i in range(10, 20)) for key in SELECTION},
    **{key: tuple(("HumanEval/" if name == "human" else "Mbpp/") + str(i)
                  for i in EVAL_GAPS[name][parity::2])
       for key, (name, parity) in EXTENDED.items()},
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
    if name in FUNCTIONS:
        require(not (name == "irrelevance" and answers), "no_reference")
        path = BFCL_FILE.format("simple_python" if name == "bfcl" else name)
        if answers:
            path = path.replace("/data/", "/data/possible_answer/")
        with zipfile.ZipFile(io.BytesIO(checked(BFCL))) as wheel:
            lines = wheel.read(path).splitlines()
        require(len(lines) == {"bfcl": 400, "irrelevance": 240}.get(name, 200), "bfcl_size")
    else:
        require(name in ("human", "mbpp"), "unknown_benchmark")
        data = checked(HUMAN if name == "human" else MBPP)
        lines = gzip.decompress(data).splitlines()
        require(len(lines) == (164 if name == "human" else 378), "evalplus_size")
    return lines


def records(name, answers=False):
    original, parity = EXTENDED.get(name, (name, 0))
    lines = _lines(original, answers)
    if name in EXTENDED:
        # Split the post-pilot population into 20 intervals. Take each midpoint
        # and alternate between batches to keep individual jobs at ten tasks.
        slots = [10 + (2 * n + 1) * (len(lines) - 10) // 40 for n in range(20)]
        lines = [lines[i] for i in slots[parity::2]]
    result = {}
    for index, key in enumerate(IDS[name], 10 if name in SELECTION else 0):
        data = json.loads(lines[index])
        require(data.get("id" if name in FUNCTIONS else "task_id") == key, "pilot_order")
        if not answers and name not in FUNCTIONS:
            data = {k: data[k] for k in ("prompt", "entry_point")}
        result[key] = data
    return result


@dataclass(frozen=True)
class Prompt:
    key: str
    request: Request = field(repr=False)


CHECKLIST = ("Identify each independent requested action. Choose matching tools and keep each "
             "action's arguments together. Include all needed calls in this turn. Check for missed "
             "or duplicate actions. If no tool fits, explain briefly without calling a tool.")


def prompts(name, *, review=False, checklist=False):
    require(not review or name in EXTENDED, "review_scope")
    require(not checklist or name in SELECTION, "checklist_scope")
    result = []
    for key, obj in records(name).items():
        if name in FUNCTIONS:
            lib = _bfcl()
            schema = lib["convert_to_tool"](obj["function"], lib["GORILLA_TO_OPENAPI"],
                                             lib["ModelStyle"].OPENAI_COMPLETIONS)
            require(len(obj["question"]) == 1, "single_turn")
            messages = tuple(Message(m["role"], m["content"]) for m in obj["question"][0])
            if checklist:
                messages = (Message("system", CHECKLIST), *messages)
            req = Request(messages, tuple(schema), 512 if "parallel" in name else 256,
                          tool_choice="auto")
        else:
            guide = ("Return a complete Python solution including the function definition and "
                     "any imports. Output only Python code. Do not include examples or tests.")
            if review:
                guide += (" Before responding, silently check one example and one boundary case. "
                          "Verify input assumptions, ties, word boundaries where applicable, "
                          "and the exact output type. Return only the final implementation.")
            prompt = obj["prompt"] + "\nRequired function: " + obj["entry_point"]
            req = Request((Message("system", guide), Message("user", prompt)), max_tokens=768)
        result.append(Prompt(key, req))
    return tuple(result)


def prediction(name: str, reply: Completion):
    if name == "irrelevance":
        return dict(calls=len(reply.message.calls), complete=reply.finish == "stop",
                    nonempty=bool((reply.message.content or "").strip()))
    if name in FUNCTIONS:
        return [{c.name: parse_object(c.arguments)} for c in reply.message.calls]
    if reply.finish != "stop" or reply.message.calls:
        return ""
    body = (reply.message.content or "").strip()
    match = re.fullmatch(r"```(?:python|py)?\s*\n(.+?)\n```", body, re.DOTALL)
    return match[1] if match else body


def grade_bfcl(key, calls, name="bfcl"):
    require(name in FUNCTIONS and key in IDS[name], "bad_prediction")
    if name == "irrelevance":
        require(isinstance(calls, dict) and type(calls.get("calls")) is int
                and calls["calls"] >= 0 and type(calls.get("complete")) is bool
                and type(calls.get("nonempty")) is bool, "bad_prediction")
        ok = calls["calls"] == 0 and calls["complete"] and calls["nonempty"]
        reason = "called" if calls["calls"] else "incomplete"
        return dict(ok=ok, reason="abstained" if ok else reason)
    require(isinstance(calls, list), "bad_prediction")
    require(all(isinstance(row, dict) and len(row) == 1
                and isinstance(next(iter(row.values())), dict) for row in calls),
            "bad_prediction")
    lib = _bfcl()
    item = records(name)[key]
    truth = records(name, answers=True)[key]
    result = lib["ast_checker"](item["function"], calls, truth["ground_truth"],
                                lib["Language"].PYTHON,
                                "simple_python" if name == "bfcl" else name, "astra")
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


def selection_controls():
    """One correct and two incorrect examples per additional function category."""
    lib = _bfcl()
    descriptions = [dict(name=name, description="Read n.", parameters=dict(
        type="dict", properties=dict(n=dict(type="integer", description="Positive")),
        required=["n"])) for name in ("f", "g")]
    passed = 0
    for category in SELECTION[:-1]:
        calls = [{"f": {"n": 1}}]
        answers = [{"f": {"n": [1]}}]
        if category != "multiple":
            fn = "f" if category == "parallel" else "g"
            calls.insert(0, {fn: {"n": 2}})
            answers.append({fn: {"n": [2]}})
        for prediction_, expected in [(calls, True), ([], False),
                                      ([{"invalid": {}}] + calls[1:], False)]:
            result = lib["ast_checker"](descriptions, prediction_, answers,
                                        lib["Language"].PYTHON, category, "astra")
            require(result["valid"] is expected, "selection_control")
            passed += 1
    for count, complete, expected in [(0, True, True), (0, False, False), (1, True, False)]:
        data = dict(calls=count, complete=complete, nonempty=True)
        result = grade_bfcl(IDS["irrelevance"][0], data, "irrelevance")
        require(result["ok"] is expected, "selection_control")
        passed += 1
    return passed


def name_controls():
    """A dotted namespace and an existing underscore must survive conversion together."""
    lib = _bfcl()
    specs = [dict(name=name, description="Read n.", parameters=dict(
        type="dict", properties=dict(n=dict(type="integer", description="Positive")),
        required=["n"])) for name in ("a.b_c", "a.d")]
    actual = lib["convert_to_tool"](copy.deepcopy(specs), lib["GORILLA_TO_OPENAPI"],
                                    lib["ModelStyle"].OPENAI_COMPLETIONS)
    require([t["function"]["name"] for t in actual] == ["a_b_c", "a_d"], "conversion_control")
    checks = 0
    for category in ("simple_python", "multiple", "parallel", "parallel_multiple"):
        for correct in (True, False):
            calls = [{"a_b_c" if correct else "a_d": {"n": 1}}]
            answers = [{"a.b_c": {"n": [1]}}]
            if category.startswith("parallel"):
                same = category == "parallel"
                calls.append({"a_b_c" if same else "a_d": {"n": 2}})
                answers.append({"a.b_c" if same else "a.d": {"n": [2]}})
            declared = specs if "multiple" in category else specs[:1]
            outcome = lib["ast_checker"](declared, calls, answers,
                                         lib["Language"].PYTHON, category, "astra")
            require(outcome["valid"] is correct, "name_control")
            checks += 1
    return checks
