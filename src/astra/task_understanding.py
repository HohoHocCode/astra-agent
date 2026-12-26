"""Closed, English task grammar for the registered read-only investigations."""
from dataclasses import dataclass
import re
from .protocol import require

IDENT = r"[A-Za-z_]\w*"
DOTTED = rf"{IDENT}(?:\.{IDENT})*"
NAME = rf"`((?:{DOTTED}:)?{DOTTED})`"
FORMS = {
    "locate_symbol": rf"Locate function {NAME}",
    "explain_module": rf"Explain module {NAME} at {NAME}",
    "trace_execution": rf"Trace(?: calls)? from {NAME} to {NAME}|Trace {NAME} to {NAME}(?: despite [a-z ]+)?",
    "trace_bug": rf"Investigate bug from {NAME} to {NAME}",
    "impact_analysis": rf"Impact of {NAME} on {NAME}",
    "find_tests": rf"Find tests for {NAME}",
    "compare_implementations": rf"Compare {NAME} and {NAME}",
}


@dataclass(frozen=True)
class Goal:
    intent: str
    anchors: tuple[str, ...] = ()

    @property
    def reverse(self):
        return self.intent in ("impact_analysis", "find_tests")

    @property
    def compare(self):
        return self.intent == "compare_implementations"

    @property
    def traversal(self):
        return self.reverse or self.intent in ("trace_execution", "trace_bug")


def understand(query):
    require(type(query) is str and 0 < len(query) <= 512, "invalid_query")
    if re.search(r"\b(delete|write|change|run|shell|edit|execute|remove)\b", query, re.I):
        return Goal("unsafe")
    for intent, form in FORMS.items():
        match = re.fullmatch(form, query.strip().removesuffix("."), re.ASCII | re.I)
        if match:
            anchors = tuple(k for k in match.groups() if k is not None)
            if intent == "explain_module":
                anchors = (":".join(anchors),)
            if any(len(a) > 150 or a.count(":") > 1 for a in anchors):
                return Goal("unknown")
            return Goal(intent, anchors)
    return Goal("unknown")


def matches(ref, anchor):
    return ref == anchor if ":" in anchor else ref.partition(":")[2] == anchor
