"""Normalize task and source vocabulary without a model or external dictionary."""
import re
from .protocol import require

STOP = frozenset("""a an and are as at back be by change changing def do does exclude find fix for
from function functions handles how identify if in include inputs is it its locate method of on or
rather return self test_under the that than through to trace under uses using what when where which
with wrong""".split())


def tokens(text):
    separated = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    for term in re.findall(r"[^\W_]+", separated.casefold()):
        if len(term) < 2 or term in STOP or term.isnumeric():
            continue
        if len(term) > 4 and term.endswith("ies"):
            term = term[:-3] + "y"
        elif len(term) > 3 and term.endswith("s") and not term.endswith("ss"):
            term = term[:-1]
        yield term


def analyze(query):
    require(type(query) is str and 0 < len(query) <= 512, "invalid_query")
    return frozenset(tokens(query))
