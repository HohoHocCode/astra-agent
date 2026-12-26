"""Private entry point for a single scripted worker. Control is via inherited pipes."""
import os
import socket
import sys
import threading
import time
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from astra.client import HOST
from astra.coding import _handler
from astra.mock import FixtureHandler, _LoopbackServer, chunk, sse
from astra.protocol import encode, parse_object, require
from astra.scenario import AnalystHandler, _call


class ExclusiveServer(_LoopbackServer):
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class Crash(FixtureHandler):
    def reply(self, body):
        os._exit(17)  # Controlled crash on the first authenticated chat request.


class Stall(FixtureHandler):
    def reply(self, body):
        time.sleep(30)
        return super().reply(body)


class Interrupted(FixtureHandler):
    def reply(self, body):
        # A complete-looking tool call lacks the mandatory stream terminator.
        payload = _call(1, "get_project_structure")
        return "text/event-stream", payload.split(b"data: [DONE]")[0]


class CancelAfterEdit(_handler("S07")):
    def reply(self, body):
        if len(body["messages"]) == 10:
            return "text/event-stream", sse(chunk({"content": "Verifying change"}),
                                            done=False)
        return super().reply(body)


HANDLERS = {
    "protocol": FixtureHandler, "agent": AnalystHandler, "coding": _handler("S07"),
    "crash": Crash, "stall": Stall, "interrupted": Interrupted, "cancel": CancelAfterEdit,
}


def main() -> int:
    control = sys.stdin.buffer
    command = control.readline(256)
    if not command:
        return 1
    data = parse_object(command)
    profile, key = data["profile"], data["key"]
    require(len(key) == 64 and key.isascii() and key.isalnum(), "invalid_session_key")
    if profile == "startup_timeout":
        control.read(1)
        return 0
    if profile in ("multi", "multi_crash"):
        from astra.multi_coding import handler
        responder = handler(on_crash=(lambda: os._exit(17)) if profile == "multi_crash" else None)
    else:
        responder = HANDLERS[profile]
    with ExclusiveServer((HOST, 0), responder) as server:
        server.authorization = ("Bearer " + key).encode("ascii")
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            sys.stdout.buffer.write(encode({"pid": os.getpid(), "port": server.server_port}) + b"\n")
            sys.stdout.buffer.flush()
            control.read(1)  # EOF is a cooperative stop, also when the parent disappears.
        finally:
            server.shutdown()
            thread.join()
            server.authorization = b""
    return 0


if __name__ == "__main__":
    sys.exit(main())
