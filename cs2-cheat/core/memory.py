"""Thin ctypes wrapper over the Win32 process-memory API."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
from dataclasses import dataclass

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_QUERY_INFORMATION = 0x0400

TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010

MAX_PATH = 260


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wt.DWORD),
        ("szExeFile", ctypes.c_char * MAX_PATH),
    ]


class MODULEENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("th32ModuleID", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("GlblcntUsage", wt.DWORD),
        ("ProccntUsage", wt.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wt.DWORD),
        ("hModule", wt.HMODULE),
        ("szModule", ctypes.c_char * 256),
        ("szExePath", ctypes.c_char * MAX_PATH),
    ]


@dataclass
class Process:
    name: str
    pid: int = 0
    handle: int = 0

    def __post_init__(self) -> None:
        self.pid = self._find_pid()
        if not self.pid:
            raise RuntimeError(f"процесс {self.name} не найден")
        self.handle = kernel32.OpenProcess(
            PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_QUERY_INFORMATION,
            False,
            self.pid,
        )
        if not self.handle:
            raise RuntimeError("OpenProcess не дал хэндл — запусти от админа")

    def _find_pid(self) -> int:
        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        entry = PROCESSENTRY32()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32)
        ok = kernel32.Process32First(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.decode(errors="ignore").lower() == self.name.lower():
                kernel32.CloseHandle(snap)
                return int(entry.th32ProcessID)
            ok = kernel32.Process32Next(snap, ctypes.byref(entry))
        kernel32.CloseHandle(snap)
        return 0

    def module_base(self, module: str) -> int:
        snap = kernel32.CreateToolhelp32Snapshot(
            TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, self.pid
        )
        entry = MODULEENTRY32()
        entry.dwSize = ctypes.sizeof(MODULEENTRY32)
        ok = kernel32.Module32First(snap, ctypes.byref(entry))
        while ok:
            if entry.szModule.decode(errors="ignore").lower() == module.lower():
                kernel32.CloseHandle(snap)
                return ctypes.cast(entry.modBaseAddr, ctypes.c_void_p).value or 0
            ok = kernel32.Module32Next(snap, ctypes.byref(entry))
        kernel32.CloseHandle(snap)
        return 0

    def read(self, address: int, size: int) -> bytes:
        buf = (ctypes.c_char * size)()
        got = ctypes.c_size_t(0)
        if not kernel32.ReadProcessMemory(
            self.handle, ctypes.c_void_p(address), buf, size, ctypes.byref(got)
        ):
            return b""
        return buf.raw[: got.value]

    def read_int(self, address: int) -> int:
        raw = self.read(address, 4)
        return int.from_bytes(raw, "little") if raw else 0

    def read_float(self, address: int) -> float:
        raw = self.read(address, 4)
        return ctypes.c_float.from_buffer_copy(raw).value if raw else 0.0

    def read_vec3(self, address: int) -> tuple[float, float, float]:
        raw = self.read(address, 12)
        if not raw:
            return (0.0, 0.0, 0.0)
        return (
            ctypes.c_float.from_buffer_copy(raw[0:4]).value,
            ctypes.c_float.from_buffer_copy(raw[4:8]).value,
            ctypes.c_float.from_buffer_copy(raw[8:12]).value,
        )

    def close(self) -> None:
        if self.handle:
            kernel32.CloseHandle(self.handle)
            self.handle = 0
