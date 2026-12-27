"""Explicitly provision only checksum-pinned public inputs into the ignored local cache."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from .protocol import require

CACHE = Path(__file__).resolve().parents[2] / "private" / "bench"
BFCL = "bfcl_eval-2025.12.17-py3-none-any.whl"
EVAL = "evalplus-0.3.1-py3-none-any.whl"
HUMAN = "HumanEvalPlus.jsonl.gz"
MBPP = "MbppPlus.jsonl.gz"
RUNTIME = "wasmtime-51.0.0-py3-none-win_amd64.whl"
PYTHON = "python-3.13.17-wasi_sdk-24.zip"
_RELEASE = "https://github.com/{}/releases/download/{}/{}"
PINS = {
    BFCL: ("bfcl-eval/2025.12.17", "8555bc9407a56682ceb7d969e87eb724"
           "f6b679deb0ef05114d9c6e786406b103"),
    EVAL: ("evalplus/0.3.1", "cd601debb67419113d10ac5c3317689d"
           "847f27de5d8cf3837975f3cab571b75d"),
    HUMAN: (_RELEASE.format("evalplus/humanevalplus_release", "v0.1.10", HUMAN),
            "272720b90ac375502c8ed23cd791c2a9" "3dfb22a911641a494da74a426c09f101"),
    MBPP: (_RELEASE.format("evalplus/mbppplus_release", "v0.2.0", MBPP),
           "af43697e8791c4c149bdfd6b489d8b54" "12507551ac20e28a439f650b8225db63"),
    RUNTIME: ("wasmtime/51.0.0", "ee0f1c5da515e1b8caaeb755102421a6"
              "10704777830771d06290fb1e37a9cc49"),
    PYTHON: (_RELEASE.format("brettcannon/cpython-wasi-build", "v3.13.17", PYTHON),
             "ceec2512d4bf2d2377a4791603e98793" "29c9b6aa0e7514a19ef827cdefe3b274"),
}
MAX_FILE = 32 << 20


def checked(name: str) -> bytes:
    require(name in PINS, "unregistered_asset")
    path = CACHE / name
    require(path.resolve() == path and path.is_file() and path.stat().st_size <= MAX_FILE,
            "missing_asset")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == PINS[name][1], "asset_mismatch")
    return data


def acquire(name: str) -> None:
    """The only network path. Not called during inference, grading or offline restore."""
    import urllib.request

    address, digest = PINS[name]
    require(CACHE.resolve() == CACHE, "cache_path")
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / name
    if path.exists():
        checked(name)
        return

    def read(url, cap):
        with urllib.request.urlopen(url, timeout=50) as res:
            require(res.status == 200 and urlsplit(res.url).scheme == "https", "asset_transport")
            body = res.read(cap + 1)
            require(len(body) <= cap, "asset_size")
            return body

    if name.endswith(".whl"):
        doc = json.loads(read("https://pypi.org/pypi/" + address + "/json", 2 << 20))
        matches = [row["url"] for row in doc["urls"] if row["filename"] == name
                   and row["digests"]["sha256"] == digest]
        require(len(matches) == 1 and urlsplit(matches[0]).hostname == "files.pythonhosted.org"
                and urlsplit(matches[0]).scheme == "https", "asset_metadata")
        address = matches[0]
    data = read(address, MAX_FILE)
    require(hashlib.sha256(data).hexdigest() == digest, "asset_mismatch")
    with tempfile.NamedTemporaryFile(dir=CACHE, delete_on_close=False) as tmp:
        tmp.write(data)
        tmp.close()
        os.link(tmp.name, path)
    checked(name)
