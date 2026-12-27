"""Private stdio bridge to the installed, guarded Boost launcher. Never a TCP server."""
from __future__ import annotations

import contextlib
import os
import queue
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from astra.client import CHAT, LocalClient
from astra.live_wire import MAX_FRAME, clock_row, envelope, frame, request_from, verify_source
from astra.protocol import (
    CONTEXT, MAX_BYTES, MODEL, AstraError, parse_object, require,
)
from astra.responses import events, from_json, from_stream


class Channel:
    """Keep launcher prints off the wire. EOF from the parent retires only our own job."""

    def __init__(self):
        self.out = sys.stdout.buffer
        self.inbox = queue.Queue(maxsize=2)
        self.lost = threading.Event()
        self.stage = "install"
        self.failure = None
        self.box = None
        threading.Thread(target=self._pump, daemon=True).start()

    def abort(self, code):
        self.failure = self.failure or code
        self.lost.set()
        if self.box is not None:
            self.box.stop(code)

    def _pump(self):
        pending = bytearray()
        try:
            while True:
                block = os.read(sys.stdin.fileno(), 65536)
                if not block:
                    break
                pending.extend(block)
                require(len(pending) <= MAX_FRAME, "frame_size")
                while b"\n" in pending:
                    line, _, pending = pending.partition(b"\n")
                    self.inbox.put_nowait(parse_object(bytes(line)))
        except (OSError, ValueError, AstraError, queue.Full):
            pass
        self.abort("parent_closed")

    def recv(self, check=lambda: None, limit=300):
        end = time.monotonic() + limit
        while True:
            require(not self.lost.is_set(), self.failure or "parent_closed")
            check()
            require(time.monotonic() < end, "live_idle")
            try:
                return self.inbox.get(timeout=.3)
            except queue.Empty:
                continue

    def send(self, kind, **fields):
        self.out.write(frame(dict(type=kind, **fields)))
        self.out.flush()

    def progress(self, step):
        self.stage = step
        self.send("stage", step=step)


def external_busy(total, previous, current, seconds, cpus):
    """Estimate host load outside the owned process tree, in whole-machine percent."""
    require(seconds > 0 and cpus > 0, "load_measurement")
    ours = sum(max(0, used - previous.get(pid, used)) for pid, used in current.items())
    return max(0, total - 100 * ours / (seconds * cpus))


def competing_load(other, apps, streak):
    # Kernel, interrupts and disk faults during a model load cannot be attributed
    # to a competing application. Count application time and system saturation separately.
    return streak + 1 if apps >= 30 or other >= 60 else 0


@contextlib.contextmanager
def courtesy(b, pipe, boss, directory):
    """Additional admission/yield checks. These do not replace any launcher gate."""
    stop = threading.Event()
    ps = b.psutil

    def watch():
        try:
            cpu, stamp, busy, prior = {}, time.monotonic(), 0, {}
            ps.cpu_percent()
            while not stop.wait(1.5):
                apps = b.cg.query_gpu_compute_apps()
                if stop.is_set():
                    return
                with boss.gate:
                    if boss.stopped:
                        return
                    proc = boss.p
                children = [] if proc is None else [ps.Process(proc.pid)]
                if children:
                    children.extend(children[0].children(recursive=True))
                owned = {p.pid for p in children}
                if any(row.get("pid") not in owned for row in apps):
                    pipe.abort("yield_gpu")
                    return
                now = time.monotonic()
                counters = {}
                for p in children:
                    t = p.cpu_times()
                    counters[p.pid] = t.user + t.system
                total = ps.cpu_percent()
                scale = 100 / (ps.cpu_count() * (now - stamp))
                other = external_busy(total, cpu, counters, now - stamp, ps.cpu_count())
                external = {}
                for q in ps.process_iter(["pid", "name", "create_time", "cpu_times"]):
                    info = q.info
                    if (info["name"] or "").lower() in ("vmmem", "vmmemwsl"):
                        pipe.abort("yield_wsl")
                        return
                    v = info["cpu_times"]
                    if q.pid in owned or q.pid in (0, 4, os.getpid()) or v is None:
                        continue
                    external[q.pid, info["create_time"]] = v.user + v.system
                delta = [max(0, v - prior.get(pid, v)) * scale for pid, v in external.items()]
                b.append(directory / "courtesy.jsonl",
                         dict(total=round(total, 2), owned=round(total - other, 2),
                              other=round(other, 2), applications=round(sum(delta), 2),
                              busiest=round(max(delta, default=0), 2), streak=busy))
                prior = external
                busy = competing_load(other, sum(delta), busy)
                if busy >= 4:
                    pipe.abort("yield_cpu")
                    return
                cpu, stamp = counters, now
        except BaseException:
            if not stop.is_set() and not boss.stopped:
                pipe.abort("yield_monitor")

    thread = threading.Thread(target=watch, daemon=True)
    thread.start()
    try:
        yield
        require(not pipe.failure, pipe.failure or "yield_monitor")
    finally:
        stop.set()
        thread.join(7)
        require(not thread.is_alive(), "yield_monitor")


