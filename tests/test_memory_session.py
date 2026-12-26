"""Bounded storage lifetimes separate from planner lifetime."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from astra.experience_eval import probe
from astra.memory_cases import example
from astra.memory_planner import experience_run
from astra.memory_schema import MAX_DB
from astra.memory_session import MemorySession
from astra.memory_store import ROOT, connect, database, stats
from astra.protocol import AstraError


class TestMemorySession(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def create(self, name="persistent-session"):
        s = MemorySession(self.root, name)
        self.addCleanup(s.close)
        return s

    def learn(self, s):
        return probe(self.root, "E01", "hybrid", 12, learn=True, session=s)

    def test_storage_requires_session_type(self):
        with self.assertRaises(AstraError):
            self.create("general")

    def test_reject_owner_root(self):
        with self.assertRaises(AstraError):
            MemorySession(ROOT, "persistent-session")

    def test_root_mismatch(self):
        with self.assertRaises(AstraError):
            experience_run(*example(), mode="learn", root=self.root/"other",
                           policy="hybrid", session=self.create())

    def test_equivalent_temporary_root_spelling(self):
        alias = self.root/".."/self.root.name
        self.assertNotEqual(alias, self.root)
        self.assertTrue(alias.samefile(self.root))
        with MemorySession(alias, "persistent-session") as s:
            self.assertTrue(probe(alias, "E01", "hybrid", 12, learn=True, session=s)["stored"])
            self.assertTrue(probe(self.root, "E01", "hybrid", 12, session=s)["candidate_reordered"])

    def test_other_existing_directory_refused(self):
        other = self.root/"other"
        other.mkdir()
        with self.create() as s, self.assertRaisesRegex(AstraError, "invalid_session"):
            probe(other, "E01", "hybrid", 12, learn=True, session=s)
        self.assertFalse(database(other).exists())
        self.assertFalse(database(self.root).exists())

    def test_lazy_empty(self):
        with self.create() as s:
            with s.access() as db:
                self.assertIsNone(db)
            self.assertFalse((self.root/"local").exists())
            self.assertEqual(s.opens, 0)

    def test_lazy_control(self):
        with self.create() as s:
            r = probe(self.root, "E07", "hybrid", 12, learn=True, session=s)
            self.assertTrue(r["correct"])
            self.assertEqual((s.opens, s.bytes), (0, 0))

    def test_independent_live_stores(self):
        with self.create("session") as one, self.create("session") as two:
            self.learn(one)
            self.assertFalse(probe(self.root, "E01", "hybrid", 12, session=two)["candidate_reordered"])
            self.assertTrue(probe(self.root, "E01", "hybrid", 12, session=one)["candidate_reordered"])
            self.assertFalse((self.root/"local").exists())

    def test_close_twice(self):
        s = self.create()
        self.learn(s)
        s.close()
        s.close()
        self.assertTrue(s.cleanup_verified)
        self.assertEqual(s.closes, 1)

    def test_stale_handle(self):
        s = self.create("session")
        with s.access(write=True) as db:
            self.assertTrue(db.in_transaction)
        self.assertFalse(db.in_transaction)
        s.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
        with self.assertRaises(AstraError):
            with s.access():
                self.fail()

    def test_reentrant_access_blocked(self):
        s = self.create()
        with s.access(write=True):
            with self.assertRaises(AstraError):
                with s.access():
                    self.fail()
            with self.assertRaises(AstraError):
                s.close()

    def test_read_does_not_write(self):
        s = self.create()
        self.learn(s)
        before = database(self.root).read_bytes()
        with s.access() as db:
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("UPDATE strategies SET state='STALE'")
        self.assertEqual(before, database(self.root).read_bytes())

    def test_open_readonly_then_explicit_upgrade(self):
        with self.create() as s:
            self.learn(s)
        with self.create() as fresh:
            with fresh.access() as db:
                self.assertEqual(db.execute("PRAGMA query_only").fetchone()[0], 1)
            self.assertTrue(self.learn(fresh)["stored"])
            self.assertEqual(fresh.opens, 2)
        self.assertEqual(stats(self.root)["episodes"], 2)

    def test_one_open_independent_transactions(self):
        s = self.create()
        for _ in range(3):
            self.learn(s)
        self.assertEqual(s.opens, 1)
        self.assertEqual(stats(self.root)["episodes"], 3)
        self.assertEqual(stats(self.root)["memory_usage"], 2)

    def test_idle_allows_exclusive_lock(self):
        s = self.create()
        self.learn(s)
        with s.access() as db:
            self.assertTrue(db.in_transaction)
        with closing(sqlite3.connect(database(self.root), timeout=0)) as external:
            external.execute("BEGIN EXCLUSIVE")
            external.rollback()

    def test_external_dispute(self):
        s = self.create()
        self.learn(s)
        with connect(self.root, write=True) as db:
            db.execute("UPDATE strategies SET state='DISPUTED'")
        self.assertFalse(probe(self.root, "E01", "hybrid", 12, session=s)["candidate_reordered"])

    def test_capacity_keeps_prior_data(self):
        s = self.create()
        self.learn(s)
        with patch("astra.memory_store.EPISODES", 1):
            with self.assertRaisesRegex(AstraError, "storage_measurement_failed"):
                self.learn(s)
        self.assertEqual(stats(self.root)["episodes"], 1)
        self.assertTrue(self.learn(s)["stored"])

    def test_read_after_rollback(self):
        s = self.create("session")
        self.learn(s)
        with self.assertRaisesRegex(ValueError, "abort"):
            with s.access(write=True) as db:
                db.execute("UPDATE strategies SET state='STALE'")
                raise ValueError("abort")
        self.assertTrue(probe(self.root, "E01", "hybrid", 12, session=s)["candidate_reordered"])

    def test_external_schema_rejected(self):
        s = self.create()
        self.learn(s)
        with connect(self.root, write=True) as db:
            db.execute("UPDATE metadata SET value='incompatible'")
        with self.assertRaisesRegex(AstraError, "memory_schema"):
            with s.access():
                self.fail()

    def test_ram_page_budget(self):
        s = self.create("session")
        with s.access(write=True) as db:
            pages = db.execute("PRAGMA max_page_count").fetchone()[0]
            size = db.execute("PRAGMA page_size").fetchone()[0]
            self.assertEqual(pages*size, MAX_DB)
            self.assertEqual(db.execute("PRAGMA database_list").fetchone()[2], "")
        self.assertLessEqual(s.bytes, MAX_DB)

    def test_disk_durability(self):
        with self.create() as s:
            with s.access(write=True) as db:
                self.assertEqual(db.execute("PRAGMA synchronous").fetchone()[0], 2)
                self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertEqual(s.bytes, database(self.root).stat().st_size)

    def test_closed_on_error(self):
        s = self.create()
        with self.assertRaises(ValueError):
            with s:
                self.learn(s)
                raise ValueError("stop")
        self.assertTrue(s.cleanup_verified)

    def test_changed_identity_refused(self):
        s = self.create()
        self.learn(s)
        with patch("astra.memory_session._identity", return_value=(-1, -1)):
            with self.assertRaisesRegex(AstraError, "changed_storage"):
                with s.access():
                    self.fail()

    def test_setup_failure_closes_handle(self):
        s = self.create("session")
        with patch("astra.memory_session.configure", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                with s.access(write=True):
                    self.fail()
        self.assertEqual((s.opens, s.closes), (1, 1))
        self.assertTrue(self.learn(s)["stored"])
        self.assertEqual(s.opens, 2)

    def test_first_rollback_binds_identity(self):
        s = self.create()
        with self.assertRaises(ValueError):
            with s.access(write=True):
                raise ValueError()
        with patch("astra.memory_session._identity", return_value=(-1, -2)):
            with self.assertRaisesRegex(AstraError, "changed_storage"):
                with s.access():
                    self.fail()

    def test_existing_handle_rechecked_on_upgrade(self):
        with self.create() as writer:
            self.learn(writer)
        s = self.create()
        with patch("astra.memory_session.verify_db") as verify:
            with s.access():
                pass
            with s.access(write=True):
                pass
            self.assertEqual(verify.call_count, 2)

    def test_process_change_refused(self):
        s = self.create()
        with patch("astra.memory_session.os.getpid", return_value=-1):
            with self.assertRaisesRegex(AstraError, "inactive_session"):
                with s.access():
                    self.fail()
