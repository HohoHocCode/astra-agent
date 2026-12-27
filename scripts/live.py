"""Opt-in research entry point. Requires an approved local installation and resources."""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from astra.live import LiveBackend
from astra.live_probes import PROBES, try_probe
from astra.protocol import AstraError, encode, require


def emit(**fields):
    print(encode(fields).decode(), flush=True)


def run_batch(backend, args, record):
    if args.action == "cycle":
        require(backend.health()["loaded"] and len(backend.models()) == 1, "health")
        record("ownership", {"ok": True})
    elif args.action == "protocol":
        for name in (args.case or PROBES):
            record(name, try_probe(backend, name))


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="action", required=True)
    modes.add_parser("doctor", help="Verify the installation without starting the engine")
    modes.add_parser("cycle", help="Verify cold load, authenticated health and shutdown")
    protocol = modes.add_parser("protocol", help="Use live chat completions and fresh tool codes")
    protocol.add_argument("--case", choices=PROBES, action="append")
    return cli


def execute(args):
    # Only aggregate measurements. A closed ledger needs an explicit successful release.
    backend = LiveBackend()
    started = time.monotonic()
    backend.preflight()
    try:
        emit(screen=backend.screen, verified=True)
        if args.action == "doctor":
            backend.shutdown()
            return 0
        if not backend.screen["candidate"]:
            backend.shutdown()
            emit(deferred="host_busy", engine_started=False)
            return 3
        base = ROOT / "private" / "runs"
        require(base.resolve() == base, "results_path")
        base.mkdir(parents=True, exist_ok=True)
        dest = base / f"{args.action}-{time.time_ns()}.jsonl"
        emit(ledger=dest.name)
        with dest.open("xb") as log:
            def note(**data):
                log.write(encode(data) + b"\n")
                log.flush()

            note(operation=args.action, screen=backend.screen)
            offset = 0
            passed = True

            def record(name, result):
                nonlocal offset, passed
                rows = backend.rows[offset:]
                offset = len(backend.rows)
                note(case=name, result=result, rows=rows)
                passed &= bool(result["ok"])
                emit(case=name, ok=result["ok"], reason=result.get("reason"), turns=len(rows),
                     seconds=round(sum(r["total_s"] for r in rows), 2))

            try:
                backend.start()
                note(startup=backend.ready)
                emit(started=True, startup_s=backend.ready["startup_including_checks_s"])
                run_batch(backend, args, record)
                require(offset == len(backend.rows), "unrecorded_turn")
                backend.shutdown()
                require(backend.release["turns"] == offset, "release_count")
                note(release=backend.release)
                emit(release=backend.release, elapsed_s=round(time.monotonic() - started, 3))
                return 0 if passed else 2
            except BaseException as exc:
                note(aborted=True, stage=backend.events[-1] if backend.events else {},
                     error=exc.code if isinstance(exc, AstraError) else type(exc).__name__,
                     pending=len(backend.rows) - offset)
                raise
    except BaseException:
        if backend.events:
            emit(last_event=backend.events[-1])
        raise
    finally:
        backend.cancel()


def main():
    args = parser().parse_args()
    try:
        return execute(args)
    except AstraError as exc:
        emit(error=exc.code, status=exc.status)
    except (OSError, ValueError) as exc:
        emit(error=type(exc).__name__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
