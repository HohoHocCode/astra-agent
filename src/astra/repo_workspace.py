"""Dedicated Git projections. Never attach a provider to the user's checkout."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from .protocol import AstraError, encode, parse_object, require
from .repo_process import cli, installed, isolated_env
from .repo_provider import PROJECTS, SYNTHETIC, VERSION, project_from_files
from .repo_sources import ROOT
from .repowise_adapter import Adapter, validate_completion

MODES = ("fast", "standard")


def size_bytes(root):
    return sum(p.stat().st_size for p in root.rglob("*")
               if not p.is_symlink() and not p.is_junction() and p.is_file())


def _git(folder, env, *args):
    cmd = [shutil.which("git"), "-c", "core.autocrlf=false", "-c", "commit.gpgSign=false",
           "-c", "core.hooksPath=../empty", "-c", "core.fsmonitor=false",
           "-c", "user.name=Astra", "-c", "user.email=fixture@localhost", *args]
    try:
        result = subprocess.run(cmd, cwd=folder, env=env, stdin=subprocess.DEVNULL, timeout=20,
                                capture_output=True, shell=False)
        require(result.returncode == 0, "projection_git")
        return result.stdout.decode("utf-8").strip()
    except (UnicodeError, OSError, subprocess.TimeoutExpired):
        raise AstraError("projection_git") from None


def _directory(project, mode):
    require(project.name in PROJECTS and mode in MODES, "unknown_project")
    path = ROOT / "indexes" / project.name / mode / project.index.digest
    require(path.resolve() == path, "invalid_cache")
    return path


def _prepare(project, root):
    project.check()
    for name in ("repo", "profile", "empty"):
        (root / name).mkdir()
    repo = root / "repo"
    env = isolated_env(root / "profile")
    env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = "2001-01-01T00:00:00Z"
    _git(repo, env, "init", "--quiet", "--initial-branch=main", "--template=../empty")
    _git(repo, env, "commit", "--quiet", "--allow-empty", "-m", "Empty projection")
    for path, content in project.index.files.items():
        dest = repo / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(content.encode())
    _git(repo, env, "add", "-f", "--", ".")
    _git(repo, env, "commit", "--quiet", "-m", "Pinned Python projection")
    head = _git(repo, env, "rev-parse", "HEAD")
    require(re.fullmatch("[a-f0-9]{40}", head), "projection_git")
    return head


def _file(path):
    return path.is_file() and not path.is_symlink() and path.resolve() == path


def verify_files(repo, index):
    """Check the selected files and detect editor wiring or unexpected additions."""
    require(repo.resolve() == repo and repo.is_dir(), "provider_missing")
    for path in repo.iterdir():
        require(path.name in {".git", ".repowise", "src", "tests"} and
                path.is_dir() and path.resolve() == path, "projection_changed")
    seen = set()
    for directory in ("src", "tests"):
        for item in (repo / directory).rglob("*"):
            require(not item.is_symlink() and not item.is_junction(), "projection_changed")
            if item.is_dir():
                continue
            path = item.relative_to(repo).as_posix()
            require(path in index.files and _file(item) and item.stat().st_size <= 65536 and
                    item.read_bytes() == index.files[path].encode(), "projection_changed")
            seen.add(path)
    require(seen == set(index.files), "projection_changed")
    for folder in (repo / ".git" / "hooks", repo.parent / "empty"):
        require(not folder.exists() or not any(folder.iterdir()), "unexpected_wiring")


class Workspace:
    def __init__(self, root, head, project):
        self.project = project
        self.repo = root / "repo"
        self.head = head
        self.env = isolated_env(root / "profile")
        self.peak_mib = 0.0

    def verify(self, index):
        require(index.digest == self.project.index.digest, "snapshot_changed")
        verify_files(self.repo, index)
        git = self.repo / ".git"
        ref = git / "refs" / "heads" / "main"
        require(_file(git / "HEAD") and (git / "HEAD").read_bytes().strip() == b"ref: refs/heads/main"
                and _file(ref) and ref.read_bytes().strip() == self.head.encode(),
                "provider_stale")
        require(not (self.repo.parent / "blocked-network").exists(), "provider_network")

    def read(self, args):
        self.verify(self.project.index)
        _, body, peak = cli(args, self.repo, self.env)
        self.peak_mib = max(self.peak_mib, peak)
        self.verify(self.project.index)
        return body

    def refresh(self):
        """Only refresh this disposable projection. Never index a working tree."""
        return self._index(("update", ".", "--index-only", "--no-agents", "--progress", "json"))

    def initialize(self, mode):
        require(mode in MODES, "unknown_mode")
        return self._index(("init", ".", "--mode", mode, "--no-prose", "--embedder", "mock",
                            "--no-editor-setup", "--no-hook", "--no-distill-hook", "--no-save-key",
                            "--no-workspace", "--no-seed", "--progress", "json"))

    def _index(self, args):
        self.verify(self.project.index)
        started = time.monotonic()
        _, raw, peak = cli(args, self.repo, self.env, seconds=240)
        done = validate_completion(raw)
        status = Adapter(self.project.index, self).status()
        self.verify(self.project.index)
        return dict(verified=status["indexed"], phase=done.get("event"),
                    elapsed_s=round(time.monotonic() - started, 3),
                    peak_mib=max(peak, self.peak_mib),
                    index_bytes=size_bytes(self.repo / ".repowise"),
                    revision=self.head, source=self.project.identity(), released=True)


def open_workspace(project, mode):
    directory = _directory(project, mode)
    pointer = directory / "current.json"
    require(_file(pointer) and pointer.stat().st_size < 4096, "not_indexed")
    record = parse_object(pointer.read_bytes())
    name, head = record.get("folder"), record.get("head")
    require(record.get("version") == VERSION and type(name) is str and
            re.fullmatch(r"build-[a-z0-9_]{8}", name) and type(head) is str
            and re.fullmatch("[a-f0-9]{40}", head), "invalid_cache")
    view = Workspace(directory / name, head, project)
    view.verify(project.index)
    return view


def prepare(project, mode):
    """Build in place under a new private name. Publish only a verified pointer."""
    require(installed(), "not_installed")
    started = time.monotonic()
    directory = _directory(project, mode)
    directory.mkdir(parents=True, exist_ok=True)
    require(not (directory / "current.json").exists(), "index_exists")
    require(size_bytes(ROOT) < 1900 * 1024**2, "storage_budget")
    root = Path(tempfile.mkdtemp(prefix="build-", dir=directory))
    head = _prepare(project, root)
    view = Workspace(root, head, project)
    result = view.initialize(mode)
    record = dict(head=head, folder=root.name, version=VERSION)
    with (directory / "current.json").open("xb") as stream:
        stream.write(encode(record))
    return {**result, "mode": mode, "version": VERSION,
            "including_projection_s": round(time.monotonic() - started, 3)}


def change_drill(project, mode):
    """Measure an actual update on a fresh fixture. Never alter a published index."""
    require(project.name == SYNTHETIC and mode in MODES, "unknown_project")
    require(installed() and ROOT.resolve() == ROOT, "not_installed")
    require(size_bytes(ROOT) < 1900 * 1024**2, "storage_budget")
    with tempfile.TemporaryDirectory(prefix="drill-", dir=ROOT) as tmp:
        root = Path(tmp).resolve()
        require(root.parent == ROOT, "invalid_cache")
        old = Workspace(root, _prepare(project, root), project)
        initial = old.initialize(mode)
        path = "src/dock/rules.py"
        files = dict(project.index.files)
        files[path] = files[path].replace("units >= 1", "units >= 2")
        changed = project_from_files(SYNTHETIC, files)
        require(changed.index.digest != project.index.digest, "invalid_change")
        old.verify(project.index)
        (old.repo / path).write_bytes(files[path].encode())
        try:
            old.verify(project.index)
        except AstraError as exc:
            require(exc.code == "projection_changed", "drill_failed")
        else:
            raise AstraError("undetected_edit")
        _git(old.repo, old.env, "add", "--", path)
        _git(old.repo, old.env, "commit", "--quiet", "-m", "Change one fixture line")
        new = Workspace(root, _git(old.repo, old.env, "rev-parse", "HEAD"), changed)
        try:
            Adapter(changed.index, new).status()
        except AstraError as exc:
            require(exc.code == "provider_stale", "drill_failed")
        else:
            raise AstraError("undetected_stale_index")
        update = new.refresh()
        new.verify(changed.index)
    return dict(mode=mode, edit_detected=True, stale_rejected=True, initial=initial,
                update=update, cleaned=not root.exists())


def optional_adapter(project, mode):
    """No auto-install, network fetch, update or indexing from a question."""
    try:
        if not installed():
            return None, "not_installed"
        return Adapter(project.index, open_workspace(project, mode)), None
    except AstraError as exc:
        return None, exc.code
    except OSError:
        return None, "provider_io"
