"""Retrieve at most three typed hints. Never add stored text to a model request."""
import json
import time
from .evidence import ref_for
from .experience_extractor import goal_id
from .memory_policy import general_support
from .memory_profiler import timed
from .memory_schema import CONTRACT, MAX_HINT_BYTES, MAX_HINTS, digest
from .memory_validation import check, oversized, valid_now
from .protocol import require


class Advice:
    def __init__(self, hints=()):
        raw = json.dumps(hints, separators=(",", ":")).encode()
        require(len(hints) <= MAX_HINTS and len(raw) <= MAX_HINT_BYTES, "hint_limit")
        self.hints, self.applied = tuple(hints), []
        self.bytes = len(raw) if hints else 0

    def _use(self, hint):
        if hint["id"] not in self.applied:
            self.applied.append(hint["id"])

    def reorder(self, catalog, choices):
        if len(choices) < 2:
            return choices
        for hint in self.hints:
            for ref in choices:
                if valid_now(hint, catalog, ref, ("prefer_candidate",)):
                    if ref != choices[0]:
                        self._use(hint)
                    return [ref] + [r for r in choices if r != ref]
        return choices

    def narrow(self, catalog, ref):
        for hint in self.hints:
            if valid_now(hint, catalog, ref, ("prefer_symbol",)):
                self._use(hint)
                return True
        return False

    def summary(self):
        return {"retrieved": len(self.hints), "hint_bytes": self.bytes,
                "applied": [h["action"] for h in self.hints if h["id"] in self.applied],
                "suggestions": [{"action": h["action"], "scope": h["scope"], "score": h["score"]}
                                for h in self.hints]}


def preflight():
    return Advice([{"id": "size_check", "action": "prefer_symbol", "scope": "stateless",
                    "target": "", "score": 1.0}])


@timed("lookup")
def retrieve(db, engine, goal, project, mode, *, now=None):
    require(mode in ("exact", "general", "route"), "invalid_memory_policy")
    index = engine.index
    found = {}
    if now is None:
        now = int(time.time())
    require(type(now) is int and now >= 0, "invalid_clock")
    for r in db.execute("""SELECT * FROM strategies WHERE state='ACTIVE' AND snapshot=?
            ORDER BY goal=? DESC, updated DESC, id LIMIT 250""", (index.digest, goal_id(goal))):
        if mode == "route" and r["action"] != "prefer_candidate":
            continue
        if not check(db, r, index, goal, project, mode):
            continue
        # Validate the target against current symbols before ranking suggestions.
        matched = False
        for path, symbols in index.symbols.items():
            if r["action"] == "prefer_symbol" and not oversized(index, path):
                continue
            if any(digest(ref_for(path, s.name)) == r["target"] for s in symbols):
                matched = True
                break
        if not matched:
            continue
        same = r["goal"] == goal_id(goal)
        total, success = db.execute("""SELECT count(*),coalesce(sum(successful),0)
            FROM memory_usage WHERE suggestion=?""", (r["id"],)).fetchone()
        require(type(success) is int and 0 <= success <= total, "invalid_usage")
        age = max(0, now-r["updated"])
        score = (.25 * (r["intent"] == goal.intent) + .25 + (.20 if same else .12)
                 + .15 * (1+success)/(1+total) + .10 * min(1, (1+success)/3)
                 + .05 / (1+age//86400))
        hint = {"id": r["id"], "action": r["action"], "target": r["target"],
                "scope": "exact" if same else "related", "score": round(score, 5)}
        key = (r["action"], r["target"])
        if key not in found or found[key]["score"] < hint["score"]:
            found[key] = hint
    ranked = sorted(found.values(), key=lambda h: (-h["score"], h["id"]))[:MAX_HINTS]
    if (mode == "general" and len(ranked) < MAX_HINTS and not any(
            h["action"] == "prefer_symbol" for h in ranked)
            and any(oversized(index, p) for p in index.symbols) and general_support(db)):
        ranked.append({"id": digest(CONTRACT, "general"), "action": "prefer_symbol",
                       "scope": "general", "target": "", "score": .70})
    return Advice(ranked)
