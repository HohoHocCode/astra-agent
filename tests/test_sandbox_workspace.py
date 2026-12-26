import json
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from astra.protocol import AstraError
from astra.sandbox_workspace import Sandbox


SOURCE = {"src/astra/task.py": b"answer = 42\n"}
EXTRA = {"option.json": b'{"enabled":false}'}
ORACLE = {"check.py": b"assert answer == 42\n"}


def workspace():
    return Sandbox(SOURCE, EXTRA, ORACLE)


class SandboxWorkspaceTests(unittest.TestCase):
    def test_layout_has_disjoint_copies_and_separate_evaluation(self):
        with workspace() as box:
            self.assertEqual({p.name for p in box.root.iterdir()},
                             {"baseline", "candidate", "evaluation", "state", "results"})
            self.assertEqual(list(box.state.iterdir()) + list(box.results.iterdir()), [])
            self.assertEqual((box.evaluation / "check.py").read_bytes(), ORACLE["check.py"])
            original = box.baseline / "src/astra/task.py"
            copy = box.candidate / "src/astra/task.py"
            self.assertEqual(original.read_bytes(), copy.read_bytes())
            self.assertFalse(original.samefile(copy))
            self.assertFalse((box.baseline / "option.json").exists())
            self.assertFalse((box.candidate / "check.py").exists())
            self.assertTrue(box.verify())
        self.assertTrue(box.rollback_verified and box.cleanup_verified)
        self.assertFalse(box.root.exists())

    def test_constructor_snapshots_inputs(self):
        source, extra, evaluation = SOURCE.copy(), EXTRA.copy(), ORACLE.copy()
        box = Sandbox(source, extra, evaluation)
        source.clear()
        extra.clear()
        evaluation.clear()
        with box:
            self.assertEqual(box.record()["remaining_files"], 4)
            self.assertTrue(box.verify())

    def test_invalid_names_are_rejected_before_creation(self):
        for name in ("", ".", "../escape.py", "/absolute.py", "d:/file.py", r"..\foo.py",
                     "src/other/foo.py", "src/astra/../foo.py", "src//astra/foo.py",
                     "file.py:stream", "nul.py", "src/astra/COM1.py", "x.json ",
                     "binary.exe", "run.py\0", "src/astra/nested/extra.py"):
            with self.subTest(name=name), self.assertRaisesRegex(AstraError, "^sandbox_input$"):
                Sandbox(SOURCE, {name: b"x"}, ORACLE)

    def test_only_byte_payloads_and_string_names(self):
        for invalid in ([], {1: b"x"}, {"x.py": "text"}, {"x.py": bytearray(b"x")}):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(AstraError, "sandbox_input"):
                Sandbox(SOURCE, EXTRA, invalid)

    def test_candidate_cannot_replace_a_source(self):
        for name in ("src/astra/task.py", "src/astra/TASK.py"):
            with self.subTest(name=name), self.assertRaisesRegex(AstraError, "sandbox_collision"):
                Sandbox(SOURCE, {name: b"replacement"}, ORACLE)

    def test_reject_case_aliases_in_one_inventory(self):
        with self.assertRaisesRegex(AstraError, "sandbox_collision"):
            Sandbox(SOURCE, EXTRA, {"Check.py": b"1", "check.py": b"2"})

    def test_rollback_only_removes_additions_including_new_directories(self):
        with Sandbox({"base.py": b"0"}, SOURCE, ORACLE) as box:
            self.assertTrue((box.candidate / "src/astra/task.py").exists())
            self.assertTrue(box.rollback())
            self.assertTrue(box.rollback())
            self.assertEqual([p.name for p in box.candidate.iterdir()], ["base.py"])
            self.assertEqual((box.candidate / "base.py").read_bytes(), b"0")
            self.assertTrue((box.evaluation / "check.py").exists())
            self.assertTrue(box.verify())
        self.assertTrue(box.rollback() and box.cleanup())

    def test_rollback_preserves_shared_source_directories(self):
        with Sandbox(SOURCE, {"src/astra/variant.py": b"v"}, ORACLE) as box:
            box.rollback()
            self.assertTrue((box.candidate / "src/astra/task.py").is_file())
            self.assertFalse((box.candidate / "src/astra/variant.py").exists())

    def test_body_error_propagates_after_cleanup(self):
        box = workspace()
        with self.assertRaisesRegex(RuntimeError, "fixture"):
            with box:
                raise RuntimeError("fixture")
        self.assertTrue(box.rollback_verified and box.cleanup_verified)
        self.assertFalse(box.root.exists())

    def test_one_shot_context(self):
        with workspace() as box:
            with self.assertRaisesRegex(AstraError, "sandbox_inactive"):
                box.__enter__()
        for action in (box.verify, box.__enter__):
            with self.assertRaisesRegex(AstraError, "sandbox_inactive"):
                action()

    def test_same_size_source_or_evaluation_drift_is_detected(self):
        with workspace() as box:
            for path in (box.baseline / "src/astra/task.py", box.candidate / "src/astra/task.py",
                         box.evaluation / "check.py"):
                original = path.read_bytes()
                try:
                    path.write_bytes(b"_" * len(original))
                    with self.assertRaisesRegex(AstraError, "sandbox_fingerprint"):
                        box.verify()
                finally:
                    path.write_bytes(original)
            self.assertTrue(box.verify())

    def test_changed_addition_blocks_removal_until_restored(self):
        with workspace() as box:
            path = box.candidate / "option.json"
            try:
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(AstraError, "sandbox_fingerprint"):
                    box.rollback()
                self.assertFalse(box.rollback_verified)
                self.assertEqual(path.read_bytes(), b"changed")
            finally:
                path.write_bytes(EXTRA["option.json"])
            self.assertTrue(box.rollback())

    def test_unknown_file_stops_exit_before_any_deletion(self):
        box = workspace()
        with self.assertRaisesRegex(AstraError, "sandbox_inventory"):
            with box:
                unknown = box.state / "foreign"
                unknown.write_bytes(b"untouched")
        self.assertFalse(box.cleanup_verified)
        self.assertEqual(unknown.read_bytes(), b"untouched")
        self.assertTrue((box.candidate / "option.json").is_file())
        unknown.unlink()
        self.assertTrue(box.resume())
        self.assertFalse(box.root.exists())

    def test_missing_file_is_not_silently_accepted(self):
        with workspace() as box:
            path = box.candidate / "option.json"
            hidden = box.results / "saved"
            path.rename(hidden)
            try:
                with self.assertRaisesRegex(AstraError, "sandbox_inventory"):
                    box.verify()
            finally:
                hidden.rename(path)

    def test_same_content_replacement_changes_ownership(self):
        with workspace() as box:
            path = box.baseline / "src/astra/task.py"
            copy = box.candidate / "src/astra/task.py"
            hidden = box.results / "saved"
            path.rename(hidden)
            copy.rename(path)
            hidden.rename(copy)
            try:
                with self.assertRaisesRegex(AstraError, "sandbox_owner"):
                    box.verify()
            finally:
                path.rename(hidden)
                copy.rename(path)
                hidden.rename(copy)

    def test_hard_link_outside_workspace_is_refused(self):
        with workspace() as box, tempfile.TemporaryDirectory(prefix="astra-link-") as other:
            path = box.candidate / "src/astra/task.py"
            link = Path(other) / "linked.py"
            os.link(path, link)
            try:
                with self.assertRaisesRegex(AstraError, "sandbox_owner"):
                    box.verify()
                self.assertEqual(link.read_bytes(), SOURCE["src/astra/task.py"])
            finally:
                link.unlink()

    def test_reparse_attribute_on_ancestor_blocks_cleanup(self):
        original = Path.lstat
        with workspace() as box:
            def marked(path):
                if path == box.root.parent:
                    return SimpleNamespace(st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return original(path)

            with patch.object(Path, "lstat", marked):
                with self.assertRaisesRegex(AstraError, "sandbox_owner"):
                    box.cleanup()
            self.assertTrue((box.candidate / "option.json").exists())

    def test_other_process_cannot_remove_an_owned_workspace(self):
        with workspace() as box:
            with patch("astra.sandbox_workspace.os.getpid", return_value=-1):
                with self.assertRaisesRegex(AstraError, "sandbox_owner"):
                    box.cleanup()
            self.assertTrue(box.root.is_dir())

    def test_interrupted_rollback_resumes_in_session(self):
        with workspace() as box:
            with patch.object(Path, "unlink", side_effect=PermissionError("private error")):
                with self.assertRaisesRegex(AstraError, "^sandbox_rollback$"):
                    box.rollback()
            self.assertFalse(box.rollback_verified)
            self.assertTrue(box.resume())
        self.assertTrue(box.cleanup_verified)

    def test_resume_after_successful_unlink_before_bookkeeping(self):
        original = Path.unlink

        def interrupted(path):
            original(path)
            raise PermissionError()

        with workspace() as box:
            box.rollback()
            with patch.object(Path, "unlink", interrupted):
                with self.assertRaisesRegex(AstraError, "sandbox_cleanup"):
                    box.cleanup()
            self.assertFalse(box.cleanup_verified)
            self.assertTrue(box.resume() and box.resume())
        self.assertFalse(box.root.exists())

    def test_failed_setup_removes_only_known_partial_tree(self):
        box = workspace()
        original = Path.mkdir

        def fail(path, *args, **kwargs):
            if path.name == "results":
                raise PermissionError()
            return original(path, *args, **kwargs)

        with patch.object(Path, "mkdir", fail):
            with self.assertRaisesRegex(AstraError, "^sandbox_create$"):
                box.__enter__()
        self.assertTrue(box.cleanup_verified)
        self.assertFalse(box.root.exists())

    def test_record_is_sanitized_and_has_final_counts(self):
        with workspace() as box:
            record = json.dumps(box.record())
            self.assertNotIn(box.root.name, record)
            self.assertNotIn("task.py", record)
            self.assertNotIn("answer", record)
            self.assertEqual(box.record()["status"], "active")
        self.assertEqual(box.record(), {"status": "clean", "remaining_files": 0,
                                        "remaining_directories": 0, "cleanup_verified": True,
                                        "rollback_verified": True})
