"""Fold duplicate observations at admission and retire invalid rules explicitly."""
from .memory_policy import dispute_duplicates, eligible, general_support
from .memory_schema import CONTRACT, STATES
from .memory_store import connect, verify_db


def consolidate(root):
    with connect(root, write=True) as db:
        verify_db(db)
        dispute_duplicates(db)
        for row in db.execute("SELECT * FROM strategies ORDER BY id LIMIT 250"):
            state = row["state"]
            new = state
            if state not in STATES or state == "DISPUTED":
                new = "QUARANTINED"
            elif state == "ACTIVE":
                if row["contract"] != CONTRACT:
                    new = "STALE"
                elif not eligible(db, row):
                    new = "QUARANTINED"
            if state != new:
                db.execute("UPDATE strategies SET state=? WHERE id=?", (new, row["id"]))
        return {"status": "CONSOLIDATED", "general_symbol_rule": general_support(db),
                "states": dict(db.execute("SELECT state,count(*) FROM strategies GROUP BY state"))}
