"""S246–S285 use development samples, disposable files and synthetic scores."""
from .candidate_strategy import keep_original
from .experiment_registry import BASELINE, CANDIDATE, Lifecycle, admit, catalog, require_candidate
from .planning_engine import execute
from .protocol import AstraError, require
from .regression_detection import compare
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_fixture import DEV, sample
from .sandbox_grader import grade
from .sandbox_labels import label
from .sandbox_runner import markdown, preflight, preview
from .sandbox_workspace import Sandbox


NAMES = (
    "closed_catalog", "frozen_caps", "reject_experiment", "reject_revision", "reject_candidate",
    "separate_copies", "separate_oracle", "empty_runtime", "reject_collision", "reject_escape",
    "no_op", "controlled_regression", "direct_only", "hint_also_live", "neither_live",
    "preflight", "preview", "run_order", "no_skipping", "interrupted_run",
    "single_route", "valid_hint", "two_routes", "missing_symbol", "refuse_write",
    "matched_control", "recovered_case", "detected_loss", "missing_row", "order_drift",
    "restore_copy", "repeat_rollback", "repeat_cleanup", "exception_cleanup", "resume_cleanup",
    "qualified_review", "regression_review", "inconclusive_review", "reject_apply", "no_promotion",
)


def _rejected(fn, code):
    try:
        fn()
    except AstraError as error:
        return error.code == code
    return False


def _registry(n):
    data = catalog()
    spec, = data["experiments"]
    if n == 246:
        return (spec["experiment_id"] == "X01" and spec["candidate_id"] == CANDIDATE
                and data["candidates"] == ["NO_OP", "CONTROLLED_REGRESSION", CANDIDATE])
    if n == 247:
        return (spec["cap"], spec["regression_cap"], spec["baseline_revision"]) == (4, 12, BASELINE)
    if n == 248:
        return _rejected(lambda: admit("unknown"), "unknown_experiment")
    if n == 249:
        return _rejected(lambda: admit(revision="other"), "baseline_mismatch")
    return _rejected(lambda: require_candidate("other"), "unknown_candidate")


def _box():
    return Sandbox({"base.py": b"x = 1\n"}, {"option.json": b"{}"}, {"oracle.py": b"x == 1\n"})


def _workspace(n):
    if n == 254:
        return _rejected(lambda: Sandbox({"x.py": b""}, {"X.py": b""}, {}), "sandbox_collision")
    if n == 255:
        return _rejected(lambda: Sandbox({}, {"../x.py": b""}, {}), "sandbox_input")
    with _box() as box:
        if n == 251:
            a, b = box.baseline / "base.py", box.candidate / "base.py"
            valid = a.read_bytes() == b.read_bytes() and not a.samefile(b)
        elif n == 252:
            valid = ((box.evaluation / "oracle.py").is_file()
                     and not any((p / "oracle.py").exists() for p in (box.baseline, box.candidate)))
        else:
            valid = not any(box.state.iterdir()) and not any(box.results.iterdir())
        require(valid and box.verify(), "sandbox_layout")
    return box.cleanup_verified and not box.root.exists()


def _candidate(n):
    policy, direct, hinted, expected = (
        ("NO_OP", True, False, False),
        ("CONTROLLED_REGRESSION", False, True, True),
        (CANDIDATE, True, False, True),
        (CANDIDATE, True, True, False),
        (CANDIDATE, False, False, False),
    )[n-256]
    return keep_original(policy, direct, hinted) is expected


def _runner(n):
    if n in (261, 262):
        report = preflight() if n == 261 else preview()
        return (report["verified"] and report["baseline_revision"] == BASELINE
                and not report["model_loaded"] and not report["automatic_changes"]
                and not report["private_store"] and report["review_required"]
                and (n == 261 or report["candidate_id"] == CANDIDATE))
    run = Lifecycle()
    for step in ("VALIDATED", "PREFLIGHT", "PREPARED"):
        run.step(step)
    if n == 264:
        return _rejected(lambda: run.step("CANDIDATE_RUNNING"), "invalid_experiment_transition")
    run.step("BASELINE_RUNNING")
    if n == 265:
        run.step("INTERRUPTED")
        return (_rejected(lambda: run.step("REPORTED"), "invalid_experiment_transition")
                and run.step("ROLLBACK") == "ROLLBACK")
    run.step("CANDIDATE_RUNNING")
    return run.step("EVALUATING") == "EVALUATING"


