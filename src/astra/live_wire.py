"""Bounded IPC and telemetry checks shared by the offline controller and Boost worker."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

from .protocol import (
    MAX_BYTES, MODEL, Completion, Message, Request, ToolCall, count, encode, require, text,
)

# Pin the imported local adapter as a set *before* invoking its own proof chain.
_MODULES = """
boost_job boost_terminal boost_trial cpu_lab forge_build forge_dist forge_driver
forge_identity forge_job forge_metrics forge_monitor forge_observe forge_paths
forge_plan forge_terminal forge_trial forge_zone full_120 guard poly stream
""".split()
_SOURCE = ("81d62b4300e8ffe86e126150d41e7cf4"
           "668b49462d03fd223c5c64e42b723788")
MAX_FRAME = 2 * MAX_BYTES


def verify_source(root: Path) -> None:
    base = root / "code"
    digest = hashlib.sha256()
    for name in _MODULES:
        path = base / (name + ".py")
        require(path.resolve(strict=True) == path and path.stat().st_size < 2**20,
                "boost_source")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    require(digest.hexdigest() == _SOURCE, "boost_source")


def frame(obj: dict) -> bytes:
    raw = encode(obj)
    require(len(raw) < MAX_FRAME, "frame_size")
    return raw + b"\n"


def request_from(data: dict) -> Request:
    """Round-trip only canonical Astra messages. Forbid provider or transport overrides."""
    require(isinstance(data, dict) and data.get("model") == MODEL and
            type(data.get("stream")) is bool and isinstance(data.get("messages"), list),
            "request_shape")
    history = []
    for row in data["messages"]:
        calls = []
        for call in row.get("tool_calls", ()):
            fn = call["function"]
            calls.append(ToolCall(call["id"], fn["name"], fn["arguments"]))
        history.append(Message(row["role"], row["content"], tuple(calls), row.get("tool_call_id")))
    req = Request(tuple(history), tuple(data.get("tools", ())), data["max_tokens"],
                  data["enable_thinking"], data.get("tool_choice"))
    require(encode(req.wire(data["stream"])) == encode(data), "noncanonical_request")
    require(not req.think and len(encode(data)) <= MAX_BYTES, "profile_scope")
    return req


def clock_row(reply: Completion, timing: dict, server: dict, cap: int, wall: float,
              first: float | None, draft: int) -> dict:
    """Check three views of each decode. The engine logs 'stop' on a complete tool turn."""
    u = reply.usage
    p, n = count(u.prompt), count(u.completion)
    require(0 < n <= cap and p > 0 and u.reasoning == 0 and not reply.reasoning,
            "decode_counts")
    require(p == server["prompt"] == count(timing["cache_n"]) + count(timing["prompt_n"])
            and u.cached == timing["cache_n"] == server["cached"]
            and n == server["generated"] == count(timing["predicted_n"])
            and timing.get("decode_window_tokens", n) == n, "telemetry_counts")
    end = "stop" if reply.finish == "tool_calls" else reply.finish
    require(end == server["end"] and (end == "stop" or (end == "length" and n == cap)),
            "decode_stop")
    ms, pp, speed = timing["predicted_ms"], timing["prompt_ms"], timing["predicted_per_second"]
    require(all(type(v) in (int, float) and math.isfinite(v) and v > 0
                for v in (ms, speed, wall)) and pp >= 0 and math.isfinite(pp)
            and speed == server["tg"] and ms > .05
            and (speed - .05000001) * (ms - .05000001) <= n * 1000
            <= (speed + .05000001) * (ms + .05000001), "decode_clock")
    if "predicted_per_token_ms" in timing:
        require(abs(timing["predicted_per_token_ms"] * n - ms) <= .0005001 * n + .050001,
                "decode_rate")
    offered = count(timing.get("draft_n", 0))
    accepted = count(timing.get("draft_n_accepted", 0))
    require(accepted <= offered and (n < 16 or not draft or offered) and (draft or not offered)
            and (not offered or abs(server["acc"] - 100 * accepted / offered) <= .501),
            "draft_counts")
    backend = server["ttft"]
    require((first is None or 0 <= first <= wall)
            and (backend is None or 0 <= backend <= wall + .25), "ttft")
    return dict(prompt=p, generated=n, cached=u.cached, finish=reply.finish,
                wall_s=round(wall, 6), visible_s=first, server_ttft_s=backend,
                prefill_ms=pp, prefill_tps=timing.get("prompt_per_second"),
                decode_ms=ms, decode_tps=speed, offered=offered, accepted=accepted,
                calls=len(reply.message.calls))


def envelope(reply: Completion) -> dict:
    """Re-encode a verified completion for the parent. No key or engine metadata."""
    u = reply.usage
    return dict(object="chat.completion", id="verified", model=MODEL,
                choices=[dict(index=0, message=reply.message.wire(),
                              finish_reason=text(reply.finish))],
                usage=dict(prompt_tokens=u.prompt, completion_tokens=u.completion,
                           total_tokens=u.prompt + u.completion,
                           prompt_tokens_details=dict(cached_tokens=u.cached),
                           completion_tokens_details=dict(reasoning_tokens=u.reasoning)))
