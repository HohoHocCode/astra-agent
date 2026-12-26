"""Counterfactual trials on private-to-the-trial, in-memory SQLite sessions."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .experience_extractor import extract, goal_id
from .experience_quality import attribute, quality, recommend
from .experience_selector import Selector
from .lifecycle_fixture import ARMS, CAPS, DAYS, EPOCH, sample, scenario
from .memory_policy import eligible, record
from .memory_retrieval import Advice, preflight, retrieve
from .memory_schema import CONTRACT, digest, rule_id
from .memory_session import MemorySession
from .planning_engine import execute
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .storage_policy import retain
from .task_understanding import understand

BLOCKED = ("ARCHIVE", "SUSPEND", "QUARANTINE", "STALE")


def _observe(engine, project, query):
    r = execute(engine, query, "adaptive", 12, advice=preflight())
    audit(r, engine, 12)
    require(r["verified"], "setup_incomplete")
    return replace(extract(engine, query, project, r), created=EPOCH)


def history(key):
    """Successful recoveries plus two deliberately misleading fixture families."""
    project, files, query = sample(key, 0)
    family, _, variant = scenario(key)
    engine = Search(RepositoryIndex(files))
    control = _observe(engine, project, "Locate function `preview`.")
    require(not retain(control), "missing_control")
    if family == "sparse":
        return [control]
    lesson = _observe(engine, project, query)
    if family in ("waste", "recovery"):
        # Synthetic fault, never an observed learning event. This record has
        # a valid shape but directs the planner to the other starting branch.
        target = digest(project + ".omega:" + understand(query).anchors[0])
        action = "prefer_candidate"
        identity = rule_id(lesson.snapshot, lesson.goal, action, target)
        lesson = replace(lesson, revisions=1, failures=(("insufficient_evidence", digest(target)),),
                         lessons=((identity, action, target, digest("synthetic", target)),))
    require(len(lesson.lessons) == 1 and lesson.lessons[0][1] == "prefer_candidate",
            "missing_route")
    repeats = [_observe(engine, project, query) for _ in range(2+variant)] if family == "repeat" else []
    return [control, lesson, *repeats]


def seed(session, events, family, variant, selective):
    count = 0
    for event in events:
        if selective and not retain(event):
            continue
        with session.access(write=True) as db:
            require(record(db, event), "duplicate_history")
        count += 1
    if family == "invalid":
        with session.access(write=True) as db:
            if variant % 2:
                db.execute("UPDATE evidence_refs SET proof='damaged'")
            else:
                db.execute("UPDATE strategies SET state='DISPUTED'")
    return count


def inspect(session, engine, goal, project, now, pairs):
    with session.access() as db:
        row = None if db is None else db.execute("SELECT * FROM strategies").fetchone()
        if row is None:
            return {"recommendation": "NO_HISTORY", "state": "EMPTY", "metrics": None}
        state = row["state"]
        origins = [r[0] for r in db.execute("SELECT origin FROM evidence_refs WHERE strategy=?",
                                            (row["id"],))]
        # A structural mismatch is about this request. It must never retire a
        # still valid strategy for its original snapshot.
        compatible = (row["snapshot"] == engine.index.digest and row["goal"] == goal_id(goal)
                      and row["project"] == digest(project))
        valid = eligible(db, {**dict(row), "state": "ACTIVE"})
        metrics = quality(pairs, origins=origins, created=row["updated"], now=now,
                          valid=valid, compatible=compatible)
        choice = recommend(metrics, "STALE" if row["contract"] != CONTRACT else state)
        if choice == "STALE" and row["contract"] == CONTRACT:
            choice = "OUT_OF_SCOPE"
        return {"recommendation": choice, "state": state, "metrics": metrics}


def probe(engine, query, project, cap, arm, session, now, pairs=(), *, mask=None):
    """One request. Mask exactly one applied ID, after current validation."""
    start = perf_counter()
    goal = understand(query)
    diagnostic = inspect(session, engine, goal, project, now, pairs) if arm == "quality" else None

    def recall():
        with session.access() as db:
            if db is None:
                return Advice(), "EMPTY"
            advice = retrieve(db, engine, goal, project, "route", now=now)
        require(len(advice.hints) <= 1, "ambiguous_intervention")
        if mask is not None:
            require([h["id"] for h in advice.hints] == [mask], "unmatched_control")
            advice = Advice()
        if diagnostic and diagnostic["recommendation"] in (*BLOCKED, "OUT_OF_SCOPE"):
            advice = Advice()
        return advice, "READY"

    selector = None
    if arm == "off" or goal.intent in ("unknown", "unsafe"):
        advice = None
    elif arm == "stateless":
        advice = preflight()
    else:
        selector = advice = Selector(goal, cap, "hybrid", recall)
    report = execute(engine, query, "adaptive", cap, advice=advice)
    elapsed = (perf_counter() - start) * 1000
    audit(report, engine, cap)
    applied = selector.applied if selector else ()
    reads = [r for r in report["observations"] if r["action"] in ("read_scope", "read_symbol")]
    first = reads[0] if reads else None
    require(not applied or (len(applied) == 1 and first is not None and
            digest(first["arguments"]["ref"]) == selector.route.hints[0]["target"]),
            "unlinked_application")
    replaced = bool(first and any(first["step"] in c["replaced"] for c in report["changes"]))
    recovered = bool(applied and replaced and report["verified"])
    return {**{k: report[k] for k in ("status", "calls", "revisions", "verified", "chain")},
            "cap": cap, "correct": report["verified"], "ms": elapsed,
            "first": first["arguments"]["ref"] if first else None,
            "applied": bool(applied), "recovered": recovered,
            "size_applied": bool(selector and selector.size.applied),
            "diagnostic": diagnostic}, applied[0] if applied else None


def timeline(key, cap):
    """History through t-1 can inform a decision at t. Scoring is external."""
    require(cap in CAPS, "invalid_budget")
    family, _, variant = scenario(key)
    events = history(key)
    baseline_pairs, observed, rows = [], [], []
    with TemporaryDirectory(prefix="astra-timeline-") as tmp:
        root = Path(tmp).resolve(strict=True)
        with MemorySession(root, "session") as full, MemorySession(root, "session") as selected:
            writes = {"full": seed(full, events, family, variant, False),
                      "selective": seed(selected, events, family, variant, True)}
            for pos, day in enumerate(DAYS):
                project, files, query = sample(key, day)
                engine = Search(RepositoryIndex(files))
                now = EPOCH + day*86400
                block = {}
                offset = (pos + variant + CAPS.index(cap)) % len(ARMS)
                for arm in ARMS[offset:] + ARMS[:offset]:
                    session = selected if arm == "selective" else full
                    row, applied = probe(engine, query, project, cap, arm, session, now, observed)
                    block[arm] = row
                    if arm == "hybrid":
                        target = applied
                    elif arm == "quality":
                        chosen = applied
                original = block["hybrid"]
                masked = None
                if target:
                    masked, used = probe(engine, query, project, cap, "hybrid", full, now, mask=target)
                    require(used is None, "mask_ignored")
                pair = attribute(original, masked, applied=original["applied"],
                                 recovered=original["recovered"])
                engine.index.assert_same(files)
                # The policy can abstain. Never let a rejected application
                # count as fresh evidence for that policy on a later day.
                candidate = block["quality"]
                require(not chosen or chosen == target, "unexpected_intervention")
                own = attribute(candidate, masked if chosen else None,
                                applied=candidate["applied"], recovered=candidate["recovered"])
                observed.append(own)
                baseline_pairs.append(pair)
                rows.append({"key": key, "day": day, "cap": cap, "arms": block,
                             "control": masked, "pair": pair, "policy_pair": own})
            final = inspect(full, engine, understand(query), project, now, baseline_pairs)
            policy_final = inspect(full, engine, understand(query), project, now, observed)
        require(full.cleanup_verified and selected.cleanup_verified, "timeline_leak")
    return {"key": key, "cap": cap, "setup_writes": writes, "rows": rows,
            "policy_final": policy_final, **final}
