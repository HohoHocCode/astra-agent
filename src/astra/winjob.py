"""Small Windows bindings for Astra's own child, job and loopback listener."""
from __future__ import annotations

import ctypes as ct
import socket
import struct
import sys
from ctypes import wintypes as w

from .protocol import AstraError, require

MIB = 1024 * 1024


class _BasicLimits(ct.Structure):
    _fields_ = [("time", ct.c_int64 * 2), ("flags", w.DWORD), ("min", ct.c_size_t),
                ("max", ct.c_size_t), ("active", w.DWORD), ("affinity", ct.c_size_t),
                ("priority", w.DWORD), ("schedule", w.DWORD)]


class _Limits(ct.Structure):
    _fields_ = [("basic", _BasicLimits), ("io", ct.c_uint64 * 6),
                ("process_limit", ct.c_size_t), ("job_limit", ct.c_size_t),
                ("process_peak", ct.c_size_t), ("job_peak", ct.c_size_t)]


class _Accounting(ct.Structure):
    _fields_ = [("time", ct.c_int64 * 4), ("faults", w.DWORD), ("total", w.DWORD),
                ("active", w.DWORD), ("terminated", w.DWORD)]


class _Memory(ct.Structure):
    _fields_ = [("size", w.DWORD), ("faults", w.DWORD), ("peak", ct.c_size_t),
                ("other", ct.c_size_t * 7)]


def _bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = result, args
    return fn


if sys.platform == "win32":
    import msvcrt

    _k = ct.WinDLL("kernel32", use_last_error=True)
    _create = _bind(_k, "CreateJobObjectW", w.HANDLE, w.LPVOID, w.LPCWSTR)
    _mutex = _bind(_k, "CreateMutexW", w.HANDLE, w.LPVOID, w.BOOL, w.LPCWSTR)
    _close = _bind(_k, "CloseHandle", w.BOOL, w.HANDLE)
    _set = _bind(_k, "SetInformationJobObject", w.BOOL, w.HANDLE, w.INT, w.LPVOID, w.DWORD)
    _get = _bind(_k, "QueryInformationJobObject", w.BOOL, w.HANDLE, w.INT, w.LPVOID,
                 w.DWORD, w.LPVOID)
    _assign = _bind(_k, "AssignProcessToJobObject", w.BOOL, w.HANDLE, w.HANDLE)
    _current = _bind(_k, "GetCurrentProcess", w.HANDLE)
    _memory = _bind(ct.WinDLL("psapi"), "GetProcessMemoryInfo", w.BOOL, w.HANDLE,
                    w.LPVOID, w.DWORD)
    _peek = _bind(_k, "PeekNamedPipe", w.BOOL, w.HANDLE, w.LPVOID, w.DWORD,
                  w.LPVOID, w.LPVOID, w.LPVOID)
    _table = _bind(ct.WinDLL("iphlpapi"), "GetExtendedTcpTable", w.DWORD, w.LPVOID,
                   w.LPVOID, w.BOOL, w.DWORD, w.INT, w.DWORD)


def acquire_lease(*, recovery=False):
    require(sys.platform == "win32", "windows_required")
    ct.set_last_error(0)
    name = r"Local\Astra.CheckoutRecovery.1" if recovery else r"Local\Astra.CpuFixture.1"
    handle = _mutex(None, False, name)
    require(handle, "lease_unavailable")
    if ct.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        close(handle)
        raise AstraError("runtime_busy")
    return handle


def close(handle):
    require(_close(handle), "release_failed")


class Job:
    def __init__(self, *, worker=True):
        require(sys.platform == "win32", "windows_required")
        self.handle = _create(None, None)
        require(self.handle, "job_unavailable")
        limits = _Limits()
        if worker:
            limits.basic.flags = 0x2000 | 0x8  # Kill on close, one active process.
            limits.basic.active = 1
        else:
            # Outer test job includes the measuring process. Never kill it on close.
            limits.basic.flags = 0x200  # JOB_OBJECT_LIMIT_JOB_MEMORY
            limits.job_limit = 200 * MIB
        if not _set(self.handle, 9, ct.byref(limits), ct.sizeof(limits)):
            self.close()
            raise AstraError("job_limits_unavailable")

    def assign(self, child=None):
        handle = _current() if child is None else int(child._handle)
        require(_assign(self.handle, handle), "job_assignment_failed")

    def _query(self, kind, record):
        require(_get(self.handle, kind, ct.byref(record), ct.sizeof(record), None), "job_query")
        return record

    def active(self):
        return self._query(1, _Accounting()).active

    def peak_mib(self):
        return round(self._query(9, _Limits()).job_peak / MIB, 2)

    def close(self):
        if self.handle:
            close(self.handle)
            self.handle = None


def peak_working_set_mib():
    info = _Memory()
    info.size = ct.sizeof(info)
    require(_memory(_current(), ct.byref(info), info.size), "memory_unavailable")
    return round(info.peak / MIB, 2)


def available(pipe):
    count = w.DWORD()
    handle = msvcrt.get_osfhandle(pipe.fileno())
    require(_peek(handle, None, 0, None, ct.byref(count), None), "startup_pipe_closed")
    return count.value


def owns_listener(port: int, pid: int) -> bool:
    """Check the worker's exact IPv4 loopback listener. Retain no other rows."""
    size = w.DWORD(4096)
    for _ in range(3):
        require(4 <= size.value <= MIB, "listener_query")
        buffer = ct.create_string_buffer(size.value)
        rc = _table(buffer, ct.byref(size), False, socket.AF_INET, 3, 0)  # OWNER_PID_LISTENER
        if rc == 122:  # ERROR_INSUFFICIENT_BUFFER
            continue
        require(rc == 0, "listener_query")
        count, = struct.unpack_from("<I", buffer)
        row = struct.Struct("<I4sI8xI")
        require(4 + count * row.size <= len(buffer), "listener_query")
        for i in range(count):
            state, address, network_port, owner = row.unpack_from(buffer, 4 + i * row.size)
            if (state == 2 and address == b"\x7f\0\0\1"
                    and network_port & 0xffff == socket.htons(port)):
                return owner == pid
        return False
    raise AstraError("listener_query")
