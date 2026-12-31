"""Standalone CPU source verifier and restorer. Requires Python, never imports Astra."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

SCHEMAS = {"package": 1, "journal": 1, "checkpoint": "astra.analyst.v1",
           "tool_contract": 3, "evaluation": "cpu-430-v1", "plan": "astra.plan.v1",
           "memory": "astra.experience.v1"}
ENVIRONMENT = {"platform": "win32", "tested_python": "3.13", "git": "required_for_git_tasks",
               "pip_dependencies": [], "model_included": False}
# A reviewed inventory, independent of archive entries and manifest claims.
FILES = tuple(""".gitattributes
.gitignore
AGENTS.md
README.md
SECURITY.md
docs/START_VI.md
docs/ablation-study.md
docs/adaptive-experience.md
docs/adaptive-recovery.md
docs/adaptive-replanning.md
docs/analysis-probes.md
docs/architecture.md
docs/benchmark-selection.md
docs/candidate-strategies.md
docs/context-builder-design.md
docs/context-builder-guide-vi.md
docs/context-builder-results.md
docs/context-builder-v2.md
docs/context-selection.md
docs/context-v3-design.md
docs/context-v3-guide-vi.md
docs/context-v3-results.md
docs/decisions/0001-local-first.md
docs/decisions/0002-runtime-supervision.md
docs/decisions/0003-multi-file-changes.md
docs/decisions/0004-offline-recovery.md
docs/decisions/0005-repository-context.md
docs/decisions/0006-agent-planning.md
docs/decisions/0007-experience-memory.md
docs/decisions/0008-adaptive-experience.md
docs/decisions/0009-memory-optimization.md
docs/decisions/0010-experience-lifecycle.md
docs/decisions/0011-self-analysis.md
docs/decisions/0012-improvement-sandbox.md
docs/decisions/0013-independent-validation.md
docs/decisions/0014-adaptive-recovery.md
docs/decisions/0015-recovery-generalization.md
docs/dependency-analysis.md
docs/evaluation.md
docs/evidence-verification.md
docs/experience-attribution.md
docs/experience-benchmark.md
docs/experience-cost-analysis.md
docs/experience-memory.md
docs/experience-quality.md
docs/experience-results.md
docs/experience-selector.md
docs/experiment-design.md
docs/experiment-lifecycle.md
docs/failure-diagnosis.md
docs/failure-recovery.md
docs/failure-taxonomy.md
docs/function-repair.md
docs/generalization-benchmark.md
docs/generalization-metrics.md
docs/generalization-reliability.md
docs/generalization-results.md
docs/generalization.md
docs/handoffs/CURRENT_STATE.md
docs/handoffs/NEXT_STEPS.md
docs/hybrid-strategy.md
docs/improvement-proposals.md
docs/improvement-sandbox.md
docs/independent-validation.md
docs/lifecycle-benchmark.md
docs/lifecycle-results.md
docs/live-method.md
docs/live-results-vi.md
docs/live-results.md
docs/local-guide-vi.md
docs/memory-architecture.md
docs/memory-consolidation.md
docs/memory-evaluation.md
docs/memory-lifecycle.md
docs/memory-performance.md
docs/memory-profiling.md
docs/memory-recovery.md
docs/memory-results.md
docs/memory-retrieval.md
docs/memory-storage.md
docs/memory-validation.md
docs/multi-file-editing.md
docs/natural-experience.md
docs/offline-recovery.md
docs/plan-validation.md
docs/planning-engine.md
docs/planning-evaluation.md
docs/planning-results.md
docs/public-pilots.md
docs/recovery-benchmark.md
docs/recovery-feasibility.md
docs/recovery-generalization.md
docs/recovery-guide-vi.md
docs/recovery-metrics.md
docs/recovery-reliability.md
docs/recovery-results.md
docs/recovery-strategies.md
docs/recovery-transfer-benchmark.md
docs/recovery-transfer-failure-analysis.md
docs/recovery-transfer-methodology.md
docs/recovery-transfer-metrics.md
docs/recovery-transfer-reliability.md
docs/recovery-transfer-results.md
docs/regression-detection.md
docs/repository-intelligence.md
docs/repowise-benchmarks.md
docs/repowise-design.md
docs/repowise-guide-vi.md
docs/repowise-integration.md
docs/reproducibility.md
docs/retention-policy.md
docs/retrieval-evaluation.md
docs/retrieval-results.md
docs/root-cause-analysis.md
docs/route-composition-results.md
docs/route-composition.md
docs/route-results.md
docs/route-study.md
docs/runtime.md
docs/sandbox-benchmark.md
docs/sandbox-isolation.md
docs/sandbox-recovery.md
docs/sandbox-results.md
docs/search-frontier.md
docs/self-analysis-benchmark.md
docs/self-analysis-results.md
docs/self-analysis.md
docs/session-memory.md
docs/storage-benchmark.md
docs/storage-policy.md
docs/storage-reliability.md
docs/storage-results.md
docs/task-decomposition.md
docs/verification.md
pyproject.toml
run.py
scripts/analyze_context.py
scripts/benchmark_context.py
scripts/benchmark_repowise.py
scripts/boost_worker.py
scripts/count_repo_tokens.py
scripts/distill_pilot.py
scripts/live.py
scripts/live_audit.py
scripts/live_summary.py
scripts/measure.py
scripts/public_pilot.py
scripts/replay_repo_budgets.py
scripts/repo_ask.py
scripts/repo_intel.py
scripts/repowise-win-py313.txt
scripts/restore_astra.py
scripts/route_combo.py
scripts/self_study.py
scripts/setup_repowise.py
scripts/verified_context_dev.py
scripts/wasm_worker.py
src/astra/__init__.py
src/astra/_calc_suite.py
src/astra/agent.py
src/astra/analysis_cases.py
src/astra/analysis_evidence.py
src/astra/analysis_fixture.py
src/astra/analysis_labels.py
src/astra/analysis_probe.py
src/astra/bench.py
src/astra/candidate_strategy.py
src/astra/cause_analysis.py
src/astra/change_manager.py
src/astra/checkout_suite.py
src/astra/client.py
src/astra/coding.py
src/astra/context_benchmark.py
src/astra/context_blinker.py
src/astra/context_builder.py
src/astra/context_builder_v2.py
src/astra/context_builder_v3.py
src/astra/context_candidates.py
src/astra/context_cases.py
src/astra/context_diagnostics.py
src/astra/context_hooks.py
src/astra/context_intent.py
src/astra/context_packing.py
src/astra/context_recovery.py
src/astra/context_scoring.py
src/astra/context_synthetic.py
src/astra/demo.py
src/astra/dependency_graph.py
src/astra/diagnostics.py
src/astra/editing.py
src/astra/environment.py
src/astra/evidence.py
src/astra/experience_cases.py
src/astra/experience_eval.py
src/astra/experience_extractor.py
src/astra/experience_fixture.py
src/astra/experience_labels.py
src/astra/experience_quality.py
src/astra/experience_retention.py
src/astra/experience_selector.py
src/astra/experience_workload.py
src/astra/experiment_registry.py
src/astra/feedback.py
src/astra/fixture.py
src/astra/generalization_arms.py
src/astra/generalization_audit.py
src/astra/generalization_cases.py
src/astra/generalization_check.py
src/astra/generalization_check_labels.py
src/astra/generalization_decision.py
src/astra/generalization_fixture.py
src/astra/generalization_history.py
src/astra/generalization_labels.py
src/astra/generalization_registry.py
src/astra/generalization_reliability.py
src/astra/generalization_runner.py
src/astra/generalization_worker.py
src/astra/improvement_proposal.py
src/astra/investigation.py
src/astra/ledgers.py
src/astra/lifecycle_cases.py
src/astra/lifecycle_eval.py
src/astra/lifecycle_fixture.py
src/astra/lifecycle_labels.py
src/astra/lifecycle_trial.py
src/astra/live.py
src/astra/live_agent.py
src/astra/live_audit.py
src/astra/live_edits.py
src/astra/live_inference.py
src/astra/live_metrics.py
src/astra/live_probes.py
src/astra/live_study.py
src/astra/live_wire.py
src/astra/memory_cases.py
src/astra/memory_cli.py
src/astra/memory_consolidation.py
src/astra/memory_eval.py
src/astra/memory_fixture.py
src/astra/memory_labels.py
src/astra/memory_planner.py
src/astra/memory_policy.py
src/astra/memory_profiler.py
src/astra/memory_recovery.py
src/astra/memory_retrieval.py
src/astra/memory_schema.py
src/astra/memory_session.py
src/astra/memory_store.py
src/astra/memory_validation.py
src/astra/mock.py
src/astra/mock_worker.py
src/astra/multi_coding.py
src/astra/multi_fixture.py
src/astra/offline_cases.py
src/astra/offline_package.py
src/astra/plan_schema.py
src/astra/plan_validator.py
src/astra/plan_verifier.py
src/astra/planning_cases.py
src/astra/planning_engine.py
src/astra/planning_eval.py
src/astra/planning_fixture.py
src/astra/planning_labels.py
src/astra/planning_report.py
src/astra/polyglot.py
src/astra/process_backend.py
src/astra/project_analysis.py
src/astra/project_check.py
src/astra/protocol.py
src/astra/public_inputs.py
src/astra/public_pair.py
src/astra/public_pilot.py
src/astra/recovery_cases.py
src/astra/recovery_check.py
src/astra/recovery_check_labels.py
src/astra/recovery_controller.py
src/astra/recovery_decision.py
src/astra/recovery_diagnosis.py
src/astra/recovery_drill.py
src/astra/recovery_evaluation.py
src/astra/recovery_feasibility.py
src/astra/recovery_fixture.py
src/astra/recovery_journal.py
src/astra/recovery_labels.py
src/astra/recovery_reliability.py
src/astra/recovery_report.py
src/astra/recovery_strategies.py
src/astra/recovery_transfer_cases.py
src/astra/recovery_transfer_check.py
src/astra/recovery_transfer_check_labels.py
src/astra/recovery_transfer_coverage.py
src/astra/recovery_transfer_decision.py
src/astra/recovery_transfer_failures.py
src/astra/recovery_transfer_fixture.py
src/astra/recovery_transfer_grader.py
src/astra/recovery_transfer_labels.py
src/astra/recovery_transfer_metrics.py
src/astra/recovery_transfer_registry.py
src/astra/recovery_transfer_reliability.py
src/astra/recovery_transfer_report.py
src/astra/recovery_transfer_runner.py
src/astra/recovery_transfer_seal.py
src/astra/recovery_worker.py
src/astra/regression_detection.py
src/astra/relevance.py
src/astra/replanner.py
src/astra/repo_benchmark.py
src/astra/repo_citations.py
src/astra/repo_distill.py
src/astra/repo_evidence.py
src/astra/repo_install.py
src/astra/repo_process.py
src/astra/repo_profiles.py
src/astra/repo_provider.py
src/astra/repo_samples.py
src/astra/repo_sources.py
src/astra/repo_tasks.py
src/astra/repo_text.py
src/astra/repo_workspace.py
src/astra/repository_index.py
src/astra/repowise_adapter.py
src/astra/responses.py
src/astra/retrieval_cases.py
src/astra/retrieval_eval.py
src/astra/retrieval_fixture.py
src/astra/retrieval_labels.py
src/astra/retrieval_router.py
src/astra/route_binding.py
src/astra/route_cases.py
src/astra/route_combo.py
src/astra/route_lab.py
src/astra/route_memory.py
src/astra/route_search.py
src/astra/runtime.py
src/astra/sandbox_cases.py
src/astra/sandbox_fixture.py
src/astra/sandbox_grader.py
src/astra/sandbox_labels.py
src/astra/sandbox_recovery.py
src/astra/sandbox_runner.py
src/astra/sandbox_transport.py
src/astra/sandbox_worker.py
src/astra/sandbox_workspace.py
src/astra/scenario.py
src/astra/search_frontier.py
src/astra/self_analysis.py
src/astra/self_grade.py
src/astra/self_guest.py
src/astra/self_study.py
src/astra/self_tasks.py
src/astra/sessions.py
src/astra/storage_cases.py
src/astra/storage_policy.py
src/astra/storage_profile.py
src/astra/storage_reliability.py
src/astra/storage_scaling.py
src/astra/storage_workload.py
src/astra/study_report.py
src/astra/supervisor.py
src/astra/task_analyzer.py
src/astra/task_decomposer.py
src/astra/task_scheduler.py
src/astra/task_understanding.py
src/astra/tools.py
src/astra/wasm_grade.py
src/astra/winjob.py
tests/test_agent.py
tests/test_analysis_probe.py
tests/test_bench.py
tests/test_change_manager.py
tests/test_coding.py
tests/test_context_benchmark.py
tests/test_context_candidates.py
tests/test_context_packing.py
tests/test_context_v2.py
tests/test_context_v3.py
tests/test_environment.py
tests/test_experience_eval.py
tests/test_experience_quality.py
tests/test_experience_retention.py
tests/test_experience_selector.py
tests/test_experiment_registry.py
tests/test_feedback.py
tests/test_generalization_decision.py
tests/test_generalization_fixture.py
tests/test_generalization_history.py
tests/test_generalization_reliability.py
tests/test_generalization_runner.py
tests/test_history.py
tests/test_improvement_proposal.py
tests/test_lifecycle.py
tests/test_live.py
tests/test_live_audit.py
tests/test_live_cli.py
tests/test_live_study.py
tests/test_live_tasks.py
tests/test_memory_planner.py
tests/test_memory_profiler.py
tests/test_memory_session.py
tests/test_memory_store.py
tests/test_multi_coding.py
tests/test_offline_package.py
tests/test_planning.py
tests/test_planning_execution.py
tests/test_process_backend.py
tests/test_project_analysis.py
tests/test_project_check.py
tests/test_protocol.py
tests/test_public_pair.py
tests/test_public_pilot.py
tests/test_recovery_controller.py
tests/test_recovery_decision.py
tests/test_recovery_evaluation.py
tests/test_recovery_fixture.py
tests/test_recovery_journal.py
tests/test_recovery_reliability.py
tests/test_recovery_transfer_analysis.py
tests/test_recovery_transfer_decision.py
tests/test_recovery_transfer_fixture.py
tests/test_recovery_transfer_reliability.py
tests/test_recovery_transfer_runner.py
tests/test_regression_detection.py
tests/test_repo_benchmark.py
tests/test_repo_citations.py
tests/test_repo_distill.py
tests/test_repo_intel.py
tests/test_repo_process.py
tests/test_repo_text.py
tests/test_repository_index.py
tests/test_responses.py
tests/test_retrieval.py
tests/test_route_binding.py
tests/test_route_combo.py
tests/test_route_lab.py
tests/test_runtime.py
tests/test_sandbox_runner.py
tests/test_sandbox_workspace.py
tests/test_self_analysis.py
tests/test_self_flow.py
tests/test_self_study.py
tests/test_session.py
tests/test_storage_workload.py
tests/test_supervisor.py
tests/test_tools.py""".splitlines())
GUIDES = {"RECOVERY_GUIDE.md": "docs/offline-recovery.md",
          "HUONG_DAN_KHOI_PHUC.md": "docs/recovery-guide-vi.md",
          "restore_astra.py": "scripts/restore_astra.py"}
MAX_FILE = 200_000
MAX_ARCHIVE = 4 * 1024 * 1024


class RecoveryError(Exception):
    pass


def check(ok, code):
    if not ok:
        raise RecoveryError(code)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode()


def regular(path, limit=MAX_FILE):
    info = path.lstat()
    check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
          and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
          and info.st_size <= limit, "invalid_file")
    with path.open("rb") as stream:
        check(os.path.samestat(info, os.fstat(stream.fileno())), "file_changed")
        data = stream.read(limit + 1)
    check(len(data) == info.st_size, "file_changed")
    return data


def directory(path):
    check(path.is_dir() and not path.is_symlink() and not path.is_junction(), "unsafe_directory")


def read_source(root):
    directory(root)
    files = {}
    for name in FILES:
        path = root / name
        for folder in path.relative_to(root).parents:
            directory(root / folder)
        files[name] = regular(path)
    return files


def archive(files):
    check(set(files) == set(FILES), "inventory_mismatch")
    check(sum(map(len, files.values())) <= MAX_ARCHIVE - 65536, "package_too_large")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as output:
        for name in FILES:
            check(len(files[name]) <= MAX_FILE, "file_too_large")
            info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, files[name])
    return buf.getvalue()


def assemble(files, commit):
    check(type(commit) is str and re.fullmatch("[0-9a-f]{40}", commit), "invalid_commit")
    payload = {"astra-source.zip": archive(files), "environment.json": canonical(ENVIRONMENT)}
    payload.update({name: files[path] for name, path in GUIDES.items()})
    payload["manifest.json"] = canonical({
        "project": "astra-agent", "package_type": "cpu-source", "schemas": SCHEMAS,
        "source_commit": commit, "python": ENVIRONMENT["tested_python"],
        "files": [{"path": p, "size_bytes": len(files[p]), "sha256": digest(files[p])}
                  for p in FILES],
    })
    payload["checksums.sha256"] = "".join(
        f"{digest(payload[name])}  {name}\n" for name in sorted(payload)).encode()
    return payload


def verify(folder, reference=None):
    directory(folder)
    raw = regular(folder / "astra-source.zip", MAX_ARCHIVE)
    manifest = regular(folder / "manifest.json")
    try:
        meta = json.loads(manifest)
        check(isinstance(meta, dict) and meta.get("schemas") == SCHEMAS, "unsupported_schema")
        commit = meta.get("source_commit")
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            check(tuple(zf.namelist()) == FILES, "inventory_mismatch")
            files = {}
            for entry in zf.infolist():
                check(entry.compress_type == zipfile.ZIP_STORED
                      and entry.compress_size == entry.file_size <= MAX_FILE
                      and entry.external_attr == 0o100644 << 16 and not entry.flag_bits,
                      "invalid_entry")
                files[entry.filename] = zf.read(entry)
    except (ValueError, RecursionError, zipfile.BadZipFile, RuntimeError, EOFError):
        raise RecoveryError("invalid_package") from None
    expected = assemble(files, commit)
    check(raw == expected["astra-source.zip"], "archive_mismatch")
    check(manifest == expected["manifest.json"], "manifest_mismatch")
    for name, content in expected.items():
        if name not in ("astra-source.zip", "manifest.json"):
            check(regular(folder / name) == content, "package_mismatch")
    fingerprint = digest(expected["checksums.sha256"])
    if reference is not None:
        check(reference == fingerprint, "reference_mismatch")
    return files, {"verified": True, "source_commit": commit, "files": len(files),
                   "archive_sha256": digest(raw), "reference": fingerprint,
                   "reference_checked": reference is not None}


# An application-level guard for the fresh parent interpreter only. No firewall changes.
PROBE = r"""
import json, runpy, sys, contextlib, io
from pathlib import Path
root = Path.cwd().resolve()
blocked = []
def guard(event, args):
    if event in ('socket.connect', 'socket.bind', 'socket.sendto', 'socket.getaddrinfo'):
        address = args[0] if event == 'socket.getaddrinfo' else args[-1]
        host = address[0] if isinstance(address, tuple) else address
        if host != '127.0.0.1':
            blocked.append(event)
            raise PermissionError('external_network_denied')
