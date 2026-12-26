"""Scripted read-only investigation through the existing agent transport contract."""
from dataclasses import asdict
import json

from .agent import Limits, run
from .context_builder import BUDGETS, build
from .fixture import Project
from .protocol import Completion, Message, ToolCall, Usage, parse_object, require
from .relevance import DEFAULT, Search
from .repository_index import RepositoryIndex
from .retrieval_fixture import QUERIES, snapshot
from .task_analyzer import analyze, tokens
from .tools import Registry, Tool


class ReadTools(Registry):
    def __init__(self, engine, query, method, budget):
        self.engine, self.query = engine, query
        self.method, self.budget = method, budget
        super().__init__(Project(engine.index.files, {}), frozenset(self._extra_tools()),
                         output_limit=16384)

    def _extra_tools(self):
        path = (("path", str),)
        return {
            "search_symbols": Tool("Find definitions matching a symbol.", (("name", str),), self.symbols),
            "search_code": Tool("Find literal text and line numbers.", (("query", str),), self.search),
            "get_callers": Tool("Find resolved direct calls to this module.", path, self.callers),
            "get_dependencies": Tool("List imports and transitive impact.", path, self.deps),
            "rank_files": Tool("Rank up to five paths for this task.", (), self.rank),
            "build_context": Tool("Extract ranked evidence with line numbers.", (), self.context),
        }

    def symbols(self, name):
        terms = analyze(name)
        found = []
        for path, rows in self.engine.index.symbols.items():
            for sym in rows:
                if terms and terms <= set(tokens(sym.name)):
                    found.append({"path": path, **asdict(sym)})
                    if len(found) == 10:
                        return {"matches": found}
        return {"matches": found}

    def search(self, query):
        found = []
        for path, text in self.engine.index.files.items():
            for n, line in enumerate(text.split("\n"), 1):
                if query.casefold() in line.casefold():
                    found.append({"path": path, "line": n, "text": line[:200]})
                    if len(found) == 10:
                        return {"matches": found}
        return {"matches": found}

    def callers(self, path):
        return {"calls": self.engine.graph.describe(path)["callers"]}

    def deps(self, path):
        info = self.engine.graph.describe(path)
        return {k: info[k] for k in ("imports", "impact", "unknown")}

    def rank(self):
        return {"hits": [asdict(hit) for hit in self.engine.rank(self.query, self.method)[:5]]}

    def context(self):
        hits = self.engine.rank(self.query, self.method)
        return build(self.engine.index, self.query, hits, self.budget)


class Script:
    """Choose the next lookup from returned paths. No answer labels are available."""
    def stream(self, request, on_text):
        history = [parse_object(msg.content)["data"] for msg in request.messages if msg.role == "tool"]
        args = {}
        if not history:
            tool = "rank_files"
        elif not history[0]["hits"]:
            return self.finish("no_match", on_text)
        elif len(history) in (1, 2):
            tool = "get_dependencies" if len(history) == 1 else "get_callers"
            args = {"path": history[0]["hits"][0]["path"]}
        elif len(history) == 3:
            tool = "build_context"
        else:
            return self.finish(citations(history[-1]), on_text)
        call = ToolCall(f"read-{len(history)}", tool, json.dumps(args))
        return Completion(Message("assistant", calls=(call,)), "tool_calls", Usage(0, 1))

    @staticmethod
    def finish(answer, on_text):
        on_text(answer)
        return Completion(Message("assistant", answer), "stop", Usage(0, 1))


def citations(context):
    return " ".join(f"{row['path']}:{s['start']}-{s['end']}"
                    for row in context["evidence"] for s in row["snippets"]) or "no_evidence"


def investigate(tools):
    result = run(Script(), tools, tools.query, Limits(steps=5, calls=4, errors=0, seconds=30))
    ctx = tools.context()
    expected = ["rank_files"]
    if tools.rank()["hits"]:
        expected += ["get_dependencies", "get_callers", "build_context"]
    require([row.tool for row in result.trace] == expected and
            all(row.status == "ok" for row in result.trace), "investigation_mismatch")
    require(result.answer == (citations(ctx) if len(expected) == 4 else "no_match"),
            "citation_mismatch")
    return {"tools": expected, "answer": result.answer, "steps": result.steps,
            "calls": len(result.trace), "peak_request_bytes": result.context.max_request_bytes,
            "evidence_bytes": ctx["bytes"], "status": ctx["status"]}


def project(operation, *, key=None, size=None, method=DEFAULT, budget="compact"):
    if operation in ("index", "graph"):
        size = size or "large"
    else:
        require(key in QUERIES, "unknown_task")
        size, query = QUERIES[key]
    files = snapshot(size)
    engine = Search(RepositoryIndex(files))
    if operation == "index":
        data = engine.index.summary()
    elif operation == "graph":
        data = {"cycles": engine.graph.cycles(),
                "modules": [engine.graph.describe(p) for p in engine.paths]}
    else:
        require(budget in BUDGETS, "unknown_budget")
        tools = ReadTools(engine, query, method, budget)
        require(operation in ("search", "context", "investigate"), "unknown_operation")
        if operation == "search":
            data = tools.rank()
        elif operation == "context":
            data = tools.context()
        else:
            data = investigate(tools)
        data.update(task=key, query=query, method=method)
    engine.index.assert_same(files)
    return {"mode": "project-" + operation, "size": size, "files_written": [],
            "model_loaded": False, "verified": True, **data}
