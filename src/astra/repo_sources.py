"""Public inputs fetched explicitly. No imports, checkout, extraction or execution."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile

from .protocol import AstraError, require
from .repo_provider import PINS, PUBLIC_FILES, SYNTHETIC, project_from_files
from .repo_samples import fixture

ROOT = Path(__file__).resolve().parents[2] / "private" / "repowise"
# Digest of sorted path -> upstream Git object IDs, including the upstream license.
INVENTORY = {
    "blinker": ("LICENSE.txt", "51b1c99fffa51a35d520a1720958c57784d31282342a2aea59f1be243a44f537"),
    "hooks": ("LICENSE", "f1062d8aa76a87354d633fa94a396474d464ed0311c712ef217dfe613afac686"),
}
CAP = 4 * 1024 * 1024


def _archive(name):
    require(name in PINS, "unknown_project")
    path = ROOT / "sources" / (name + "-" + PINS[name][1] + ".zip")
    require(path.resolve() == path, "invalid_cache")
    return path


def plain_member(entry):
    # Git's ZIP writer can omit the mode of ordinary files. No entry is extracted.
    # Only the exact pre-registered content can pass the inventory check below.
    mode = entry.external_attr >> 16
    return (not entry.is_dir() and not entry.external_attr & 0x410 and
            (mode == 0 or mode & 0o170000 == 0o100000))


def read_public(name, raw):
    require(name in PINS and type(raw) is bytes and 0 < len(raw) <= CAP, "invalid_archive")
    license_file, expected = INVENTORY[name]
    owner, commit, count, _ = PINS[name]
    prefix = f"{owner.split('/')[1]}-{commit}/"
    blobs, files = {}, {}
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as source:
            require(len(source.infolist()) <= 1500, "source_inventory")
            for entry in source.infolist():
                require(entry.filename.startswith(prefix), "source_revision")
                key = entry.filename[len(prefix):]
                if key != license_file and not (key.startswith(("src/", "tests/"))
                                               and key.endswith(".py")):
                    continue
                require((key == license_file or PUBLIC_FILES.fullmatch(key)) and key not in blobs
                        and len(blobs) <= count and entry.file_size <= 65536
                        and plain_member(entry),
                        "source_inventory")
                data = source.read(entry)
                git_header = f"blob {len(data)}\0".encode()
                blobs[key] = hashlib.sha1(git_header + data, usedforsecurity=False).hexdigest()
                if key != license_file:
                    files[key] = data.decode("utf-8")
    except (zipfile.BadZipFile, RuntimeError, UnicodeError, OSError, ValueError):
        raise AstraError("invalid_archive") from None
    canonical = json.dumps(blobs, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(canonical).hexdigest() == expected, "source_mismatch")
    return files


def public_files(name):
    path = _archive(name)
    require(path.is_file() and 0 < path.stat().st_size <= CAP, "source_unavailable")
    return read_public(name, path.read_bytes())


def provision(name):
    """Only this operation may download benchmark source. Use the pinned public URL."""
    from urllib.request import urlopen
    path = _archive(name)
    if not path.exists():
        owner, revision, _, _ = PINS[name]
        url = f"https://codeload.github.com/{owner}/zip/{revision}"
        try:
            with urlopen(url, timeout=40) as response:
                target = urlsplit(response.url)
                require(target.scheme == "https" and target.hostname == "codeload.github.com"
                        and response.status == 200, "source_transport")
                raw = response.read(CAP + 1)
        except OSError:
            raise AstraError("source_transport") from None
        read_public(name, raw)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(raw)
    files = public_files(name)
    return dict(project=name, revision=PINS[name][1], python_files=len(files),
                raw_bytes=sum(len(body.encode()) for body in files.values()),
                inventory_verified=True, indexed=False)


def load_project(name):
    if name == SYNTHETIC:
        return fixture()
    return project_from_files(name, public_files(name))
