"""Fixed, disposable function snapshots. No paths or tests come from the model."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from textwrap import dedent

from .protocol import encode, require

BASE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Task:
    module: str
    name: str
    digest: str
    contract: str
    mutation: tuple[str, str] | None
    visible: tuple
    hidden: tuple

    def source(self):
        text = (BASE / (self.module + ".py")).read_text("utf-8")
        matches = [n for n in ast.walk(ast.parse(text))
                   if isinstance(n, ast.FunctionDef) and n.name == self.name]
        require(len(matches) == 1, "snapshot_target")
        node = matches[0]
        clean = dedent("".join(text.splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
        require(sha256(clean.encode()).hexdigest() == self.digest, "snapshot_changed")
        if self.mutation is None:
            return clean, clean
        old, new = self.mutation
        require(clean.count(old) == 1 and old != new, "mutation_target")
        return clean, clean.replace(old, new, 1)


# Fixtures are plain data. The guest only receives the input halves.
# Each function gets two visible examples and four separately scored checks.
def merge_example(spans, result):
    return spans, {"path": "unit.py", "reasons": ["matched"], "snippets": [
        {"start": a, "end": b, "text": body} for a, b, body in result]}


def hint_example(hints, value, result, used):
    return [hints, value], [result, used]


HINTS = ("Hints have unique identifiers. Each fixture supplies [target, current] pairs "
         "in priority order, with IDs starting at 1. The harness provides self.hints, "
         "self._use(hint) and valid_now(hint, catalog, ref, (action,)). "
         "Use only valid_now to decide whether a hint applies. The result shows "
         "[return value, list of used hint IDs]. ")


TASKS = {
    "T01": Task("context_builder", "byte_count",
                "dac043cd10ea6b328bce9c4fc020f6998b3abad04467be40af5f975b19072f26",
                "Count the UTF-8 bytes in compact JSON with non-ASCII characters unescaped. "
                "Preserve JSON quoting and escaping. json is provided.",
                (".encode()", ""),
                (("a", 3), ("é", 4)),
                (("Hà Nội", 11), ({"é": "✓"}, 12), (["\n", "\\", True, None], 21), ("🧭", 6))),
    "T02": Task("context_builder", "_merge",
                "b68b72c9aec4ad8c5329e6066ecd2cbe54bfb585280dbcf4de7924b30012975d",
                "Order and merge inclusive 1-based spans that touch or overlap. Keep gaps. "
                "Preserve path and reasons. Use index.lines(path, start, end) for exact text. "
                "The example file contains lines A through H.",
                ("merged[-1][1] + 1", "merged[-1][1]"),
                (merge_example([[1, 2], [3, 3]], [(1, 3, "A\nB\nC")]),
                 merge_example([[5, 5], [1, 1]], [(1, 1, "A"), (5, 5, "E")])),
                (merge_example([[6, 6], [3, 5], [2, 2]], [(2, 6, "B\nC\nD\nE\nF")]),
                 merge_example([[1, 5], [2, 3]], [(1, 5, "A\nB\nC\nD\nE")]),
                 merge_example([[8, 8], [7, 7], [5, 5]], [(5, 5, "E"), (7, 8, "G\nH")]),
                 merge_example([], []))),
    "T03": Task("memory_retrieval", "narrow",
                "23538f0fd815a8821bc16908ef77670200ae34fb0dc85fe8586a80e83d8803b7",
                HINTS + "Return True and record only the first valid prefer_symbol match. "
                "Otherwise return False and record nothing.",
                None,
                (hint_example([["a", True]], "a", True, [1]),
                 hint_example([["a", False]], "a", False, [])),
                (hint_example([], "a", False, []),
                 hint_example([["x", True], ["a", True]], "a", True, [2]),
                 hint_example([["a", True], ["a", True]], "a", True, [1]),
                 hint_example([["a", False], ["a", True]], "a", True, [2]))),
    "T04": Task("context_builder", "_spans",
                "2a5aae5e8b0608fc8a0bad12290e7b67cb26db7451ec28068fbb038e2d009bbf",
                "Yield up to three groups of inclusive 1-based ranges from a file. "
                "A name match scores three per matching term. Use body overlap only for zero "
                "name hits. Sort by decreasing score then start and end, keep the first even "
                "if unmatched. Add each enclosing class header to a method group. "
                "For a file without symbols, yield up to 20 initial lines. Input is "
                "[list of [name, kind, start, end], terms, text lines]. tokens is provided.",
                ('if sym.kind == "method":', 'if sym.kind == "class":'),
                (([[["box", "class", 1, 3], ["read", "method", 2, 3]], ["read"],
                   ["box", "read", "value"]], [[[2, 3], [1, 1]], [[1, 3]]]),
                 ([[], ["unknown"], ["line", "line"]], [[[1, 2]]])),
                (([[["box", "class", 1, 2], ["save", "method", 2, 2]], ["save"],
                   ["box", "body"]], [[[2, 2], [1, 1]]]),
                 ([[["box", "class", 1, 2]], ["box"], ["box", "body"]], [[[1, 2]]]),
                 ([[["beta", "function", 2, 2], ["alpha", "function", 1, 1]],
                   ["other"], ["title", "body"]], [[[1, 1]]]),
                 ([[], ["alpha"], ["line"] * 24], [[[1, 20]]]))),
    "T05": Task("memory_retrieval", "reorder",
                "ef55485cbca37bdc60428618a33e56d14b73995777369f041b7c99ab91156241",
                HINTS + "With two or more distinct choices, move the first valid "
                "prefer_candidate match to the front. Preserve other order and record the "
                "hint only if it moves a choice. Otherwise keep the input unchanged.",
                ("for hint in self.hints:", "for hint in reversed(self.hints):"),
                (hint_example([["b", True], ["c", True]], ["a", "b", "c"], ["b", "a", "c"], [1]),
                 hint_example([["a", True]], ["a", "b"], ["a", "b"], [])),
                (hint_example([["c", False], ["b", True]], ["a", "b", "c"], ["b", "a", "c"], [2]),
                 hint_example([["a", True], ["b", True]], ["a", "b"], ["a", "b"], []),
                 hint_example([["a", True]], ["a"], ["a"], []),
                 hint_example([["x", True], ["b", True], ["a", True]], ["a", "b"], ["b", "a"], [2]))),
    "T06": Task("task_analyzer", "tokens",
                "16d158bdb0d14d0ef1fc8863ca925ecd997a8312b99eed07739357d0f8f3cdda",
                "Split lower-to-upper camel case and tokenize Unicode words, ignoring "
                "underscores. Casefold. Discard STOP, numeric and single-character words. "
                "For lengths above four replace the suffix ies with y. Otherwise for lengths "
                "above three remove a final s unless the word ends in ss. re and STOP are provided.",
                ('term[:-3] + "y"', 'term[:-1]'),
                (("categories", ["category"]), ("redBoxes 123", ["red", "boxe"])),
                (("entries_cities", ["entry", "city"]), ("glass", ["glass"]),
                 ("a 23 Bytes", ["byte"]), ("Find userPolicies", ["user", "policy"]))),
}


def snapshots():
    """Bind requests to source text and fixtures, without distributing private inputs."""
    return {k: spec.source() for k, spec in TASKS.items()}


def manifest():
    return sha256(encode([(key, task.digest, task.contract, task.mutation, task.visible, task.hidden)
                          for key, task in TASKS.items()])).hexdigest()
