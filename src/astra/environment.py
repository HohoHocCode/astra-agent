"""Readiness for local CPU workflows. No installers or live inference probes."""
import ast
import importlib.util
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from .diagnostics import snapshot
from .fixture import sample_project
from .process_backend import ProcessBackend
from .protocol import AstraError

ROOT = Path(__file__).resolve().parents[2]


def assess(checks):
    core = ("windows", "python", "stdlib", "source", "temporary", "loopback", "process")
    if any(checks.get(k) is False for k in core):
        return "BLOCKED"
    if any(checks.get(k) is None for k in core):
        return "UNKNOWN"
    if (checks.get("git") is not True or checks.get("storage") is not True
            or checks.get("sqlite_memory") is False):
        return "DEGRADED"
    return "READY"


def inspect():
    host = snapshot()
    checks = {"windows": sys.platform == "win32", "python": sys.version_info >= (3, 13),
              "stdlib": all(importlib.util.find_spec(m) for m in
                            ("ctypes", "hashlib", "http.client", "zipfile", "tomllib", "unittest")),
              "source": False, "temporary": False, "process": None,
              "loopback": None, "storage": None, "git": False}
    versions = {"python": platform.python_version(), "architecture": platform.machine(),
                "git": None}
    try:
        import sqlite3
        checks["sqlite_memory"] = hasattr(sqlite3.Connection, "backup")
        versions["sqlite"] = sqlite3.sqlite_version
    except ImportError:
        checks["sqlite_memory"] = False
    try:
        from .offline_package import portable
        from .sessions import FORMAT
        try:
            files = portable.read_source(ROOT)
            for name, data in files.items():
                if name.endswith(".py"):
                    ast.parse(data, filename=name)
            checks["source"] = bool(files) and portable.SCHEMAS["checkpoint"] == FORMAT
        except portable.RecoveryError:
            checks["source"] = False
    except (OSError, ImportError, ValueError, SyntaxError):
        checks["source"] = False
    try:
        checks["storage"] = shutil.disk_usage(ROOT).free >= 30 * 1024 * 1024
        with tempfile.TemporaryDirectory(prefix="astra-check-") as temp:
            probe = Path(temp) / "probe"
            probe.write_bytes(b"ok")
            checks["temporary"] = probe.read_bytes() == b"ok"
    except OSError:
        checks["temporary"] = False
    if git := shutil.which("git"):
        try:
            version = subprocess.run([git, "--version"], capture_output=True, timeout=5,
                                     shell=False, check=True).stdout.decode().strip()
            if version.startswith("git version ") and len(version) < 72:
                versions["git"] = version[12:]
            checks["git"] = bool(sample_project().files)
        except (OSError, AstraError, subprocess.SubprocessError, UnicodeError):
            pass
    try:
        with ProcessBackend() as worker:
            checks["loopback"] = bool(worker.health())
        checks["process"] = worker.metrics["cleanup_verified"]
    except (OSError, AstraError):
        checks["process"] = False
    return {"mode": "offline-doctor", "status": assess(checks), "checks": checks,
            "versions": versions, "available_gib": round(host.available_gib, 3)
            if host.available_gib is not None else None,
            "git_workflow": "READY" if checks["git"] else "BLOCKED",
            "live_launch_permitted": False, "model_loaded": False, "inference": "UNKNOWN"}
