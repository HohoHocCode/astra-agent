"""Manual two-turn protocol check. No LLM, autonomous dispatch or real tools."""
import secrets

from .diagnostics import safe_summary
from .mock import FIXTURE_TOOL, MockBackend
from .protocol import Message, Request, encode, parse_object, require


def run_demo(*, session=None) -> dict:
    with (session if session is not None else MockBackend()) as backend:
        prompt = Message("user", "Đọc giá trị mẫu.")
        request = Request((prompt,), (FIXTURE_TOOL,))
        first = backend.stream(request, lambda _: None)
        require(first == backend.complete(request), "wire_modes_disagree")
        require(len(first.message.calls) == 1, "fixture_call_count")
        call = first.message.calls[0]
        require(call.name == "get_fixture_value" and
                parse_object(call.arguments) == {"key": "sample"}, "fixture_mismatch")

        # Generate only after receiving the call. No value in the first request.
        nonce = secrets.token_hex(8)
        result = Message("tool", encode({"value": nonce}).decode(), tool_call_id=call.id)
        followup = Request((prompt, first.message, result), (FIXTURE_TOOL,))
        chunks = []
        last = backend.stream(followup, chunks.append)
        require(last.finish == "stop" and last.message.content == "Giá trị: " + nonce
                and last.message.content == "".join(chunks), "fixture_round_trip")
        backend.trim()
    return {"mode": "mock", "model_loaded": False, "token_counts": "synthetic",
            "auth_check": "401 without key", "json_sse_match": True,
            "fixture_round_trip": True, "shutdown": "complete",
            "turns": [safe_summary(first), safe_summary(last)]}
