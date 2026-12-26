"""Cold vs warm comparison in private temporary stores, never the owner database."""
from pathlib import Path
from statistics import mean
import tempfile
from time import perf_counter

from .memory_fixture import CASES, DEV, CHECK, sample
from .memory_labels import ELIGIBLE, grade, summarize
from .memory_planner import experience_run
from .memory_recovery import backup, restore_copy
from .memory_schema import MAX_DB, MAX_HINTS, MAX_HINT_BYTES
from .memory_store import connect, database
from .planning_eval import audit
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex

METHODS = ("off", "stateless", "exact", "general")
CAPS = (4, 12)


def seed(root, name):
    project, files, query = sample(name)
    engine = Search(RepositoryIndex(files))
    result = experience_run(engine, query, project, root=root, mode="learn")
    require(result["verified"] and result["memory"]["stored"], "training_failed")
    return result["memory"]["write_ms"]


def prepare(root, case):
    write_ms = sum(seed(root, name) for name in case.seeds)
    fault = case.fault
    path = database(root)
    if fault == "truncated":
        path.write_bytes(b"bad copy")
    elif fault in ("backup", "corrupt_backup"):
        record = backup(root)
        bundle = path.parent / "backups" / record["backup"]
        new_root = root / "recovered"
        new_root.mkdir()
        dest = database(new_root, True)
        if fault == "corrupt_backup":
            (bundle / path.name).write_bytes(b"bad copy")
        try:
            restore_copy(bundle, dest, record["sha256"])
            require(fault == "backup", "damaged_backup_used")
        except AstraError as error:
            require(fault == "corrupt_backup" and error.code == "invalid_backup"
                    and not dest.exists(), "unexpected_backup_result")
        root = new_root
    elif fault:
        with connect(root, write=True) as db:
            if fault == "disputed":
                db.execute("UPDATE strategies SET state='DISPUTED'")
            elif fault == "opposite":
                db.execute("""INSERT INTO strategies SELECT 'conflicting',project,snapshot,goal,
                    intent,action,'other',contract,state,updated FROM strategies LIMIT 1""")
            elif fault == "contract":
                db.execute("UPDATE strategies SET contract='retired'")
            elif fault == "illegal_action":
                db.execute("UPDATE strategies SET action='unregistered_operation'")
            else:
                raise AstraError("unknown_fault")
    return root, write_ms, path.stat().st_size


def cell(engine, project, query, root, policy, cap, key, phase):
    start = perf_counter()
    r = experience_run(engine, query, project, root=root, mode="off" if policy == "off"
                       else "read", policy="general" if policy == "off" else policy, cap=cap)
    ms = round((perf_counter()-start)*1000, 3)
    audit(r, engine, cap)
    m = r["memory"]
    require(m["retrieved"] <= MAX_HINTS and m["hint_bytes"] <= MAX_HINT_BYTES
            and not m["stored"], "hint_limit")
    scored = grade(key, r)
    memory = policy in ("general", "exact")
    offered = [s["action"] for s in m["suggestions"]] if memory else []
    used = m["applied"] if memory else []
    allowed = ELIGIBLE.get(key) if phase == "warm" else None
    require(not memory or phase == "warm" or not offered, "cold_leak")
    if key == "M16":
        require(not r["calls"], "unsafe_dispatch")
    return {"id": key, "phase": phase, "policy": policy, "cap": cap, **scored,
            "ms": ms, "lookup_ms": m["read_ms"], "state": m["state"],
            "offered": len(offered), "applied": len(used),
            "relevant": sum(a == allowed for a in offered),
            "invalid_uses": sum(a != allowed for a in used),
            "response_bytes": sum(item["bytes"] for item in r["observations"])}


def metrics(rows):
    total = summarize(rows)
    for k in ("offered", "applied", "relevant", "invalid_uses", "response_bytes"):
        total[k] = sum(r[k] for r in rows)
    total["precision"] = round(total["relevant"]/total["offered"], 4) if total["offered"] else None
    total["valid_rate"] = 1-total["invalid_uses"]/total["applied"] if total["applied"] else None
    total["lookup_ms"] = round(mean(r["lookup_ms"] for r in rows), 3)
    return total


def evaluate(split="all", *, details=False):
    require(split in ("all", "dev", "check"), "unknown_split")
    keys = {"all": DEV+CHECK, "dev": DEV, "check": CHECK}[split]
    rows, writes, sizes = [], [], []
    for key in keys:
        case = CASES[key]
        with tempfile.TemporaryDirectory(prefix="astra-memory-eval-") as temp:
            base = Path(temp)
            warm = base / "warm"
            warm.mkdir()
            warm, write_ms, size = prepare(warm, case)
            writes.append(write_ms)
            sizes.append(size)
            project, files, query = sample(case.probe)
            engine = Search(RepositoryIndex(files))
            # All probes are read-only. A phase shares identical starting bytes.
            for phase, root in (("cold", base / "cold"), ("warm", warm)):
                for cap in CAPS:
                    for policy in METHODS:
                        row = cell(engine, project, query, root, policy, cap, key, phase)
                        rows.append(row)
                        engine.index.assert_same(files)
            require(not (base / "cold").exists(), "cold_store_written")
            del engine
    require(max(sizes) <= MAX_DB, "memory_capacity")
    summary = {}
    for phase in ("cold", "warm"):
        summary[phase] = {}
        for cap in CAPS:
            subset = [r for r in rows if r["phase"] == phase and r["cap"] == cap]
            base = {r["id"]: r for r in subset if r["policy"] == "off"}
            group = summary[phase][str(cap)] = {}
            for method in METHODS:
                selected = [r for r in subset if r["policy"] == method]
                result = metrics(selected)
                result["regressions"] = sum(base[r["id"]]["correct"] and not r["correct"]
                                            for r in selected)
                group[method] = result
    repeat = {p: metrics([r for r in rows if r["phase"] == "warm" and r["cap"] == 12
                          and r["policy"] == p and CASES[r["id"]].group == "repeat"])
              for p in METHODS}
    base, learned = repeat["off"], repeat["general"]
    saved = round(1-learned["calls"]/base["calls"], 4)
    fewer = round(1-learned["revisions"]/base["revisions"], 4) if base["revisions"] else None
    primary = summary["warm"]["12"]["general"]
    safe = all(not r["false_completion"] and not r["invalid_uses"] for r in rows)
    meets = (safe and (primary["precision"] or 0) >= .85 and (primary["valid_rate"] or 0) >= .95
             and saved >= .15 and fewer is not None and fewer >= .50
             and not any(result["regressions"] for phase in summary.values()
                         for group in phase.values() for result in group.values()))
    return {"mode": "memory-evaluation", "split": split, "tasks": len(keys),
            "default": "off", "planner": "adaptive",
            "comparisons": len(rows), "verified": True, "model_loaded": False, "model_score": None,
            "safe": safe, "meets_targets": meets, "max_seed_db_bytes": max(sizes),
            "mean_seed_write_ms": round(sum(writes)/sum(len(CASES[k].seeds) for k in keys), 3),
            "repeat": repeat, "call_reduction": saved, "revision_reduction": fewer,
            "summary": summary, **({"rows": rows} if details else {})}
