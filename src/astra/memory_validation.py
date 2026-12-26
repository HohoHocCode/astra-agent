"""An active record is only a candidate until current conditions match."""
from .experience_extractor import goal_id
from .memory_policy import eligible
from .memory_profiler import timed
from .memory_schema import digest
from .plan_schema import TOOL_BYTES


def oversized(index, path):
    # Conservative lower bound on a scope reply, including no serialized overhead.
    return len(index.files[path].encode()) > TOOL_BYTES


@timed("validation")
def check(db, row, index, goal, project, mode):
    if not eligible(db, row):
        return False
    if row["snapshot"] != index.digest or row["project"] != digest(project):
        return False
    same = row["goal"] == goal_id(goal)
    if row["action"] == "prefer_candidate":
        return same and goal.traversal and db.execute("""
            SELECT count(*) FROM strategies WHERE snapshot=? AND goal=?
            AND action='prefer_candidate' AND state IN ('ACTIVE','DISPUTED')""",
            (index.digest, row["goal"])).fetchone()[0] == 1
    return same or (mode == "general" and row["intent"] == goal.intent)


def valid_now(hint, catalog, ref, actions):
    if ref not in catalog.rows or hint["action"] not in actions:
        return False
    if hint["target"] and digest(ref) != hint["target"]:
        return False
    if hint["action"] == "prefer_symbol":
        return oversized(catalog.index, catalog.rows[ref][0])
    return hint["action"] == "prefer_candidate" and bool(hint["target"])
