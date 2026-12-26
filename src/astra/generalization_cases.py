"""Y smoke cases use development projects and small synthetic scored comparisons."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .candidate_strategy import keep_original
from .experiment_registry import CANDIDATE
from .generalization_arms import suppress
from .generalization_decision import _block, _separate, evaluate
from .generalization_fixture import CHECK, DEV, family, sample
from .generalization_history import bind, observation, prepare, summarize
from .generalization_labels import label
from .generalization_registry import ARMS, CAPS, GUARDS, inputs, overview, split_guard
from .generalization_worker import _restore, validate
from .memory_retrieval import retrieve
from .memory_session import MemorySession
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_workspace import Sandbox
from .task_understanding import understand


_NAMES = (
    "registered_y", "budgets", "histories", "six_arms", "primary_count",
    "disjoint_projects", "balanced_families", "reject_check_only", "no_labels", "reject_extra_input",
    "cold_episode", "unsafe_no_episode", "bind_origin", "episode_mutation", "empty_denominator",
    "controlled_recall", "ignore_stale", "empty_store", "stateless_strip", "reject_route_in_learned",
    "two_edges", "original_edge", "hint_edge", "tie_behavior", "reject_unknown_arm",
    "paired_counts", "timing_orders", "first_read_delta", "single_gain", "reject_partial_history",
    "lost_correct", "helpful_blocked", "cap_twelve", "bad_proof", "unstable_ablation",
    "restore_history", "restore_policy", "repeat_cleanup", "interrupted_grading", "resume_rollback",
    "json_registration", "thresholds", "limited_report", "stress_report", "manual_adoption",
)


def _rejected(fn, code):
    try:
        fn()
    except AstraError as error:
        return error.code == code
    return False


def _registry(n):
    spec = overview()
    if n == 286:
        return spec["projects"] == 32 and spec["candidate"] == "ROUTE_CONSISTENCY_V1"
    if n == 287:
        return spec["caps"] == [4, 12]
    if n == 288:
        return spec["histories"] == ["controlled", "learned"]
    if n == 289:
        return spec["arms"] == ["stateless", "hybrid", "index", "candidate",
                                "original_only", "hint_only"]
    return spec["planned_primary_runs"] == 1536


def _split(n):
    if n == 291:
        return len(DEV) == len(CHECK) == 16 and set(DEV).isdisjoint(CHECK)
    if n == 292:
        names = [family(k) for k in DEV]
        return len(set(names)) == 8 and all(names.count(f) == 2 for f in names)
    if n == 293:
        return _rejected(lambda: split_guard(CHECK), "invalid_generalization_keys")
    if n == 294:
        return all(set(d) == {"project", "files", "query", "route", "seed"}
                   for d in inputs(DEV).values())
    packet = observation(sample("Y01"), None, "controlled", 0, "hybrid")
    return _rejected(lambda: validate(dict(packet, answer=[]), "hybrid"), "invalid_worker_fields")


def _learned(n):
    examples = {k: sample(k) for k in (("Y01", "Y30") if n == 300 else
                                      ("Y30",) if n == 297 else ("Y01",))}
    with TemporaryDirectory(prefix="astra-learn-") as tmp:
        root = Path(tmp)
        bank = prepare(examples, root)
        require(not any(root.iterdir()), "learning_file_leak")
    require(not root.exists(), "learning_cleanup")
    if n == 300:
        stats = summarize(bank, tuple(examples))
        return stats["episodes"] == 1 and stats["cold_runs"] == 2
    key = next(iter(examples))
    data = examples[key]
    episode, _, report, _ = bank[key]
    if n == 296:
        status, paths = label(key)
        return (episode is not None and report["status"] == status
                and report["chain"] in paths and not episode["usage"])
    if n == 297:
        return episode is None and report["status"] == "unsafe_task" and report["calls"] == 0
    if n == 298:
        return _rejected(lambda: bind(dict(data, project="other"), episode),
                         "learning_origin_mismatch")
    episode["calls"] += 1
    return _rejected(lambda: observation(data, bank[key], "learned", 0, "hybrid"),
                     "altered_learning_episode")


def _controlled(n):
    key = "Y26" if n == 302 else "Y29" if n == 303 else "Y01"
    arm = "stateless" if n == 304 else "hybrid"
    packet = observation(sample(key), None, "controlled", 0, arm)
    validate(packet, arm)
    if n == 304:
        return packet["source"] == "empty" and "route" not in packet and "seed" not in packet
    if n == 305:
        mixed = dict(packet, history="learned", source="learned", episode=None)
        return _rejected(lambda: validate(mixed, arm), "invalid_worker_fields")
    engine = Search(RepositoryIndex(packet["files"]))
    goal = understand(packet["query"])
    with TemporaryDirectory(prefix="astra-control-") as tmp:
        with MemorySession(Path(tmp), "session") as session:
            created = _restore(session, packet, engine, goal)
            with session.access() as db:
                hints = None if db is None else retrieve(
                    db, engine, goal, packet["project"], "route", now=created + 86400).hints
    require(session.cleanup_verified and not Path(tmp).exists(), "controlled_cleanup")
    if n == 301:
        return bool(hints) and len(hints) == 1 and hints[0]["action"] == "prefer_candidate"
    return hints == () if n == 302 else hints is None


def _ablation(n):
    if n == 306:
        return (keep_original(CANDIDATE, True, False)
                and not keep_original(CANDIDATE, False, True))
    if n == 307:
        return suppress("original_only", True) and not suppress("original_only", False)
    if n == 308:
        return suppress("hint_only", False) and not suppress("hint_only", True)
    if n == 309:
        return all(not keep_original(CANDIDATE, edge, edge)
                   and suppress("original_only", edge) != suppress("hint_only", edge)
                   for edge in (True, False))
    return _rejected(lambda: suppress("unregistered", False), "invalid_ablation")


def _scored(n):
    # One invented project. Both orders must agree except in the instability drill.
    rows = []
    for cap in CAPS:
        for arm in ARMS:
            for order in (0, 1):
                primary = cap == 4
                missed = primary and ((n == 314 and arm in ("hybrid", "index"))
                                      or (n == 316 and arm == "candidate"))
                changed = ((n == 313 and primary and arm == "hint_only")
                           or (n == 318 and not primary and arm == "candidate")
                           or (n == 320 and arm == "original_only" and order == 1))
                suppressed = n == 317 and primary and arm == "candidate"
                rows.append(dict(key="example", arm=arm, cap=cap, order=order, correct=not missed,
                                 status="budget_exhausted" if missed else "completed",
                                 refusal=False, first="b" if changed else "a",
                                 chain=[] if missed else ["a", "end"], calls=4, revisions=0,
                                 applied=arm != "stateless" and not suppressed,
                                 helpful=n == 317 and primary and arm == "hybrid",
                                 protected=True, proof_ok=True, ms=1.0 + 2*order, index_checks=0))
    if n == 315:
        return _rejected(lambda: evaluate([], DEV), "incomplete_trial")
    if n == 320:
        return _rejected(lambda: _block(rows, ("example",)), "trial_order_mismatch")
    if n == 319:
        rows[0]["proof_ok"] = False
        both = [dict(r, history=h) for h in ("controlled", "learned") for r in rows]
        return _rejected(lambda: _separate(both, ("example",)), "invalid_generalization_proof")
    result = _block(rows, ("example",))
    if n == 311:
        return result["pairs"] == 2 and len(result["methods"]) == 6
    if n == 312:
        m = result["methods"]["candidate"]
        return m["runs"] == 4 and m["p50_ms"] == 2.0 and m["p95_ms"] == 3.0
    if n == 313:
        return result["ablation"]["hint_only"]["first_changed"] == 1
    if n == 314:
        return result["gains"] == 1 and result["by_cap"]["12"]["gains"] == 0
    field = {316: "lost_correct", 317: "helpful_suppressed", 318: "cap12_changes"}[n]
    return result["verdict"] == "REGRESSION" and result[field] == 1


def _recovery(n):
    box = Sandbox({"main.py": b"source"}, {"arm.py": b"trial"}, {"oracle.json": b"{}"})
    try:
        with box:
            if n == 321:
                data = sample("Y01")
                bank = prepare({"Y01": data}, box.state)
                packet = observation(data, bank["Y01"], "learned", 1, "hybrid")
                validate(packet, "hybrid")
                require(packet["episode"] and box.verify() and not any(box.state.iterdir()),
                        "state_leak")
            elif n == 322:
                require(box.rollback() and not (box.candidate / "arm.py").exists()
                        and box.verify(), "policy_restore_failed")
            elif n == 323:
                require(box.cleanup() and box.cleanup(), "cleanup_failed")
            elif n == 324:
                evaluate([], DEV)
                return False
            else:
                test_copy = box.evaluation / "oracle.json"
                try:
                    test_copy.write_bytes(b"altered")
                    require(_rejected(box.rollback, "sandbox_fingerprint"), "undetected_change")
                finally:
                    test_copy.write_bytes(b"{}")
                require(box.resume(), "cleanup_failed")
    except AstraError as error:
        if n != 324 or error.code != "incomplete_trial":
            raise
    return box.rollback_verified and box.cleanup_verified and not box.root.exists()


def _reporting(n):
    if n == 326:
        spec = overview()
        return json.loads(json.dumps(spec)) == spec
    if n == 327:
        rules = overview()["qualification"]
        return (rules["minimum_learned_check_gains"] == rules["minimum_families"] == 2
                and rules["cap12_changes_allowed"] == rules["losses_allowed"] == 0)
    if n == 330:
        spec = overview()
        return (spec["review_required"] and not spec["automatic_changes"]
                and not spec["private_store"] and not spec["model_loaded"])
    from .generalization_runner import markdown
    verdict = "LIMITED_GENERALIZATION" if n == 328 else "STRESS_ONLY"
    output = markdown({"verdict": verdict, "primary_runs": 1536, "learned_check_gains": int(n == 328),
                       "controlled_check_gains": 1, "cleanup_verified": True})
    return verdict in output and "review" in output.lower()


_GROUPS = (("registry", _registry), ("split", _split), ("learned", _learned),
           ("controlled", _controlled), ("ablation", _ablation), ("evaluator", _scored),
           ("regression", _scored), ("recovery", _recovery), ("reporting", _reporting))


def bench_row(key):
    n = int(key[1:])
    require(286 <= n <= 330, "unknown_task")
    group, check = _GROUPS[(n - 286) // 5]
    name = _NAMES[n - 286]
    require(check(n), "generalization_regression")
    return {**GUARDS, "kind": "generalization", "group": group, "steps": None,
            "calls": None, "peak_request_bytes": None, "statuses": [name], "outcome": name,
            "cleanup_verified": True}
