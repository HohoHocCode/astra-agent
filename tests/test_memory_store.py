import dataclasses
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from astra.experience_extractor import extract
from astra.memory_cases import example, probe
from astra.memory_consolidation import consolidate
from astra.memory_policy import general_support, integrity, record
from astra.memory_recovery import backup, drill, restore_copy
from astra.memory_store import DB_NAME, connect, database, stats
from astra.planning_engine import execute
from astra.protocol import AstraError


class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="astra-store-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = database(self.root)

    def learn(self):
        self.assertTrue(probe(self.root, mode="learn")["memory"]["stored"])

    def episode(self):
        e, q, p = example()
        return extract(e, q, p, execute(e, q))

    def test_no_store(self):
        self.assertEqual(stats(self.root)["status"], "EMPTY")
        self.assertFalse((self.root/"local").exists())

    def test_create_and_reopen(self):
        self.learn()
        self.assertEqual(stats(self.root, verify=True)["active"], 1)
        with connect(self.root) as db:
            integrity(db)

    def test_read_only(self):
        self.learn()
        with self.assertRaises(sqlite3.OperationalError):
            with connect(self.root) as db:
                db.execute("DELETE FROM episodes")

    def test_no_raw_payload(self):
        self.learn()
        content = self.path.read_bytes()
        for field in (b"shop.pricing", b"line_price", b"positive_quantity",
                      b"parcel freight", str(self.root).encode()):
            self.assertNotIn(field, content)

    def test_rollback(self):
        self.learn()
        with self.assertRaises(ValueError):
            with connect(self.root, write=True) as db:
                db.execute("UPDATE strategies SET state='STALE'")
                raise ValueError
        self.assertEqual(stats(self.root)["active"], 1)

    def test_idempotent_same_run(self):
        e = self.episode()
        with connect(self.root, write=True, create=True) as db:
            self.assertTrue(record(db, e))
            self.assertFalse(record(db, e))
        self.assertEqual(stats(self.root)["episodes"], 1)

    def test_same_origin_not_extra_support(self):
        e = self.episode()
        with connect(self.root, write=True, create=True) as db:
            record(db, e)
            record(db, dataclasses.replace(e, run="a"*32))
        self.assertEqual(stats(self.root)["episodes"], 2)
        self.assertEqual(stats(self.root)["evidence_refs"], 1)

    def test_capacity_all_tables_atomic(self):
        for name in ("EPISODES", "FAILURES", "STRATEGIES"):
            with self.subTest(name=name), patch("astra.memory_store." + name, 0):
                result = probe(self.root, mode="learn")
                self.assertEqual(result["memory"]["state"], "WRITE_SKIPPED")
                self.assertTrue(result["verified"])
                self.assertEqual(stats(self.root)["episodes"], 0)

    def test_wrong_schema_preserved(self):
        self.learn()
        with connect(self.root, write=True) as db:
            db.execute("UPDATE metadata SET value='different'")
        original = self.path.read_bytes()
        self.assertEqual(probe(self.root, mode="learn")["memory"]["state"], "UNAVAILABLE")
        self.assertEqual(original, self.path.read_bytes())

    def test_empty_file_not_initialized_over(self):
        database(self.root, True).touch()
        self.assertEqual(probe(self.root, mode="learn")["memory"]["state"], "UNAVAILABLE")
        self.assertEqual(self.path.stat().st_size, 0)

    def test_size_guard(self):
        self.learn()
        with patch("astra.memory_store.MAX_DB", 64):
            with self.assertRaisesRegex(AstraError, "memory_size"):
                stats(self.root)

    def test_malformed_state(self):
        self.learn()
        with connect(self.root, write=True) as db:
            db.execute("UPDATE strategies SET state='bad'")
        with self.assertRaisesRegex(AstraError, "invalid_state"):
            stats(self.root)
        self.assertEqual(consolidate(self.root)["states"], {"QUARANTINED": 1})

    def test_malformed_origin(self):
        self.learn()
        with connect(self.root, write=True) as db:
            db.execute("UPDATE evidence_refs SET proof='invalid'")
        self.assertFalse(probe(self.root)["memory"]["applied"])
        with self.assertRaisesRegex(AstraError, "invalid_strategy"):
            backup(self.root)

    def test_malformed_run(self):
        self.learn()
        external = sqlite3.connect(self.path)
        try:
            external.execute("PRAGMA foreign_keys=OFF")
            external.execute("UPDATE evidence_refs SET run=?", (b"fake",))
            external.execute("UPDATE episodes SET run=?", (b"fake",))
            external.commit()
        finally:
            external.close()
        self.assertEqual(probe(self.root)["memory"]["applied"], [])

    def test_blocked_general_rule_stays_blocked(self):
        for key in ("P12", "P13", "parts", "factory"):
            probe(self.root, key, "learn", policy="exact")
        with connect(self.root, write=True) as db:
            self.assertTrue(general_support(db))
            db.execute("UPDATE strategies SET state='DISPUTED' WHERE rowid=1")
            self.assertFalse(general_support(db))
        self.assertFalse(consolidate(self.root)["general_symbol_rule"])

    def test_quarantine_contract(self):
        self.learn()
        with connect(self.root, write=True) as db:
            db.execute("UPDATE strategies SET contract='retired'")
        self.assertEqual(consolidate(self.root)["states"], {"STALE": 1})

    def test_usage_registered_only_on_learn(self):
        self.learn()
        probe(self.root)
        self.assertEqual(stats(self.root)["memory_usage"], 0)
        self.learn()
        self.assertEqual(stats(self.root)["memory_usage"], 1)

    def test_backup_restore(self):
        self.learn()
        item = backup(self.root)
        original = self.path.read_bytes()
        dst = self.root/"fresh.db"
        restore_copy(self.path.parent/"backups"/item["backup"], dst, item["sha256"])
        self.assertTrue(dst.is_file())
        self.assertEqual(original, self.path.read_bytes())

    def test_wrong_reference(self):
        self.learn()
        item = backup(self.root)
        dst = self.root/"target"
        with self.assertRaisesRegex(AstraError, "invalid_backup"):
            restore_copy(self.path.parent/"backups"/item["backup"], dst, "0"*64)
        self.assertFalse(dst.exists())

    def test_destination_exists(self):
        self.learn()
        item = backup(self.root)
        with self.assertRaisesRegex(AstraError, "destination_exists"):
            restore_copy(self.path.parent/"backups"/item["backup"], self.path, item["sha256"])

    def test_corrupt_copy(self):
        self.learn()
        item = backup(self.root)
        bundle = self.path.parent/"backups"/item["backup"]
        (bundle/DB_NAME).write_bytes(b"damaged")
        with self.assertRaisesRegex(AstraError, "invalid_backup"):
            restore_copy(bundle, self.root/"fresh.db", item["sha256"])

    def test_drill_does_not_publish(self):
        self.learn()
        self.assertTrue(drill(self.root)["verified"])
        self.assertFalse((self.path.parent/"backups").exists())

    def test_storage_bound(self):
        self.learn()
        with patch("astra.memory_recovery.MAX_DB", self.path.stat().st_size):
            item = backup(self.root)
            with self.assertRaisesRegex(AstraError, "backup_capacity"):
                backup(self.root)
            self.assertTrue((self.path.parent/"backups"/item["backup"]/DB_NAME).exists())

    def test_lock_fallback(self):
        self.learn()
        with connect(self.root, write=True):
            report = probe(self.root, mode="learn")
            self.assertTrue(report["verified"])
            self.assertEqual(report["memory"]["state"], "WRITE_SKIPPED")
