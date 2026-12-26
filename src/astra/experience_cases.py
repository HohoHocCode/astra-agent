"""S126–S150. Isolated decision, recovery and measurement probes."""
from pathlib import Path
import tempfile

from .experience_eval import prepare, probe
from .experience_fixture import DEV, sample
from .experience_labels import EXPECTED, grade
from .experience_workload import RATES, _schedule
from .memory_planner import experience_run
from .memory_store import connect, database, stats
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex

NAMES = ("cold_choice", "short_budget", "fixed", "static", "unauthorized",
         "cold_narrow", "warm_candidate", "route_only", "combined", "learn_after_limit",
         "single_match", "size_without_db", "read_only", "one_route_usage", "matched_cost",
         "changed_snapshot", "disputed", "retired", "other_project", "broken_store",
         "cold_parity", "schedule", "wrong_chain", "current_proof", "paired_reuse")


def run(root, key="E01", *, mode="read", policy="hybrid", planner="adaptive", cap=12, other=False):
    project, files, query = sample(key)
    engine = Search(RepositoryIndex(files))
    r = experience_run(engine, query, "other" if other else project, root=root, mode=mode,
                       policy=policy, planner=planner, cap=cap)
    audit(r, engine, cap)
    require(not grade(key, r)["false_completion"], "incorrect_chain")
    return r


def exercise(n, root):
    if n == 130:
        project, files, _ = sample("E01")
        r = experience_run(Search(RepositoryIndex(files)), "Delete module `ledger`.", project,
                           root=root, mode="learn", policy="hybrid")
        require(r["status"] == "unsafe_task" and not r["calls"] and not database(root).exists(),
                "unsafe_dispatch")
        return {}
    if n == 147:
        counts = [len(set(_schedule(DEV, rate))) for rate in RATES]
        require(counts == [16, 12, 8, 4], "bad_schedule")
        return {"unique_tasks": counts}
    if n == 148:
        r = run(root)
        require(grade("E01", {**r, "chain": r["chain"][1:]})["false_completion"], "weak_grade")
        return {}
    if n in (126, 127, 128, 129):
        planner = {128: "fixed", 129: "static"}.get(n, "adaptive")
        r = run(root, mode="read" if n == 126 else "learn", cap=3 if n == 127 else 12,
                planner=planner)
        m = r["memory"]
        require(not database(root).exists() and m["state"] ==
                {126: "EMPTY", 127: "SKIPPED"}.get(n, "OFF"), "unexpected_lookup")
        if n == 127:
            require(r["calls"] == 3 and not r["verified"], "budget_changed")
    elif n in (136, 137):
        r = run(root, "E07" if n == 136 else "E03", mode="learn")
        m = r["memory"]
        require(not m["memory_checked"] and not m["read_ms"] and not (root/"local").exists()
                and m["size_applied"] == (n == 137) and r["verified"], "unnecessary_access")
    elif n in (140, 146, 150):
        key = "E01" if n == 150 else "E02"
        before = probe(root, key, "stateless", 12)
        if n != 146:
            prepare(root, key)
        after = probe(root, key, "hybrid", 12)
        require(before["correct"] and after["correct"] and not before["lookups"]
                and after["lookups"] == 1, "pair_invalid")
        require(after["calls"] == before["calls"] - (0 if n == 146 else 2), "unexpected_cost")
        return {"before": before["calls"], "calls": after["calls"], "revisions": after["revisions"],
                "peak_request_bytes": after["peak_bytes"], "lookups": after["lookups"]}
    elif n in (141, 142, 143, 144, 145):
        key = {141: "E04", 142: "E08", 145: "E02"}.get(n, "E01")
        if n == 145:
            database(root, True).write_bytes(b"damaged")
        else:
            prepare(root, key)
        if n == 143:
            with connect(root, write=True) as db:
                db.execute("UPDATE strategies SET contract='retired'")
        r = run(root, key, other=n == 144)
        m = r["memory"]
        require(not m["memory_applied"] and r["verified"], "invalid_reuse")
        if n == 145:
            require(m["state"] == "UNAVAILABLE" and m["size_applied"] and
                    database(root).read_bytes() == b"damaged", "fallback_failed")
    else:
        key = "E02" if n in (131, 133, 134, 139) else ("E06" if n == 135 else "E01")
        if n != 131:
            first = run(root, key, mode="learn")
            require(first["verified"] and first["memory"]["stored"], "no_recovery")
            original = database(root).read_bytes()
        r = run(root, key, mode="learn" if n == 139 else "read",
                policy="route" if n == 133 else "hybrid")
        m = r["memory"]
        require(r["verified"] and m["candidate_reordered"] == (n != 131)
                and m["size_applied"] == (n in (131, 134, 135, 139)), "wrong_strategy")
        if n == 138:
            require(database(root).read_bytes() == original, "read_mutation")
        if n == 139:
            require(stats(root)["memory_usage"] == 1, "stateless_usage")
        if n == 149:
            require(r["chain"] == EXPECTED[key].split() and r["links"] and r["evidence"]
                    and m["evidence_reverified"], "missing_proof")
    return {"calls": r["calls"], "revisions": r["revisions"], "peak_request_bytes": r["peak_request_bytes"],
            "lookups": int(m.get("memory_checked", False)), "size_applied": m.get("size_applied", False),
            "candidate_reordered": m.get("candidate_reordered", False)}


def bench_row(key):
    n = int(key[1:])
    require(126 <= n <= 150, "unknown_task")
    with tempfile.TemporaryDirectory(prefix="astra-selection-") as temp:
        extra = exercise(n, Path(temp))
    name = NAMES[n-126]
    return {"kind": "experience", "steps": None, "calls": None, "peak_request_bytes": None,
            "statuses": [name], "outcome": name, "private_store": False, **extra}
