"""One cold task per project. Retain only its internally extracted episode in RAM."""
from dataclasses import asdict
from time import perf_counter

from .experience_extractor import extract, goal_id
from .memory_policy import record
from .memory_retrieval import preflight
from .memory_schema import digest
from .memory_session import MemorySession
from .planning_engine import execute
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_understanding import understand


def learn(data, state):
    start = perf_counter()
    project, query = data["project"], data["query"]
    engine = Search(RepositoryIndex(data["files"]))
    goal = understand(query)
    episode = None
    with MemorySession(state, "session") as session:
        with session.access() as db:
            require(db is None, "warm_learning_state")
        report = execute(engine, query, "adaptive", 12, advice=preflight())
        audit(report, engine, 12)
        engine.index.assert_same(data["files"])
        if goal.intent not in ("unknown", "unsafe"):
            experience = extract(engine, query, project, report)
            with session.access(write=True) as db:
                require(record(db, experience), "learning_record_failed")
            episode = asdict(experience)
    require(session.cleanup_verified, "learning_session_leak")
    return episode, report, (perf_counter() - start)*1000


def bind(data, episode):
    goal = understand(data["query"])
    if episode is None:
        require(goal.intent in ("unsafe", "unknown"), "missing_learning_episode")
    else:
        require(goal.intent not in ("unsafe", "unknown")
                and episode["project"] == digest(data["project"])
                and episode["snapshot"] == RepositoryIndex(data["files"]).digest
                and episode["goal"] == goal_id(goal) and episode["intent"] == goal.intent
                and not episode["usage"], "learning_origin_mismatch")
    return digest(data["project"], data["files"], data["query"], episode)


def prepare(items, state):
    bank = {}
    for key, data in items.items():
        episode, report, ms = learn(data, state)
        bank[key] = (episode, bind(data, episode), report, ms)
    return bank


def observation(data, stored, history, order, arm):
    require(history in ("learned", "controlled") and type(order) is int and order in (0, 1),
            "invalid_history_request")
    result = {name: data[name] for name in ("project", "files", "query")}
    if arm == "stateless":
        result.update(source="empty")
    elif history == "controlled":
        result.update(source="controlled", route=data["route"], seed=data["seed"])
    else:
        episode, binding, _, _ = stored
        require(binding == digest(data["project"], data["files"], data["query"], episode),
                "altered_learning_episode")
        result.update(source="learned", episode=episode)
    # Match the transport reply even for an empty history or a refusal.
    result.update(order=order, history=history)
    return result


def summarize(bank, keys):
    records = [bank[k] for k in keys]
    episodes = [episode for episode, *_ in records if episode is not None]
    strategies = sum(any(action == "prefer_candidate" for _, action, *_ in e["lessons"])
                     for e in episodes)
    return {"cold_runs": len(records), "episodes": len(episodes),
            "calls": sum(report["calls"] for _, _, report, _ in records),
            "with_lessons": sum(bool(e["lessons"]) for e in episodes),
            "with_route": strategies, "route_coverage": round(strategies/len(records), 4),
            "learning_ms": round(sum(r[-1] for r in records), 3)}
