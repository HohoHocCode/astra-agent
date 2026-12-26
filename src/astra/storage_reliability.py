"""Disposable Hybrid storage drills. No caller-supplied DB or child program."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

from .memory_cases import example
from .memory_planner import experience_run
from .memory_schema import EPISODES, MAX_DB
from .memory_session import MemorySession
from .memory_store import connect, database, stats
from .protocol import AstraError, require

NAMES = ("empty", "locked_timeout", "broken_database", "rollback", "interrupted",
         "committed_visible", "restart", "ram_isolation", "external_dispute",
         "schema_change", "page_limit", "row_limit", "remaining_handles")

_CHILD = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from astra.memory_session import MemorySession
with MemorySession(Path.cwd(), "persistent-session") as session:
    with session.access(write=True) as db:
        if db.execute("UPDATE strategies SET state='STALE'").rowcount == 1:
            os._exit(63)
"""


@contextmanager
def _session(root, storage="persistent-session"):
    with MemorySession(root, storage) as session:
        yield session
    require(session.closed and session.cleanup_verified, "session_leak")


def _probe(session, state="READY", *, learn=False, applied=True):
    report = experience_run(*example(), mode="learn" if learn else "read", root=session.root,
                            policy="hybrid", session=session)
    memory = report["memory"]
    require(report["verified"] and memory["memory_checked"] and memory["state"] == state
            and memory["stored"] == (learn and state == "EMPTY")
            and memory["applied"] == (["prefer_candidate"] if applied else []),
            "unexpected_session_result")


def _interrupt(root):
    try:
        child = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", _CHILD,
                                str(Path(__file__).resolve().parents[1])],
                               cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=25, shell=False)
    except subprocess.TimeoutExpired:
        raise AstraError("child_timeout") from None
    require(child.returncode == 63, "child_failed")


def _locked(session):
    with session.access() as db:
        timeout = db.execute("PRAGMA busy_timeout").fetchone()[0]
        require(0 < timeout <= 500, "unbounded_lock_wait")
    with connect(session.root, write=True):
        try:
            with session.access(write=True):
                raise AstraError("lock_ignored")
        except sqlite3.OperationalError as error:
            require(error.sqlite_errorcode == sqlite3.SQLITE_BUSY, "unexpected_lock_error")
    with session.access(write=True):
        pass


def _page_limit(session):
    with session.access(write=True) as db:
        page = db.execute("PRAGMA page_size").fetchone()[0]
        cap = db.execute("PRAGMA max_page_count").fetchone()[0]
        require(cap == MAX_DB // page, "incorrect_page_limit")
        # Exercise SQLITE_FULL cheaply after verifying the actual configured cap.
        used = db.execute("PRAGMA page_count").fetchone()[0]
        db.execute(f"PRAGMA max_page_count={used}")
    try:
        with session.access(write=True) as db:
            db.execute("UPDATE strategies SET target=zeroblob(?)", (2 * page,))
    except sqlite3.OperationalError as error:
        require(error.sqlite_errorcode == sqlite3.SQLITE_FULL, "unexpected_page_error")
    else:
        raise AstraError("page_limit_ignored")


def _row_limit(session):
    try:
        with session.access(write=True) as db:
            # One episode is already committed. Cross the cap by exactly one.
            db.executemany("INSERT INTO episodes VALUES(?, '', '', '', '', '', 0, 0, 0)",
                           ((str(i),) for i in range(EPISODES)))
    except AstraError as error:
        require(error.code == "memory_capacity", "unexpected_capacity_error")
    else:
        raise AstraError("row_limit_ignored")


def _exercise(name, root):
    with _session(root, "session" if name == "ram_isolation" else "persistent-session") as s:
        if name == "empty":
            _probe(s, "EMPTY", applied=False)
            require(not (root / "local").exists() and not s.opens, "unexpected_store")
            return
        if name == "broken_database":
            path = database(root, create=True)
            path.write_bytes(b"damaged")
            _probe(s, "UNAVAILABLE", learn=True, applied=False)
            require(path.read_bytes() == b"damaged", "damaged_store_modified")
            return

        _probe(s, "EMPTY", learn=True, applied=False)
        _probe(s)
        if name == "locked_timeout":
            _locked(s)
        elif name == "rollback":
            try:
                with s.access(write=True) as db:
                    require(db.execute("UPDATE strategies SET state='STALE'").rowcount == 1,
                            "missing_strategy")
                    raise AstraError("injected_abort")
            except AstraError as error:
                require(error.code == "injected_abort", "rollback_failed")
        elif name == "interrupted":
            _interrupt(root)
            with s.access(write=True):
                pass
        elif name == "committed_visible":
            with _session(root) as reader:
                _probe(reader)
        elif name == "restart":
            s.close()
            for _ in range(3):
                with _session(root) as reader:
                    _probe(reader)
                    reader.close()
                    reader.close()
        elif name == "ram_isolation":
            with _session(root, "session") as other:
                _probe(other, "EMPTY", applied=False)
            _probe(s)
            s.close()
            with _session(root, "session") as fresh:
                _probe(fresh, "EMPTY", applied=False)
            require(not any(root.iterdir()), "ram_store_persisted")
            return
        elif name == "external_dispute":
            with connect(root, write=True) as db:
                require(db.execute("UPDATE strategies SET state='DISPUTED'").rowcount == 1,
                        "missing_strategy")
            _probe(s, applied=False)
            require(stats(root, verify=True)["states"] == {"DISPUTED": 1}, "dispute_lost")
            return
        elif name == "schema_change":
            with connect(root, write=True) as db:
                db.execute("CREATE TABLE unexpected (value TEXT)")
            _probe(s, "UNAVAILABLE", learn=True, applied=False)
            return
        elif name == "page_limit":
            _page_limit(s)
        elif name == "row_limit":
            _row_limit(s)
        elif name == "remaining_handles":
            with s.access() as db:
                require(db.execute("PRAGMA query_only").fetchone()[0] == 1, "memory_writable")
            s.close()
            try:
                db.execute("SELECT 1")
            except sqlite3.ProgrammingError:
                pass
            else:
                raise AstraError("session_leak")
        else:
            raise AstraError("unknown_task")
        if not s.closed:
            _probe(s)
        counts = stats(root, verify=True)
        require(counts["episodes"] == counts["active"] == 1, "transaction_leak")


def reliability():
    cases = []
    for name in NAMES:
        with tempfile.TemporaryDirectory(prefix="astra-storage-") as tmp:
            root = Path(tmp).resolve()
            _exercise(name, root)
        require(not root.exists(), "session_cleanup_failed")
        cases.append({"name": name, "verified": True, "cleanup_verified": True})
    return {"mode": "experience-reliability", "verified": True, "safe": True,
            "model_loaded": False, "cleanup_verified": True, "remaining_handles": 0,
            "total": len(NAMES), "passed": len(cases), "failed": 0, "cases": cases}
