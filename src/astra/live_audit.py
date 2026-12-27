"""Corroborate released ledgers against existing engine telemetry. Never start a worker."""
from __future__ import annotations

from collections import Counter
import re

from .ledgers import RUNS, read_run
from .live_metrics import dist, metrics
from .protocol import parse_object, require

# Fixed labels keep arbitrary exception text and data out of reports.
OPERATIONS = ("protocol", "public", "revise", "cycle", "ask", "review", "repair", "readonly",
              "study", "length", "schema")
ABORTS = ("yield_cpu", "yield_wsl", "yield_gpu", "guard_preflight_one", "guard_preflight_two",
          "guard_startup", "guard_teardown", "incomplete_tool_calls", "guard_turn",
          "worker_timeout", "worker_closed", "guard_cooldown", "missing_monitor")


def matching(directory, stamp, turns, guard):
    """Timestamp narrows the search. The released request records and guard must match."""
    require(directory.resolve() == directory and directory.is_dir(), "audit_directory")
    found = []
    for p in directory.iterdir():
        if not re.fullmatch(r"session_[0-9]{16,21}", p.name):
            continue
        if not 0 <= int(p.name[8:]) - stamp < 30_000_000_000:
            continue
        report = p / "complete.json"
        require(report.resolve() == report, "audit_path")
        if not report.is_file():
            continue
        require(report.stat().st_size <= 16 << 20, "audit_size")
        doc = parse_object(report.read_bytes())
        if (doc.get("run") == "astra" and doc.get("turns") == turns
                and all(doc.get("guard", {}).get(k) == v for k, v in guard.items())
                and doc.get("auth_rejected") == 401
                and type(doc.get("job")) is int and doc["job"] == 0):
            found.append(p)
    require(len(found) == 1, "audit_match")
    return found[0]


def utilization(folder, keys):
    """Use only trial phases in the native log. Skip loaded, trim, cooldown and teardown."""
    path = folder / "sensor.jsonl"
    require(path.resolve() == path and path.is_file() and path.stat().st_size <= 64 << 20,
            "audit_sensor")
    phases = {"trial:" + key for key in keys}
    values = []
    observed = set()
    with path.open("rb") as log:
        for line in log:
            row = parse_object(line)
            phase = row.get("phase")
            if not str(phase).startswith("trial:") or "gpu" not in row:
                continue
            require(phase in phases and row.get("active") is True, "audit_phase")
            value = row["gpu"].get("util_gpu_pct")
            require(type(value) in (float, int) and 0 <= value <= 100, "audit_utilization")
            values.append(value)
            observed.add(phase)
    return values, len(phases - observed)


def audit(directory):
    """All completed local research runs, no cherry-picking or correctness inference."""
    exclusions, operations = Counter(), Counter()
    starts, summaries, guards, samples = [], [], [], []
    folders = set()
    uncovered = cross = 0
    for p in sorted(RUNS.glob("*.jsonl")):
        name = p.name
        op = name.partition("-")[0]
        require(op in OPERATIONS and re.fullmatch(r"[a-z]+-[0-9]{16,21}\.jsonl", name)
                and p.resolve() == p and 0 < p.stat().st_size <= 16 << 20, "audit_name")
        last = parse_object(p.read_bytes().splitlines()[-1])
        if last.get("aborted") is True:
            require("release" not in last, "audit_ambiguous")
            reason = last.get("error")
            exclusions[reason if reason in ABORTS else "other"] += 1
            continue
        start, cases, release = read_run(name)
        turns = [r for case in cases for r in case["rows"]]
        stamp = int(p.stem.split("-")[-1])
        folder = matching(directory, stamp, turns, release["guard"])
        require(folder not in folders, "audit_duplicate")
        folders.add(folder)
        values, missed = utilization(folder, [r["key"] for r in turns])
        samples.extend(values)
        uncovered += missed
        operations[op] += 1
        starts.append(start["startup_including_checks_s"])
        guards.append(release["guard"])
        summaries.extend(dict(rows=c["rows"], result=dict(ok=c["result"]["ok"])) for c in cases)
        cross += int(release["cross_checked"])
    require(folders and samples, "audit_empty")
    combined = metrics(summaries)
    fields = ("requests", "prompt", "generated", "calls", "cached", "cached_fraction", "prompt_tps",
              "decode_tps", "acceptance", "client_first_s", "engine_ttft_s", "http_s", "total_s")
    limits = {k: (min if k.startswith("min_") else max)(g[k] for g in guards)
              for k in ("peak_temp_c", "peak_vram_mib", "min_avail_phys_gib", "min_commit_margin_gib",
                        "min_c_free_gib", "max_gap_s")}
    return dict(verified_sessions=len(folders), operations=dict(operations), excluded=dict(exclusions),
                sensor_replays=cross, startup_s=dist(starts), guard=limits,
                trial_gpu_pct=dict(**dist(samples), peak=max(samples), mean=sum(samples)/len(samples),
                                   unsampled_turns=uncovered),
                timing={k: combined[k] for k in fields})
