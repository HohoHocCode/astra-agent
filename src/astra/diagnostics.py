"""Read-only host snapshot and a partial preflight. No GPU queries or launch path."""
from __future__ import annotations

import ctypes
import math
import shutil
import sys
from dataclasses import dataclass, fields

from .protocol import CONTEXT, MODEL, AstraError, Completion

GIB = 1024**3


@dataclass(frozen=True)
class Snapshot:
    available_gib: float | None = None
    c_free_gib: float | None = None
    d_free_gib: float | None = None
    commit_margin_gib: float | None = None
    ac_connected: bool | None = None
    gpu_temp_c: float | None = None
    vram_used_mib: float | None = None
    gpu_busy_percent: float | None = None
    port_free: bool | None = None


def _windows_available() -> float:
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                    ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                    ("remaining", ctypes.c_uint64 * 5)]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    probe = ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx
    probe.argtypes = [ctypes.POINTER(MemoryStatus)]
    probe.restype = ctypes.c_int
    if not probe(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    return status.available / GIB


def snapshot() -> Snapshot:
    if sys.platform != "win32":
        return Snapshot()

    def read(probe):
        try:
            return probe()
        except OSError:
            return None

    return Snapshot(read(_windows_available), read(lambda: shutil.disk_usage("C:/").free / GIB),
                    read(lambda: shutil.disk_usage("D:/").free / GIB))


def dry_run(host: Snapshot) -> dict:
    """Mirror only a subset of admission checks. Unknown is never a pass."""
    rules = {
        "available_gib": lambda n: n >= 5.85,
        "c_free_gib": lambda n: n >= 6.2,
        "d_free_gib": lambda n: n > 15,
        "commit_margin_gib": lambda n: n > 4,
        "gpu_temp_c": lambda n: 0 < n < 74,
        "vram_used_mib": lambda n: 0 <= n <= 160,
        "gpu_busy_percent": lambda n: n == 0,
    }
    checks = {}
    for field in fields(host):
        name = field.name
        value = getattr(host, name)
        if value is None:
            checks[name] = {"status": "unknown"}
            continue
        if name in rules:
            if type(value) not in (int, float) or not math.isfinite(value):
                checks[name] = {"status": "invalid"}
                continue
            passed = rules[name](value)
        else:
            if type(value) is not bool:
                checks[name] = {"status": "invalid"}
                continue
            passed = value
        checks[name] = {"status": "pass" if passed else "blocked", "value": round(value, 3)
                        if type(value) is float else value}
    blocked = [name for name, row in checks.items() if row["status"] in ("blocked", "invalid")]
    unknown = [name for name, row in checks.items() if row["status"] == "unknown"]
    return {
        "mode": "dry-run",
        "live_launch_permitted": False,
        "profile_expected": {"model": MODEL, "context": CONTEXT},
        "checks": checks,
        "blocked": blocked,
        "unknown": unknown,
        "supervisor": {
            "state": "blocked" if blocked else "incomplete",
            "next": "resolve_host_limits" if blocked else "verify_live_prerequisites",
            "not_performed": [
                "verify pinned model, engine and runtime identity",
                "acquire GPU lock and confirm AC power",
                "validate device, two preflights and thermal monitor",
                "start contained process with temporary credential",
                "verify listener ownership, health, 401 and model identity",
                "run inference under continuous monitoring",
                "verify shutdown, job, key, port and GPU release",
            ],
        },
    }


def safe_summary(result: Completion | AstraError) -> dict:
    """Log by allowlist. Do not walk arbitrary response, exception or request objects."""
    if isinstance(result, AstraError):
        event = {"result": "error"}
        if type(result.status) is int and 100 <= result.status <= 599:
            event["http_status"] = result.status
        return event
    return {"result": "ok", "calls": len(result.message.calls),
            "input_tokens": result.usage.prompt, "output_tokens": result.usage.completion,
            "cached_tokens": result.usage.cached, "reasoning_tokens": result.usage.reasoning}
