"""Fixed synthetic transcripts and three real Git reads, never commands from the model."""
from __future__ import annotations

from pathlib import Path
import re
import subprocess
import tempfile

from .protocol import require
from .repo_process import cli, isolated_env
from .repo_samples import fixture
from .repo_sources import ROOT
from .repo_workspace import _prepare

PROBES = ("unittest", "pytest", "build", "lint", "benchmark", "git-diff", "git-status",
          "git-log")
REF = re.compile(rb"\[repowise#([0-9a-f]{12}):")


def transcript(name):
    """Synthetic, sanitized output only. There is no parameter for raw commands or paths."""
    require(name in PROBES[:5], "unknown_transcript")
    if name == "pytest":
        rows = [f"tests/test_total.py::test_valid_{n} PASSED" for n in range(110)]
        anchors = ["tests/test_total.py:42", "AssertionError: expected 12, got 10", "1 failed"]
        rows += ["tests/test_total.py::test_cart_total FAILED", "=== FAILURES ===",
                 "___ test_cart_total ___", "E   " + anchors[1], anchors[0] + ": AssertionError",
                 "=== 1 failed, 110 passed in 0.10s ==="]
    elif name == "unittest":
        rows = [f"test_valid_{n} (test_total.Cart) ... ok" for n in range(105)]
        anchors = ["FAIL: test_cart_total", "line 42", "AssertionError: 10 != 12", "failures=1"]
        rows += [anchors[0] + " (test_total.Cart)", "Traceback (most recent call last):",
                 '  File "tests/test_total.py", line 42, in test_cart_total', anchors[2],
                 "Ran 106 tests in 0.10s", "FAILED (failures=1)"]
    elif name == "build":
        rows = [f"Building module {n}/120" for n in range(1, 121)]
        anchors = ["src/total.ts:42", "error TS2322", "Build failed"]
        rows += [f"{anchors[0]}:7 - error TS2322: Type number is not assignable to string.",
                 "Build failed"]
    elif name == "lint":
        rows = ["INFO formatting pass, no edits"] * 105
        anchors = ["src/total.py:42", "F821", "1 error"]
        rows += ["src/total.py:42:1: F821 Undefined name 'quantity'", "Found 1 error."]
    else:
        rows = ["INFO event: warmed fixture, run accepted"] * 105
        anchors = ["WARN: timer drift", "median=18ms"]
        rows += ["WARN: timer drift", "SUMMARY: median=18ms"]
    return ("\n".join(rows) + "\n").encode(), int(name != "benchmark"), anchors


def normalized(data):
    return data.replace(b"\r\n", b"\n")


def unframe(wire):
    """v0.66.0 distill and expand each call click.echo(text) with one trailing LF."""
    value = normalized(wire)
    require(value.endswith(b"\n"), "distill_framing")
    return value[:-1]


def score(raw, code, markers, observed, output, recovered):
    """Compare complete channel contents after Windows console newline normalization."""
    raw, output = normalized(raw), normalized(output)
    refs = REF.findall(output)
    exact = (not refs and raw == output) or (
        len(refs) == 1 and recovered is not None and normalized(recovered) == raw)
    retained = all(s.encode() in output for s in markers)
    return dict(original_bytes=len(raw), rendered_bytes=len(output), code_match=code == observed,
                details_retained=retained, reversible=exact, estimated_tokens=(len(raw) + 3) // 4,
                estimated_rendered_tokens=(len(output) + 3) // 4,
                eligible=exact and retained and code == observed and len(output) < len(raw))


def _git_sample(name, repo, env):
    if name == "git-diff":
        args = ("git", "diff", "--no-color", "--no-ext-diff")
        target = repo / "src" / "dock" / "rules.py"
        target.write_bytes(target.read_bytes().replace(b"units >= 1", b"units >= 2"))
        markers = ["src/dock/rules.py", "units >= 2"]
    elif name == "git-log":
        args = ("git", "log", "--no-color", "--oneline", "-2")
        markers = ["Empty projection", "Pinned Python projection"]
    else:
        require(name == "git-status", "unknown_transcript")
        args = ("git", "status", "--short", "--untracked-files=no")
        for path in (repo / "src").glob("*/*.py"):
            with path.open("ab") as out:
                out.write(b"\n")
        markers = ["src/dock/rules.py"]
    result = subprocess.run(args, cwd=repo, env=env, stdin=subprocess.DEVNULL, shell=False,
                            capture_output=True, timeout=10)
    require(result.returncode == 0 and not result.stderr and
            all(s.encode() in result.stdout for s in markers), "projection_git")
    return args, result.stdout, 0, markers


def probe(name, samples=None):
    require(name in PROBES, "unknown_transcript")
    require(ROOT.resolve() == ROOT and ROOT.is_dir(), "invalid_cache")
    with tempfile.TemporaryDirectory(prefix="distill-", dir=ROOT) as tmp:
        root = Path(tmp).resolve()
        require(root.parent == ROOT, "invalid_cache")
        repo = root / "repo"
        env = isolated_env(root / "profile")
        if name.startswith("git-"):
            _prepare(fixture(), root)
            args, raw, code, markers = _git_sample(name, repo, env)
        else:
            repo.mkdir()
            (root / "profile").mkdir()
            raw, code, markers = transcript(name)
            (repo / "sample.log").write_bytes(raw)
            # The CLI executes its command. Only this fixed emitter can print our test data.
            # Do not run pytest, a build, a linter or arbitrary repository code.
            (repo / "emit.cmd").write_bytes(b"@type sample.log\r\n@exit /b " +
                                            str(code).encode() + b"\r\n")
            args = ("emit.cmd",)
        observed, wire, peak = cli(("distill", "--", *args), repo, env, allow_one=True)
        output = unframe(wire)
        refs = REF.findall(output)
        recovered = None
        if len(refs) == 1:
            _, recovery_wire, recovery_peak = cli(("expand", refs[0].decode("ascii")), repo, env)
            recovered = unframe(recovery_wire)
            peak = max(peak, recovery_peak)
        data = score(raw, code, markers, observed, output, recovered)
        if samples is not None:
            samples[name + ".before"] = normalized(raw).decode("utf-8")
            samples[name + ".after"] = normalized(output).decode("utf-8")
        return dict(case=name, source="git" if name.startswith("git-") else "synthetic",
                    wire_bytes=len(normalized(wire)), cli_added_lf=1,
                    expanded=recovered is not None, peak_mib=peak, **data)
