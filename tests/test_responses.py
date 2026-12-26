import unittest

from astra.mock import USAGE, chunk, sse
from astra.protocol import MAX_BYTES, MODEL, AstraError, ToolCall
from astra.responses import EVENT_LIMIT, events, from_json, from_stream


def piece(index, args, name=None, identity=None):
    delta = {"index": index, "function": {"arguments": args}}
    if name is not None:
        delta.update(type="function", id=identity)
        delta["function"]["name"] = name
    return chunk({"tool_calls": [delta]})


def read(data):
    return from_stream([data], lambda _: None)


END = chunk({}, "stop")
USAGE_ROW = chunk(usage=USAGE)
TEXT = chunk({"content": "Chào Việt Nam! 🧪"})
CALL = piece(0, '{"x":42}', "lookup", "a")
CALL_END = chunk({}, "tool_calls")


class StreamTests(unittest.TestCase):
    def test_one_byte_at_a_time_preserves_unicode_and_hides_reasoning(self):
        data = sse(chunk({"role": "assistant", "content": ""}),
                   chunk({"reasoning_content": "hidden"}), TEXT, END, USAGE_ROW)
        visible = []
        result = from_stream((data[i:i+1] for i in range(len(data))), visible.append)
        self.assertEqual(visible, ["Chào Việt Nam! 🧪"])
        self.assertEqual(result.message.content, "".join(visible))
        self.assertEqual(result.reasoning, "hidden")
        self.assertEqual((result.usage.reasoning, result.usage.cached), (2, 6))

    def test_lf_multiline_data_and_heartbeat(self):
        self.assertEqual(list(events([b": ping\n\ndata: a\ndata: b\n\n"])), [b"a\nb"])
        self.assertEqual(read(sse(TEXT, END, USAGE_ROW).replace(b"\r\n", b"\n")).finish, "stop")

    def test_two_interleaved_calls_are_sorted_by_index(self):
        data = sse(piece(1, '{"b":', "two", "b"),
                   piece(0, '{"a":', "one", "a"), piece(1, "2}"), piece(0, "1}"),
                   CALL_END, USAGE_ROW)
        result = read(data)
        self.assertEqual(result.message.calls, (ToolCall("a", "one", '{"a":1}'),
                                                ToolCall("b", "two", '{"b":2}')))
        self.assertIsNone(result.message.content)

    def test_inline_usage(self):
        result = read(sse(TEXT, chunk({}, "length", usage=USAGE)))
        self.assertEqual(result.finish, "length")

    def test_never_return_partial_calls(self):
        for data in (
            sse(CALL, CALL_END, USAGE_ROW, done=False),
            sse(CALL, END, USAGE_ROW),
            sse(CALL, chunk({}, "length"), USAGE_ROW),
            sse(CALL_END, USAGE_ROW),
            sse(piece(0, '{"x":', "f", "a"), CALL_END, USAGE_ROW),
            sse(piece(0, "[]", "f", "a"), CALL_END, USAGE_ROW),
            sse(piece(0, "{}", "f"), CALL_END, USAGE_ROW),
            sse(piece(0, "{}"), CALL_END, USAGE_ROW),
            sse(piece(1, "{}", "f", "b"), CALL_END, USAGE_ROW),
            sse(CALL, piece(1, "{}", "f", "a"), CALL_END, USAGE_ROW),
            sse(CALL, piece(0, "", "x", "b"), CALL_END, USAGE_ROW),
            sse(piece(0, {"a": 1}, "f", "a"), CALL_END, USAGE_ROW),
        ):
            with self.subTest(data=data[:120]), self.assertRaises(AstraError):
                read(data)

    def test_reject_untrusted_envelopes(self):
        for broken in ({"id": "different"}, {"model": "different"}, {"error": "private"},
                       {"choices": []}, {"object": "other"}, {"choices": [None]}):
            with self.subTest(broken=broken), self.assertRaises(AstraError):
                read(sse(TEXT, END | broken, USAGE_ROW))

    def test_reject_bad_sequence_and_malformed_data(self):
        for data in (sse(), sse(END, USAGE_ROW), sse(TEXT, USAGE_ROW), sse(TEXT, END),
                     sse(TEXT, END, TEXT, USAGE_ROW), sse(TEXT, END, USAGE_ROW, USAGE_ROW),
                     sse(TEXT, END, USAGE_ROW)[:-1], b"data: \xff\n\n", b"data: {\n\n",
                     b"wrong: [DONE]\n\n", sse(chunk({"function_call": {}}), END, USAGE_ROW)):
            with self.assertRaises(AstraError):
                read(data)

    def test_bounded_decoding(self):
        with self.assertRaisesRegex(AstraError, "event_too_large"):
            read(b"x" * (EVENT_LIMIT + 1))
        # Reuse one small heartbeat many times instead of allocating a whole response.
        heartbeat = b":" + b"a" * 4094 + b"\n"
        with self.assertRaisesRegex(AstraError, "response_too_large"):
            list(events(heartbeat for _ in range(MAX_BYTES // len(heartbeat) + 1)))

    def test_nonstream_uses_same_tool_validation(self):
        response = {"id": "c", "object": "chat.completion", "model": MODEL,
                    "usage": USAGE, "choices": [{"index": 0, "finish_reason": "stop",
                    "message": {"role": "assistant", "content": None,
                                "tool_calls": [{"id": "abc", "type": "function",
                                                "function": {"name": "f", "arguments": "{}"}}]}}]}
        with self.assertRaisesRegex(AstraError, "incomplete_tool_calls"):
            from_json(response)
        response["choices"][0]["finish_reason"] = "tool_calls"
        self.assertEqual(from_json(response).message.calls[0].name, "f")
