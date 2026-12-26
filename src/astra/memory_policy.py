"""Bounded admission policy. One recovery can support one rule once per origin."""
from .memory_schema import ACTIONS, CONTRACT, STATES, digest, rule_id
from .memory_profiler import timed
from .protocol import require


def eligible(db, row):
    if (type(row["updated"]) is not int or row["updated"] < 0 or
            any(type(row[k]) is not str or len(row[k]) != 64 for k in
                ("id", "project", "snapshot", "goal", "target"))):
        return False
    if (row["state"] != "ACTIVE" or row["contract"] != CONTRACT or row["action"] not in ACTIONS
            or row["id"] != rule_id(row["snapshot"], row["goal"], row["action"], row["target"])):
        return False
    origin = digest(row["project"], row["snapshot"], row["goal"])
    result = db.execute("""SELECT r.proof,r.run FROM evidence_refs r JOIN episodes e ON e.run=r.run
        WHERE r.strategy=? AND r.origin=? AND e.outcome='completed' AND e.revisions>0
        AND e.snapshot=? AND e.goal=? AND e.project=? AND e.intent=? AND length(r.proof)=128""",
        (row["id"], origin, row["snapshot"], row["goal"], row["project"], row["intent"])).fetchone()
    if (result is None or type(result["proof"]) is not str
            or type(result["run"]) is not str or len(result["run"]) != 32
            or any(c not in "0123456789abcdef" for c in result["run"] + result["proof"])):
        return False
    proof = result["proof"]
    return proof[64:] == digest(CONTRACT, row["id"], origin, result["run"], proof[:64])


@timed("record")
def record(db, episode):
    e = episode
    require(not e.lessons or e.outcome == "completed", "ineligible_episode")
    inserted = db.execute("""INSERT INTO episodes VALUES(?,?,?,?,?,?,?,?,?)
        ON CONFLICT(run) DO NOTHING""",
        (e.run, e.project, e.snapshot, e.goal, e.intent, e.outcome, e.calls, e.revisions, e.created))
    if not inserted.rowcount:
        return False
    for cause, condition in e.failures:
        key = digest(condition, cause)
        db.execute("""INSERT INTO failures VALUES(?,?,?,1,?)
            ON CONFLICT(id) DO UPDATE SET occurrences=occurrences+1,last_run=excluded.last_run""",
            (key, condition, cause, e.run))
    for key, action, target, proof in e.lessons:
        require(action in ACTIONS and key == rule_id(e.snapshot, e.goal, action, target)
                and e.revisions and e.failures, "invalid_strategy")
        db.execute("""INSERT INTO strategies VALUES(?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO NOTHING""",
            (key, e.project, e.snapshot, e.goal, e.intent, action, target, CONTRACT, "CANDIDATE", e.created))
        sealed = proof + digest(CONTRACT, key, e.origin, e.run, proof)
        db.execute("""INSERT INTO evidence_refs VALUES(?,?,?,?)
            ON CONFLICT(strategy,origin) DO NOTHING""", (key, e.run, e.origin, sealed))
        db.execute("UPDATE strategies SET state='VALIDATED' WHERE id=? AND state='CANDIDATE'", (key,))
        db.execute("UPDATE strategies SET state='ACTIVE' WHERE id=? AND state='VALIDATED'", (key,))
        if action == "prefer_candidate":
            dispute_duplicates(db)
    for suggestion in set(e.usage):
        ok = int(e.outcome == "completed")
        db.execute("INSERT INTO memory_usage VALUES(?,?,1,?)", (e.run, suggestion, ok))
        if not ok:
            db.execute("UPDATE strategies SET state='DISPUTED' WHERE id=? AND state='ACTIVE'",
                       (suggestion,))
    return True


def dispute_duplicates(db):
    db.execute("""UPDATE strategies SET state='DISPUTED' WHERE action='prefer_candidate'
        AND state='ACTIVE' AND EXISTS (SELECT 1 FROM strategies x WHERE
        x.snapshot=strategies.snapshot AND x.goal=strategies.goal
        AND x.action='prefer_candidate' AND x.target<>strategies.target
        AND x.state IN ('ACTIVE','DISPUTED'))""")


def general_support(db):
    """Stream independent, verified sources. A majority cannot bypass a recorded dispute."""
    origins, projects = set(), set()
    for row in db.execute("SELECT * FROM strategies WHERE action='prefer_symbol' ORDER BY id LIMIT 250"):
        if row["state"] in ("DISPUTED", "QUARANTINED"):
            return False
        if eligible(db, row):
            origins.add(digest(row["project"], row["snapshot"], row["goal"]))
            projects.add(row["project"])
    failed = db.execute("""SELECT 1 FROM memory_usage WHERE suggestion=?
        AND successful=0 LIMIT 1""", (digest(CONTRACT, "general"),)).fetchone()
    return not failed and len(origins) >= 3 and len(projects) >= 2


def integrity(db):
    for row in db.execute("SELECT * FROM strategies LIMIT 251"):
        require(row["state"] in STATES, "invalid_state")
        if row["state"] == "ACTIVE":
            require(eligible(db, row), "invalid_strategy")
