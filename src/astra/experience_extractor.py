"""Derive closed strategy records from completed and independently checked recoveries."""
from dataclasses import dataclass
import secrets
import time

from .evidence import Catalog, Ledger
from .memory_schema import CONTRACT, digest, rule_id
from .plan_verifier import corroborate
from .protocol import require
from .task_understanding import understand


@dataclass(frozen=True)
class Experience:
    run: str
    project: str
    snapshot: str
    goal: str
    intent: str
    outcome: str
    calls: int
    revisions: int
    lessons: tuple
    failures: tuple
    usage: tuple
    created: int

    @property
    def origin(self):
        return digest(self.project, self.snapshot, self.goal)


def goal_id(goal):
    return digest(goal.intent, goal.anchors)


def extract(engine, query, project, report, *, applied=()):
    """All arguments come from a local run. No user-supplied report deserializer."""
    goal = understand(query)
    require(report["intent"] == goal.intent and goal.intent not in ("unsafe", "unknown")
            and report["policy"] == "adaptive" and not report["files_written"]
            and not report["model_loaded"], "ineligible_episode")
    require(report["status"] in ("completed", "insufficient_evidence", "budget_exhausted",
                                 "no_progress"), "ineligible_episode")
    index = engine.index
    index.assert_same(index.files)
    fingerprint = goal_id(goal)
    rows = {o["step"]: o for o in report["observations"]}
    require(len(rows) == len(report["observations"]) <= report["calls"] <= 12 and
            report["revisions"] == len(report["changes"]) <= 2, "invalid_trace")
    done = report["status"] == "completed"
    require(done == report["verified"], "unverified_objective")
    lessons, failures = [], []
    if done:
        book = Ledger(Catalog(engine), query)
        for evidence in report["evidence"]:
            step, ref = evidence["step"], evidence["ref"]
            source = book.catalog.source(ref)
            require(step in rows and rows[step]["status"] == "ok"
                    and rows[step]["action"] in ("read_scope", "read_symbol")
                    and rows[step]["arguments"] == {"ref": ref}
                    and all(evidence.get(k) == v for k, v in source.items() if k != "text"),
                    "invalid_evidence")
            book.add(step, source)
        corroborate(goal, book, report["chain"], report["links"])
        for change in report["changes"]:
            cause = change["reason"]
            require(cause in ("output_limit", "insufficient_evidence"), "invalid_recovery")
            old = next(iter(change["replaced"]))
            new = change["replaced"][old]
            require(old in rows and new in rows, "invalid_recovery")
            if new not in book.records:
                continue  # A later revision superseded this recovery.
            previous, after = rows[old], rows[new]
            ref = book.records[new].source["ref"]
            if ref not in report["chain"]:
                continue
            if cause == "output_limit":
                require(previous["action"] == "read_scope" and previous["status"] == cause
                        and previous["arguments"] == {"ref": ref}
                        and after["action"] == "read_symbol", "invalid_recovery")
                action = "prefer_symbol"
            else:
                require(previous["status"] == "ok" and previous["action"] in ("read_scope", "read_symbol")
                        and previous["arguments"].get("ref") != ref, "invalid_recovery")
                action = "prefer_candidate"
            target = digest(ref)
            identity = rule_id(index.digest, fingerprint, action, target)
            lessons.append((identity, action, target, digest(CONTRACT, identity, index.digest,
                                                            report["chain"], report["links"])))
            failures.append((cause, digest(previous["arguments"])))
    elif rows:
        failures.append((report["status"], digest(report["intent"], index.digest)))
    return Experience(secrets.token_hex(16), digest(project), index.digest, fingerprint,
                      goal.intent, report["status"], report["calls"], report["revisions"],
                      tuple(lessons), tuple(failures), tuple(applied), int(time.time()))
