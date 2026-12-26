"""One supervised local CPU worker. The caller owns a single-use session."""
from __future__ import annotations

import math
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

from . import winjob
from .client import LocalClient
from .protocol import AstraError, Completion, Request, encode, parse_object, require

PROFILES = frozenset({"protocol", "agent", "coding", "crash", "stall", "interrupted",
                      "cancel", "startup_timeout", "multi", "multi_crash"})


def _ms(start):
    return round((time.monotonic() - start) * 1000, 2)


class ProcessBackend:
    def __init__(self, profile="protocol", *, startup_timeout=5.0, request_timeout=5.0):
        require(profile in PROFILES, "unknown_profile")
        for value in (startup_timeout, request_timeout):
            require(type(value) in (int, float) and math.isfinite(value) and 0 < value <= 10,
                    "invalid_timeout")
        self._profile = profile
        self._startup_timeout = startup_timeout
        self._request_timeout = request_timeout
        self._job = self._lease = self._child = self._client = None
        self.pid = self.port = None
        self.events = ["idle"]
        self.metrics = {"cleanup_verified": False, "forced_stop": False}

    def preflight(self):
        require(self.events == ["idle"], "invalid_lifecycle")
        require(sys.platform == "win32", "windows_required")
        require(sys.version_info >= (3, 13) and Path(sys.executable).is_absolute(), "python_required")

    def _receive(self, deadline):
        pipe = self._child.stdout
        raw = b""
        while time.monotonic() < deadline:
            require(self._child.poll() is None, "worker_exited")
            count = winjob.available(pipe)
            if count:
                require(len(raw) + count <= 128, "startup_record")
                raw += pipe.read(count)
                if raw.endswith(b"\n"):
                    result = parse_object(raw)
                    require(result.keys() == {"pid", "port"} and type(result["pid"]) is int
                            and result["pid"] == self.pid and type(result["port"]) is int
                            and 0 < result["port"] <= 65535, "startup_record")
                    return result["port"]
            time.sleep(0.01)
        raise AstraError("startup_timeout")

    def _check_owner(self):
        require(self._child is not None and self._child.poll() is None, "worker_exited")
        require(winjob.owns_listener(self.port, self.pid), "foreign_listener")
        require(self._child.poll() is None, "worker_exited")

    def start(self):
        self.preflight()
        started = time.monotonic()
        self.events.append("preflight")
        try:
            self._lease = winjob.acquire_lease()
            self._job = winjob.Job()
            self.events.append("starting")
            worker = Path(__file__).resolve().with_name("mock_worker.py")
            env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
            self._child = subprocess.Popen(
                [sys.executable, "-I", "-B", "-S", str(worker)], shell=False,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                # All three handles are explicit. Avoid creating a hidden console host.
                env=env, cwd=worker.parent, creationflags=subprocess.DETACHED_PROCESS, bufsize=0,
            )
            self.pid = self._child.pid
            require(self.pid != os.getpid(), "worker_identity")
            self._job.assign(self._child)
            key = secrets.token_hex(32)
            # No permission to bind a listener until the child is contained.
            packet = encode({"profile": self._profile, "key": key}) + b"\n"
            require(self._child.stdin.write(packet) == len(packet), "startup_pipe_closed")
            self.metrics["spawn_ms"] = _ms(started)
            deadline = started + self._startup_timeout
            self.port = self._receive(deadline)
            self.events.append("verifying")
            self._client = LocalClient(self.port, key, self._request_timeout,
                                       check_owner=self._check_owner)
            self._client.verify()
            require(self._job.active() == 1, "worker_count")
            require(time.monotonic() < deadline, "startup_timeout")
            self.metrics.update(ready_ms=_ms(started), separate_process=True)
            self.events.append("ready")
        except BaseException:
            self.shutdown()
            raise

    def _invoke(self, name, *args):
        require(self.events[-1] in ("ready", "running"), "not_running")
        if self.events[-1] == "ready":
            self.events.append("running")
        try:
            result = getattr(self._client, name)(*args)
            self._check_owner()
            return result
        except BaseException:
            self.events.append("failed")
            raise

    def health(self) -> dict:
        return self._invoke("health")

    def models(self) -> tuple[str, ...]:
        return self._invoke("models")

    def complete(self, request: Request) -> Completion:
        return self._invoke("complete", request)

    def stream(self, request: Request, on_text: Callable[[str], None]) -> Completion:
        return self._invoke("stream", request, on_text)

    def trim(self) -> dict:
        return self._invoke("trim")

    def cancel(self):
        if self._client is not None:
            self._client.cancel()

    def _stop_child(self):
        child = self._child
        if child is None:
            return
        try:
            child.stdin.close()
            try:
                child.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                self.metrics["forced_stop"] = True
                child.terminate()  # The Popen handle only. Never open an observed PID.
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    raise AstraError("worker_still_running") from None
            self.metrics["exit_code"] = child.returncode
        finally:
            child.stdout.close()
            self._child = None

    def _verify_release(self):
        if self._job is None:
            return
        deadline = time.monotonic() + 1
        while True:
            remaining = self._job.active()
            listening = self.port is not None and winjob.owns_listener(self.port, self.pid)
            if remaining == 0 and not listening:
                break
            require(time.monotonic() < deadline, "cleanup_unverified")
            time.sleep(0.02)
        self.metrics.update(remaining_workers=remaining, worker_listener_released=True,
                            worker_job_peak_mib=self._job.peak_mib())

    def shutdown(self):
        if self.events[-1] == "closed":
            return
        require(self.events[-1] != "cleanup_failed", "cleanup_unverified")
        started = time.monotonic()
        self.events.append("stopping")
        try:
            try:
                if self._client:
                    self._client.close()
                    self._client = None
                self._stop_child()
                self._verify_release()
            finally:
                try:
                    if self._job:
                        self._job.close()
                finally:
                    if self._lease:
                        winjob.close(self._lease)
                        self._lease = None
        except BaseException:
            self.events.append("cleanup_failed")
            raise
        self.metrics.update(cleanup_verified=True, shutdown_ms=_ms(started))
        self.events.append("closed")

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, kind, exc, traceback):
        self.shutdown()
        if kind is None:
            require(self.metrics["exit_code"] == 0 and not self.metrics["forced_stop"],
                    "unexpected_worker_exit")
