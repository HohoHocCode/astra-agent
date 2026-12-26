"""Strict, single-choice Chat Completions contract for the Boost profile."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

MODEL = "Qwen4-35B-A3B"
CONTEXT = 65_536
MAX_BYTES = 4 * 1024 * 1024
MAX_CALLS = 32


class AstraError(Exception):
    """Use fixed codes only. Never copy HTTP bodies, credentials or prompts into errors."""

    def __init__(self, code: str, status: int | None = None):
        self.code, self.status = code, status
        super().__init__(code)


def require(ok: object, code: str = "invalid_response") -> None:
    if not ok:
        raise AstraError(code)


def text(value: Any, *, optional: bool = False) -> str:
    if optional and value is None:
        return ""
    require(isinstance(value, str) and (optional or value.strip()), "invalid_text")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise AstraError("invalid_utf8") from None
    return value


def count(value: Any) -> int:
    require(type(value) is int and value >= 0, "invalid_counter")
    return value


def _unique(pairs: list[tuple[str, Any]]) -> dict:
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate_json_key")
        obj[key] = value
    return obj


def _number(token: str) -> float:
    number = float(token)
    require(math.isfinite(number), "invalid_json_number")
    return number


def parse_object(raw: str | bytes) -> dict:
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        value = json.loads(raw, object_pairs_hook=_unique, parse_constant=_number,
                           parse_float=_number)
    except (ValueError, TypeError, RecursionError):
        raise AstraError("invalid_json") from None
    require(isinstance(value, dict), "expected_json_object")
    return value


def encode(data: object) -> bytes:
    try:
        return json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, RecursionError):
        raise AstraError("invalid_payload") from None


@dataclass(frozen=True)
class Usage:
    prompt: int
    completion: int
    cached: int | None = None
    reasoning: int | None = None

    @classmethod
    def read(cls, obj: dict) -> Usage:
        require(isinstance(obj, dict), "missing_usage")
        prompt, output = count(obj.get("prompt_tokens")), count(obj.get("completion_tokens"))
        require(count(obj.get("total_tokens")) == prompt + output, "usage_mismatch")

        def detail(group: str, name: str, ceiling: int) -> int | None:
            row = obj.get(group)
            if row is None:
                return None
            require(isinstance(row, dict), "invalid_usage")
            if row.get(name) is None:
                return None
            n = count(row[name])
            require(n <= ceiling, "invalid_usage")
            return n

        return cls(prompt, output, detail("prompt_tokens_details", "cached_tokens", prompt),
                   detail("completion_tokens_details", "reasoning_tokens", output))


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str = field(repr=False)

    def __post_init__(self):
        text(self.id)
        text(self.name)
        parse_object(text(self.arguments))

    def wire(self) -> dict:
        return {"id": self.id, "type": "function",
                "function": {"name": self.name, "arguments": self.arguments}}


@dataclass(frozen=True)
class Message:
    role: str
    content: str | None = field(default=None, repr=False)
    calls: tuple[ToolCall, ...] = field(default=(), repr=False)
    tool_call_id: str | None = field(default=None, repr=False)

    def wire(self) -> dict:
        require(self.role in ("system", "user", "assistant", "tool"), "invalid_role")
        require(not self.calls or self.role == "assistant", "unexpected_calls")
        require((self.role == "tool") == (self.tool_call_id is not None), "tool_result_id")
        text(self.content, optional=bool(self.calls) or self.role == "tool")
        out = {"role": self.role, "content": self.content}
        if self.calls:
            out["tool_calls"] = [call.wire() for call in self.calls]
        if self.role == "tool":
            out["tool_call_id"] = text(self.tool_call_id)
        return out


@dataclass(frozen=True)
class Request:
    messages: tuple[Message, ...] = field(repr=False)
    tools: tuple[dict, ...] = field(default=(), repr=False)
    max_tokens: int = 3072
    think: bool = False
    tool_choice: str | dict | None = field(default=None, repr=False)

    def wire(self, stream: bool) -> dict:
        require(self.messages, "empty_conversation")
        require(type(self.think) is bool and type(stream) is bool, "invalid_mode")
        limit = 12_288 if self.think else 3_072
        require(0 < count(self.max_tokens) <= limit, "budget")
        pending = set()
        history = []
        for message in self.messages:
            row = message.wire()
            if message.role == "tool":
                require(message.tool_call_id in pending, "unmatched_tool_result")
                pending.remove(message.tool_call_id)
            else:
                require(not pending, "missing_tool_result")
                pending = {call.id for call in message.calls}
                require(len(pending) == len(message.calls), "duplicate_tool_id")
            history.append(row)
        require(not pending, "missing_tool_result")
        data = dict(model=MODEL, messages=history, stream=stream, max_tokens=self.max_tokens,
                    enable_thinking=self.think, seed=42, temperature=0)
        if self.think:
            data["reasoning_effort"] = "xhigh"
        if stream:
            data["stream_options"] = {"include_usage": True}
        if self.tools:
            data["tools"] = list(self.tools)
        if self.tool_choice is not None:
            data["tool_choice"] = self.tool_choice
        return data


@dataclass(frozen=True)
class Completion:
    message: Message = field(repr=False)
    finish: str
    usage: Usage
    reasoning: str = field(default="", repr=False)


class InferenceBackend(Protocol):
    """One owned session. A future live implementation must enforce its own gates."""

    def preflight(self) -> None: ...
    def start(self) -> None: ...
    def health(self) -> dict: ...
    def models(self) -> tuple[str, ...]: ...
    def complete(self, request: Request) -> Completion: ...
    def stream(self, request: Request, on_text: Callable[[str], None]) -> Completion: ...
    def cancel(self) -> None: ...
    def trim(self) -> dict: ...
    def shutdown(self) -> None: ...
