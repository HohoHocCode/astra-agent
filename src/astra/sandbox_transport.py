"""Pinned source material and a fixed, job-bound child protocol."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from .experiment_registry import require_candidate
from .memory_schema import digest
from .protocol import AstraError, require
from .winjob import Job

_SOURCE = Path(__file__).resolve().parent
_MODULES = """
__init__ agent context_builder dependency_graph evidence experience_extractor experience_selector
fixture investigation memory_policy memory_profiler memory_retrieval memory_schema memory_session
memory_store memory_validation plan_schema plan_validator plan_verifier planning_engine protocol
relevance replanner repository_index retrieval_fixture task_analyzer task_decomposer task_scheduler
task_understanding tools winjob
""".split()
_PIN = ("6b2248030fc097673fc8af25f188eebd"
        "2f2f81aa90ec234a62a329c6ce5e1299")
_GRADER = ("sandbox_labels", "sandbox_fixture", "sandbox_grader", "planning_eval",
           "regression_detection", "experiment_registry")


def _load(module):
    path = _SOURCE / (module + ".py")
    require(path.is_file() and not path.is_symlink() and not path.is_junction(), "missing_source")
    return path.read_bytes()


def material():
    sources = {"src/astra/" + name + ".py": _load(name) for name in _MODULES}
    h = sha256()
    for filename, content in sources.items():
        h.update(filename.encode() + b"\0" + sha256(content).digest())
    require(h.hexdigest() == _PIN, "baseline_mismatch")
    sources["worker.py"] = _load("sandbox_worker")
    additions = {"src/astra/candidate_strategy.py": _load("candidate_strategy")}
    grading = {name + ".py": _load(name) for name in _GRADER}
    return sources, additions, grading


def _communicate(child, payload):
    try:
        out, _ = child.communicate(payload, timeout=40)
    except subprocess.TimeoutExpired:
        raise AstraError("sandbox_timeout") from None
    except MemoryError:
        raise AstraError("sandbox_memory_limit") from None
    require(child.returncode == 0, "sandbox_worker_failed")
    require(len(out) < 8 * 1024 * 1024, "sandbox_output_limit")
    try:
        return json.loads(out)
    except (ValueError, UnicodeError):
        raise AstraError("sandbox_invalid_output") from None


def batch(box, jobs, policy):
    if policy is not None:
        require_candidate(policy)
    return _exchange(box, jobs, policy)


def recovery_batch(box, jobs, arm):
    require(arm in ("adaptive", "shallow", "budget", "index", "r01")
            and type(jobs) is list and 0 < len(jobs) <= 96
            and all(type(job) in (tuple, list) and len(job) == 3 and job[2] == arm for job in jobs),
            "invalid_recovery_batch")
    return _exchange(box, jobs, None if arm == "adaptive" else arm)


def _exchange(box, jobs, policy):
    require(type(jobs) is list and 0 < len(jobs) <= 128, "invalid_batch")
    data = json.dumps({"policy": policy, "jobs": jobs}).encode()
    require(len(data) <= 1024 * 1024, "sandbox_input_limit")
    box.verify()
    root = box.baseline if policy is None else box.candidate
    environment = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    memory, worker = Job(worker=False), None
    try:
        worker = Job()
        with subprocess.Popen([sys.executable, "-I", "-B", "-S", "worker.py"],
                              cwd=root, env=environment, shell=False, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              creationflags=subprocess.CREATE_NO_WINDOW) as child:
            try:
                memory.assign(child)
                worker.assign(child)
                rows = _communicate(child, data)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        # Job accounting may settle just after the process handle is signaled.
        deadline = time.monotonic() + 2
        while worker.active() and time.monotonic() < deadline:
            time.sleep(.01)
        require(memory.peak_mib() < 200 and worker.active() == 0, "sandbox_resource_failure")
    finally:
        if worker is not None:
            worker.close()
        memory.close()
    box.verify()
    return _match(rows, jobs)


def _match(rows, jobs):
    require(type(rows) is list and len(rows) == len(jobs) and
            all(type(row) is list and len(row) == 3 for row in rows), "incomplete_trial")
    require(all(row[0] == digest(*job) for row, job in zip(rows, jobs, strict=True)),
            "trial_identity_mismatch")
    return [(raw, masked) for _, raw, masked in rows]
