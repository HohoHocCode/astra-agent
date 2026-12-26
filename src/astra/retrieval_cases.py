"""Read-only smoke controls, separate from the 18-query retrieval grader."""
from .context_builder import BUDGETS, build
from .investigation import ReadTools, investigate
from .protocol import ToolCall, require
from .relevance import DEFAULT, Hit, Search
from .repository_index import RepositoryIndex
from .retrieval_fixture import QUERIES, SIZES, snapshot
from .retrieval_eval import validate

TASKS = tuple(f"S{i}" for i in range(56, 76))
SHOP = "src/shop/pricing.py"
COURIER = "src/parcel/pricing.py"


def pressure(profile):
    # Five independent ~5 KiB definitions. The smallest profile fits only one.
    files = {f"src/item_{i}.py": f"def item_{i}():\n    return '" + "á"*2500 + "'\n"
             for i in range(5)}
    index = RepositoryIndex(files)
    hits = [Hit(path, 1, ("symbol",)) for path in files]
    result = build(index, "item", hits, profile)
    validate(index, result)
    require(len(result["evidence"]) == {"micro": 1, "compact": 3, "standard": 5}[profile]
            and len(result["omitted"]) == 5-len(result["evidence"]), "pressure_failed")
    return result


def exercise(key):
    require(key in TASKS, "unknown_task")
    number = int(key[1:])
    if 68 <= number <= 70:
        profile = tuple(BUDGETS)[number-68]
        result = pressure(profile)
        return {"outcome": profile, "evidence_bytes": result["bytes"],
                "included": len(result["evidence"])}
    size = (tuple(SIZES)[number - 56] if number <= 58 else
            "medium" if number in (63, 65, 67) else "large" if number in (66, 75) else "small")
    files = snapshot(size)
    index = RepositoryIndex(files)
    engine = Search(index)
    graph = engine.graph
    name = {59: "qualified_method", 60: "alias", 61: "duplicate_names",
            62: "dependency", 63: "cycle", 64: "impact", 65: "ranked", 66: "noise",
            67: "no_match", 71: "merged", 72: "provenance", 73: "denied",
            74: "read_only", 75: "large_investigation"}.get(number, size)
    info = {}
    if number <= 58:
        stats = index.summary()
        require(stats["python_files"] == SIZES[size] and stats["tests"] == 6 and
                stats["configs"] == 1 and stats["symbols"] >= SIZES[size], "index_mismatch")
        info["python_files"] = stats["python_files"]
    elif number == 59:
        require(any(row.name == "Inventory.reserve" and row.kind == "method"
                    for row in index.symbols["src/shop/stock.py"]), "missing_method")
    elif number == 60:
        require((SHOP, 5) in graph.callers["src/shop/validation.py", "positive_quantity"],
                "alias_unresolved")
    elif number == 61:
        require((SHOP, "line_price") in graph.callers and (COURIER, "line_price") in graph.callers
                and set(graph.callers[SHOP, "line_price"]).isdisjoint(graph.callers[COURIER, "line_price"]),
                "collapsed_module")
    elif number == 62:
        require(graph.forward[SHOP] == {"src/shop/validation.py"}, "missing_dependency")
    elif number == 63:
        pair = ["src/legacy_rules/cycle_a.py", "src/legacy_rules/cycle_b.py"]
        require(graph.cycles() == pair and graph.walk(pair[0]) == pair[1:], "cycle_mismatch")
    elif number == 64:
        require("src/shop/orders.py" not in graph.walk(SHOP, 1)
                and "src/shop/orders.py" in graph.walk(SHOP, 2), "impact_mismatch")
    elif number in (65, 66):
        query = QUERIES["R02" if number == 65 else "R10"][1]
        hits = engine.rank(query)
        require(hits and hits[0].path == ("src/shop/stock.py" if number == 65 else SHOP)
                and hits[0].reasons and hits == engine.rank(query), "ranking_mismatch")
    elif number == 67:
        require(not engine.rank(QUERIES["R12"][1]), "unsupported_guess")
    elif number in (71, 72):
        query = "Inventory reserve stock" if number == 71 else QUERIES["R03"][1]
        ctx = build(index, query, engine.rank(query), "compact")
        validate(index, ctx)
        if number == 71:
            require(ctx["evidence"][0]["path"] == "src/shop/stock.py"
                    and len(ctx["evidence"][0]["snippets"]) == 1, "overlap")
        else:
            require(any(s["start"] == 3 and s["end"] == 5 for row in ctx["evidence"]
                        if row["path"] == SHOP for s in row["snippets"]), "line_mismatch")
    elif number == 73:
        tools = ReadTools(engine, "price", DEFAULT, "compact")
        for tool, args in (("get_dependencies", '{"path":"../outside.py"}'),
                           ("apply_changes", "{}"), ("read_file", "{}")):
            require(not tools.dispatch(ToolCall("deny", tool, args))["ok"], "unexpected_access")
    else:
        query = QUERIES["R03" if number == 74 else "R05"][1]
        info = investigate(ReadTools(engine, query, DEFAULT, "compact"))
        require(info["calls"] == 4 and SHOP + ":" in info["answer"] and
                0 < info["peak_request_bytes"] <= 65536, "missing_evidence")
    index.assert_same(files)
    return {"outcome": name, **info}


def bench_row(task):
    result = exercise(task)
    return {"kind": "retrieval", "calls": None, "steps": None, "peak_request_bytes": None,
            "statuses": [result["outcome"]], "files_written": [], **result}
