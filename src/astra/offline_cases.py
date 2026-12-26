"""S41–S55 use temporary, explicitly synthetic packages. No nested suite runs."""
import json
from pathlib import Path
import tempfile

from . import environment
from .offline_package import ROOT, portable, standalone, write_bundle
from .protocol import AstraError, require
from .recovery_drill import child, drill
from .recovery_journal import Journal, recover, status

TASKS = tuple(f"S{n}" for n in range(41, 56))
FIXTURE_REVISION = "0" * 40  # Never used by the publication path.


def _expect_error(action, expected):
    try:
        action()
    except (portable.RecoveryError, AstraError) as error:
        require(str(error) == expected, "wrong_rejection")
        return {"outcome": expected}
    raise AstraError("missing_rejection")


def _package_case(key, base):
    files = portable.read_source(ROOT)
    folder, ref = write_bundle(base, files, FIXTURE_REVISION)
    if key == "S42":
        restored, result = portable.verify(folder, ref)
        require(restored == files and not any(name.startswith(
            (".git/", "sessions/", "runtime/", "artifacts/", "private/")) for name in restored),
            "inventory_mismatch")
        return {"outcome": "inventory_checked", "files": result["files"]}
    if key == "S43":
        second = base / "second"
        second.mkdir()
        other, ref2 = write_bundle(second, dict(reversed(list(files.items()))), FIXTURE_REVISION)
        require(ref == ref2 and (folder / "astra-source.zip").read_bytes()
                == (other / "astra-source.zip").read_bytes(), "non_reproducible")
        return {"outcome": "byte_identical"}
    if key in ("S44", "S45"):
        if key == "S44":
            files["run.py"] += b"\n# changed fixture\n"
            archive = portable.archive(files)
        else:
            import zipfile
            import io
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr("README.md", files["README.md"])
            archive = buf.getvalue()
        (folder / "astra-source.zip").write_bytes(archive)
        expected = "manifest_mismatch" if key == "S44" else "inventory_mismatch"
        return _expect_error(lambda: portable.verify(folder, ref), expected)
    if key == "S46":
        manifest = folder / "manifest.json"
        meta = json.loads(manifest.read_bytes())
        meta["schemas"]["package"] = 999
        manifest.write_bytes(portable.canonical(meta))
        return _expect_error(lambda: portable.verify(folder, ref), "unsupported_schema")
    if key == "S48":
        existing = base / ("restored-astra-" + FIXTURE_REVISION[:12])
        existing.mkdir()
        marker = existing / "preserve.txt"
        marker.write_bytes(b"preserve")
        result = _expect_error(lambda: portable.restore(folder, ref), "destination_exists")
        require(list(existing.iterdir()) == [marker] and marker.read_bytes() == b"preserve",
                "destination_changed")
        return result
    if key == "S49":
        result = portable.probes(ROOT)
        require(result["external_requests"] == 0 and result["local_imports"], "offline_probe")
        return {"outcome": "local_probes", **result}
    require(key in ("S47", "S55"), "unknown_task")
    report = (portable.restore(folder, ref) if key == "S47"
              else standalone(folder, "restore", ref))
    require(report["restored"] and report["local_imports"] and report["git_probe"]
            and report["external_requests"] == 0 and "agent" in report["probes"]
            and portable.read_source(base / report["directory"]) == files, "restore_unverified")
    return {"outcome": "clean_restore" if key == "S47" else "standalone_restore",
            "files": len(files), "probes": report["probes"], "local_imports": True}


def _journal_case(key, base):
    if key == "S54":
        return {"outcome": "idempotent", **drill()}
    child(base, "two")
    summary = status(base)
    require(summary["status"] == "RECOVERY_REQUIRED" and len(summary["transactions"]) == 1,
            "missing_journal")
    ident = summary["transactions"][0]["transaction"]
    journal = Journal(base, ident).load()
    require(len(journal.inspect()) == 2, "missing_writes")
    if key == "S51":
        return {"outcome": "interruption_detected"}
    if key == "S52":
        restored = child(base, "restore")
        require(restored["writes"] == 2 and not journal.load().inspect(), "restore_incomplete")
        return {"outcome": "reverse_restore", "writes": restored["writes"]}
    journal.file.write_bytes(b'{"partial":')
    before = {p: p.read_bytes() for p in journal.path.rglob("*") if p.is_file()}
    result = _expect_error(lambda: recover(base, ident), "recovery_blocked")
    require(status(base)["status"] == "RECOVERY_BLOCKED"
            and before == {p: p.read_bytes() for p in journal.path.rglob("*") if p.is_file()},
            "evidence_changed")
    return result


def exercise(key):
    require(key in TASKS, "unknown_task")
    if key in ("S41", "S50"):
        report = environment.inspect()
        require(report["status"] == "READY" and not report["live_launch_permitted"],
                "environment_unready")
        if key == "S41":
            return {"outcome": "ready"}
        degraded = environment.assess({**report["checks"], "git": False})
        require(degraded == "DEGRADED", "missing_git_unhandled")
        return {"outcome": "git_degraded"}
    with tempfile.TemporaryDirectory(prefix="astra-journal-") as temp:
        try:
            return (_journal_case if key in ("S51", "S52", "S53", "S54")
                    else _package_case)(key, Path(temp))
        except portable.RecoveryError as error:
            raise AstraError(str(error)) from None
