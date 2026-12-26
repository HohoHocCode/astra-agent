"""Deterministic, source-only bundles. The standalone helper is also the verifier."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .protocol import AstraError, require

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("restore_astra", ROOT / "scripts/restore_astra.py")
portable = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(portable)


def _git(*args):
    git = shutil.which("git")
    require(git and Path(git).is_absolute(), "git_unavailable")
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "TEMP", "TMP") if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1")
    try:
        return subprocess.run([git, "--no-pager", *args], cwd=ROOT, env=env, shell=False,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=10,
                              check=True).stdout
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        raise AstraError("git_source_required") from None


def committed():
    """Require exact Git blob bytes for all allowlisted files, even if the worktree is dirty."""
    require((ROOT / ".git").exists(), "git_source_required")
    sha = _git("rev-parse", "--verify", "HEAD").decode("ascii").strip()
    tree = {}
    for entry in _git("ls-tree", "-rz", sha, "--", *portable.FILES).split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            mode, kind, oid = meta.split()
            require(mode in (b"100644", b"100755") and kind == b"blob", "unexpected_git_entry")
            tree[name.decode()] = oid.decode()
    require(set(tree) == set(portable.FILES), "inventory_mismatch")
    files = portable.read_source(ROOT)
    for name, data in files.items():
        git_blob = b"blob " + str(len(data)).encode() + b"\0" + data
        require(hashlib.sha1(git_blob, usedforsecurity=False).hexdigest() == tree[name],
                "uncommitted_source")
    return files, sha


def write_bundle(parent, files, sha):
    portable.directory(parent)
    require(shutil.disk_usage(parent).free >= 3 * portable.MAX_ARCHIVE, "storage_low")
    content = portable.assemble(files, sha)
    reference = portable.digest(content["checksums.sha256"])
    folder = parent / ("astra-cpu-v1-" + sha[:12])
    if os.path.lexists(folder):
        portable.verify(folder, reference)
        return folder, reference
    require(sys.platform == "win32", "windows_required")
    with tempfile.TemporaryDirectory(dir=parent, prefix="astra-build-") as temp:
        stage = Path(temp) / "kit"
        stage.mkdir()
        for name, body in content.items():
            with (stage / name).open("xb") as stream:
                stream.write(body)
        portable.verify(stage, reference)
        stage.rename(folder)
    return folder, reference


def _folder():
    parent = ROOT
    for name in ("artifacts", "offline"):
        parent = parent / name
        parent.mkdir(exist_ok=True)
        portable.directory(parent)
    return parent


def standalone(folder, operation, reference):
    """Invoke only a helper matching this checkout, in an isolated fresh Python process."""
    portable.directory(folder)
    script = folder / "restore_astra.py"
    require(portable.regular(script) == portable.regular(ROOT / "scripts/restore_astra.py"),
            "unexpected_helper")
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", str(script), operation,
                               "--reference", reference], cwd=folder, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=140, shell=False)
    except subprocess.TimeoutExpired:
        raise AstraError("restore_timeout") from None
    require(proc.returncode == 0, "standalone_failed")
    report = json.loads(proc.stdout)
    require(report["verified"] and report["reference_checked"], "restore_unverified")
    return report


def offline(operation):
    try:
        files, sha = committed()
        if operation == "drill":
            with tempfile.TemporaryDirectory(prefix="astra-drill-") as tmp:
                base = Path(tmp)
                first, ref = write_bundle(base, files, sha)
                other = base / "second"
                other.mkdir()
                second, ref2 = write_bundle(other, files, sha)
                same = (first / "astra-source.zip").read_bytes() == (second / "astra-source.zip").read_bytes()
                require(same and ref == ref2, "non_reproducible")
                result = standalone(first, "restore", ref)
                require(portable.read_source(base / result["directory"]) == files, "restore_mismatch")
                return {**result, "reproducible": True, "temporary_drill": True}
        parent = _folder()
        if operation == "build":
            folder, reference = write_bundle(parent, files, sha)
        else:
            require(operation == "verify", "unknown_operation")
            folder = parent / ("astra-cpu-v1-" + sha[:12])
            reference = portable.digest(portable.assemble(files, sha)["checksums.sha256"])
        return {**portable.verify(folder, reference)[1], "kit": folder.relative_to(ROOT).as_posix()}
    except portable.RecoveryError as error:
        raise AstraError(str(error)) from None
