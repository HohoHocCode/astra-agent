"""Controlled inference probes with the pinned launch profile, never engine overrides."""
from __future__ import annotations

from .fixture import Project
from .live_probes import invoke, strict_answer
from .protocol import Message, require
from .tools import Registry

LEVELS = (4, 8, 16, 32, 64)
SCHEMAS = ("none", "compact", "full")
FILLER = " red blue green orange"


def schema(model, style, block, warm=False):
    require(style in SCHEMAS and 0 <= block < 9, "schema_probe")
    tools = Registry(Project({}, {}), frozenset(
        {"read_file", "get_project_structure", "search_text", "file_metadata", "list_directory",
         "git_status", "git_diff", "git_log"})).schemas()
    if style == "none":
        tools = ()
    elif style == "compact":
        for item in tools:
            item["function"].pop("description")
    label = f"{block}{SCHEMAS.index(style)}"
    msgs = [Message("system", f"Trial {label}. Return only the requested text. No tool is needed."),
            Message("user", "Write the following exactly once: cedar maple river garden blue tea")]
    reply = invoke(model, msgs, tools, cap=40)
    return dict(ok=strict_answer(reply, "cedar maple river garden blue tea"),
                style=style, block=block, warm=warm)


def length(model, level):
    """A prefix-growing synthetic retrieval test. Count tokens from the server, not characters."""
    require(level in LEVELS, "context_probe")
    goal = level * 1024
    # The same opening and body are deliberate. Larger inputs can reuse prior prefill.
    # Leave a reserve for special tokens, the question, the two codes and output.
    msg = ("First parcel code is V853218. Ignore the following colors.\n"
           + FILLER * ((goal - 192) // 4) +
           f"\nLast parcel code is R{600000 + level}. Return the first and last parcel codes "
           "in that order separated only by a comma. No spaces.")
    messages = [Message("system", "Extract the requested codes. Give only the answer."),
                Message("user", msg)]
    reply = invoke(model, messages, cap=48)
    return dict(ok=strict_answer(reply, f"V853218,R{600000 + level}"), level=level,
                observed_prompt=reply.usage.prompt, bytes_utf8=len(msg.encode()),
                cached=reply.usage.cached, within_model=reply.usage.prompt + 48 <= 65536)
