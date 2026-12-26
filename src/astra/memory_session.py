"""One synchronous, disposable experience session. No connection crosses processes."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3

from .memory_profiler import span, timed
from .memory_schema import MAX_DB
from .memory_store import (ROOT, configure, database, file_state, open_database, safe_path,
                           transaction, verify_db)
from .protocol import require


@timed("path_check")
def _identity(path):
    info = path.stat()
    require(0 < info.st_size <= MAX_DB and info.st_nlink == 1, "memory_size")
    return info.st_dev, info.st_ino


class MemorySession:
    """Borrow one handle, never a transaction or a cached answer, across tasks."""

    def __init__(self, root, storage):
        require(storage in ("session", "persistent-session"), "invalid_storage")
        root = Path(root)
        safe_path(root, directory=True)
        self.root = root.resolve(strict=True)
        require(self.root.is_dir() and self.root != ROOT and
                not self.root.is_relative_to(ROOT/"local"), "invalid_session_root")
        self.ram = storage == "session"
        self.storage = storage
        self.owner = os.getpid()
        self.closed = self.busy = False
        self.opens = self.closes = self.bytes = 0
        self._db = self._identity = self._version = None
        self._writable = False

    @property
    def cleanup_verified(self):
        return self.closed and not self.busy and self._db is None and self.opens == self.closes

    def matches_root(self, root):
        # TemporaryDirectory may return a short Windows path. Compare the
        # resolved directory, and keep all storage access on the bound root.
        if root == self.root:
            return True
        try:
            candidate = Path(root)
            safe_path(candidate, directory=True)
            return candidate.resolve(strict=True) == self.root
        except OSError:
            return False

    def _check(self):
        require(not self.closed and self.owner == os.getpid() and not self.busy, "inactive_session")

    def __enter__(self):
        self._check()
        return self

    def __exit__(self, *exc):
        self.close()

    def _release(self):
        if self._db is not None:
            with span("close"):
                self._db.close()
            self.closes += 1
            self._db = None
            self._version = None
            self._writable = False

    def close(self):
        if not self.closed:
            self._check()
            self._release()
            self.closed = True

    def _acquire(self, write):
        if self.ram:
            if self._db is not None or not write:
                return self._db is not None
            with span("connection_open"):
                db = sqlite3.connect(":memory:", isolation_level=None, timeout=.5)
            exists = False
        else:
            path = database(self.root, create=write and self._db is None)
            if self._identity is not None:
                require(_identity(path) == self._identity, "changed_storage")
            if self._db is not None and (not write or self._writable):
                return True
            if not write and not path.exists():
                return False
            # A store first opened for reading stays mode=ro until a separate
            # write request explicitly reopens it with write permission.
            self._release()
            exists = file_state(path, write, write)
            if exists and self._identity is None:
                self._identity = _identity(path)
            db = open_database(path, write, write)
        self.opens += 1
        try:
            configure(db, write)
            if exists:
                require(_identity(path) == self._identity, "changed_storage")
        except BaseException:
            with span("close"):
                db.close()
            self.closes += 1
            raise
        self._db = db
        self._writable = write
        return exists

    @contextmanager
    def access(self, *, write=False):
        self._check()
        self.busy = True
        try:
            exists = self._acquire(write)
            db = self._db
            if db is None:
                yield None
                return
            require(not db.in_transaction, "transaction_leak")
            with span("connection_setup"):
                db.execute("PRAGMA query_only=OFF" if write else "PRAGMA query_only=ON")
            with transaction(db, exists, write):
                # Creation commits the schema before yielding. Bind this file
                # even if the very first application write later rolls back.
                if not self.ram and self._identity is None:
                    self._identity = _identity(database(self.root))
                with span("validation"):
                    version = db.execute("PRAGMA data_version").fetchone()[0]
                    if exists and self._version != version:
                        verify_db(db)
                    self._version = version
                yield db
                with span("limits"):
                    size = db.execute("PRAGMA page_count").fetchone()[0]
                    size *= db.execute("PRAGMA page_size").fetchone()[0]
                    require(0 < size <= MAX_DB, "memory_size")
            self.bytes = size
            require(not db.in_transaction, "transaction_leak")
        finally:
            try:
                if self._db is not None:
                    if not self.ram and self._identity is None:
                        self._release()
                    else:
                        with span("connection_setup"):
                            self._db.execute("PRAGMA query_only=ON")
            finally:
                self.busy = False
