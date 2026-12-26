"""Versioned local checkpoints for the synthetic analyst only. No live chat persistence."""
import json
import math
import os
import re
import secrets
import stat
import tempfile
import tomllib
from pathlib import Path

from .agent import Checkpoint, Run, Turn, compact, drive
from .fixture import sample_project
from .mock import USAGE, MockBackend
from .protocol import (
    AstraError, Completion, Message, ToolCall, Usage, count, encode, parse_object, require,
)
from .scenario import AnalystHandler, GRANTS, TASK, verify_scenario
from .tools import Registry

FORMAT = "astra.analyst.v1"
MAX_SIZE = 16_384
ID = re.compile("[0-9a-f]{16}")


def _safe(path: Path) -> None:
    require(not path.is_symlink() and not path.is_junction(), "session_link")


def _save(directory: Path, content: dict) -> str:
    directory.mkdir(exist_ok=True)
    _safe(directory)
    session_id = secrets.token_hex(8)
    target = directory / (session_id + ".json")
    require(not target.exists(), "session_collision")
    data = encode(content)
    require(len(data) <= MAX_SIZE, "session_too_large")
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as fp:
        tmp = Path(fp.name)
        try:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
        except BaseException:
            fp.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)
    return session_id


def list_sessions(directory: Path) -> dict:
    _safe(directory)
    ids = []
    if directory.is_dir():
        ids = sorted(p.stem for p in directory.glob("*.json")
                     if ID.fullmatch(p.stem) and not p.is_symlink() and p.is_file())
    return {"mode": "scripted-agent", "checkpoints": ids}


def _read(directory: Path, session_id: str) -> dict:
    require(isinstance(session_id, str) and ID.fullmatch(session_id), "invalid_session_id")
    _safe(directory)
    target = directory / (session_id + ".json")
    _safe(target)
    require(target.is_file(), "session_not_found")
    info = target.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "session_link")
    with target.open("rb") as src:
        raw = src.read(MAX_SIZE + 1)
    require(len(raw) <= MAX_SIZE, "session_too_large")
    data = parse_object(raw)
    require(set(data) == {"format", "workers", "elapsed_seconds", "turns"}
            and data["format"] == FORMAT, "session_format")
    return data


def _record(turn: Turn) -> dict:
    return {"assistant": turn.reply.message.wire(), "results": list(turn.results),
            "original_bytes": turn.original_bytes,
            "prompt": turn.reply.usage.prompt, "completion": turn.reply.usage.completion}


def _restore(data: dict, registry: Registry) -> Checkpoint:
    """Validate persisted evidence against the two expected observations before replay."""
    elapsed = data["elapsed_seconds"]
    require(type(elapsed) in (int, float) and 0 <= elapsed < 300 and math.isfinite(elapsed),
            "invalid_elapsed")
    workers = count(data["workers"])
    require(3 <= workers <= 9, "invalid_worker_count")
    rows = data["turns"]
    require(isinstance(rows, list) and len(rows) == 2, "session_incomplete")
    expected = [
        ("git_status", {}, {"output": " M config/jobs.toml", "exit_code": 0}),
        ("search_text", {"query": "workers ="},
         {"matches": [{"path": "config/jobs.toml", "line": 2, "text": f"workers = {workers}"}]}),
    ]
    turns = []
    for i, (name, args, evidence) in enumerate(expected, 1):
        row = rows[i-1]
        require(isinstance(row, dict), "invalid_turn")
        payload = compact({"ok": True, "data": evidence, "truncated": False})
        original = count(row.get("original_bytes"))
        require(len(payload.encode()) <= original <= 4096, "invalid_turn_size")
        call = ToolCall(f"step_{i}", name, encode(args).decode())
        message = Message("assistant", calls=(call,))
        reply = Completion(message, "tool_calls", Usage.read(USAGE))
        turn = Turn(reply, (payload,), original)
        # Compare typed fields and contents. No tools, prompts or executable code are loaded.
        canonical = json.dumps(_record(turn), sort_keys=True)
        require(json.dumps(row, sort_keys=True) == canonical, "session_mismatch")
        turns.append(turn)
    return Checkpoint(tuple(turns), elapsed, TASK, registry)


def start(directory: Path) -> dict:
    project = sample_project()
    registry = Registry(project, GRANTS)
    with MockBackend(AnalystHandler) as backend:
        saved = drive(backend, registry, TASK, pause_after=2)
    require(isinstance(saved, Checkpoint), "no_checkpoint")
    workers = tomllib.loads(project.files["config/jobs.toml"])["jobs"]["workers"]
    record = {"format": FORMAT, "workers": workers, "elapsed_seconds": saved.elapsed_seconds,
              "turns": [_record(turn) for turn in saved.turns]}
    _restore(record, registry)
    session_id = _save(directory, record)
    return {"mode": "scripted-agent", "session_id": session_id, "completed_steps": 2,
            "next_step": 3, "model_loaded": False}


def resume(directory: Path, session_id: str) -> dict:
    data = _read(directory, session_id)
    project = sample_project(workers=count(data["workers"]))
    registry = Registry(project, GRANTS)
    checkpoint = _restore(data, registry)
    with MockBackend(AnalystHandler) as backend:
        result = drive(backend, registry, TASK, restored=checkpoint)
    require(isinstance(result, Run), "resume_failed")
    return {**verify_scenario(project, result), "session_id": session_id,
            "restored_steps": len(checkpoint.turns), "new_steps": result.steps - 2}
