"""Windows resource bounds for the optional Repowise CLI. Separate from the CPU core job."""
from __future__ import annotations

from contextlib import contextmanager
import ctypes
import hashlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time

from . import winjob
from .diagnostics import snapshot
from .protocol import AstraError, require
from .repo_provider import VERSION
from .repo_sources import ROOT

PYTHON = ROOT / "venv" / "Scripts" / "python.exe"
LOCK = ROOT / "repowise-wheels.txt"
READY = ROOT / "installed.sha256"
MIB = 1 << 20
OUTPUT_LIMIT = 2 * MIB

# A tiny trusted child waits for job assignment before launching any optional program.
_GATE = """import sys
if sys.stdin.buffer.read(1) != b'1': raise SystemExit(125)
import subprocess
raise SystemExit(subprocess.call(sys.argv[1:], stdin=subprocess.DEVNULL, shell=False))
"""

# This audit hook covers Python socket operations in the CLI, not arbitrary native code.
# Also isolate the profile, use no provider, and give the projection no remote.
_CLI = """import sys
sys.path.insert(0, sys.argv[1])
from astra.repo_process import offline_guard
sys.path.pop(0)
sys.addaudithook(offline_guard)
import importlib.metadata
if importlib.metadata.version('repowise') != sys.argv[2]: raise SystemExit(124)
sys.argv = ['repowise', *sys.argv[3:]]
from repowise.cli.main import cli
cli(prog_name='repowise')
"""


def internal_pair(frame, event, arguments):
    """On Windows asyncio wakes itself with CPython's private, transient socket pair."""
    if (event not in ("socket.bind", "socket.connect") or
            frame.f_code is not getattr(socket.socketpair, "__code__", None) or
            frame.f_globals is not vars(socket)):
        return False
    endpoint, address = arguments
    listener = frame.f_locals.get("lsock")
    if not listener or address[0] not in ("127.0.0.1", "::1"):
        return False
    if event == "socket.bind":
        return endpoint is listener and address[1] == 0
    return endpoint is frame.f_locals.get("csock") and address == listener.getsockname()[:2]


def offline_guard(event, arguments):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.bind", "socket.sendto"):
        caller = sys._getframe(1)
        if internal_pair(caller, event, arguments):
            return
        # No addresses, credentials, queries or paths in the marker.
        Path("../blocked-network").write_text(event, encoding="ascii")
        raise PermissionError("offline")


def idle_sample():
    require(sys.platform == "win32", "windows_required")
    buf = (ctypes.c_uint64 * 3)()
    ok = ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(buf, i * 8) for i in range(3)))
    require(ok, "host_unknown")
    return tuple(buf)


def admission():
    """No polling loop. Return control when another session needs the host."""
    host = snapshot()
    require((host.available_gib or 0) >= 3, "memory_busy")
    require((host.d_free_gib or 0) > 3 and (host.c_free_gib or 0) >= 5.5, "storage_low")
    a = idle_sample()
    time.sleep(5)
    idle, kernel, user = (end - start for start, end in zip(a, idle_sample()))
    total = kernel + user
    require(0 <= idle <= total and total > 0, "host_unknown")
    busy = 100 * (1 - idle / total)
    require(busy < 18, "cpu_busy")
    require((snapshot().available_gib or 0) >= 3, "memory_busy")
    return round(busy, 2)


@contextmanager
def lease_only():
    """Serialize local setup, public archive acquisition and provider work."""
    lease = winjob.acquire_lease()
    try:
        yield
    finally:
        winjob.close(lease)


@contextmanager
def exclusive():
    admit = admission()
    with lease_only():
        yield admit