def capture(client, data, check, send):
    """Measure first visible content or call separately from the engine-reported TTFT."""
    t = time.monotonic()
    first, timing = None, None
    stream = data["stream"]
    with client._response(CHAT, data, stream=stream) as res:
        if stream:
            def blocks():
                nonlocal first, timing
                for part in events(iter(lambda: res.read1(8192), b"")):
                    check()
                    if part != b"[DONE]":
                        packet = parse_object(part)
                        if packet.get("timings") is not None:
                            require(timing is None, "duplicate_timings")
                            timing = packet["timings"]
                        for row in packet.get("choices", []):
                            delta = row.get("delta", {})
                            if first is None and (delta.get("content") or delta.get("tool_calls")):
                                first = time.monotonic() - t
                    yield b"data: " + part + b"\n\n"

            reply = from_stream(blocks(), lambda part: send("text", fragment=part))
        else:
            raw = res.read(MAX_BYTES + 1)
            require(len(raw) <= MAX_BYTES and res.length in (0, None), "response_size")
            packet = parse_object(raw)
            timing = packet.get("timings")
            reply = from_json(packet)
    require(isinstance(timing, dict), "missing_timings")
    return reply, timing, time.monotonic() - t, first


def turn(b, pipe, session, client, data):
    request_from(data)
    tag = "turn" + str(len(session.history) + 1)
    started = time.monotonic()
    session.m.cool()
    session.check_owner()
    old = b.done_lines(session.log)
    require(len(old) == len(session.history), "unexpected_activity")
    session.begin("trial:" + tag)
    reply, timing, wall, first = capture(client, data, session.check, pipe.send)
    session.m.capture_fresh_pair("trial:" + tag)
    session.check_owner()
    for _ in range(25):
        logs = b.done_lines(session.log)
        if len(logs) > len(old):
            break
        time.sleep(.05)
        session.check()
    require(len(logs) == len(old) + 1 and logs[:-1] == old, "completion_count")
    row = clock_row(reply, timing, b.finished(logs[-1]), data["max_tokens"],
                    wall, first, session.doc["settings"]["draft"])
    session.m.cool()
    time.sleep(.5)
    session.begin("trim:" + tag)
    trim = client.trim()
    session.m.capture_fresh_pair("trim:" + tag)
    session.check_owner()
    row.update(key=tag, stream=data["stream"], total_s=round(time.monotonic() - started, 6),
               trim={k: trim[k] for k in ("status", "before_mib", "after_mib")})
    session.history.append(row)
    b.append(session.d / "counters.jsonl", row)
    pipe.send("result", response=envelope(reply), metrics=row)


def serve(b, session, pipe):
    client = LocalClient(b.PORT, session.secret, timeout=session.doc["request_timeout"],
                         check_owner=session.check_owner)
    try:
        client.verify()
        pipe.send("ready", **b.load(session.d / "ready.json"))
        while True:
            cmd = pipe.recv(session.check)
            if cmd == {"op": "stop"}:
                break
            if cmd == {"op": "health"}:
                client.verify()
                pipe.send("healthy", model=MODEL, loaded=True, api_key=True, status="ok",
                          service="basalt", max_context=CONTEXT)
                continue
            require(cmd.keys() == {"op", "request"} and cmd["op"] == "chat", "unknown_op")
            pipe.stage = "chat"
            turn(b, pipe, session, client, cmd["request"])
    finally:
        client.close()


def verify_interrupted(b, d, ended):
    """Allow Windows to retire the listener. Never terminate a foreign owner."""
    first = listeners = len(b.sockets())
    for _ in range(20):
        if not listeners:
            break
        time.sleep(.15)
        listeners = len(b.sockets())
    files = len(list(d.glob("local_*")))
    b.save(d / "interrupted_job.json", dict(active=ended["active"], session_files=files,
           listeners=listeners, initial_listeners=first))
    require(not listeners and not files and ended["active"] == 0, "interrupted_cleanup_failed")


