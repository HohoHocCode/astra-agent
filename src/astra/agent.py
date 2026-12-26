"""Sequential, budgeted agent loop. The caller owns the backend lifetime."""
from __future__ import annotations

import json
import math
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable

from .protocol import (
    Completion, InferenceBackend, Message, Request, encode, parse_object, require, text,
)
from .tools import Registry


@dataclass(frozen=True)
class Limits:
    steps: int = 8
    calls: int = 12
    repeats: int = 2
    errors: int = 2
    seconds: float = 300.0
    generated_tokens: int = 8192
    context_bytes: int = 65_536

    def __post_init__(self):
        for value in (self.steps, self.calls, self.repeats, self.generated_tokens, self.context_bytes):
            require(type(value) is int and value > 0, "invalid_limit")
        require(type(self.errors) is int and self.errors >= 0, "invalid_limit")
        require(type(self.seconds) in (int, float) and math.isfinite(self.seconds)
                and self.seconds > 0, "invalid_limit")


@dataclass(frozen=True)
class Observation:
    step: int
    tool: str
    status: str
    reused: bool = False


@dataclass(frozen=True)
class Turn:
    """A completed tool batch. Omit reasoning and transport metadata."""
    reply: Completion = field(repr=False)
    results: tuple[str, ...] = field(repr=False)
    original_bytes: int


@dataclass(frozen=True)
class Checkpoint:
    turns: tuple[Turn, ...]
    elapsed_seconds: float
    task: str = field(repr=False)
    registry: Registry = field(repr=False)


@dataclass(frozen=True)
class ContextStats:
    max_request_bytes: int
    tool_bytes_before: int
    tool_bytes_after: int
    reused_calls: int


@dataclass(frozen=True)
class Run:
    answer: str = field(repr=False)
    steps: int
    prompt_tokens: int
    generated_tokens: int
    trace: tuple[Observation, ...]
    context: ContextStats


def compact(outcome: dict) -> str:
    """Keep the full evidence and failure flags. Remove only timing and JSON padding."""
    visible = {k: v for k, v in outcome.items() if k != "elapsed_ms"}
    return json.dumps(visible, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def run(backend: InferenceBackend, tools: Registry, task: str, limits: Limits = Limits(),
        *, clock: Callable[[], float] = time.monotonic) -> Run:
    result = drive(backend, tools, task, limits, clock=clock)
    assert isinstance(result, Run)
    return result


def drive(backend: InferenceBackend, tools: Registry, task: str, limits: Limits = Limits(),
          *, clock: Callable[[], float] = time.monotonic, pause_after: int | None = None,
          restored: Checkpoint | None = None) -> Run | Checkpoint:
    """Reconstruct accounting from trusted complete turns, then continue with fresh requests."""
    require(not tools.mutable or (pause_after is None and restored is None), "mutable_checkpoint")
    prior = restored.turns if restored else ()
    if restored:
        require(restored.task == task and restored.registry is tools, "checkpoint_scope")
    elapsed = restored.elapsed_seconds if restored else 0.0
    require(0 <= elapsed < limits.seconds and len(prior) < limits.steps, "invalid_checkpoint")
    if pause_after is not None:
        require(len(prior) < pause_after < limits.steps, "invalid_pause")
    started = clock()
    deadline = started + limits.seconds - elapsed

    def check_time() -> None:
        require(clock() < deadline, "time_limit")

    messages = [
        Message("system", tools.instructions),
        Message("user", text(task)),
    ]
    schemas = tools.schemas()
    trace: list[Observation] = []
    seen_ids = set()
    repeats: Counter = Counter()
    cache: dict[tuple[str, str], str] = {}
    journal: list[Turn] = []
    before = after = peak = 0
    errors = prompt = output = 0
    for step in range(1, limits.steps + 1):
        check_time()
        remaining = limits.generated_tokens - output
        require(remaining > 0, "token_limit")
        request = Request(tuple(messages), schemas, max_tokens=min(3072, remaining))
        # The same serialization used by LocalClient, including tool schemas and history.
        size = len(encode(request.wire(True)))
        require(size <= limits.context_bytes, "context_limit")
        peak = max(peak, size)
        saved = prior[step - 1] if step <= len(prior) else None
        reply = saved.reply if saved else backend.stream(request, lambda _: check_time())
        check_time()
        prompt += reply.usage.prompt
        output += reply.usage.completion
        require(reply.usage.completion <= request.max_tokens, "token_limit")
        message = reply.message
        require(message.role == "assistant", "unexpected_role")
        if reply.finish == "stop":
            require(not saved and not message.calls, "incomplete_tool_calls")
            stats = ContextStats(peak, before, after, sum(row.reused for row in trace))
            return Run(text(message.content), step, prompt, output, tuple(trace), stats)

        require(reply.finish == "tool_calls" and message.calls, "incomplete_reply")
        require(not tools.mutable or len(message.calls) == 1, "mutable_batch")
        require(step < limits.steps, "step_limit")
        require(output < limits.generated_tokens, "token_limit")
        require(len(trace) + len(message.calls) <= limits.calls, "call_limit")
        # Check the entire batch first. Never partially dispatch a duplicate-ID batch.
        signatures = []
        for call in message.calls:
            require(call.id not in seen_ids, "duplicate_tool_id")
            seen_ids.add(call.id)
            signature = (call.name, json.dumps(parse_object(call.arguments), sort_keys=True))
            signatures.append(signature)
            repeats[signature] += 1
            require(repeats[signature] <= limits.repeats, "repeat_limit")

        messages.append(message)
        results = []
        raw_size = 0
        if saved:
            require(len(saved.results) == len(message.calls), "invalid_checkpoint")
            raw_size = saved.original_bytes
        for i, (call, signature) in enumerate(zip(message.calls, signatures, strict=True)):
            check_time()
            reused = signature in cache
            if saved:
                payload = saved.results[i]
            elif reused:
                payload = cache[signature]
                raw_size += len(payload.encode("utf-8"))
            else:
                response = tools.dispatch(call)
                raw_size += len(encode(response))
                payload = compact(response)
            outcome = parse_object(payload)
            check_time()
            status = "ok" if outcome["ok"] else outcome["error"]
            trace.append(Observation(step, tools.label(call.name), status, reused))
            if outcome["ok"] and not tools.mutable:
                cache[signature] = payload
            elif not outcome["ok"]:
                errors += 1
                require(errors <= limits.errors, "tool_error_limit")
            results.append(payload)
            after += len(payload.encode("utf-8"))
            messages.append(Message("tool", payload, tool_call_id=call.id))
        before += raw_size
        if pause_after is not None:
            journal.append(Turn(Completion(message, reply.finish, reply.usage),
                                tuple(results), raw_size))
            if step == pause_after:
                return Checkpoint(tuple(journal), elapsed + (clock() - started), task, tools)
    raise AssertionError("unreachable")
