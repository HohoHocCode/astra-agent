"""One private checkout fixture. Stage a whole plan and compensate in reverse order."""
from __future__ import annotations

import difflib
import os
import secrets
import stat
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from . import checkout_suite as suite
from .project_analysis import ProjectIndex
from .protocol import AstraError, encode, parse_object, require

FILE_LIMIT = 32 * 1024
TOTAL_LIMIT = 256 * 1024


@dataclass(frozen=True)
class ChangePlan:
    objective: str
    targets: tuple[str, ...]
    checks: tuple[str, ...]

    @classmethod
    def validate(cls, objective, targets, checks, index):
        impact = index.get_impact("calculate_total")
        require(not impact["unknown"], "impact_unknown")
        expected = suite.TARGETS[objective]
        require(1 <= len(targets) <= 3 and tuple(targets) == expected
                and set(impact["source"]) <= set(expected), "incomplete_plan")
        require(tuple(checks) == suite.CHECKS, "required_tests")
        return cls(objective, expected, suite.CHECKS)


def _bounds(files):
    sizes = [len(body.encode("utf-8")) for body in files.values()]
    require(sum(path.endswith(".py") for path in files) <= 8
            and max(sizes) <= FILE_LIMIT and sum(sizes) <= TOTAL_LIMIT, "fixture_limit")


def run_suite(objective, files):
    """Pass checked source bytes to a fixed, isolated Python program with its own templates."""
    source = {path: files[path] for path in suite.SOURCE}
    require(all(body in (suite.SOURCE[p], *suite.EDITS.get(p, {}).values())
                for p, body in source.items()), "unexpected_source")
    packet = encode({"objective": objective, "source": source})
    require(len(packet) <= TOTAL_LIMIT, "fixture_limit")
    try:
        child = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(Path(suite.__file__).resolve())],
            input=packet, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5,
            shell=False, env={k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ},
        )
    except subprocess.TimeoutExpired:
        raise AstraError("suite_timeout") from None
    require(child.returncode in (0, 3), "suite_failed")
    report = parse_object(child.stdout)
    totals = [4, 4 if objective == "validated_quantity" else 2, 3, 4]
    require(report.keys() == set(suite.CHECKS), "invalid_suite_result")
    for key, total in zip(suite.CHECKS, totals, strict=True):
        row = report[key]
        require(type(row) is dict and row.keys() == {"passed", "total"}
                and type(row["total"]) is int and row["total"] == total
                and type(row["passed"]) is int and 0 <= row["passed"] <= total,
                "invalid_suite_result")
    success = all(row["passed"] == row["total"] for row in report.values())
    require(success == (child.returncode == 0), "invalid_suite_result")
    return {"checks": report, "success": success}


