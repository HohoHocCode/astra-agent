"""External Y grading. Worker data never includes labels, keys or comparison outcomes."""
from collections import Counter
from math import isfinite

from .evidence import Catalog
from .generalization_labels import label
from .generalization_registry import ARMS, CAPS, POLICIES
from .memory_schema import digest
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_grader import attribution, grade_input
from .task_understanding import matches, understand


def _behavior(row):
    return tuple(row[k] for k in ("status", "first", "chain", "calls", "revisions", "correct"))


def cold_check(items, bank):
    for key, data in items.items():
        _, _, report, ms = bank[key]
        raw = dict(report=report, ms=ms, index_checks=0, applied=False)
        row = grade_input(key, 12, 0, "stateless", raw, data, label(key))
        require(not row["chain"] or row["correct"], "unverified_learning_answer")


def signal_case(data, cap, hybrid, original, catalog):
    if cap != 4 or not hybrid["applied"]:
        return None
    goal = understand(data["query"])
    if goal.intent != "trace_execution" or len(goal.anchors) != 2:
        return None
    starts, targets = [[r for r in catalog.rows if matches(r, anchor)] for anchor in goal.anchors]
    if len(starts) != 2 or len(targets) != 1:
        return None
    refs = original["first"], hybrid["first"]
    require(set(refs) == set(starts), "unmatched_route_choice")
    return "".join("1" if (ref, targets[0]) in catalog.edges else "0" for ref in refs)


def check_signal(cell, code):
    for arm in POLICIES:
        lookups = 0 if code is None else 2 if arm in ("index", "candidate") else 1
        require(cell[arm]["index_checks"] == lookups, "signal_cost_mismatch")
        block = {"index": False, "candidate": code == "10",
                 "original_only": code in ("10", "11"),
                 "hint_only": code in ("00", "10")}[arm]
        expected = cell["stateless" if block else "hybrid"]
        require(cell[arm]["applied"] == expected["applied"] and
                _behavior(cell[arm]) == _behavior(expected), "route_decision_mismatch")


def check_source(data, episode, row, target, retrieved):
    """Bind a reported retrieval to the actual episode, including suppressed hints."""
    require(retrieved == (target is not None), "unbound_retrieval")
    if not retrieved:
        return
    if row["history"] == "learned":
        lessons = episode["lessons"] if episode else []
        allowed = [t for _, action, t, _ in lessons if action == "prefer_candidate"]
    else:
        current = data["seed"] is None or data["seed"] == data["files"]
        allowed = [digest(data["route"])] if current and data["route"] else []
    require(allowed == [target] and row["arm"] != "stateless"
            and (not row["applied"] or digest(row["first"]) == target),
            "unbound_retrieval")


