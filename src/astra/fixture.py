"""Build a disposable, synthetic project and freeze its read-only observations."""
from __future__ import annotations

import os
import secrets
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from .protocol import AstraError, require


@dataclass(frozen=True)
class Project:
    """Only the trusted builder supplies data. No agent path or Git input reaches the OS."""

    files: Mapping[str, str]
    git: Mapping[str, str]


def sample_project(*, workers: int | None = None) -> Project:
    """Use fixed Git operations, then destroy the working directory before any model turn."""
    git = shutil.which("git")
    require(git and Path(git).is_absolute(), "git_unavailable")
    baseline = 2
    if workers is None:
        workers = 3 + secrets.randbelow(7)
    require(type(workers) is int and 3 <= workers <= 9, "invalid_worker_count")
    config = "config/jobs.toml"
    sources = {
        "README.md": "# Orchard\n\nJobs run locally.\n",
        "src/jobs.py": 'def capacity(workers):\n    return workers * 2\n',
        config: f'[jobs]\nworkers = {baseline}\n',
    }
    with tempfile.TemporaryDirectory(prefix="astra-example-") as root:
        path = Path(root)
        # Do not inherit the user's repository, author, hooks, filters or Git configuration.
        env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "TEMP", "TMP")
               if key in os.environ}
        env.update(HOME=root, XDG_CONFIG_HOME=root, GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
                   GIT_OPTIONAL_LOCKS="0", LC_ALL="C")

        def run(*args: str) -> str:
            try:
                reply = subprocess.run(
                    [git, "--no-pager", "-c", "core.autocrlf=false", "-c", "color.ui=false",
                     "-c", "core.hooksPath=.no-hooks", *args],
                    cwd=path, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, timeout=5, check=True,
                )
                return reply.stdout.decode("utf-8").rstrip("\r\n")
            except subprocess.TimeoutExpired:
                raise AstraError("fixture_git_timeout") from None
            except (OSError, subprocess.CalledProcessError, UnicodeError):
                raise AstraError("fixture_git_failed") from None

        run("init", "--quiet", "--template=", "--initial-branch=main")
        for name, content in sources.items():
            target = path / name
            target.parent.mkdir(exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        run("add", "--", *sources)
        run("-c", "user.name=Astra Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--quiet", "--no-gpg-sign", "-m", "Set the initial worker count")
        (path / config).write_text(f"[jobs]\nworkers = {workers}\n", encoding="utf-8", newline="\n")
        files = {name: (path / name).read_text(encoding="utf-8") for name in sources}
        observations = {
            "git_status": run("status", "--porcelain=v1", "--untracked-files=no"),
            "git_diff": run("diff", "--no-ext-diff", "--no-textconv", "--", *sources),
            "git_log": run("log", "-1", "--format=%h %s"),
        }
        require(observations["git_status"] == " M " + config, "unexpected_fixture")
    return Project(MappingProxyType(files), MappingProxyType(observations))
