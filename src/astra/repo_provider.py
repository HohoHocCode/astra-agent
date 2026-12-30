"""A closed set of read-only inputs. External providers supply paths, never source."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .protocol import require
from .repository_index import RepositoryIndex, SOURCE
from .task_analyzer import analyze

SYNTHETIC = "fixture"
# Name, upstream revision, number of tracked Python inputs, total raw bytes.
PINS = {
    "blinker": ("pallets-eco/blinker", "669f3a027828d19786e708b511277fabcd6b9532", 6, 34754),
    "hooks": ("pypa/pyproject-hooks", "4b7c6d113fb89b755d762a88712c8a6873cddd47", 22, 47718),
}
PROJECTS = (SYNTHETIC, *PINS)
PUBLIC_FILES = re.compile(r"(?:src|tests)/(?:[\w-]+/)*[\w-]+\.py", re.ASCII)
VERSION = "0.66.0"


@dataclass(frozen=True)
class Project:
    name: str
    revision: str
    index: RepositoryIndex
    excluded: tuple[str, ...] = ()

    def check(self):
        expected = "fixture-v1" if self.name == SYNTHETIC else PINS[self.name][1]
        require(self.revision == expected, "wrong_revision")
        self.index.assert_same(self.index.files)

    def identity(self):
        return dict(project=self.name, revision=self.revision, snapshot=self.index.digest,
                    files=len(self.index.symbols), bytes=self.index.size,
                    excluded=list(self.excluded))


def project_from_files(name, files):
    """Validate all registered bytes before projection. Omitted paths remain reportable."""
    require(name in PROJECTS and type(files) is dict, "unknown_project")
    for path, body in files.items():
        require(type(path) is str and PUBLIC_FILES.fullmatch(path) and type(body) is str,
                "invalid_source")
    if name == SYNTHETIC:
        revision = "fixture-v1"
    else:
        _, revision, count, size = PINS[name]
        require(len(files) == count and sum(len(v.encode()) for v in files.values()) == size,
                "source_inventory")
    skipped = tuple(sorted(path for path in files if not SOURCE.fullmatch(path)))
    index = RepositoryIndex({path: body.replace("\r\n", "\n") for path, body in files.items()
                             if path not in skipped})
    return Project(name, revision, index, skipped)


def question(value):
    """Only a single bounded question can enter a request or a report."""
    require(type(value) is str and value.isprintable() and value.strip()
            and not value.lstrip().startswith("-"), "invalid_query")
    require(analyze(value), "empty_query")
    return value


def source_path(index, path):
    require(type(path) is str and path in index.symbols, "path_not_available")
    return path


def identifier(index, path, name):
    source_path(index, path)
    require(type(name) is str and name and len(name) <= 240, "invalid_symbol")
    rows = [s for s in index.symbols[path] if s.name == name]
    require(len(rows) == 1, "ambiguous_symbol")
    return rows[0]


@dataclass(frozen=True)
class Observation:
    """One external observation can be shared across arms but only for this exact input."""
    snapshot: str
    query: str
    paths: tuple[str, ...]
    reason: str = ""
    calls: int = 0
    elapsed_ms: float = 0.0
    peak_mib: float = 0.0

    def validate(self, index, query):
        require(self.snapshot == index.digest and self.query == query, "observation_mismatch")
        require(type(self.paths) is tuple and len(self.paths) <= 20, "invalid_candidates")
        for path in self.paths:
            source_path(index, path)
        require(len(set(self.paths)) == len(self.paths), "duplicate_candidate")
        require(not self.reason or not self.paths, "mixed_observation")
