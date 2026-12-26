"""SQLite copies kept outside source kits. No in-place restore."""
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import secrets
import sqlite3
import tempfile

from .memory_schema import MAX_DB, SCHEMA
from .memory_policy import integrity
from .memory_store import DB_NAME, ROOT, database, folder, handle, safe_path, verify_db
from .protocol import require


def checksum(path):
    safe_path(path)
    require(0 < path.stat().st_size <= MAX_DB, "memory_size")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_database(source, dest):
    safe_path(source)
    safe_path(dest)
    require(not dest.exists(), "destination_exists")
    with handle(source) as db:
        verify_db(db)
        integrity(db)
        with dest.open("xb"):
            pass
        target = sqlite3.connect(dest.as_uri() + "?mode=rw", uri=True, timeout=.5)
        try:
            db.backup(target, pages=32)
        finally:
            target.close()
    with handle(dest) as db:
        verify_db(db)
        integrity(db)
    return checksum(dest)


def backup(root=ROOT):
    source = database(root)
    require(source.exists(), "memory_empty")
    base = folder(root) / "backups"
    safe_path(base, directory=True)
    base.mkdir(exist_ok=True)
    safe_path(base, directory=True)
    # Bound the extra private copies. Do not rotate or remove an older copy.
    existing = list(base.glob("backup-*"))
    for entry in existing:
        safe_path(entry, directory=True)
        safe_path(entry / DB_NAME)
    require(sum((entry / DB_NAME).stat().st_size for entry in existing)
            + source.stat().st_size <= MAX_DB, "backup_capacity")
    target = base / ("backup-" + secrets.token_hex(8))
    with tempfile.TemporaryDirectory(dir=base, prefix="stage-") as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        ref = copy_database(source, stage / DB_NAME)
        (stage / "manifest.json").write_text(json.dumps(
            {"schema": SCHEMA, "sha256": ref}, sort_keys=True), encoding="utf-8")
        require(not target.exists(), "destination_exists")
        stage.rename(target)
    return {"backup": target.name, "verified": True, "sha256": ref}


def restore_copy(bundle, dest, reference):
    safe_path(bundle, directory=True)
    manifest = bundle / "manifest.json"
    safe_path(manifest)
    require(manifest.stat().st_size < 512, "invalid_backup")
    require(manifest.read_text(encoding="utf-8") == json.dumps(
        {"schema": SCHEMA, "sha256": reference}, sort_keys=True), "invalid_backup")
    require(checksum(bundle / DB_NAME) == reference, "invalid_backup")
    copy_database(bundle / DB_NAME, dest)


def drill(root=ROOT):
    source = database(root)
    require(source.exists(), "memory_empty")
    # Create a new disposable backup for this drill. Never overwrite the owner store.
    with tempfile.TemporaryDirectory(prefix="astra-memory-") as temp:
        isolated = Path(temp)
        bundle = isolated / "copy"
        bundle.mkdir()
        reference = copy_database(source, bundle / DB_NAME)
        (bundle / "manifest.json").write_text(json.dumps(
            {"schema": SCHEMA, "sha256": reference}, sort_keys=True), encoding="utf-8")
        target = isolated / "restored.db"
        restore_copy(bundle, target, reference)
        with handle(source) as original, handle(target) as restored:
            verify_db(restored)
            # Compare rows incrementally, including metadata and usage, without a full dump.
            for table in ("metadata", "episodes", "strategies", "evidence_refs", "failures", "memory_usage"):
                sql = f"SELECT * FROM {table} ORDER BY rowid"
                for a, b in zip_longest(original.execute(sql), restored.execute(sql)):
                    require(a is not None and b is not None and tuple(a) == tuple(b), "restore_mismatch")
    return {"verified": True, "restored": True, "temporary": True, "overwritten": False}