class Audit:
    """Keep compact paired observations. Raw evidence can be released after each batch."""
    def __init__(self, items):
        self.items = items
        self.rows, self.costs, self.masks = {}, {}, {}

    def add(self, key, cap, order, arm, history, raw, mask):
        slot = history, key, cap, order, arm
        require(slot not in self.rows, "duplicate_trial_cell")
        data, expected = self.items[key], label(key)
        row = grade_input(key, cap, order, arm, raw, data, expected)
        require(type(raw["retrieved"]) is bool and (not row["applied"] or raw["retrieved"])
                and type(raw["scanned"]) is int and raw["scanned"] >= 0
                and all(type(raw[f]) is float and isfinite(raw[f]) and raw[f] >= 0
                        for f in ("restore_ms", "signal_ms")), "invalid_history_metrics")
        require((mask is not None) == (arm == "hybrid" and row["applied"]),
                "missing_matched_control")
        if mask is not None:
            require(type(mask["ms"]) is float and isfinite(mask["ms"]) and mask["ms"] >= 0
                    and not mask["retrieved"] and mask.get("hint_target") is None,
                    "invalid_mask_measurement")
            shadow = grade_input(key, cap, order, arm, mask, data, expected)
            effect = attribution(row, shadow)
            row["helpful"] = effect == "helpful"
            self.masks[slot[:-1]] = effect, shadow
        self.rows[slot] = dict(row, history=history)
        self.costs[slot] = {k: raw[k] for k in ("restore_ms", "retrieved", "scanned", "signal_ms")}
        self.costs[slot]["target"] = raw.get("hint_target")

    def check_sources(self, bank):
        for slot, row in self.rows.items():
            cost, key = self.costs[slot], row["key"]
            check_source(self.items[key], bank[key][0], row, cost["target"], cost["retrieved"])

    def _pair(self, history, key, cap, catalog):
        slots = [(history, key, cap, order) for order in (0, 1)]
        cell = {arm: self.rows[(*slots[0], arm)] for arm in ARMS}
        hybrid, original = cell["hybrid"], cell["stateless"]
        code = signal_case(self.items[key], cap, hybrid, original, catalog)
        check_signal(cell, code)
        if hybrid["applied"]:
            first, second = (self.masks[s] for s in slots)
            require(first[0] == second[0] and _behavior(first[1]) == _behavior(second[1])
                    == _behavior(original), "mask_behavior_mismatch")
        else:
            require(_behavior(hybrid) == _behavior(original), "unexplained_route_change")
        require(len({self.costs[(*s, a)]["scanned"] for s in slots for a in POLICIES}) == 1
                and len({self.costs[(*s, a)]["retrieved"] for s in slots for a in ARMS[1:]}) == 1
                and not any(self.costs[(*s, "stateless")]["retrieved"] for s in slots),
                "inconsistent_signal")
        return code, cell

    def summary(self, keys, history):
        counts = Counter()
        signals = Counter()
        for key in keys:
            catalog = Catalog(Search(RepositoryIndex(self.items[key]["files"])))
            for cap in CAPS:
                code, cell = self._pair(history, key, cap, catalog)
                if code:
                    signals[code] += 1
                slot = history, key, cap, 0
                counts["retrieved"] += self.costs[(*slot, "hybrid")]["retrieved"]
                for arm, row in cell.items():
                    for order in (0, 1):
                        cost = self.costs[history, key, cap, order, arm]
                        counts["restore_ms"] += cost["restore_ms"]
                        if arm in POLICIES:
                            counts[arm+"_signal_ms"] += cost["signal_ms"]
                if cell["hybrid"]["applied"]:
                    effect = self.masks[slot][0]
                    counts[effect] += 1
                    counts["applied"] += 1
                    for order in (0, 1):
                        counts["masked_ms"] += self.masks[history, key, cap, order][1]["ms"]
                    if not cell["candidate"]["applied"]:
                        counts["interventions"] += 1
                        counts["prevented"] += effect == "harmful" and cell["candidate"]["correct"]
        pairs = len(keys)*len(CAPS)
        fields = ("retrieved", "applied", "helpful", "harmful", "unknown", "neutral",
                  "interventions", "prevented", "masked_ms", "restore_ms")
        result = {f: round(counts[f], 4) for f in fields}
        result.update(pairs=pairs, masked_runs=2*counts["applied"],
                      matrix={code: signals[code] for code in ("10", "01", "11", "00")},
                      signal_ms={a: round(counts[a+"_signal_ms"], 4) for a in POLICIES})
        result["rates"] = {}
        for field, denom in (("retrieved", pairs), ("applied", pairs),
                             ("interventions", pairs), ("helpful", counts["applied"]),
                             ("harmful", counts["applied"]), ("prevented", counts["harmful"])):
            result["rates"][field] = round(counts[field]/denom, 4) if denom else None
        return result


def quality(rows, keys, history, cap, arm):
    """Separate successful traces from correct refusals, counting only order zero."""
    subset = [r for r in rows if r["key"] in keys and r["history"] == history and
              r["arm"] == arm and r["cap"] == cap and r["order"] == 0]
    positives = [r for r in subset if not r["refusal"]]
    solved = sum(r["correct"] for r in positives)
    return dict(answerable=len(positives), solved=solved,
                success_rate=round(solved/len(positives), 4) if positives else None,
                refusals=len(subset)-len(positives),
                correct_refusals=sum(r["correct"] and r["refusal"] for r in subset),
                false_completions=sum(r["status"] == "completed" and not r["correct"]
                                      for r in subset))