sys.addaudithook(guard)
try:
    sys.audit('socket.connect', None, ('example.invalid', 443))
except PermissionError:
    pass
if blocked != ['socket.connect']:
    raise SystemExit(2)
blocked.clear()
output = io.StringIO()
sys.argv[0] = str(root / 'run.py')
with contextlib.redirect_stdout(output):
    try:
        runpy.run_path(sys.argv[0], run_name='__main__')
    except SystemExit as stop:
        if stop.code != 0:
            raise
modules = [m for n,m in sys.modules.items() if n=='astra' or n.startswith('astra.')]
if not modules or blocked or any(not Path(m.__file__).resolve().is_relative_to(root/'src')
                                 for m in modules):
    raise SystemExit(3)
data = json.loads(output.getvalue())
if not (data.get('verified') or data.get('fixture_round_trip')) or data['model_loaded']:
    raise SystemExit(4)
print('local_only_ok')
"""


def probes(root):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "TEMP", "TMP")
           if k in os.environ}
    commands = [("demo",), ("project", "inspect"), ("coding",)]
    if shutil.which("git"):
        commands.append(("agent",))
    completed = []
    for args in commands:
        try:
            result = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", PROBE, *args],
                                    cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                                    timeout=30, shell=False)
        except subprocess.TimeoutExpired:
            raise RecoveryError("probe_timeout") from None
        check(result.returncode == 0 and result.stdout.strip() == b"local_only_ok",
              "restored_probe_failed")
        completed.append(" ".join(args))
    return {"probes": completed, "external_requests": 0, "local_imports": True,
            "network_scope": "python_probe", "git_probe": "agent" in completed}


def restore(folder, reference=None):
    files, report = verify(folder, reference)
    check(sys.platform == "win32" and sys.version_info >= (3, 13), "unsupported_runtime")
    target = folder.parent / ("restored-astra-" + report["source_commit"][:12])
    check(not os.path.lexists(target), "destination_exists")
    check(shutil.disk_usage(folder.parent).free > MAX_ARCHIVE * 2, "storage_low")
    # Construct only the reviewed regular files, then publish a new sibling on Windows.
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix="astra-restore-") as temp:
        stage = Path(temp) / "source"
        stage.mkdir()
        for name in FILES:
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(files[name])
        check(read_source(stage) == files, "restore_mismatch")
        check(not os.path.lexists(target), "destination_exists")
        stage.rename(target)
    check(read_source(target) == files, "restore_mismatch")
    results = probes(target)
    check(read_source(target) == files, "post_probe_mismatch")
    return {**report, **results, "restored": True, "directory": target.name}


def main():
    parser = argparse.ArgumentParser(description="Verify or restore the adjacent Astra bundle")
    parser.add_argument("operation", choices=("check", "restore"))
    parser.add_argument("--reference", help="Trusted SHA-256 of checksums.sha256")
    args = parser.parse_args()
    try:
        folder = Path(__file__).resolve().parent
        report = (verify(folder, args.reference)[1] if args.operation == "check"
                  else restore(folder, args.reference))
        print(json.dumps(report, indent=2))
        return 0
    except (RecoveryError, OSError) as exc:
        code = str(exc) if isinstance(exc, RecoveryError) else "local_io"
        print(f"Restore stopped ({code})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
