"""Opt-in statement selection over one immutable, already ranked snapshot."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .context_builder import byte_count
from .context_candidates import collect
from .context_intent import interpret
from .context_packing import pack
from .context_scoring import POLICIES, score
from .protocol import parse_object, require
from .relevance import Hit, Search
from .repo_evidence import packet, render
from .repo_provider import Observation, source_path
from .retrieval_router import ARMS, Ranking

VERSION = "astra.repo-brief.v2"
DEFAULT_OPTION = "no-intent"
PROMPT_LIMIT = 12 * 1024


@dataclass(frozen=True)
class FixedInput:
    """Internal packet adapter. A reduction in the evidence budget never re-ranks files."""
    index: object
    graph: object
    query: str
    ranking: Ranking
    value: dict | None = None

    def select(self, arm):
        require(self.ranking.requested == arm, "sample_mismatch")
        return self.ranking

    def context(self, arm, profile):
        require(profile == "micro" and self.value is not None, "unknown_budget")
        self.select(arm)
        return self.value


def _prepare(index, query, graph, ranking, variant, trace):
    require(variant in POLICIES, "unknown_builder")
    hits = ranking.hits[:5]
    require(len({h.path for h in hits}) == len(hits), "duplicate_candidate")
    for hit in hits:
        source_path(index, hit.path)
    policy = POLICIES[variant]
    intent = interpret(query)
    skipped = {}
    units, clipped = collect(index, hits, intent, sparse=trace is None,
                             graph=graph if policy.relations else None, skipped=skipped)
    scored = score(units, graph, hits, intent, policy, skipped=sum(skipped.values()))
    if trace is not None:
        trace.update(ranked={h.path for h in hits}, budget=set(),
                     offered={(u.path, n) for u in units for n in range(u.start, u.end + 1)},
                     intents=sorted(intent.kinds), candidates=len(units), scored=len(scored))
        scores = {(s.unit.path, s.unit.start, s.unit.end, s.unit.role): s for s in scored}
        trace["statements"] = []
        for u in units:
            match = scores.get((u.path, u.start, u.end, u.role))
            trace["statements"].append(dict(path=u.path, start=u.start, end=u.end, role=u.role,
                score=match.score if match else 0, reasons=match.reasons if match else ()))
    return hits, policy, scored, clipped


def brief(project, router, arm, profile="micro", *, variant=DEFAULT_OPTION, trace=None):
    """Charge the actual evidence array and bound the final consumer payload separately."""
    require(profile == "micro", "v2_micro_required")
    project.check()
    index = project.index
    require(router.index is index, "snapshot_changed")
    ranking = router.select(arm)
    hits, policy, scored, clipped = _prepare(index, router.query, router.graph, ranking,
                                             variant, trace)
    limit = 8192
    for _ in range(6):
        if trace is not None:
            trace["budget"].clear()
        ctx = pack(index, hits, scored, policy, limit, clipped, trace)
        given = FixedInput(index, router.graph, router.query, ranking, ctx)
        # packet verifies the snapshot, reasons, byte count and every source span.
        # Only envelope metadata changes below. Preserve the verified evidence verbatim.
        out = packet(project, given, arm, profile)
        # Keep the in-memory v2 object identical to its decoded wire representation.
        out["imports"] = [list(pair) for pair in out["imports"]]
        # Retain the original signals even for a ranked path with no selected snippets.
        out.update(schema=VERSION, builder=variant, rank_signals=[list(h.reasons) for h in hits])
        over = byte_count(out) + 1 - PROMPT_LIMIT
        if over <= 0:
            return out
        if not ctx["evidence"]:
            break
        limit = max(2, ctx["bytes"] - over - 32)
    require(False, "handoff_limit")


def replay(project, text, digest):
    """Offline, byte-exact replay of a trusted v2 prompt. Never call an external provider."""
    require(type(text) is str and len(text) <= PROMPT_LIMIT and
            len(text.encode()) <= PROMPT_LIMIT and hashlib.sha256(text.encode()).hexdigest()
            == digest, "sample_digest")
    original = parse_object(text)
    require(original.get("schema") == VERSION and original.get("source") == project.identity(),
            "sample_mismatch")
    arm = original.get("requested")
    paths, signals = original.get("ranked"), original.get("rank_signals")
    require(arm in ARMS and type(paths) is list and type(signals) is list and
            len(paths) == len(signals) <= 5 and
            all(type(s) is list and all(type(x) is str for x in s) for s in signals),
            "missing_rank_signals")
    hits = tuple(Hit(source_path(project.index, p), 0, tuple(why))
                 for p, why in zip(paths, signals))
    query, mode, why = original.get("question"), original.get("used"), original.get("reason")
    fallback = original.get("fallback")
    require(type(fallback) is bool and type(why) is str and mode in ARMS and
            isinstance(original.get("builder"), str), "sample_mismatch")
    observed = Observation(project.index.digest, query, (), why) if fallback else None
    ranking = Ranking(arm, mode, hits, why, observed)
    fixed = FixedInput(project.index, Search(project.index).graph, query, ranking)
    out = brief(project, fixed, arm, variant=original["builder"])
    require(render(out, "prompt") + "\n" == text, "sample_mismatch")
    return out
