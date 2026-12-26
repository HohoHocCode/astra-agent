"""Local SQLite handles with explicit write scopes and bounded read queries."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import stat

from .memory_schema import DDL, EPISODES, FAILURES, MAX_DB, SCHEMA, STATES, STRATEGIES
from .memory_profiler import span, timed
from .protocol import AstraError, require

ROOT = Path(__file__).resolve().parents[2]
DB_NAME = "experience.db"
STORAGE_ERRORS = (sqlite3.Error, OSError, AstraError)


def safe_path(path, *, directory=False):
    if os.path.lexists(path):
        info = path.lstat()
        require(not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                and not path.is_symlink() and (stat.S_ISDIR(info.st_mode) if directory else
                stat.S_ISREG(info.st_mode) and info.st_nlink == 1), "unsafe_memory_path")


def folder(root, create=False):
    place = root
    safe_path(place, directory=True)
    for name in ("local", "memory"):
        place = place / name
        safe_path(place, directory=True)
        if create:
            place.mkdir(exist_ok=True)
            safe_path(place, directory=True)
    return place


@timed("path_check")
def database(root, create=False):
    path = folder(root, create) / DB_NAME
    safe_path(path)
    for suffix in ("-journal", "-shm", "-wal"):
        safe_path(path.with_name(path.name + suffix))
    return path


@timed("schema_check")
def check_schema(db):
    tables = {r[0] for r in db.execute(
        "SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL LIMIT 16")}
    require(tables == set(DDL), "memory_schema")
    require([tuple(r) for r in db.execute("SELECT key,value FROM metadata LIMIT 2")] ==
            [("schema", SCHEMA)], "memory_schema")


@timed("limits")
def check_limits(db):
    for name, cap in (("episodes", EPISODES), ("strategies", STRATEGIES), ("failures", FAILURES)):
        count = db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
        require(count <= cap, "memory_capacity")


def verify_db(db):
    check_schema(db)
    require(db.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok" and
            db.execute("PRAGMA foreign_key_check").fetchone() is None, "memory_damaged")
    check_limits(db)


@timed("path_check")
def file_state(path, write=False, create=False):
    safe_path(path)
    exists = path.exists()
    require(exists or (write and create), "memory_empty")
    if exists:
        require(0 < path.stat().st_size <= MAX_DB, "memory_size")
    return exists


@timed("connection_open")
def open_database(path, write=False, create=False):
    mode = ("rwc" if create else "rw") if write else "ro"
    return sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=.5,
                           isolation_level=None)


@timed("connection_setup")
def configure(db, write):
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA cache_size=-512")
    if write:
        db.execute("PRAGMA synchronous=FULL")
        page = db.execute("PRAGMA page_size").fetchone()[0]
        db.execute(f"PRAGMA max_page_count={MAX_DB//page}")
    else:
        db.execute("PRAGMA query_only=ON")


@contextmanager
def transaction(db, exists, write):
    try:
        with span("begin"):
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if not exists:
            with span("schema_check"):
                for statement in DDL:
                    db.execute(statement)
                db.execute("INSERT INTO metadata VALUES('schema',?)", (SCHEMA,))
        check_schema(db)
        if write:
            # If the first insertion fails, retain a valid empty schema.
            if not exists:
                with span("commit"):
                    db.commit()
                with span("begin"):
                    db.execute("BEGIN IMMEDIATE")
            check_limits(db)
        yield db
        if write:
            check_limits(db)
        with span("commit"):
            db.commit()
    finally:
        if db.in_transaction:
            with span("rollback"):
                db.rollback()


@contextmanager
def handle(path, *, write=False, create=False):
    exists = file_state(path, write, create)
    db = open_database(path, write, create)
    try:
        configure(db, write)
        with transaction(db, exists, write):
            yield db
    finally:
        with span("close"):
            db.close()


def connect(root=ROOT, *, write=False, create=False):
    return handle(database(root, create), write=write, create=create)


def stats(root=ROOT, *, verify=False):
    path = database(root)
    if not path.exists():
        return {"status": "EMPTY", "bytes": 0, "episodes": 0, "active": 0}
    with connect(root) as db:
        if verify:
            verify_db(db)
        result = {name: db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
                  for name in ("episodes", "strategies", "failures", "memory_usage", "evidence_refs")}
        result["states"] = dict(db.execute("SELECT state,count(*) FROM strategies GROUP BY state"))
        require(set(result["states"]) <= set(STATES), "invalid_state")
        return {"status": "HEALTHY", "bytes": path.stat().st_size, **result,
                "active": result["states"].get("ACTIVE", 0)}
