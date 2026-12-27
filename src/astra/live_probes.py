"""Credential-free protocol probes. Every lookup value is drawn *after* validation."""
from __future__ import annotations

import secrets

from .protocol import AstraError, Message, Request, ToolCall, encode, parse_object, require
from .tools import Tool

LOOKUP = Tool("Look up a fresh private code by label. A label is a string.",
              (("label", str),), lambda label: {"code": secrets.token_hex(6)})
PRIMARY = LOOKUP.schema("lookup_value")
DECOY = Tool("Look up a public date by label.", (("label", str),), lambda label: {}).schema(
    "lookup_date")
FORCE = {"type": "function", "function": {"name": "lookup_value"}}
PROBES = ("plain", "stream", "json", "single", "auto", "forced", "required", "choose",
          "parallel", "invalid", "recover", "no_tool")
SYSTEM = Message("system", "Use native tool calls when needed. Do not guess codes. "
                 "Return only the requested value, without Markdown.")


def parts(reply):
    return [(c.name, parse_object(c.arguments)) for c in reply.message.calls]


def json_text(obj):
    return encode(obj).decode("utf8")


def strict_answer(reply, expected):
    return (reply.finish == "stop" and not reply.message.calls
            and (reply.message.content or "").strip() == expected)


def invoke(backend, messages, tools=(), choice=None, *, stream=True, cap=128):
    request = Request(tuple(messages), tuple(tools), cap, tool_choice=choice)
    if not stream:
        return backend.complete(request)
    observed = []
    response = backend.stream(request, observed.append)
    require("".join(observed) == (response.message.content or ""), "delta_mismatch")
    return response


def try_probe(backend, key):
    """Result exposes no prompt, raw text, private value, or call ID."""
    require(key in PROBES, "unknown_probe")
    if key in ("plain", "stream", "json", "no_tool"):
        question = "Reply with just the number 542."
        tools = (PRIMARY,) if key == "no_tool" else ()
        if key == "json":
            question = 'Return exactly one JSON object with integer field "result" equal to 542.'
        reply = invoke(backend, [SYSTEM, Message("user", question)], tools,
                       stream=key not in ("plain", "json"), cap=48)
        ok = strict_answer(reply, "542")
        if key == "json":
            try:
                obj = parse_object(reply.message.content or "")
                ok = (reply.finish == "stop" and obj == {"result": 542}
                      and type(obj["result"]) is int)
            except AstraError:
                ok = False
        return dict(ok=ok, reason="correct" if ok else "wrong_answer", tool=None, arguments=None)

    pair = key == "parallel"
    labels = ["alpha", "beta"] if pair else ["alpha"]
    query = ("Look up the fresh private codes for labels alpha and beta in two calls in the "
             "same turn. Return the alpha code, a comma and the beta code with no spaces."
             if pair else "Look up the fresh private code for label alpha and return that code.")
    messages = [SYSTEM, Message("user", query)]
    tools = (DECOY, PRIMARY) if key in ("choose", "forced") else (PRIMARY,)
    choice = {"forced": FORCE, "required": "required", "auto": "auto"}.get(key)
    stream = key not in ("single", "forced")
    if key == "invalid":
        # A seeded ill-typed past turn probes model repair, not the model's error frequency.
        bad = ToolCall("fixture_invalid", "lookup_value", '{"label":7}')
        try:
            LOOKUP.invoke(parse_object(bad.arguments))
        except AstraError as exc:
            require(exc.code == "invalid_arguments", "validation")
        else:
            raise AstraError("bad_argument_accepted")
        messages += [Message("assistant", calls=(bad,)),
                     Message("tool", '{"error":"label must be a string"}', tool_call_id=bad.id)]
    used = {"fixture_invalid"} if key == "invalid" else set()
    for attempt in range(1 + (key == "recover")):
        reply = invoke(backend, messages, tools, choice, stream=stream, cap=192)
        calls = reply.message.calls
        chosen = len(calls) == len(labels) and all(c.name == "lookup_value" for c in calls)
        args = parts(reply)
        good = (chosen and all(args.count(("lookup_value", {"label": k})) == 1 for k in labels))
        if not good or any(c.id in used for c in calls):
            return dict(ok=False, reason="binding" if good else "arguments" if chosen else "tool",
                        tool=chosen, arguments=good)
        used.update(c.id for c in calls)
        messages.append(reply.message)
        if key == "recover" and not attempt:
            messages.append(Message("tool", '{"error":"temporary failure, retry once"}',
                                    tool_call_id=calls[0].id))
            continue
        break
    values = {}
    for c in reversed(calls):
        params = parse_object(c.arguments)
        data = LOOKUP.invoke(params)
        values[params["label"]] = data["code"]
        messages.append(Message("tool", json_text(data), tool_call_id=c.id))
    # Do not force another call on the answer turn. Reversed results test ID binding.
    final = invoke(backend, messages, tools, stream=stream, cap=96)
    ok = strict_answer(final, ",".join(values[k] for k in labels))
    return dict(ok=ok, reason="correct" if ok else "result", tool=True, arguments=True)
