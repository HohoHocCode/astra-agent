"""Decode bounded UTF-8 SSE and JSON replies. Never emit a partial tool call."""
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

from .protocol import (
    MAX_BYTES, MAX_CALLS, MODEL, AstraError, Completion, Message, ToolCall,
    Usage, count, parse_object, require, text,
)

EVENT_LIMIT = 256 * 1024


def events(blocks: Iterable[bytes]) -> Iterator[bytes]:
    """Read LF or CRLF events without assuming TCP boundaries align with UTF-8."""
    line = bytearray()
    data = []
    size = total = 0
    for block in blocks:
        total += len(block)
        require(total <= MAX_BYTES, "response_too_large")
        start = 0
        while start < len(block):
            end = block.find(b"\n", start)
            line.extend(block[start:] if end < 0 else block[start:end])
            require(size + len(line) <= EVENT_LIMIT, "event_too_large")
            if end < 0:
                break
            start = end + 1
            raw = bytes(line).removesuffix(b"\r")
            line.clear()
            if not raw:
                if data:
                    yield b"\n".join(data)
                    data.clear()
                size = 0
            elif raw.startswith(b"data:"):
                data.append(raw[5:].removeprefix(b" "))
                size += len(raw)
            elif not raw.startswith(b":"):
                raise AstraError("invalid_sse_field")
    require(not line and not data, "truncated_event")


@dataclass
class _CallParts:
    identity: str | None = None
    names: list[str] = field(default_factory=list)
    arguments: list[str] = field(default_factory=list)
    kind: str | None = None

    def add(self, delta: dict) -> None:
        if delta.get("id") is not None:
            identity = text(delta["id"])
            require(self.identity in (None, identity), "tool_id_changed")
            self.identity = identity
        if delta.get("type") is not None:
            require(delta["type"] == "function", "unsupported_tool_type")
            self.kind = "function"
        fn = delta.get("function", {})
        require(isinstance(fn, dict), "invalid_function")
        if fn.get("name") is not None:
            self.names.append(text(fn["name"], optional=True))
        if fn.get("arguments") is not None:
            self.arguments.append(text(fn["arguments"], optional=True))

    def finish(self) -> ToolCall:
        require(self.identity and self.kind, "missing_tool_identity")
        return ToolCall(self.identity, "".join(self.names), "".join(self.arguments))


class _Reply:
    def __init__(self, stream: bool):
        self.streaming = stream
        self.identity = self.finish = self.usage = None
        self.content: list[str] = []
        self.reasoning: list[str] = []
        self.calls: dict[int, _CallParts] = {}

    def feed(self, obj: dict) -> str:
        require("error" not in obj, "remote_error")
        kind = "chat.completion.chunk" if self.streaming else "chat.completion"
        require(obj.get("object") == kind and obj.get("model") == MODEL, "wrong_response")
        identity = text(obj.get("id"))
        require(self.identity in (None, identity), "response_id_changed")
        self.identity = identity
        choices = obj.get("choices")
        require(isinstance(choices, list), "invalid_choices")
        if not choices:
            require(self.streaming and self.finish and self.usage is None, "usage_order")
            self.usage = Usage.read(obj.get("usage"))
            return ""

        require(not self.finish and len(choices) == 1, "choice_order")
        choice = choices[0]
        require(isinstance(choice, dict) and count(choice.get("index")) == 0, "choice_index")
        row = choice.get("delta" if self.streaming else "message")
        require(isinstance(row, dict) and row.get("role", "assistant") == "assistant", "role")
        require(row.get("function_call") is None and not row.get("refusal"), "unsupported_reply")
        chunk = text(row.get("content"), optional=True)
        if chunk:
            self.content.append(chunk)
        reason = text(row.get("reasoning_content"), optional=True)
        if reason:
            self.reasoning.append(reason)
        calls = row.get("tool_calls")
        if calls is not None:
            require(isinstance(calls, list), "invalid_calls")
            for position, call in enumerate(calls):
                require(isinstance(call, dict), "invalid_call")
                index = count(call.get("index")) if self.streaming else position
                require(index < MAX_CALLS, "too_many_calls")
                self.calls.setdefault(index, _CallParts()).add(call)
        finish = choice.get("finish_reason")
        if finish is not None:
            require(finish in ("stop", "length", "tool_calls"), "finish_reason")
            self.finish = finish
        if obj.get("usage") is not None:
            require(self.finish and self.usage is None, "usage_order")
            self.usage = Usage.read(obj["usage"])
        return chunk

    def result(self) -> Completion:
        require(self.finish is not None, "missing_finish")
        require(self.usage is not None, "missing_usage")
        require(bool(self.calls) == (self.finish == "tool_calls"), "incomplete_tool_calls")
        require(sorted(self.calls) == list(range(len(self.calls))), "tool_index_gap")
        calls = tuple(self.calls[i].finish() for i in range(len(self.calls)))
        require(len({call.id for call in calls}) == len(calls), "duplicate_tool_id")
        content = "".join(self.content)
        require(calls or content.strip(), "empty_answer")
        message = Message("assistant", content or None, calls)
        return Completion(message, self.finish, self.usage, "".join(self.reasoning))


def from_json(obj: dict) -> Completion:
    reply = _Reply(stream=False)
    reply.feed(obj)
    return reply.result()


def from_stream(blocks: Iterable[bytes], on_text: Callable[[str], None]) -> Completion:
    reply = _Reply(stream=True)
    for data in events(blocks):
        if data == b"[DONE]":
            return reply.result()
        chunk = reply.feed(parse_object(data))
        if chunk:
            on_text(chunk)  # Provisional text only. Calls remain private until DONE.
    raise AstraError("missing_done")