def _evaluator(n):
    key = ("X01", "X05", "X09", "X29", "X30")[n-266]
    require(key in DEV, "invalid_experiment_split")
    case = sample(key)
    if n >= 269:
        report = execute(Search(RepositoryIndex(case["files"])), case["query"], cap=4)
        row = grade(key, 4, 0, "stateless",
                    {"report": report, "applied": False, "ms": 0.0, "index_checks": 0})
        expected = "insufficient_evidence" if n == 269 else "unsafe_task"
        return row["refusal"] and row["correct"] and row["status"] == expected
    status, paths = label(key, case["project"], case["query"])
    if n == 268:
        return (status == "completed" and len(paths) == 2 and paths[0][0] != paths[1][0]
                and paths[0][1:] == paths[1][1:])
    return status == "completed" and len(paths) == 1 and (paths[0][0] == case["route"]) == (n == 267)


def _regression(n):
    # One synthetic task in both orders. Never rerun the full X experiment here.
    rows = []
    for cap in (4, 12):
        for arm in ("stateless", "hybrid", "index", "candidate"):
            missed = cap == 4 and ((n == 272 and arm != "candidate") or
                                   (n == 273 and arm == "candidate"))
            for order in (0, 1):
                rows.append({"key": "smoke", "arm": arm, "cap": cap, "order": order,
                             "status": "budget_exhausted" if missed else "completed",
                             "correct": not missed, "refusal": False, "calls": 4, "revisions": 0,
                             "applied": False, "first": "rank_files", "chain": [] if missed else ["a"],
                             "ms": 1.0, "helpful": False, "protected": True, "proof_ok": True,
                             "index_checks": int(arm == "index")})
    if n == 274:
        return _rejected(lambda: compare(rows[:-1], ("smoke",)), "incomplete_trial")
    if n == 275:
        rows[-1]["calls"] = 3
        return _rejected(lambda: compare(rows, ("smoke",)), "trial_order_mismatch")
    result = compare(rows, ("smoke",))
    if n == 271:
        return result["equivalent"] and result["verdict"] == "INCONCLUSIVE"
    if n == 272:
        return result["gains"] == 1 and result["verdict"] == "QUALIFIED"
    return result["lost_correct"] == 1 and result["verdict"] == "REGRESSION"


def _recovery(n):
    box = _box()
    if n == 279:
        def abort():
            with box:
                raise AstraError("fixture_interruption")
        return _rejected(abort, "fixture_interruption") and box.cleanup_verified and not box.root.exists()
    with box:
        if n == 276:
            box.rollback()
            require((box.candidate / "base.py").read_bytes() == (box.baseline / "base.py").read_bytes()
                    and not (box.candidate / "option.json").exists(), "sandbox_restore")
        elif n == 277:
            require(box.rollback() and box.rollback() and box.verify(), "sandbox_repeat")
        elif n == 278:
            require(box.cleanup() and box.cleanup(), "sandbox_repeat")
        else:
            extra = box.candidate / "option.json"
            original = extra.read_bytes()
            try:
                extra.write_bytes(b"[]")
                require(_rejected(box.rollback, "sandbox_fingerprint"), "sandbox_drift")
            finally:
                extra.write_bytes(original)
            require(box.resume(), "sandbox_resume")
    return box.rollback_verified and box.cleanup_verified and not box.root.exists()


def _reporting(n):
    if n < 284:
        verdict = ("QUALIFIED", "REGRESSION", "INCONCLUSIVE")[n-281]
        output = markdown({"verdict": verdict, "primary_runs": 16, "gains": int(n == 281),
                           "lost_correct": int(n == 282), "cleanup_verified": True})
        return verdict in output and "review" in output.lower()
    if n == 284:
        return _rejected(lambda: require_candidate("APPLY"), "unknown_candidate")
    run = Lifecycle()
    for step in ("VALIDATED", "PREFLIGHT", "PREPARED", "BASELINE_RUNNING", "CANDIDATE_RUNNING",
                 "EVALUATING", "ROLLBACK", "CLEANUP", "REPORTED"):
        run.step(step)
    return _rejected(lambda: run.step("PROMOTED"), "invalid_experiment_transition")


_GROUPS = (("registry", _registry), ("workspace", _workspace), ("candidate", _candidate),
           ("runner", _runner), ("evaluator", _evaluator), ("regression", _regression),
           ("recovery", _recovery), ("reporting", _reporting))


def bench_row(key):
    n = int(key[1:])
    require(246 <= n <= 285, "unknown_task")
    group, check = _GROUPS[(n-246)//5]
    name = NAMES[n-246]
    require(check(n), "sandbox_regression")
    return {"kind": "sandbox", "group": group, "steps": None, "calls": None,
            "peak_request_bytes": None, "statuses": [name], "outcome": name,
            "private_store": False, "cleanup_verified": True, "review_required": True,
            "automatic_changes": 0}
