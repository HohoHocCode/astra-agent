"""CLI for private memory operations. Never accepts an arbitrary database path."""
import sqlite3
from .memory_consolidation import consolidate
from .memory_planner import lookup
from .memory_policy import integrity
from .memory_recovery import backup, drill
from .memory_store import ROOT, connect, stats
from .planning_fixture import inputs, task
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_understanding import understand


def command(args, *, root=ROOT):
    op = args.operation
    try:
        if op == "evaluate":
            from .memory_eval import evaluate
            return evaluate(args.split, details=args.details)
        if op == "search":
            size, query = task(args.task)
            require(understand(query).intent not in ("unsafe", "unknown"), "ineligible_task")
            hints, state = lookup(root, Search(RepositoryIndex(inputs(size))), query,
                                  "tickets" if size == "tickets" else "shop", "general")
            return {"status": state, **hints.summary()}
        if op in ("status", "verify"):
            report = stats(root, verify=op == "verify")
            if op == "verify" and report["status"] != "EMPTY":
                with connect(root) as db:
                    integrity(db)
                report["verified"] = True
            return report
        return {"consolidate": consolidate, "backup": backup, "drill": drill}[op](root)
    except (sqlite3.Error, OSError):
        raise AstraError("memory_unavailable") from None
