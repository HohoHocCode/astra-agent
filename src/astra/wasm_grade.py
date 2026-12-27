"""Isolated EvalPlus-derived checks. No host Python execution of dataset or model code."""
from __future__ import annotations

import io
import os
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from .protocol import AstraError, encode, parse_object, require
from .public_inputs import CACHE, PYTHON, RUNTIME, checked
from .public_pilot import IDS, records

WORKER = Path(__file__).resolve().parents[2] / "scripts" / "wasm_worker.py"


def unpack(data: bytes, folder: Path, allow: tuple[str, ...]):
    """Only a private, new directory. Zip members cannot supply links or drive names."""
    folder.mkdir()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(sum(item.file_size for item in archive.infolist()) < 180 << 20, "bundle_size")
        for item in archive.infolist():
            name = item.filename
            if not name.startswith(allow) or item.is_dir():
                continue
            rel = PurePosixPath(name)
            require(not rel.is_absolute() and ".." not in rel.parts and ":" not in name
                    and "\\" not in name and not stat.S_ISLNK(item.external_attr >> 16),
                    "bundle_path")
            path = folder.joinpath(*rel.parts)
            require(path.resolve().is_relative_to(folder), "bundle_path")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(archive.read(item))


def prepared(name, predictions):
    require(name in ("human", "mbpp") and predictions and set(predictions) <= set(IDS[name]),
            "wasm_tasks")
    tasks = records(name, answers=True)
    rows = []
    for key, code in predictions.items():
        item = tasks[key]
        require(type(code) is str and len(code.encode()) <= 65_536, "prediction_size")
        rows.append(dict(key=key, candidate=code, entry=item["entry_point"], atol=item["atol"],
                         reference=(item["prompt"] if name == "human" else "")
                         + item["canonical_solution"], base=item["base_input"],
                         plus=item["plus_input"]))
    return rows


def run_guest(rows, *, controls=False):
    """One sequential CPU worker per batch. It cannot launch or contact the model."""
    require(os.name == "nt" and sys.version_info[:2] == (3, 13), "wasm_host")
    require(CACHE.resolve() == CACHE and CACHE.is_dir(), "cache_path")
    require(controls or 1 <= len(rows) <= 10, "wasm_batch")
    with tempfile.TemporaryDirectory(dir=CACHE, prefix="grade-") as temporary:
        root = Path(temporary)
        unpack(checked(RUNTIME), root / "host", ("wasmtime/",))
        unpack(checked(PYTHON), root / "guest", ("lib/python3.13/", "python.wasm"))
        env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
        env.update(TMP=temporary, TEMP=temporary)
        try:
            proc = subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", str(WORKER)],
                                  input=encode(dict(controls=controls, tasks=rows)), env=env,
                                  cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  timeout=120 + 50 * len(rows), creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired:
            raise AstraError("wasm_timeout") from None
        require(len(proc.stdout) < 65536, "wasm_response")
        data = parse_object(proc.stdout)
        require(proc.returncode == 0 and data.get("ok"), "wasm_" + data.get("error", "worker"))
        return data
