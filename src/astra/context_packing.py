"""Budgeted selection over whole source lines. No guessed byte-to-token conversion."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from heapq import heapify, heappop, heappush

from .context_builder import _merge, byte_count
from .protocol import require

SHORT_SCOPE = 26
PER_FILE = 24
MAX_PICKS = 18
# Even a standalone, one-digit focused snippet must carry these fields.
MIN_FOCUS = byte_count(dict(start=1, end=1, text="", focus=1, role=""))


@dataclass(frozen=True, slots=True)
class Offer:
    match: object
    variants: tuple
    cost: int
    rank: int


def windows(u):
    """Offer a readable excerpt first, then the narrowest useful lines with their header."""
    a, b = u.start, u.end
    focus = (a, b)
    lo = u.head[0] if u.head else max(1, a - 3)
    hi = u.stop if u.head else min(u.stop, b + 3)
    header = [u.head] if u.head and u.head[1] - u.head[0] < 12 else []
    guard = [u.guard] if u.guard and u.guard[1] - u.guard[0] < 6 else []
    nearby = (max(lo, a - 4), min(hi, b + 5))
    if u.role == "class" or u.role == "import":
        nearby = focus
    elif u.head and hi - lo < SHORT_SCOPE:
        nearby = (lo, hi)
    elif u.head and u.role == "definition":
        nearby = (lo, min(hi, b + 7))
    proposals = [header + guard + [nearby], header + guard + [focus], [focus]]
    return tuple(dict.fromkeys(tuple(sorted(set(r))) for r in proposals))


class _LineView:
    """Split once per selected file for a single packing pass, then discard."""
    def __init__(self, index, hits):
        self.sources = {h.path: index.files[h.path].split("\n") for h in hits}

    def lines(self, path, start, end):
        rows = self.sources[path]
        require(1 <= start <= end <= len(rows), "invalid_range")
        return "\n".join(rows[start - 1:end])


def offers(index, hits, scored, use_cost=True):
    orders = {h.path: i for i, h in enumerate(hits)}
    seen, per_path = set(), defaultdict(int)
    chosen = []
    for item in scored:
        u = item.unit
        if per_path[u.path] >= PER_FILE:
            continue
        variants = windows(u)
        key = (u.path, u.start, u.end)
        if key in seen:
            continue
        seen.add(key)
        per_path[u.path] += 1
        cost = byte_count(_merge(index, u.path, variants[0], ())) if use_cost else 0
        chosen.append(Offer(item, variants, cost, orders[u.path]))
    return chosen


def _priority(offer, policy, covered, counts, served):
    item, u = offer.match, offer.match.unit
    if policy.packing == "P0":
        return -counts[u.path], -offer.rank, item.score
    if policy.packing == "P1":
        return (item.score,)
    if policy.packing == "P2":
        return (item.score / max(1, offer.cost),)
    require(policy.packing == "P3", "unknown_packing")
    bonus = min(24, 4 * len(item.coverage - covered))
    penalty = 0
    if policy.diversity:
        penalty = min(12, 4 * served[u.path, u.owner])
    return ((item.score + bonus - penalty) / (1 + offer.cost / 2200),)


def _next(choices, policy, covered, counts, served):
    """Lazy maximum with stable ties. Every key is an upper bound until recomputed."""
    def key(i):
        values = _priority(choices[i], policy, covered, counts, served)
        return (*(-v for v in values), i)

    queue = [key(i) for i in range(len(choices))]
    heapify(queue)
    while queue:
        old = heappop(queue)
        i = old[-1]
        if queue and policy.packing in ("P0", "P3"):
            # Coverage only grows. A path count or an owner penalty only increases.
            new = key(i)
            if new > queue[0]:
                heappush(queue, new)
                continue
        yield choices[i]


def _entry(index, hit, plans):
    """Merge first, then charge for the actual serialized spans including provenance."""
    item = _merge(index, hit.path, [span for _, spans in plans for span in spans], hit.reasons)
    for part in item["snippets"]:
        for candidate, _ in plans:
            u = candidate.unit
            if part["start"] <= u.start <= part["end"]:
                part["focus"] = u.start
                part["role"] = u.role
                if u.owner:
                    part["symbol"] = u.owner
                break
    return item


def _cannot_add(lines, offer, previous, slack):
    """Bound only isolated insertions. Merging existing spans may recover metadata bytes."""
    u = offer.match.unit
    if slack >= MIN_FOCUS + len(u.role) + len(lines.sources[u.path][u.start - 1]):
        return False  # A character count is only a lower bound on encoded size.
    if previous:
        # Every narrower variant is contained in the first. A touching range, even
        # a shared header, needs the full merge and exact byte calculation.
        for a, b in offer.variants[0]:
            for span in previous["snippets"]:
                if a <= span["end"] + 1 and b >= span["start"] - 1:
                    return False
    return True


def pack(index, hits, scored, policy, limit, clipped=(), trace=None):
    require(2 <= limit <= 8192, "evidence_budget")
    lines = _LineView(index, hits)
    remaining = offers(lines, hits, scored, policy.packing in ("P2", "P3"))
    by_path = {h.path: h for h in hits}
    used, planned = {}, defaultdict(list)
    sizes, current = {}, 2
    counts, served, covered = defaultdict(int), defaultdict(int), set()
    short, dropped, selections = False, 0, 0
    peak = scored[0].score if scored else 0
    if trace is not None:
        trace["choices"] = []
    for offer in _next(remaining, policy, covered, counts, served):
        if selections >= MAX_PICKS:
            break
        item = offer.match
        u = item.unit
        path = u.path
        if any(s["start"] <= u.start and u.end <= s["end"]
               for s in used.get(path, {}).get("snippets", ())):
            continue
        if item.score * 5 < peak and selections >= 4:
            continue
        # Stop paying for weak signals after the most useful excerpts have been included.
        if item.score * 2 < peak and current > 5400:
            continue
        # Bytes of every other file are unchanged. JSON arrays use exactly one comma per join.
        fixed = current - sizes.get(path, 0) + int(bool(used) and path not in used)
        variants = (() if _cannot_add(lines, offer, used.get(path), limit - current)
                    else offer.variants)
        for level, spans in enumerate(variants):
            proposals = planned[path] + [(item, spans)]
            entry = _entry(lines, by_path[path], proposals)
            size = byte_count(entry)
            if fixed + size <= limit:
                short |= level > 0
                used[path], sizes[path], current = entry, size, fixed + size
                planned[path] = proposals
                selections += 1
                counts[path] += 1
                served[path, u.owner] += 1
                covered.update(item.coverage)
                if trace is not None:
                    trace["choices"].append((path, u.start, item.score, item.reasons, level))
                break
        else:
            dropped += 1
            if trace is not None:
                trace["budget"].update((path, n) for a, b in offer.variants[0]
                                       for n in range(a, b + 1))
    rows = [used[h.path] for h in hits if h.path in used]
    data = dict(profile="micro", limit=8192, bytes=byte_count(rows), evidence=rows,
                sampled=True, narrowed=short, rejected_for_size=dropped,
                scan_clipped=list(clipped), status="partial" if rows else "no_match")
    require(data["bytes"] == current <= limit, "evidence_budget")
    return data
