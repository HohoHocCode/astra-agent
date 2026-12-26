"""Signal-driven lifecycle simulation. No host probes, process handles or live permissions."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .diagnostics import Snapshot, dry_run
from .protocol import MODEL, AstraError, require

IDLE = Snapshot(available_gib=8, c_free_gib=12, d_free_gib=24, commit_margin_gib=6,
                ac_connected=True, gpu_temp_c=48, vram_used_mib=100, gpu_busy_percent=0,
                port_free=True)
ACTIVE = replace(IDLE, available_gib=3, gpu_temp_c=71, vram_used_mib=4600,
                 gpu_busy_percent=90, port_free=False)
POLL_LIMIT = 3


@dataclass(frozen=True)
class Signals:
    pins_ok: bool = True
    lock_available: bool = True
    first: Snapshot = IDLE
    second: Snapshot = IDLE
    ready_on_poll: int | None = 2
    listener_owned: bool = True
    health_ok: bool = True
    unauthenticated_status: int = 401
    model: str = MODEL
    samples: tuple[Snapshot, ...] = (ACTIVE, ACTIVE)
    still_owned: bool = True
    release_failures: tuple[str, ...] = ()


def _monitor(sample: Snapshot) -> None:
    require(sample.ac_connected is True, "power_lost")
    for value in (sample.available_gib, sample.c_free_gib, sample.vram_used_mib,
                  sample.gpu_temp_c):
        require(type(value) in (int, float) and math.isfinite(value) and value >= 0,
                "telemetry_unavailable")
    require(sample.gpu_temp_c > 0, "telemetry_unavailable")
    require(sample.available_gib >= 1.60, "low_ram")
    require(sample.c_free_gib >= 5.5, "low_disk")
    require(sample.vram_used_mib < 5180, "vram_limit")
    require(sample.gpu_temp_c < 82, "thermal_limit")


def simulate(signals: Signals) -> dict:
    """Acquire simulated resources in order and unwind only what this run owns."""
    events, held, released, remaining = [], [], [], []
    reason = "completed"
    try:
        events.append("identity")
        require(signals.pins_ok is True, "identity_mismatch")
        require(signals.lock_available is True, "lock_busy")
        held.append("lock")
        events.append("locked")
        for host in (signals.first, signals.second):
            events.append("preflight")
            admission = dry_run(host)
            require(not admission["unknown"], "preflight_incomplete")
            require(not admission["blocked"], "preflight_blocked")
        held.extend(("key", "gpu", "job"))
        events.append("starting")
        for attempt in range(1, POLL_LIMIT + 1):
            events.append("poll")
            if type(signals.ready_on_poll) is int and attempt == signals.ready_on_poll:
                break
        else:
            raise AstraError("startup_timeout")
        events.append("verify_listener")
        require(signals.listener_owned is True, "foreign_listener")
        held.append("listener")
        require(signals.health_ok is True, "health_failed")
        require(type(signals.unauthenticated_status) is int and signals.unauthenticated_status == 401,
                "auth_failed")
        require(signals.model == MODEL, "model_mismatch")
        events.append("ready")
        require(signals.samples, "telemetry_unavailable")
        for sample in signals.samples:
            events.append("monitor")
            require(signals.still_owned is True, "ownership_lost")
            _monitor(sample)
            events.append("running")
    except AstraError as error:
        reason = error.code
    finally:
        if held:
            events.append("stopping")
        for resource in reversed(held):
            unverified = resource == "listener" and reason == "ownership_lost"
            if unverified or resource in signals.release_failures or (resource == "lock" and remaining):
                remaining.append(resource)
            else:
                released.append(resource)
        events.append("cleanup_failed" if remaining else "closed")
    return {"mode": "supervisor-simulation", "model_loaded": False, "live_launch_permitted": False,
            "reason": reason, "events": events, "released": released, "remaining": remaining,
            "cleanup_verified": not remaining}


TASKS = {
    "S12": Signals(),
    "S13": Signals(second=replace(IDLE, available_gib=4)),
    "S14": Signals(listener_owned=False),
    "S15": Signals(samples=(ACTIVE, replace(ACTIVE, gpu_temp_c=82))),
}

_BOOT = ["identity", "locked", "preflight", "preflight"]
_CONNECT = _BOOT + ["starting", "poll", "poll", "verify_listener"]
_RUNNING = _CONNECT + ["ready", "monitor", "running", "monitor"]
_RELEASE = ["listener", "job", "gpu", "key", "lock"]
EXPECTED = {
    "S12": ("completed", _RUNNING + ["running"], _RELEASE),
    "S13": ("preflight_blocked", _BOOT, ["lock"]),
    "S14": ("foreign_listener", _CONNECT, ["job", "gpu", "key", "lock"]),
    "S15": ("thermal_limit", _RUNNING, _RELEASE),
}


def run_supervisor(key: str = "S12") -> dict:
    require(key in TASKS, "unknown_task")
    result = simulate(TASKS[key])
    reason, events, released = EXPECTED[key]
    require(result["reason"] == reason and result["events"] == events + ["stopping", "closed"],
            "lifecycle_mismatch")
    require(result["cleanup_verified"] and not result["remaining"]
            and result["released"] == released, "cleanup_mismatch")
    require(result["live_launch_permitted"] is False and result["model_loaded"] is False,
            "simulation_boundary")
    return {**result, "id": key, "verified": True}
