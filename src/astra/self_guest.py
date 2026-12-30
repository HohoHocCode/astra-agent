"""Adapter source for CPython in WASI. Candidate source remains data on the host."""
from __future__ import annotations

from .protocol import require
from .task_analyzer import STOP

# This string is sent to scripts/wasm_worker.py. No solution import or compile on the host.
ADAPTER = r'''
import ast, json, re
from types import SimpleNamespace

def _load(text, signature, action, stops):
    tree = ast.parse(text)
    template = ast.parse(signature + "\n    pass").body[0]
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("function")
    f = tree.body[0]
    if (f.name != template.name or ast.dump(f.args) != ast.dump(template.args)
            or f.decorator_list or f.returns or f.type_params):
        raise ValueError("signature")
    for n in ast.walk(f):
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.Global, ast.Nonlocal,
                          ast.AsyncFunctionDef, ast.With, ast.AsyncWith, ast.Delete)):
            raise ValueError("scope")
        if isinstance(n, ast.FunctionDef) and n is not f:
            raise ValueError("nested")
        if isinstance(n, ast.Name) and n.id.startswith("__"):
            raise ValueError("private")
        if isinstance(n, ast.Attribute) and (not isinstance(n.ctx, ast.Load) or
                (n.attr.startswith("_") and n.attr != "_use")):
            raise ValueError("attribute")
    def valid_now(hint, catalog, ref, actions):
        return actions == (action,) and catalog == "unit" and hint["current"] and hint["ref"] == ref
    builtins = dict(len=len, str=str, range=range, enumerate=enumerate, list=list, set=set,
                    sorted=sorted, max=max, min=min, tuple=tuple, reversed=reversed, bool=bool,
                    sum=sum, zip=zip, next=next, any=any, all=all, int=int, dict=dict)
    scope = {"__builtins__": builtins, "valid_now": valid_now, "STOP": frozenset(stops),
             "json": SimpleNamespace(dumps=json.dumps), "tokens": lambda s: s.lower().split(),
             "re": SimpleNamespace(findall=re.findall, sub=re.sub)}
    exec(compile(tree, "candidate.py", "exec"), scope)
    return f.name, scope[f.name]

def _probe(value):
    if _name == "byte_count":
        answer = _candidate(value)
    elif _name == "_merge":
        index = SimpleNamespace(lines=lambda path, a, b: "\n".join("ABCDEFGH"[a-1:b])
                                if path == "unit.py" else "")
        answer = _candidate(index, "unit.py", value, ("matched",))
    elif _name == "_spans":
        symbols, terms, lines = value
        entries = [SimpleNamespace(name=s, kind=k, start=a, end=b) for s,k,a,b in symbols]
        index = SimpleNamespace(files={"unit.py": "\n".join(lines)}, symbols={"unit.py":entries})
        answer = list(_candidate(index, "unit.py", frozenset(terms)))
    elif _name in ("narrow", "reorder"):
        raw, ref = value
        hints = tuple(dict(id=i, ref=r, current=ok) for i,(r,ok) in enumerate(raw, 1))
        used = []
        obj = SimpleNamespace(hints=hints, _use=lambda hint: used.append(hint["id"]))
        answer = [_candidate(obj, "unit", ref), used]
    elif _name == "tokens":
        answer = list(_candidate(value))
    else:
        raise ValueError("entry")
    return json.dumps(answer, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",",":"))
'''


def wrapped(source, starter, name):
    require(type(source) is str and 0 < len(source.encode()) <= 16384, "proposal_size")
    signature = starter.splitlines()[0]
    action = {"reorder": "prefer_candidate", "narrow": "prefer_symbol"}.get(name)
    args = (source, signature, action, sorted(STOP))
    return ADAPTER + "\n_name, _candidate = _load(*" + repr(args) + ")\n"
