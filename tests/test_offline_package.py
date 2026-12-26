import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from astra.offline_package import ROOT, committed, portable, standalone, write_bundle
from astra.protocol import AstraError


class PackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="astra-pack-test-")
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.files = portable.read_source(ROOT)
        self.folder, self.ref = write_bundle(self.parent, self.files, "0" * 40)

    def test_canonical_build_ignores_unlisted_paths(self):
        for name in portable.FILES:
            self.assertNotIn(name.split("/")[0], {".git", "sessions", "artifacts", "runtime"})
        self.assertEqual(len(portable.FILES), len({p.casefold() for p in portable.FILES}))
        with self.assertRaisesRegex(portable.RecoveryError, "inventory_mismatch"):
            portable.assemble({**self.files, "sessions/extra": b"no"}, "0" * 40)
        verified, report = portable.verify(self.folder, self.ref)
        self.assertEqual(verified, self.files)
        self.assertTrue(report["reference_checked"])
        self.assertNotIn(str(ROOT), (self.folder / "environment.json").read_text())

    def test_unavailable_git_blocks_publication(self):
        with patch("astra.offline_package.shutil.which", return_value=None):
            with self.assertRaisesRegex(AstraError, "git_unavailable|git_source_required"):
                committed()

    def test_wrong_reference_or_missing_guide_stops_restore(self):
        with self.assertRaisesRegex(portable.RecoveryError, "reference_mismatch"):
            portable.restore(self.folder, "0" * 64)
        (self.folder / "RECOVERY_GUIDE.md").unlink()
        with self.assertRaises(OSError):
            portable.restore(self.folder)
        self.assertEqual(list(self.parent.iterdir()), [self.folder])

    def test_changed_archive_and_handoff_never_overwrite_existing_kit(self):
        path = self.folder / "astra-source.zip"
        path.write_bytes(b"partial")
        with self.assertRaisesRegex(portable.RecoveryError, "invalid_package"):
            write_bundle(self.parent, self.files, "0" * 40)
        self.assertEqual(path.read_bytes(), b"partial")
        with self.assertRaisesRegex(portable.RecoveryError, "invalid_package"):
            portable.restore(self.folder)

    def test_entry_names_never_choose_output_paths(self):
        for key in ("../outside", "/outside", "README.MD", "README.md:extra", "CON"):
            with zipfile.ZipFile(self.folder / "astra-source.zip", "w") as zf:
                zf.writestr(key, b"unexpected")
            with self.assertRaisesRegex(portable.RecoveryError, "inventory_mismatch"):
                portable.restore(self.folder)
        self.assertEqual(list(self.parent.iterdir()), [self.folder])

    def test_incompatible_schemas_are_not_migrated(self):
        path = self.folder / "manifest.json"
        initial = json.loads(path.read_bytes())
        for key in portable.SCHEMAS:
            data = {**initial, "schemas": {**initial["schemas"], key: 999}}
            raw = portable.canonical(data)
            path.write_bytes(raw)
            with self.assertRaisesRegex(portable.RecoveryError, "unsupported_schema"):
                portable.restore(self.folder)
            self.assertEqual(path.read_bytes(), raw)

    def test_fresh_interpreter_no_root_imports(self):
        checked = standalone(self.folder, "check", self.ref)
        self.assertTrue(checked["reference_checked"])
        restored = standalone(self.folder, "restore", self.ref)
        self.assertTrue(restored["local_imports"])
        self.assertEqual(restored["external_requests"], 0)
        self.assertEqual(portable.read_source(self.parent / restored["directory"]), self.files)
        with self.assertRaisesRegex(portable.RecoveryError, "destination_exists"):
            portable.restore(self.folder)

    def test_low_disk_space_refuses_restore(self):
        with patch.object(portable.shutil, "disk_usage") as usage:
            usage.return_value.free = 0
            with self.assertRaisesRegex(portable.RecoveryError, "storage_low"):
                portable.restore(self.folder)
        self.assertEqual(list(self.parent.iterdir()), [self.folder])
