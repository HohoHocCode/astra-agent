"""Disposable workspaces for the host's registered, trusted fixtures."""

import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile

from .protocol import AstraError, require


_NAME = re.compile(r"(?:src/astra/[A-Za-z0-9_-]+\.py|[A-Za-z0-9_-]+\.(?:py|json))")
_DEVICE = re.compile(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])\.", re.IGNORECASE)
_AREAS = ("baseline", "candidate", "evaluation", "state", "results")


def _inputs(files: dict[str, bytes]) -> dict[str, bytes]:
    require(type(files) is dict, "sandbox_input")
    names = set()
    for name, data in files.items():
        require(type(name) is str and _NAME.fullmatch(name)
                and not _DEVICE.match(name.rsplit("/", 1)[-1])
                and type(data) is bytes, "sandbox_input")
        require(name.casefold() not in names, "sandbox_collision")
        names.add(name.casefold())
    return files.copy()


def _identity(path: Path, directory: bool) -> tuple[int, int]:
    info = path.lstat()
    require(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and (stat.S_ISDIR(info.st_mode) if directory
                 else stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
            and info.st_ino != 0, "sandbox_owner")
    return info.st_dev, info.st_ino


def _fingerprint(data: bytes) -> tuple[int, bytes]:
    return len(data), hashlib.sha256(data).digest()


class Sandbox:
    """One process, one workspace. Only this live instance may resume removal."""

    def __init__(self, sources: dict[str, bytes], candidate: dict[str, bytes],
                 evaluation: dict[str, bytes]):
        self._sources = _inputs(sources)
        self._additions = _inputs(candidate)
        self._evaluation = _inputs(evaluation)
        require(not {n.casefold() for n in sources} & {n.casefold() for n in candidate},
                "sandbox_collision")
        self._owner = os.getpid()
        self._root: Path | None = None
        self._parents: dict[Path, tuple[int, int]] = {}
        self._owned: dict[Path, tuple[int, int]] = {}
        self._files: dict[Path, tuple[int, bytes]] = {}
        self._extra: list[Path] = []
        self._pending: Path | None = None
        self._phase = "new"
        self.rollback_verified = False
        self.cleanup_verified = False

    @property
    def root(self) -> Path:
        require(self._root is not None, "sandbox_inactive")
        return self._root

    @property
    def baseline(self) -> Path:
        return self.root / "baseline"

    @property
    def candidate(self) -> Path:
        return self.root / "candidate"

    @property
    def evaluation(self) -> Path:
        return self.root / "evaluation"

    @property
    def state(self) -> Path:
        return self.root / "state"

    @property
    def results(self) -> Path:
        return self.root / "results"

    def record(self) -> dict:
        return {"status": self._phase, "remaining_files": len(self._files),
                "remaining_directories": len(self._owned) - len(self._files),
                "rollback_verified": self.rollback_verified,
                "cleanup_verified": self.cleanup_verified}

    def _check_parent(self) -> None:
        require(self._owner == os.getpid(), "sandbox_owner")
        for parent, identity in self._parents.items():
            require(_identity(parent, True) == identity, "sandbox_owner")

    def _mkdir(self, path: Path) -> None:
        path.mkdir(mode=0o700)
        self._owned[path] = _identity(path, True)

    def _copy(self, area: Path, files: dict[str, bytes]) -> None:
        for name, data in files.items():
            path = area / name
            if path.parent not in self._owned:
                self._mkdir(area / "src")
                self._mkdir(path.parent)
            with path.open("xb") as stream:
                self._owned[path] = _identity(path, False)
                self._files[path] = _fingerprint(data)
                stream.write(data)

    def __enter__(self):
        require(self._phase == "new", "sandbox_inactive")
        self._phase = "creating"
        try:
            parent = Path(tempfile.gettempdir()).absolute()
            for path in (*reversed(parent.parents), parent):
                self._parents[path] = _identity(path, True)
            self._check_parent()
            self._root = Path(tempfile.mkdtemp(prefix="astra-sandbox-", dir=parent))
            require(self.root.parent == parent, "sandbox_owner")
            self._owned[self.root] = _identity(self.root, True)
            for area in _AREAS:
                self._mkdir(self.root / area)
            self._copy(self.baseline, self._sources)
            self._copy(self.candidate, self._sources)
            self._copy(self.evaluation, self._evaluation)
            original = set(self._owned)
            self._copy(self.candidate, self._additions)
            self._extra = [path for path in self._owned if path not in original]
            self._verify()
            self._phase = "active"
            return self
        except BaseException as error:
            if self._owned:
                self._phase = "cleaning"
                self.cleanup()
            if isinstance(error, OSError):
                raise AstraError("sandbox_create") from None
            raise

    def _check(self, path: Path) -> None:
        directory = path not in self._files
        require(_identity(path, directory) == self._owned[path], "sandbox_owner")
        if not directory:
            size, digest = self._files[path]
            require(path.lstat().st_size == size, "sandbox_fingerprint")
            with path.open("rb") as stream:
                require(_fingerprint(stream.read(size + 1)) == (size, digest),
                        "sandbox_fingerprint")

    def _verify(self) -> None:
        self._check_parent()
        # Parents always precede children. Never descend into an unregistered entry.
        children = {}
        for path in self._owned:
            children.setdefault(path.parent, set()).add(path.name)
        for path in self._owned:
            self._check(path)
            if path not in self._files:
                require({p.name for p in path.iterdir()} == children.get(path, set()),
                        "sandbox_inventory")

    def verify(self) -> bool:
        require(self._phase in ("active", "rolled_back"), "sandbox_inactive")
        try:
            self._verify()
        except OSError:
            raise AstraError("sandbox_inventory") from None
        return True

    def _forget(self, path: Path) -> None:
        self._files.pop(path, None)
        self._owned.pop(path, None)
        self._pending = None

    def _reconcile(self) -> None:
        # An interrupt may land between unlink/rmdir and the in-memory update.
        self._check_parent()
        if self._pending is not None:
            path = self._pending
            for parent in reversed(path.parents):
                if parent in self._owned:
                    self._check(parent)
            try:
                path.lstat()
            except FileNotFoundError:
                self._forget(path)
        self._verify()

    def _remove(self, path: Path) -> None:
        self._check_parent()
        for parent in reversed(path.parents):
            if parent in self._owned:
                self._check(parent)
        self._check(path)
        self._pending = path
        if path in self._files:
            path.unlink()
        else:
            path.rmdir()
        self._forget(path)

    def rollback(self) -> bool:
        if self._phase in ("cleaning", "clean") and self.rollback_verified:
            return True
        require(self._phase in ("active", "rolling_back", "rolled_back"), "sandbox_inactive")
        try:
            self._phase = "rolling_back"
            self._reconcile()
            for path in reversed(self._extra):
                if path in self._owned:
                    self._remove(path)
            self._verify()
            self._phase = "rolled_back"
            self.rollback_verified = True
        except OSError:
            raise AstraError("sandbox_rollback") from None
        return True

    def cleanup(self) -> bool:
        if self.cleanup_verified:
            return True
        if self._phase != "cleaning":
            self.rollback()
        try:
            self._phase = "cleaning"
            self._reconcile()
            for path in reversed(tuple(self._owned)):
                self._remove(path)
            self._check_parent()
            try:
                self.root.lstat()
            except FileNotFoundError:
                self.cleanup_verified = True
                self._phase = "clean"
                return True
            raise AstraError("sandbox_owner")
        except OSError:
            raise AstraError("sandbox_cleanup") from None

    def resume(self) -> bool:
        require(self._phase in ("rolling_back", "cleaning", "clean"), "sandbox_inactive")
        return self.cleanup()

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.cleanup()