def isolated_env(home):
    """Never copy the calling editor's environment or profile into the provider."""
    git = shutil.which("git")
    require(git, "missing_git")
    windir = Path(os.environ["SystemRoot"])
    root = str(home)
    paths = [str(Path(git).parent), str(windir / "System32"), str(windir)]
    env = {k: root for k in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                             "CODEX_HOME", "CLAUDE_CONFIG_DIR", "XDG_CONFIG_HOME",
                             "XDG_CACHE_HOME", "XDG_DATA_HOME", "TMP", "TEMP")}
    env.update(SystemRoot=str(windir), WINDIR=str(windir), PATH=os.pathsep.join(paths),
               COMSPEC=str(windir / "System32" / "cmd.exe"), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
               GIT_CEILING_DIRECTORIES=str(home.parent), GIT_OPTIONAL_LOCKS="0",
               REPOWISE_WORKSPACE_CEILING=str(home.parent), REPOWISE_SKIP_EDITOR_SETUP="1",
               REPOWISE_NO_SAVE_KEY="1", REPOWISE_NO_COST_TRACKING="1", REPOWISE_NO_HINTS="1",
               REPOWISE_OFFLINE="1", REPOWISE_TELEMETRY_DISABLED="1", DO_NOT_TRACK="1",
               REPOWISE_PARSE_WORKERS="1", REPOWISE_GIT_WORKERS="1", OPENBLAS_NUM_THREADS="1",
               MKL_NUM_THREADS="1", OMP_NUM_THREADS="1", RAYON_NUM_THREADS="1",
               NO_COLOR="1", TERM="dumb", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def job_for_provider():
    # Keep worker and CPU fixture policies intact. Limit this one process tree separately.
    job = winjob.Job()
    limits = winjob._Limits()
    limits.basic.flags = 0x2000 | 0x200  # Kill on close and enforce total committed job memory.
    limits.job_limit = 1024 * MIB
    if not winjob._set(job.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
        job.close()
        raise AstraError("job_limits_unavailable")
    return job


def _read(pipe, target, exceeded):
    try:
        data = pipe.read(OUTPUT_LIMIT + 1)
        if len(data) > OUTPUT_LIMIT:
            exceeded.set()
        target.append(data[:OUTPUT_LIMIT])
    except OSError:
        exceeded.set()


def _spawn(argv, cwd, env):
    return subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", _GATE, *argv],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            shell=False, cwd=cwd, env=env, creationflags=subprocess.CREATE_NO_WINDOW)


def _bounded(argv, cwd, env, seconds):
    """Return captured bytes and the provider's own peak, with no inherited terminal."""
    require((snapshot().available_gib or 0) >= 2, "memory_pressure")
    job = job_for_provider()
    child, threads = None, []
    out, err, overflow = [], [], threading.Event()
    try:
        child = _spawn(argv, cwd, env)
        job.assign(child)
        for pipe, target in ((child.stdout, out), (child.stderr, err)):
            thread = threading.Thread(target=_read, args=(pipe, target, overflow), daemon=True)
            thread.start()
            threads.append(thread)
        child.stdin.write(b"1")
        child.stdin.close()
        deadline = time.monotonic() + seconds
        while child.poll() is None or job.active():
            require(not overflow.is_set(), "provider_size")
            require(time.monotonic() < deadline, "provider_timeout")
            require((snapshot().available_gib or 0) >= 2, "memory_pressure")
            time.sleep(0.05)
        for thread in threads:
            thread.join(2)
        require(not overflow.is_set() and out and err, "provider_size")
        require(job.active() == 0, "provider_cleanup")
        return child.returncode, out[0], err[0], job.peak_mib()
    finally:
        job.close()
        if child is not None:
            if not child.stdin.closed:
                child.stdin.close()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
            for thread in threads:
                thread.join(2)
            child.stdout.close()
            child.stderr.close()


def installed():
    """An interrupted setup may have created a Python environment with no usable CLI."""
    return (all(p.resolve() == p and p.is_file() for p in (PYTHON, READY, LOCK))
            and LOCK.stat().st_size < 131072 and READY.stat().st_size == 64
            and READY.read_bytes() == hashlib.sha256(LOCK.read_bytes()).hexdigest().encode())


def cli(args, cwd, env, seconds=45, *, allow_one=False):
    require(args and args[0] in {"init", "update", "status", "search", "symbol", "context",
                                  "why", "risk", "impacted-tests", "distill", "expand"},
            "unknown_operation")
    require(installed(), "not_installed")
    argv = [str(PYTHON), "-I", "-B", "-X", "utf8", "-c", _CLI,
            str(Path(__file__).resolve().parents[1]), VERSION, *args]
    code, raw, errors, peak = _bounded(argv, cwd, env, seconds)
    require(not (cwd.parent / "blocked-network").exists(), "provider_network")
    require(code != 124, "provider_version")
    require(code != 2, "provider_degraded")
    require(code == 0 or (allow_one and code == 1), "provider_exit")
    return code, raw, peak
