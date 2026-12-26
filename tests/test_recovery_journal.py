import tempfile
import unittest
from pathlib import Path

from astra import checkout_suite as suite
from astra.protocol import AstraError
from astra.recovery_drill import child
from astra.recovery_journal import DurableCheckout, Journal, recover, status


class JournalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="astra-journal-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def interrupt(self, mode="two"):
        self.assertEqual(child(self.base, mode)["exit"], 61)
        row, = status(self.base)["transactions"]
        return Journal(self.base, row["transaction"]).load()

    def test_inspection_does_not_create_anything(self):
        self.assertEqual(status(self.base), {"status": "CLEAN", "transactions": []})
        self.assertEqual(list(self.base.iterdir()), [])

    def test_new_session_is_exclusive_and_teardown_releases_lease(self):
        with DurableCheckout("quantity", base=self.base) as manager:
            with self.assertRaisesRegex(AstraError, "runtime_busy"):
                status(self.base)
            with self.assertRaisesRegex(AstraError, "runtime_busy"):
                recover(self.base, manager.store.name)
        self.assertTrue(manager.cleaned_up)
        self.assertEqual(status(self.base)["status"], "CLEAN")

    def test_write_ahead_intent_without_install_needs_zero_writes(self):
        journal = self.interrupt("intent")
        self.assertEqual(journal.inspect(), {})
        self.assertEqual(child(self.base, "restore")["writes"], 0)
        self.assertEqual(journal.load().phase, "RESTORED")

    def test_partial_recovery_rechecks_disk_and_does_not_replay(self):
        journal = self.interrupt("three")
        self.assertEqual(set(journal.inspect()), set(suite.TRIPLE))
        self.assertEqual(child(self.base, "interrupt_restore")["exit"], 62)
        self.assertEqual(set(journal.load().inspect()), set(suite.PAIR))
        restored = child(self.base, "restore")
        self.assertEqual(restored["restored"], list(reversed(suite.PAIR)))
        record = journal.file.read_bytes()
        self.assertEqual(child(self.base, "restore")["writes"], 0)
        self.assertEqual(journal.file.read_bytes(), record)
        self.assertEqual(journal.load().inspect(), {})

    def test_foreign_change_blocks_the_entire_repair(self):
        journal = self.interrupt()
        checkout = journal.path / "checkout"
        (checkout / suite.PRICE).write_bytes(b"foreign")
        before = journal.file.read_bytes()
        with self.assertRaisesRegex(AstraError, "recovery_blocked"):
            recover(self.base, journal.name)
        self.assertEqual((checkout / suite.PRICE).read_bytes(), b"foreign")
        self.assertEqual((checkout / suite.INVOICE).read_bytes(), suite.NEW_INVOICE.encode())
        self.assertEqual(journal.file.read_bytes(), before)
        self.assertEqual(status(self.base)["status"], "RECOVERY_BLOCKED")

    def test_invalid_snapshot_and_missing_snapshot_preserve_journal(self):
        journal = self.interrupt("one")
        snapshot = journal.path / "snapshot/pricing.py"
        before = journal.file.read_bytes()
        snapshot.write_bytes(b"not a valid snapshot")
        for _ in range(2):
            with self.assertRaisesRegex(AstraError, "recovery_blocked"):
                recover(self.base, journal.name)
            self.assertEqual(journal.file.read_bytes(), before)
            snapshot.unlink(missing_ok=True)

    def test_changed_record_is_not_applied(self):
        journal = self.interrupt()
        for data in (b"{}", journal.raw.replace(b"APPLYING", b"PREPARED"),
                     journal.raw.replace(b'"version": 1', b'"version": 8')):
            self.assertNotEqual(data, journal.raw)
            journal.file.write_bytes(data)
            with self.assertRaisesRegex(AstraError, "recovery_blocked"):
                recover(self.base, journal.name)
            self.assertEqual(journal.file.read_bytes(), data)

    def test_transaction_ids_are_scoped(self):
        for bad in ("../elsewhere", "incomplete", "transaction-000"):
            with self.assertRaisesRegex(AstraError, "recovery_blocked"):
                recover(self.base, bad)
