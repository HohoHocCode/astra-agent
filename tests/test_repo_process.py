"""Provider process tests never launch a provider, access the network or use global configs."""
from hashlib import sha256
import io
import socket
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from astra.protocol import AstraError
from astra.repo_install import PRIMARY, manifest, registered_manifest
from astra.repo_process import _bounded, cli, exclusive, installed, internal_pair, offline_guard
from astra.repo_samples import fixture
from astra.repo_workspace import change_drill, open_workspace, _directory


class ProvisionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.wheel = self.root / "repowise-0.66.0-py3-none-any.whl"
        self.wheel.write_bytes(b"test only")

    def test_wrong_primary_rejected(self):
        with self.assertRaisesRegex(AstraError, "wheel_mismatch"):
            manifest(self.root)

    def test_fixed_binary_register(self):
        data = registered_manifest()
        self.assertEqual(len(data.splitlines()), 105)
        self.assertIn(self.wheel.name.encode() + b" --hash=sha256:" + PRIMARY.encode(), data)
        self.assertNotIn(b"://", data)
        with patch("astra.repo_install.REGISTER", self.wheel):
            with self.assertRaisesRegex(AstraError, "wheel_mismatch"):
                registered_manifest()

    def test_interrupted_environment_never_reports_ready(self):
        lock, marker = self.root / "lock", self.root / "ready"
        with patch("astra.repo_process.PYTHON", self.wheel), patch(
                "astra.repo_process.LOCK", lock), patch("astra.repo_process.READY", marker):
            self.assertFalse(installed())
            lock.write_bytes(b"local example")
            self.assertFalse(installed())
            marker.write_bytes(sha256(lock.read_bytes()).hexdigest().encode())
            self.assertTrue(installed())
            lock.write_bytes(b"other")
            self.assertFalse(installed())

    def test_only_hash_locked_wheels(self):
        dependency = self.root / "example_pkg-1.0-cp313-cp313-win_amd64.whl"
        dependency.write_bytes(b"fixture")
        with patch("astra.repo_install.PRIMARY", sha256(b"test only").hexdigest()):
            record = manifest(self.root)
            self.assertIn(sha256(b"fixture").hexdigest().encode(), record)
            dependency.write_bytes(b"changed")
            self.assertNotEqual(manifest(self.root), record)
            (self.root / "unexpected.tar.gz").touch()
            with self.assertRaisesRegex(AstraError, "wheel_inventory"):
                manifest(self.root)

    def test_unknown_pointer_cannot_select_other_directories(self):
        with patch("astra.repo_workspace.ROOT", self.root):
            project = fixture()
            directory = _directory(project, "fast")
            directory.mkdir(parents=True)
            (directory / "current.json").write_text(
                '{"folder":"../repo","head":"' + "0" * 40 + '","version":"0.66.0"}')
            with self.assertRaisesRegex(AstraError, "invalid_cache"):
                open_workspace(project, "fast")

    def test_no_drill_on_public_sources(self):
        with self.assertRaisesRegex(AstraError, "unknown_project"):
            change_drill(SimpleNamespace(name="hooks"), "fast")


class ChildTest(unittest.TestCase):
    def setUp(self):
        self.job = Mock()
        self.job.active.return_value = 0
        self.job.peak_mib.return_value = 15.0
        self.child = Mock()
        self.child.stdin = io.BytesIO()
        self.child.stdout = io.BytesIO(b"output")
        self.child.stderr = io.BytesIO()
        self.child.poll.return_value = self.child.returncode = 0
        self.host = SimpleNamespace(available_gib=5)
        for key, value in (("_spawn", self.child), ("job_for_provider", self.job),
                           ("snapshot", self.host)):
            mock = patch("astra.repo_process." + key, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)

    def test_gated_child(self):
        self.job.assign.side_effect = lambda c: self.assertEqual(c.stdin.getvalue(), b"")
        self.assertEqual(_bounded([], None, {}, 1), (0, b"output", b"", 15.0))
        self.job.assign.assert_called_once_with(self.child)
        self.assertTrue(self.child.stdin.closed and self.child.stdout.closed)
        self.job.close.assert_called_once()

    def test_assignment_failure_releases_lease_and_pipes(self):
        self.job.assign.side_effect = AstraError("job_failed")
        with self.assertRaisesRegex(AstraError, "job_failed"):
            _bounded([], None, {}, 1)
        self.assertTrue(self.child.stdin.closed and self.child.stdout.closed)
        self.job.close.assert_called_once()

    def test_timeout_closes_tree(self):
        self.child.poll.return_value = None
        with self.assertRaisesRegex(AstraError, "provider_timeout"):
            _bounded([], None, {}, -1)
        self.job.close.assert_called_once()

    def test_oversize_stderr_closes_tree(self):
        self.child.stderr = io.BytesIO(b"sample beyond limit")
        with patch("astra.repo_process.OUTPUT_LIMIT", 10):
            with self.assertRaisesRegex(AstraError, "provider_size"):
                _bounded([], None, {}, 1)
        self.job.close.assert_called_once()

    def test_memory_pressure_during_request(self):
        self.child.poll.return_value = None
        self.job.assign.side_effect = lambda c: setattr(self.host, "available_gib", 1.8)
        with self.assertRaisesRegex(AstraError, "memory_pressure"):
            _bounded([], None, {}, 5)
        self.job.close.assert_called_once()

    def test_controller_lease_released_on_error(self):
        with patch("astra.repo_process.admission", return_value=5), patch(
                "astra.repo_process.winjob.acquire_lease", return_value=123), patch(
                "astra.repo_process.winjob.close") as release:
            with self.assertRaisesRegex(AstraError, "interrupted"):
                with exclusive():
                    raise AstraError("interrupted")
            release.assert_called_once_with(123)

    def test_no_model_commands(self):
        with patch("astra.repo_process.PYTHON", Path(__file__).resolve()):
            with self.assertRaisesRegex(AstraError, "unknown_operation"):
                cli(("ask", "question"), None, {})
        self.job.assign.assert_not_called()

    def test_only_cpython_self_pair_can_connect_to_its_own_port(self):
        listener, client = Mock(), Mock()
        listener.getsockname.return_value = ("127.0.0.1", 54123)
        frame = SimpleNamespace(f_code=getattr(socket.socketpair, "__code__", None),
                                f_globals=vars(socket), f_locals={"lsock": listener,
                                                              "csock": client})
        self.assertTrue(internal_pair(frame, "socket.bind", (listener, ("127.0.0.1", 0))))
        self.assertTrue(internal_pair(frame, "socket.connect", (client, ("127.0.0.1", 54123))))
        self.assertFalse(internal_pair(frame, "socket.connect", (client, ("127.0.0.1", 54000))))
        self.assertFalse(internal_pair(frame, "socket.bind", (listener, ("0.0.0.0", 0))))
        self.assertFalse(internal_pair(frame, "socket.bind", (client, ("127.0.0.1", 0))))
        frame.f_globals = {}
        self.assertFalse(internal_pair(frame, "socket.connect", (client, ("127.0.0.1", 54123))))

    def test_unrelated_loopback_and_dns_attempts_stay_blocked(self):
        with patch("astra.repo_process.Path.write_text") as marker:
            for key in ("socket.bind", "socket.connect", "socket.getaddrinfo", "socket.sendto"):
                with self.assertRaises(PermissionError):
                    offline_guard(key, (None, ("127.0.0.1", 123)))
            self.assertEqual(marker.call_count, 4)