def launch(b, pipe, doc):
    from forge_driver import driver

    pipe.progress("admission")
    b.idle()
    b.avail(15, 5.85)
    require(not b.cg.query_gpu_compute_apps(), "yield_gpu")
    root = b.ours(b.ROOTCHAT)
    root.mkdir(exist_ok=True)
    d = b.ours(root / ("session_" + str(time.time_ns())))
    d.mkdir()
    try:
        with b.exclusive("local_" + d.name):
            pipe.progress("preflight_one")
            env = b.armed(d)
            require(not pipe.lost.is_set(), "parent_closed")
            boss = pipe.box = b.LocalBox(doc, d)
            try:
                with b.init_guard(d, boss) as monitor:
                    pipe.progress("preflight_two")
                    b.arm2(d, monitor, env)
                    library = driver(d)
                    monitor.raise_if_aborted("driver initialization")
                    session = b.Interactive(d, boss, monitor, doc)
                    with (d / "server.log").open("xb") as fp:
                        with courtesy(b, pipe, boss, d):
                            pipe.progress("startup")
                            require(not pipe.lost.is_set(), "parent_closed")
                            session.ready(fp, env)
                            serve(b, session, pipe)
                            session.check_owner()
                            require(len(b.done_lines(session.log)) == len(session.history),
                                    "answer_count")
                            monitor.cool()
                        pipe.progress("teardown")
                        limits = b.final_checks(d, monitor, boss, [*session.phases, "teardown"])
            finally:
                try:
                    if boss.life._job:
                        verify_interrupted(b, d, boss.finish())
                except BaseException:
                    pipe.failure = "interrupted_cleanup_failed"
                    raise
                finally:
                    pipe.box = None
            require(not b.sockets() and not list(d.glob("local_*"))
                    and b.load(d / "job.json")["active"] == 0, "release_unverified")
            keys = [r["key"] for r in session.history]
            cross = b.cross(d, keys) if sum(r["wall_s"] for r in session.history) >= 8 else None
            fields = ("peak_vram_mib", "peak_temp_c", "min_avail_phys_gib",
                      "min_commit_margin_gib", "min_c_free_gib", "max_gap_s", "acpi_max_c")
            summary = {k: limits[k] for k in fields}
            b.save(d / "complete.json", dict(released=b.now(), guard=limits, exe=b.BOOST,
                   engine_proof=b.PROOF, profile=b.REF, run="astra", script=b.sha(__file__),
                   telemetry_crosscheck=cross, turns=session.history, auth_rejected=401, job=0))
        pipe.send("released", clean=True, guard=summary, cross_checked=cross is not None,
                  turns=len(session.history))
    except BaseException as exc:
        b.save(d / "status.json", dict(time=b.now(), stage=pipe.stage, exception=type(exc).__name__))
        raise


def screen(b):
    """Cheap, non-admitting snapshot. Leave both native preflights in charge."""
    ps = b.psutil
    cpu = ps.cpu_percent(5)
    free = ps.virtual_memory().available / 2**30
    rows = b.cg.query_gpu_compute_apps()
    ac = b.on_ac()
    idle = True
    try:
        b.idle()
    except RuntimeError:
        idle = False
    raw = b.subprocess.check_output(
        [str(b.rs.SMI), "--query-gpu=memory.used,utilization.gpu,temperature.gpu",
         "--format=csv,noheader,nounits"], creationflags=b.subprocess.CREATE_NO_WINDOW,
        timeout=5, text=True)
    used, util, temp = map(int, raw.strip().split(","))
    available = bool(idle and ac and not rows and used <= 160 and util == 0
                     and 0 < temp < 74 and free >= 5.85)
    return dict(available_gib=round(free, 3), ac=ac, idle=idle, compute=len(rows),
                used_mib=used, utilization=util, gpu_c=temp, cpu=cpu,
                wait_cpu=available and cpu >= 18, candidate=available and cpu < 18)


def main(pipe):
    require(os.name == "nt" and len(sys.argv) == 1 and sys.flags.isolated
            and sys.flags.dont_write_bytecode, "isolated_worker")
    verify_source(Path.cwd())
    sys.path.insert(0, str(Path.cwd() / "code"))
    import boost_terminal as b

    pipe.progress("verify")
    doc = b.verify()
    require(b.HOST == "127.0.0.1" and b.PORT == 8096 and doc["alias"] == MODEL
            and b.MAX == CONTEXT and doc["settings"]["draft"] == 8
            and b.MODEL.stat().st_size == 37_052_305_672, "profile_identity")
    pipe.send("verified", model=MODEL, context=CONTEXT, screen=screen(b))
    cmd = pipe.recv()
    while cmd == {"op": "resample"}:
        pipe.send("sample", screen=screen(b))
        cmd = pipe.recv()
    if cmd == {"op": "stop"}:
        pipe.send("released", clean=True, turns=0)
        return
    require(cmd == {"op": "start"}, "unknown_op")
    launch(b, pipe, doc)


if __name__ == "__main__":
    channel = Channel()
    with open(os.devnull, "w", encoding="utf8") as sink, contextlib.redirect_stdout(sink):
        try:
            main(channel)
        except BaseException as problem:
            # Never serialize a native exception, path, command line, key, model output or prompt.
            code = problem.code if isinstance(problem, AstraError) else "guard_" + channel.stage
            channel.send("error", stage=channel.stage, code=channel.failure or code,
                         status=getattr(problem, "status", None) if isinstance(problem, AstraError)
                         else None, category=type(problem).__name__)
            raise SystemExit(1)
