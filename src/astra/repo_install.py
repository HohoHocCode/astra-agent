"""Explicit provisioning of the optional Windows CLI. No effect on core imports."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile
import time

from .protocol import AstraError, require
from .repo_process import LOCK, PYTHON, READY, _bounded, isolated_env
from .repo_provider import VERSION
from .repo_sources import ROOT
from .repo_workspace import size_bytes

WHEELS = ROOT / "packages"
CACHE = ROOT / "pip-cache"
VENV = PYTHON.parents[1]
PRIMARY = "344093d1fba1b36713f651bbf5faddc34e42f0ca2f2ee8cc67bf9c70f793ed50"
WHEEL = re.compile(r"[A-Za-z0-9_+.]+-[0-9A-Za-z_+.!]+-(?:[A-Za-z0-9_.]+-){2,3}[\w.]+\.whl",
                   re.ASCII)


def manifest(folder):
    """Build a local lock over every wheel. Always verify the registered primary hash."""
    items = sorted(folder.iterdir())
    require(0 < len(items) <= 256, "wheel_inventory")
    rows = []
    for item in items:
        require(item.is_file() and item.resolve() == item and WHEEL.fullmatch(item.name),
                "wheel_inventory")
        with item.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        rows.append(f"{item.name} --hash=sha256:{digest}\n")
    require([r for r in rows if r.lower().startswith("repowise-")] ==
            [f"repowise-{VERSION}-py3-none-any.whl --hash=sha256:{PRIMARY}\n"], "wheel_mismatch")
    return "".join(rows).encode("ascii")


def check_base():
    require(sys.platform == "win32" and sys.version_info[:2] == (3, 13),
            "python_313_windows_required")
    require(all(p.resolve() == p for p in (ROOT, WHEELS, VENV, LOCK, PYTHON, CACHE, READY)),
            "invalid_cache")
    require((Path(sys.executable).resolve() != PYTHON), "use_base_python")
    require(not ROOT.exists() or size_bytes(ROOT) < 1900 * 1024**2, "storage_budget")


def install(*, download=False):
    """The only permitted acquisition is a binary-only, explicit PyPI download."""
    check_base()
    if not download:
        require(WHEELS.is_dir() and LOCK.is_file(), "offline_wheels_missing")
    ROOT.mkdir(parents=True, exist_ok=True)
    marker = ROOT / "provision-python313"
    require(marker.resolve() == marker, "invalid_cache")
    if not marker.exists():
        require(not VENV.exists(), "unknown_environment")
        with marker.open("xb") as file:
            file.write(VERSION.encode("ascii"))
    require(marker.read_bytes() == VERSION.encode(), "provider_version")
    started = time.monotonic()
    peaks = {}
    with tempfile.TemporaryDirectory(prefix="setup-", dir=ROOT) as tmp:
        home = Path(tmp).resolve()
        require(home.parent == ROOT, "invalid_cache")
        env = isolated_env(home)
        env["PIP_CONFIG_FILE"] = os.devnull

        def run(step, argv, cwd=home):
            code, _, errors, peak = _bounded(argv, cwd, env, 1500 if step == "download" else 420)
            peaks[step] = peak
            if code != 0:
                # Omit command lines, paths and URLs from diagnostics.
                match = re.search(rb"No matching distribution found for ([a-zA-Z0-9_-]+)", errors)
                if match:
                    raise AstraError("no_wheel_" + match[1].decode("ascii"))
                if b"CERTIFICATE_VERIFY_FAILED" in errors:
                    raise AstraError("pypi_certificate")
                raise AstraError("setup_" + step)
            require(size_bytes(ROOT) < 2 * 1024**3, "storage_budget")

        if not PYTHON.exists() or not (VENV / "Scripts" / "pip.exe").is_file():
            run("venv", [sys.executable, "-I", "-B", "-m", "venv", str(VENV)])
        require(PYTHON.is_file() and PYTHON.resolve() == PYTHON, "invalid_cache")
        pip = [str(PYTHON), "-I", "-B", "-m", "pip", "--isolated", "--no-input",
               "--disable-pip-version-check", "--retries", "2"]
        if download and not LOCK.exists():
            WHEELS.mkdir(exist_ok=True)
            # Retain HTTP responses across memory-pressure stops, inside the private root.
            run("download", [*pip, "--cache-dir", str(CACHE), "download",
                             "--only-binary=:all:", "--progress-bar", "off",
                             "--index-url", "https://pypi.org/simple", "--dest", str(WHEELS),
                             "repowise==" + VERSION])
            data = manifest(WHEELS)
            with LOCK.open("xb") as stream:
                stream.write(data)
        require(LOCK.stat().st_size < 131072 and LOCK.read_bytes() == manifest(WHEELS),
                "wheel_mismatch")
        # A memory stop may leave a dist-info directory without all package files.
        # Reapply every locked wheel only inside this dedicated, unfinished environment.
        recovery = [] if READY.exists() else ["--ignore-installed"]
        run("install", [*pip, "--no-cache-dir", "install", "--only-binary=:all:",
                        "--no-index", "--no-compile", *recovery,
                        "--require-hashes", "--no-deps", "-r", str(LOCK)], WHEELS)
        run("check", [*pip, "--no-cache-dir", "check"])
    digest = hashlib.sha256(LOCK.read_bytes()).hexdigest()
    if not READY.exists():
        with READY.open("xb") as stream:
            stream.write(digest.encode())
    require(READY.read_bytes() == digest.encode(), "wheel_mismatch")
    return dict(version=VERSION, wheel_count=len(LOCK.read_bytes().splitlines()),
                manifest_sha256=digest,
                peaks_mib=peaks, dependency_check=True, bytes=size_bytes(ROOT),
                elapsed_s=round(time.monotonic() - started, 2))
