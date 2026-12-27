"""Explicit, single-owner local inference. Importing this module never starts a worker."""
from __future__ import annotations

import os
import queue
import re
import subprocess
import threading
import time
from pathlib import Path

from .live_wire import MAX_FRAME, frame, verify_source
from .protocol import CONTEXT, MODEL, AstraError, Request, parse_object, require
from .responses import from_json

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "private" / "boost.json"
WORKER = ROOT / "scripts" / "boost_worker.py"


def installation() -> tuple[Path, Path]:
    require(os.name == "nt", "windows_required")
    require(SETTINGS.is_file() and SETTINGS.resolve() == SETTINGS
            and SETTINGS.stat().st_size < 4096, "local_install_required")
    conf = parse_object(SETTINGS.read_bytes())
    require(conf.keys() == {"python", "root"}, "local_settings")
    root, python = Path(conf["root"]), Path(conf["python"])
    for path in (root, python):
        require(path.is_absolute() and len(path.drive) == 2 and path.resolve(strict=True) == path,
                "local_path")
    require(python.name == "python.exe" and python.is_file(), "local_python")
    verify_source(root)
    return root, python


def _reader(pipe, pending):
    try:
        while True:
            line = pipe.readline(MAX_FRAME + 1)
            if not line or len(line) > MAX_FRAME or not line.endswith(b"\n"):
                break
            pending.put(parse_object(line))
    except (OSError, ValueError, AstraError):
        pass
    finally:
        pending.put(None)


class LiveBackend:
    """Explicit preflight -> guarded start -> sequential requests -> verified release.

    Each session has its own process, inherited pipes and private Job. No attach, retry
    or externally supplied endpoint. The child rechecks ownership on every request.
    """

    def __init__(self):
        self._proc = self._reader = None
        self._pending = queue.SimpleQueue()
        self._inflight = threading.Lock()
        self._state = "new"
        self.screen = {}
        self.ready = {}
        self.rows = []
        self.release = {}
        self.events = []

    def _read(self, expected, timeout, on_text=None):
        until = time.monotonic() + timeout
        while True:
            try:
                event = self._pending.get(timeout=max(0, until - time.monotonic()))
            except queue.Empty:
                raise AstraError("worker_timeout") from None
            require(event is not None, "worker_closed")
            kind = event.get("type")
            if kind == "error":
                code = event.get("code")
                require(isinstance(code, str) and re.fullmatch("[a-z0-9_]{1,64}", code),
                        "worker_error")
                self.events.append(event)
                raise AstraError(code, event.get("status"))
            if kind == "text" and on_text is not None:
                on_text(event["fragment"])
            elif kind == "stage":
                self.events.append(event)
            else:
                require(kind == expected, "worker_order")
                return event

    def _send(self, op, **kw):
        require(self._proc is not None and self._proc.poll() is None, "worker_closed")
        try:
            self._proc.stdin.write(frame(dict(op=op, **kw)))
            self._proc.stdin.flush()
        except (OSError, ValueError):
            raise AstraError("worker_closed") from None

    def preflight(self) -> None:
        require(self._state == "new", "live_state")
        root, python = installation()
        args = [str(python), "-I", "-B", "-u", "-X", "utf8", str(WORKER)]
        # Only the installed interpreter and the reviewed bridge, no shell.
        keep = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "NUMBER_OF_PROCESSORS",
                "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "PROGRAMFILES",
                "PROGRAMFILES(X86)", "ALLUSERSPROFILE", "COMMONPROGRAMFILES", "OS", "PATHEXT"}
        env = {k: v for k, v in os.environ.items() if k.upper() in keep}
        env.update(PATH=os.pathsep.join(map(str, (Path(os.environ["SystemRoot"]) / "System32",
                                                   python.parent, python.parent / "Library/bin",
                                                   Path(os.environ["SystemRoot"])))))
        self._proc = subprocess.Popen(args, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, env=env,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
        self._reader = threading.Thread(target=_reader, args=(self._proc.stdout, self._pending),
                                        daemon=True)
        self._reader.start()
        try:
            note = self._read("verified", 300)
            require(note["model"] == MODEL and note["context"] == CONTEXT, "install_identity")
            self.screen = note["screen"]
            self._state = "verified"
        except BaseException:
            self.cancel()
            raise

    def wait_for_cpu(self, samples=18):
        require(self._state == "verified" and type(samples) is int and 1 <= samples <= 32,
                "live_state")
        taken = 0
        while self.screen.get("wait_cpu") and taken < samples:
            self._send("resample")
            self.screen = self._read("sample", 30)["screen"]
            taken += 1
        return taken

    def start(self) -> None:
        require(self._state == "verified", "live_state")
        require(self.screen.get("candidate") is True, "host_busy")
        self._send("start")
        self.ready = self._read("ready", 730)
        require(self.ready.get("model") == MODEL and self.ready.get("context") == CONTEXT
                and self.ready.get("unkeyed_status") == 401
                and self.ready.get("authenticated") is True, "live_identity")
        self._state = "ready"

    def health(self) -> dict:
        require(self._state == "ready", "live_state")
        self._send("health")
        event = self._read("healthy", 60)
        require(event["model"] == MODEL, "live_identity")
        return event

    def models(self) -> tuple[str, ...]:
        return (self.health()["model"],)

    def _invoke(self, request, stream, on_text=None):
        require(self._state == "ready", "live_state")
        require(self._inflight.acquire(blocking=False), "busy")
        try:
            self._send("chat", request=request.wire(stream))
            event = self._read("result", 1200, on_text)
            reply = from_json(event["response"])
            self.rows.append(event["metrics"])
            return reply
        finally:
            self._inflight.release()

    def stream(self, request: Request, on_text):
        return self._invoke(request, True, on_text)

    def complete(self, request: Request):
        return self._invoke(request, False)

    def trim(self) -> dict:
        require(self._state == "ready" and self.rows, "live_state")
        return dict(self.rows[-1]["trim"])  # Mandatory in the child after every request.

    def _close(self):
        if self._proc is not None:
            try:
                if not self._proc.stdin.closed:
                    self._proc.stdin.close()
                self._proc.wait(55)
            except subprocess.TimeoutExpired:
                # Only our private bridge. The engine job is kill-on-close.
                self._proc.kill()
                self._proc.wait(10)
                raise AstraError("worker_cleanup_timeout") from None
            finally:
                self._proc.stdout.close()
                self._reader.join(5)
                self._state = "closed"

    def cancel(self) -> None:
        self._close()

    def shutdown(self) -> None:
        if self._state in ("new", "closed"):
            return
        try:
            self._send("stop")
            self.release = self._read("released", 180)
        finally:
            self._close()
        require(self._proc.returncode == 0 and self.release.get("clean") is True,
                "release_unverified")

    def __enter__(self):
        self.preflight()
        try:
            self.start()
            return self
        except BaseException:
            self.cancel()
            raise

    def __exit__(self, exc_type, exc, tb):
        if exc_type and (not isinstance(exc, AstraError)
                         or self._proc.poll() is not None or self.events and
                         self.events[-1]["type"] == "error"):
            self.cancel()
        else:
            self.shutdown()
