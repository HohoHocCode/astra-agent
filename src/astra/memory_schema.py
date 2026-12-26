"""Closed local format. No query text, code, tool payloads or credentials."""
import hashlib
import json

from .plan_schema import CONTEXT, TOOL_BYTES, VERSION

SCHEMA = "astra.experience.v1"
MAX_DB = 16 * 1024 * 1024
EPISODES, STRATEGIES, FAILURES = 1000, 250, 250
MAX_HINTS, MAX_HINT_BYTES = 3, 2048
ACTIONS = ("prefer_candidate", "prefer_symbol")
STATES = ("CANDIDATE", "VALIDATED", "ACTIVE", "STALE", "DISPUTED", "QUARANTINED", "ARCHIVED")


def digest(*values):
    return hashlib.sha256(json.dumps(values, ensure_ascii=True, separators=(",", ":"),
                                     sort_keys=True).encode()).hexdigest()


CONTRACT = digest(VERSION, "planning-reads-v1", TOOL_BYTES, CONTEXT, SCHEMA)
DDL = (
    """CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)""",
    """CREATE TABLE episodes (
        run TEXT PRIMARY KEY, project TEXT NOT NULL, snapshot TEXT NOT NULL,
        goal TEXT NOT NULL, intent TEXT NOT NULL, outcome TEXT NOT NULL,
        calls INTEGER NOT NULL CHECK(calls BETWEEN 0 AND 12),
        revisions INTEGER NOT NULL CHECK(revisions BETWEEN 0 AND 2),
        created INTEGER NOT NULL)""",
    """CREATE TABLE strategies (
        id TEXT PRIMARY KEY, project TEXT NOT NULL, snapshot TEXT NOT NULL,
        goal TEXT NOT NULL, intent TEXT NOT NULL, action TEXT NOT NULL,
        target TEXT NOT NULL, contract TEXT NOT NULL, state TEXT NOT NULL,
        updated INTEGER NOT NULL)""",
    """CREATE TABLE evidence_refs (
        strategy TEXT NOT NULL REFERENCES strategies(id),
        run TEXT NOT NULL REFERENCES episodes(run), origin TEXT NOT NULL,
        proof TEXT NOT NULL, PRIMARY KEY(strategy, origin))""",
    """CREATE TABLE failures (
        id TEXT PRIMARY KEY, condition TEXT NOT NULL, cause TEXT NOT NULL,
        occurrences INTEGER NOT NULL, last_run TEXT NOT NULL REFERENCES episodes(run))""",
    """CREATE TABLE memory_usage (
        run TEXT NOT NULL REFERENCES episodes(run), suggestion TEXT NOT NULL,
        applied INTEGER NOT NULL, successful INTEGER NOT NULL, PRIMARY KEY(run, suggestion))""",
    "CREATE INDEX by_snapshot ON strategies(snapshot, goal, state)",
    "CREATE INDEX by_rule ON strategies(action, state, contract)",
    "CREATE INDEX by_run ON evidence_refs(run)",
)


def rule_id(snapshot, goal, action, target):
    return digest(snapshot, goal, action, target)
