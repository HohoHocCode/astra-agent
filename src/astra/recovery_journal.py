"""Write-ahead records and reverse-only recovery for the fixed checkout templates."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import tempfile

from . import checkout_suite as suite, winjob
from .change_manager import ChangeManager, FILE_LIMIT
from .protocol import AstraError, encode, parse_object, require

ROOT = Path(__file__).resolve().parents[2]
VERSION = 1
NAME = re.compile(r"transaction-[0-9a-f]{16}")
PHASES = {"SNAPSHOT_SAVED", "PREPARED", "APPLYING", "APPLIED", "TESTING", "VERIFIED",
          "ROLLING_BACK", "RESTORED", "COMPLETED"}


def _directory(path):
    require(path.is_dir() and not path.is_symlink() and not path.is_junction(),
            "unsafe_recovery_directory")


def _base(root, *, create=False):
    _directory(root)
    for part in ("runtime", "recovery"):
        root = root / part
        if create:
            root.mkdir(exist_ok=True)
        if not os.path.lexists(root):
            return None
        _directory(root)
    return root


def _bytes(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= FILE_LIMIT
            and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "invalid_recovery_file")
    with path.open("rb") as stream:
        require(os.path.samestat(info, os.fstat(stream.fileno())), "recovery_changed")
        data = stream.read(FILE_LIMIT + 1)
    require(len(data) == info.st_size, "recovery_changed")
    return data


def _write(path, data, *, expected=None):
    _directory(path.parent)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
        staged = Path(stream.name)
    try:
        if expected is not None:
            require(_bytes(path) == expected, "recovery_changed")
        else:
            require(not os.path.lexists(path), "recovery_collision")
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


@contextmanager
def _exclusive():
    handle = winjob.acquire_lease(recovery=True)
    try:
        yield
    finally:
        winjob.close(handle)


def _record(name, objective, phase, variant, count):
    body = {"version": VERSION, "transaction": name, "objective": objective, "phase": phase,
            "price_variant": variant, "intent_count": count}
    return encode({"body": body, "checksum": hashlib.sha256(encode(body)).hexdigest()})


class Journal:
    def __init__(self, root, name):
        require(isinstance(name, str) and NAME.fullmatch(name), "invalid_transaction")
        self.root, self.name = root, name
        parent = _base(root)
        require(parent is not None, "transaction_missing")
        self.path = parent / name
        self.file = self.path / "journal.json"
        self.raw = None

    @classmethod
    def begin(cls, root, objective):
        _base(root, create=True)
        journal = cls(root, "transaction-" + secrets.token_hex(8))
        journal.path.mkdir()
        journal.identity = journal.path.lstat()
        journal.objective = objective
        journal.variant, journal.count = "", 0
        (journal.path / "checkout").mkdir()
        snapshots = journal.path / "snapshot"
        snapshots.mkdir()
        for target in suite.TARGETS[objective]:
            _write(snapshots / Path(target).name, suite.SOURCE[target].encode())
        return journal

    def _scope(self):
        require(_base(self.root) == self.path.parent, "recovery_changed")
        for path in (self.path, self.path / "snapshot", self.path / "checkout",
                     self.path / "checkout/src", self.path / "checkout/tests"):
            _directory(path)
        require(os.path.samestat(self.path.lstat(), self.identity), "recovery_changed")

    def save(self, phase):
        self._scope()
        raw = _record(self.name, self.objective, phase, self.variant, self.count)
        _write(self.file, raw, expected=self.raw)
        self.raw, self.phase = raw, phase

    def load(self):
        self.identity = self.path.lstat()
        self._scope()
        self.raw = _bytes(self.file)
        body = parse_object(self.raw).get("body")
        require(type(body) is dict and type(body.get("version")) is int
                and body["version"] == VERSION, "journal_schema")
        self.objective, self.phase = body.get("objective"), body.get("phase")
        self.count, self.variant = body.get("intent_count"), body.get("price_variant")
        require(type(self.objective) is str and self.objective in suite.TARGETS
                and type(self.phase) is str and self.phase in PHASES and type(self.variant) is str
                and type(self.count) is int and 0 <= self.count <= len(suite.TARGETS[self.objective])
                and self.raw == _record(self.name, self.objective, self.phase,
                                        self.variant, self.count), "invalid_journal")
        if not self.variant:
            require(self.phase in ("SNAPSHOT_SAVED", "ROLLING_BACK", "RESTORED", "COMPLETED"),
                    "invalid_journal")
            require(self.count == 0 and not self.variant, "invalid_journal")
        else:
            require(self.phase != "SNAPSHOT_SAVED", "invalid_journal")
            choices = (("multiply", "minimum_price") if self.objective == "quantity"
                       else ("validated",))
            require(self.variant in choices, "invalid_journal")
        if self.phase == "APPLYING":
            require(self.count > 0, "invalid_journal")
        if self.phase == "PREPARED":
            require(self.count == 0, "invalid_journal")
        if self.phase in ("APPLIED", "TESTING", "VERIFIED"):
            require(self.count == len(suite.TARGETS[self.objective]), "invalid_journal")
        self.inspect()
        return self

    def inspect(self):
        """Validate all evidence before any recovery write. Paths never come from JSON."""
        self._scope()
        require(_bytes(self.file) == self.raw, "recovery_changed")
        targets = suite.TARGETS[self.objective]
        variants = (self.variant, "forward_quantity", "check_quantity")
        edits = {path: suite.EDITS[path][choice].encode()
                 for path, choice in zip(targets[:self.count], variants)}
        for path in targets:
            snapshot = self.path / "snapshot" / Path(path).name
            require(_bytes(snapshot) == suite.SOURCE[path].encode(), "snapshot_mismatch")
        pending = {}
        for path, text in suite.manifest(self.objective).items():
            current = _bytes(self.path / "checkout" / path)
            if current != text.encode():
                require(self.phase not in ("RESTORED", "COMPLETED")
                        and path in edits and current == edits[path], "foreign_change")
                pending[path] = current
        return pending

    def restore(self, *, after_write=None):
        pending = self.inspect()
        restored = []
        if self.phase not in ("RESTORED", "COMPLETED"):
            self.save("ROLLING_BACK")
            for path in reversed(suite.TARGETS[self.objective]):
                if path not in pending:
                    continue
                require(self.inspect() == pending, "recovery_changed")
                original = _bytes(self.path / "snapshot" / Path(path).name)
                require(original == suite.SOURCE[path].encode(), "snapshot_mismatch")
                _write(self.path / "checkout" / path, original, expected=pending.pop(path))
                restored.append(path)
                if after_write:
                    after_write()
            require(not self.inspect(), "restore_incomplete")
            self.save("RESTORED")
        require(not self.inspect(), "restore_incomplete")
        return {"status": self.phase, "transaction": self.name, "restored": restored,
                "verified": True, "writes": len(restored)}


def recover(root, name, *, after_write=None):
    with _exclusive():
        try:
            return Journal(root, name).load().restore(after_write=after_write)
        except (AstraError, OSError, KeyError, ValueError, RecursionError):
            raise AstraError("recovery_blocked") from None


def status(root):
    rows = []
    with _exclusive():
        base = _base(root)
        if base:
            for entry in sorted(base.iterdir()):
                if not NAME.fullmatch(entry.name):
                    continue
                try:
                    journal = Journal(root, entry.name).load()
                    state = journal.phase
                except (AstraError, OSError, KeyError, ValueError, RecursionError):
                    state = "RECOVERY_BLOCKED"
                rows.append({"transaction": entry.name, "phase": state})
    states = {row["phase"] for row in rows}
    result = "CLEAN" if states <= {"COMPLETED", "RESTORED"} else "RECOVERY_REQUIRED"
    return {"status": "RECOVERY_BLOCKED" if "RECOVERY_BLOCKED" in states else result,
            "transactions": rows}


class DurableCheckout(ChangeManager):
    """Keep the journal and owned checkout together until verified normal cleanup."""
    def __init__(self, objective, *, base=ROOT):
        super().__init__(objective)
        self.base = base

    def __enter__(self):
        require(self.state == "new", "invalid_lifecycle")
        self.lease = winjob.acquire_lease(recovery=True)
        try:
            self.store = Journal.begin(self.base, self.objective)
            self._initialize(self.store.path / "checkout")
            self.store.save("SNAPSHOT_SAVED")
            return self
        except BaseException:
            winjob.close(self.lease)
            raise

    def __exit__(self, *exc):
        try:
            require(self.state != "rollback_incomplete", "rollback_incomplete")
            if self._journal:
                self.rollback()
            require(not self.store.inspect(), "restore_incomplete")
            self.store.save("COMPLETED")
            self.store._scope()
            require(self.store.path.parent == _base(self.base)
                    and NAME.fullmatch(self.store.path.name), "unsafe_recovery_directory")
            expected = {"journal.json", "checkout", "checkout/src", "checkout/tests", "snapshot"}
            expected.update("checkout/" + p for p in self.original)
            expected.update("snapshot/" + Path(p).name for p in suite.TARGETS[self.objective])
            require({p.relative_to(self.store.path).as_posix() for p in self.store.path.rglob("*")}
                    == expected, "unexpected_recovery_content")
            # Only the transaction allocated and verified in this context is disposable.
            shutil.rmtree(self.store.path)
            self.cleaned_up = not self.store.path.exists()
            require(self.cleaned_up, "cleanup_failed")
            self.state = "closed"
        finally:
            self._ticket = None
            winjob.close(self.lease)

    def _install(self, staged, name):
        self.store._scope()
        if self.state == "applying":
            if len(self._journal) == 1:
                self.store.variant = next(k for k, v in suite.EDITS[suite.PRICE].items()
                                          if v == self.proposals[suite.PRICE])
                self.store.count = 0
                self.store.save("PREPARED")
            self.store.count = len(self._journal)
            self.store.save("APPLYING")
        self.store.inspect()
        expected = self.original[name] if self.state == "applying" else self._journal[name]
        require(self._read(name) == expected.encode(), "fixture_changed")
        super()._install(staged, name)

    def apply(self, change_id):
        result = super().apply(change_id)
        self.store.save("APPLIED")
        return result

    def test(self, phase):
        if phase == "verify" and self.state == "applied":
            self.store.save("TESTING")
        result = super().test(phase)
        if self.state == "verified":
            self.store.save("VERIFIED")
        return result

    def rollback(self):
        if self._journal:
            self.store.inspect()
            self.store.save("ROLLING_BACK")
        result = super().rollback()
        self.store.save("RESTORED")
        return result
