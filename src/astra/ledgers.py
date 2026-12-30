"""Read only completed, reconciled local runs. Never fall back to a partial batch."""
from __future__ import annotations

import re
from pathlib import Path

from .protocol import CONTEXT, MODEL, parse_object, require

RUNS = Path(__file__).resolve().parents[2] / "private" / "runs"
# The generation marker only attests to a reply. Grading takes place after release.
COMPLETION_ONLY = ("public", "revise", "improve", "ask", "cycle")


def read_run(filename: str):
    require(re.fullmatch(r"[a-z]+-[0-9]{16,21}\.jsonl", filename), "run_name")
    path = RUNS / filename
    require(path.resolve() == path and path.is_file() and path.stat().st_size <= 16 << 20,
            "run_path")
    return decode_run(path.read_bytes(), filename.split("-")[0])


def decode_run(data, operation):
    require(data.endswith(b"\n"), "partial_ledger")
    lines = [parse_object(line) for line in data.splitlines()]
    require(len(lines) >= 4 and lines[0].get("operation") == operation
            and lines[0].get("screen", {}).get("candidate") is True, "incomplete_ledger")
    startup = lines[1].get("startup", {})
    require(isinstance(startup, dict) and startup.get("authenticated") is True
            and startup.get("unkeyed_status") == 401 and startup.get("model") == MODEL
            and startup.get("context") == CONTEXT,
            "unverified_startup")
    release = lines[-1].get("release", {})
    require(isinstance(release, dict) and release.get("clean") is True, "release_unverified")
    guard = release.get("guard")
    require(isinstance(guard, dict) and all(type(guard.get(k)) in (float, int) for k in (
        "peak_vram_mib", "peak_temp_c", "min_avail_phys_gib", "min_commit_margin_gib",
        "min_c_free_gib")), "guard_missing")
    require(0 < guard["peak_vram_mib"] < 5180 and 0 < guard["peak_temp_c"] < 82
            and guard["min_avail_phys_gib"] >= 1.6 and guard["min_commit_margin_gib"] > 0
            and guard["min_c_free_gib"] >= 5.5, "guard_limit")
    cases = lines[2:-1]
    require(all(row.keys() == {"case", "result", "rows"} and type(row["case"]) is str
                and isinstance(row["result"], dict) and type(row["result"].get("ok")) is bool
                and isinstance(row["rows"], list) for row in cases), "incomplete_ledger")
    turns = [r for item in cases for r in item["rows"]]
    require(type(release.get("turns")) is int and len(turns) == release["turns"]
            and all(isinstance(r, dict) and r.get("key") == f"turn{i}"
                    for i, r in enumerate(turns, 1)), "release_count")
    require(all(type(r.get("wall_s")) in (int, float) and r["wall_s"] > 0
                and isinstance(r.get("trim"), dict) and r["trim"].get("status") == "ok"
                for r in turns), "turn_unverified")
    require(release.get("cross_checked") is True or
            (release.get("cross_checked") is False and sum(r["wall_s"] for r in turns) < 8),
            "missing_sensor_replay")
    return startup, cases, release
