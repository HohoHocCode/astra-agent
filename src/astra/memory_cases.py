"""Small isolated checks. Test and benchmark commands never open the owner's store."""
from pathlib import Path
import subprocess
import sys
import tempfile

from .experience_extractor import extract
from .memory_consolidation import consolidate
from .memory_fixture import sample
from .memory_planner import experience_run
from .memory_policy import general_support, integrity, record
from .memory_recovery import drill
from .memory_retrieval import Advice
from .memory_store import ROOT, connect, database, stats
from .planning_engine import execute
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex

NAMES = ("empty", "schema", "read_only", "episode", "candidate", "symbol", "failure",
         "unverified_rejected", "no_learning_on_denial", "exact", "general", "hint_budget",
         "changed_source", "incompatible_contract", "changed_goal", "idempotent", "consolidated",
         "quarantined", "rollback", "interrupted", "backup_drill", "action_denied", "fallback",
         "cross_process", "reuse_verified")


def example(key="P11"):
    project, files, query = sample(key)
    return Search(RepositoryIndex(files)), query, project


def probe(root, key="P11", mode="read", policy="general"):
    engine, query, project = example(key)
    return experience_run(engine, query, project, mode=mode, policy=policy, root=root)


def negative(code, operation):
    try:
        operation()
    except AstraError as error:
        require(code == error.code, "unexpected_error")
        return
    raise AstraError("missing_refusal")


CHILD = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from astra.memory_cases import probe
from astra.memory_store import connect
root, mode = Path.cwd(), sys.argv[2]
if mode == 'interrupt':
    with connect(root, write=True) as db:
        db.execute("UPDATE strategies SET state='STALE'")
        os._exit(63)
report = probe(root, mode=mode)
if not report["verified"] or (mode == "learn" and not report["memory"]["stored"]):
    raise SystemExit(1)
if mode == "read" and report["calls"] != 4:
    raise SystemExit(2)
"""


def child(root, mode):
    require(mode in ("learn", "read", "interrupt"), "unknown_operation")
    try:
        p = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", CHILD, str(ROOT/"src"), mode],
                           cwd=root, capture_output=True, stdin=subprocess.DEVNULL, timeout=25,
                           shell=False)
    except subprocess.TimeoutExpired:
        raise AstraError("child_timeout") from None
    require(p.returncode == (63 if mode == "interrupt" else 0), "child_failed")


def exercise(n, root):
    if n == 101:
        require(stats(root)["status"] == "EMPTY" and not database(root).exists(), "unexpected_store")
    elif n in (102, 103):
        with connect(root, write=True, create=True):
            pass
        if n == 103:
            with connect(root) as db:
                require(db.execute("PRAGMA query_only").fetchone()[0] == 1, "memory_writable")
        require(stats(root, verify=True)["episodes"] == 0, "unexpected_data")
    elif n == 108:
        engine, query, project = example()
        result = execute(engine, query)
        result["verified"] = False
        negative("unverified_objective", lambda: extract(engine, query, project, result))
    elif n == 109:
        r = probe(root, "P15", "learn")
        require(r["calls"] == 0 and not database(root).exists(), "unsafe_store")
    elif n == 111:
        for name in ("P12", "P13", "parts"):
            require(probe(root, name, "learn")["memory"]["stored"], "training_failed")
        with connect(root) as db:
            require(general_support(db), "insufficient_support")
        require(probe(root, "factory")["memory"]["applied"] == ["prefer_symbol"], "no_transfer")
    elif n == 112:
        negative("hint_limit", lambda: Advice([{}]*4))
        negative("hint_limit", lambda: Advice([{"target": "x"*2049}]))
    elif n == 116:
        engine, query, project = example()
        e = extract(engine, query, project, execute(engine, query))
        with connect(root, write=True, create=True) as db:
            require(record(db, e) and not record(db, e), "duplicate_run")
    elif n == 124:
        child(root, "learn")
        child(root, "read")
        require(stats(root)["episodes"] == 1, "unexpected_write")
    else:
        key = "P12" if n == 106 else "P11"
        first = probe(root, key, "learn")
        require(first["memory"]["stored"], "training_failed")
        counts = stats(root)
        if n == 104:
            require(counts["episodes"] == counts["active"] == 1, "admission_failed")
        elif n in (105, 106, 110):
            r = probe(root, key, policy="exact" if n == 110 else "general")
            action = "prefer_symbol" if n == 106 else "prefer_candidate"
            require(r["verified"] and r["memory"]["applied"] == [action], "hint_missing")
        elif n == 107:
            require(counts["failures"] == 1, "missing_failure")
        elif n in (113, 115):
            r = probe(root, "edited" if n == 113 else "other_goal")
            require(not r["memory"]["applied"] and r["verified"], "stale_used")
        elif n in (114, 118, 122):
            field, value = {114: ("contract", "old"), 118: ("state", "DISPUTED"),
                            122: ("action", "unlisted")}[n]
            with connect(root, write=True) as db:
                db.execute(f"UPDATE strategies SET {field}=?", (value,))
            require(not probe(root)["memory"]["applied"], "unsafe_hint")
            result = consolidate(root)
            require(result["states"] == {("STALE" if n == 114 else "QUARANTINED"): 1},
                    "invalid_transition")
        elif n == 117:
            engine, query, project = example()
            with connect(root, write=True) as db:
                record(db, extract(engine, query, project, execute(engine, query)))
                integrity(db)
            consolidate(root)
            require(stats(root)["evidence_refs"] == 1 and stats(root)["episodes"] == 2, "duplicate")
        elif n in (119, 120):
            if n == 119:
                try:
                    with connect(root, write=True) as db:
                        db.execute("UPDATE strategies SET state='STALE'")
                        raise ValueError("abort")
                except ValueError:
                    pass
            else:
                child(root, "interrupt")
            with connect(root, write=True) as db:
                integrity(db)
            require(stats(root, verify=True)["active"] == 1, "transaction_leak")
        elif n == 121:
            require(drill(root)["restored"], "drill_failed")
        elif n == 123:
            path = database(root)
            path.write_bytes(b"damaged")
            r = probe(root, mode="learn")
            require(r["verified"] and r["memory"]["state"] == "UNAVAILABLE"
                    and path.read_bytes() == b"damaged", "fallback_failed")
        elif n == 125:
            r = probe(root)
            require(first["revisions"] == 1 and r["verified"] and r["revisions"] == 0
                    and first["chain"] == r["chain"] and r["calls"] < first["calls"]
                    and r["evidence"] and r["links"], "reuse_failed")
            return {"before": first["calls"], "calls": r["calls"], "revisions": r["revisions"],
                    "peak_request_bytes": r["peak_request_bytes"]}
        else:
            raise AstraError("unknown_task")
    return {}


def bench_row(key):
    n = int(key[1:])
    require(101 <= n <= 125, "unknown_task")
    with tempfile.TemporaryDirectory(prefix="astra-private-smoke-") as tmp:
        extra = exercise(n, Path(tmp))
    name = NAMES[n-101]
    return {"kind": "memory", "steps": None, "calls": None, "peak_request_bytes": None,
            "statuses": [name], "outcome": name, "private_store": False, **extra}