class ChangeManager:
    def __init__(self, objective):
        require(objective in suite.TARGETS, "unknown_objective")
        self.objective = objective
        self.original = suite.manifest(objective)
        _bounds(self.original)
        self.state = "new"
        self.plan = None
        self.plans = []
        self.proposals = {}
        self._ticket = None
        self._journal = {}
        self.attempts = 0
        self.diffs = []
        self.writes = []
        self.tests = []
        self.restorations = []
        self.cleaned_up = False

    def __enter__(self):
        require(self.state == "new", "invalid_lifecycle")
        self._temp = tempfile.TemporaryDirectory(prefix="astra-checkout-")
        try:
            self._initialize(Path(self._temp.name))
        except BaseException:
            self._temp.cleanup()
            raise
        return self

    def _initialize(self, root):
        self.root = root
        self._dirs = {self.root: self.root.lstat()}
        for folder in ("src", "tests"):
            directory = self.root / folder
            directory.mkdir()
            self._dirs[directory] = directory.lstat()
        for name, content in self.original.items():
            with (self.root / name).open("xb") as stream:
                stream.write(content.encode())
                stream.flush()
                os.fsync(stream.fileno())
        self.state = "original"
        self.snapshot()

    def __exit__(self, *exc):
        try:
            if self.state == "rollback_incomplete":
                raise AstraError("rollback_incomplete")
            if self._journal:
                self.rollback()
        finally:
            self._ticket = None
            self._temp.cleanup()
            self.cleaned_up = not self.root.exists()
            require(self.cleaned_up, "cleanup_failed")
            if self.state != "rollback_incomplete":
                self.state = "closed"

    def _read(self, name):
        require(name in self.original, "path_not_available")
        path = self.root / name
        try:
            for folder in dict.fromkeys((self.root, path.parent)):
                info = folder.lstat()
                require(stat.S_ISDIR(info.st_mode) and not folder.is_junction()
                        and os.path.samestat(info, self._dirs[folder]), "fixture_changed")
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                    and info.st_size <= FILE_LIMIT, "fixture_changed")
            with path.open("rb") as stream:
                require(os.path.samestat(info, os.fstat(stream.fileno())), "fixture_changed")
                return stream.read(FILE_LIMIT + 1)
        except OSError:
            raise AstraError("fixture_unavailable") from None

    def snapshot(self):
        require(self.state not in ("closed", "new", "rollback_incomplete"), "fixture_inactive")
        expected = {**self.original, **self._journal}
        for name, content in expected.items():
            require(self._read(name) == content.encode(), "fixture_changed")
        return expected

    def create_plan(self, objective, targets, checks):
        require(self.state in ("original", "restored"), "plan_active")
        require(self.attempts < 2, "attempt_limit")
        require(objective == self.objective, "wrong_objective")
        index = ProjectIndex(self.snapshot())
        self.plan = ChangePlan.validate(objective, targets, checks, index)
        self.plans.append(asdict(self.plan))
        self.proposals.clear()
        self.state = "planning"
        return {"objective": objective, "targets": list(self.plan.targets), "checks": list(checks)}

    def propose(self, path, variant):
        require(self.state == "planning", "plan_required")
        require(path in self.plan.targets, "path_not_available")
        require(path not in self.proposals, "duplicate_edit")
        allowed = {suite.PRICE: ("validated",) if self.objective == "validated_quantity"
                   else ("multiply", "minimum_price"), suite.INVOICE: ("forward_quantity",),
                   suite.VALIDATION: ("check_quantity",)}
        require(variant in allowed[path], "replacement_denied")
        self.proposals[path] = suite.EDITS[path][variant]
        return {"path": path, "variant": variant}

    def validate(self):
        require(self.state == "planning", "plan_required")
        require(set(self.proposals) == set(self.plan.targets), "incomplete_changes")
        _bounds({**self.snapshot(), **self.proposals})
        self.state = "validated"
        return {"validated": True, "count": len(self.proposals)}

    def preview(self):
        require(self.state == "validated", "validation_required")
        current = self.snapshot()
        diff = "".join(
            line for path in self.plan.targets
            for line in difflib.unified_diff(current[path].splitlines(True),
                                             self.proposals[path].splitlines(True),
                                             "a/" + path, "b/" + path)
        )
        require(diff not in self.diffs, "repeat_patch")
        change_id = secrets.token_hex(12)
        self._ticket = (change_id, self.plan, self.proposals.copy())
        self.diffs.append(diff)
        self.state = "previewed"
        return {"change_id": change_id, "diff": diff}

    def _stage(self, folder, content):
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as handle:
            handle.write(content.encode())
            handle.flush()
            os.fsync(handle.fileno())
            return Path(handle.name)

    def _install(self, staged, name):
        os.replace(staged, self.root / name)

    def apply(self, change_id):
        ticket, self._ticket = self._ticket, None
        require(self.state == "previewed" and ticket == (change_id, self.plan, self.proposals),
                "invalid_change")
        require(self.tests and self.tests[0]["phase"] == "baseline", "baseline_required")
        self.snapshot()
        self.attempts += 1
        self.state = "applying"
        try:
            with tempfile.TemporaryDirectory(dir=self.root) as staging:
                staged = {p: self._stage(staging, self.proposals[p]) for p in self.plan.targets}
                for name, file in staged.items():
                    self.snapshot()
                    require(file.read_bytes() == self.proposals[name].encode(), "stage_changed")
                    # Capture the intent before the replace to cover interruptions either side.
                    self._journal[name] = self.proposals[name]
                    self._install(file, name)
                    self.writes.append(name)
            self.snapshot()
        except BaseException:
            if self._journal:
                self.rollback()
            else:
                self.state = "restored"
            raise
        self.state = "applied"
        return {"applied": list(self._journal), "attempt": self.attempts}

    def rollback(self):
        require(self.state != "rollback_incomplete" and self._journal, "nothing_to_restore")
        self.state = "restoring"
        restored = []
        failed = False
        for name, after in reversed(self._journal.items()):
            try:
                before = self.original[name].encode()
                current = self._read(name)
                if current == before:
                    continue
                require(current == after.encode(), "fixture_changed")
                with tempfile.TemporaryDirectory(dir=self.root) as staging:
                    staged = self._stage(staging, self.original[name])
                    require(self._read(name) == current and staged.read_bytes() == before,
                            "fixture_changed")
                    self._install(staged, name)
                require(self._read(name) == before, "restore_mismatch")
                restored.append(name)
            except (OSError, AstraError):
                failed = True
        self._journal.clear()
        self.state = "restored"
        try:
            self.snapshot()
        except AstraError:
            failed = True
        if failed:
            self.state = "rollback_incomplete"
            raise AstraError("rollback_incomplete")
        self.restorations.append(restored)
        return {"restored": restored}

    def test(self, phase):
        baseline = phase == "baseline"
        require((baseline and not self.tests and self.state == "original")
                or (phase == "verify" and self.state == "applied"), "invalid_test_phase")
        try:
            result = run_suite(self.objective, self.snapshot())
            self.snapshot()
        except BaseException:
            if self._journal:
                self.rollback()
            raise
        if baseline:
            require(not result["success"], "unexpected_baseline")
        elif result["success"]:
            self.state = "verified"
        else:
            self.rollback()
        record = {"phase": phase, **result, "restored": self.state == "restored"}
        self.tests.append(record)
        return record

    def status(self):
        self.snapshot()
        return {"state": self.state, "attempts": self.attempts, "changed": list(self._journal),
                "rollbacks": len(self.restorations)}
