"""Acceso de solo lectura, con I/O alineado a sector (necesario en discos físicos de Windows)."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from typing import BinaryIO, Optional

GENERIC_READ = 0x80000000
FILE_SHARE_READ = 0x00000001
FILE_SHARE_WRITE = 0x00000002
OPEN_EXISTING = 3
FILE_ATTRIBUTE_NORMAL = 0x00000080
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
IOCTL_DISK_GET_LENGTH_INFO = 0x0007405C
IOCTL_DISK_GET_DRIVE_GEOMETRY_EX = 0x000700A0

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None


class MediaError(OSError):
    """No se pudo leer el medio (imagen o disco físico)."""


def is_physical_path(path: str) -> bool:
    compact = path.replace("/", "\\").upper()
    return compact.startswith("\\\\.\\PHYSICALDRIVE") or compact.startswith("\\\\.\\PHYSICALDRIVE")


def _create_file_readonly(path: str) -> int:
    if kernel32 is None:
        raise MediaError("CreateFile solo está disponible en Windows")
    handle = kernel32.CreateFileW(
        path,
        GENERIC_READ,
        FILE_SHARE_READ | FILE_SHARE_WRITE,
        None,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL,
        None,
    )
    if handle == INVALID_HANDLE_VALUE or handle is None:
        err = ctypes.get_last_error()
        raise MediaError(
            f"No se pudo abrir {path} (error {err}). "
            "Los discos físicos requieren ejecutar Python como administrador."
        )
    return int(handle)


class ReadOnlyMedia:
    """Fuente aleatoria de bytes. Nunca escribe."""

    def __init__(self, path: str, sector_size: int = 512):
        self.path = path
        self.sector_size = max(int(sector_size or 512), 512)
        self._owns = True
        self._handle: Optional[int] = None
        self._file: Optional[BinaryIO] = None
        self.size: Optional[int] = None
        self._open()

    def _open(self) -> None:
        physical = is_physical_path(self.path)
        if physical and os.name == "nt":
            self._handle = _create_file_readonly(self.path)
            self.size = self._query_length()
        else:
            self._file = open(self.path, "rb", buffering=0)
            try:
                self._file.seek(0, os.SEEK_END)
                self.size = self._file.tell()
                self._file.seek(0)
            except OSError:
                self.size = self._query_length_from_fd() if os.name == "nt" else None

    def _fd_handle(self) -> Optional[int]:
        if self._handle is not None:
            return self._handle
        if self._file is None:
            return None
        try:
            import msvcrt

            return int(msvcrt.get_osfhandle(self._file.fileno()))
        except Exception:
            return None

    def _device_io(self, code: int, out_size: int) -> bytes:
        h = self._fd_handle()
        if h is None or kernel32 is None:
            raise MediaError("IOCTL no disponible")
        out = ctypes.create_string_buffer(out_size)
        returned = wintypes.DWORD()
        ok = kernel32.DeviceIoControl(
            ctypes.c_void_p(h),
            wintypes.DWORD(code),
            None,
            0,
            out,
            out_size,
            ctypes.byref(returned),
            None,
        )
        if not ok:
            raise MediaError(f"DeviceIoControl 0x{code:X} falló ({ctypes.get_last_error()})")
        return out.raw[: returned.value or out_size]

    def _query_length(self) -> Optional[int]:
        try:
            data = self._device_io(IOCTL_DISK_GET_LENGTH_INFO, 8)
            return int.from_bytes(data[:8], "little")
        except OSError:
            return None

    def _query_length_from_fd(self) -> Optional[int]:
        try:
            return self._query_length()
        except OSError:
            return None

    def close(self) -> None:
        if not self._owns:
            return
        if self._file is not None:
            self._file.close()
            self._file = None
        if self._handle is not None and kernel32 is not None:
            kernel32.CloseHandle(ctypes.c_void_p(self._handle))
            self._handle = None

    def __enter__(self) -> "ReadOnlyMedia":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def pread(self, offset: int, length: int) -> bytes:
        if length <= 0:
            return b""
        if offset < 0:
            raise MediaError("offset negativo")
        if self.size is not None and offset + length > self.size:
            if offset >= self.size:
                raise MediaError(f"lectura fuera de rango en {offset}")
            length = self.size - offset
        align = self.sector_size
        start = offset - (offset % align)
        end = -(-(offset + length) // align) * align
        raw = self._raw_read(start, end - start)
        data = raw[offset - start : offset - start + length]
        if len(data) < length:
            raise MediaError(f"lectura corta en byte {offset} (¿imagen truncada?)")
        return data

    def _raw_read(self, pos: int, n: int) -> bytes:
        if self._handle is not None and kernel32 is not None:
            overlapped = ctypes.create_string_buffer(8 + 8 + 4 + 4 + ctypes.sizeof(ctypes.c_void_p) * 2)
            # Use SetFilePointerEx + ReadFile for simplicity
            hi = wintypes.LONG((pos >> 32) & 0xFFFFFFFF)
            kernel32.SetFilePointer(
                ctypes.c_void_p(self._handle),
                wintypes.LONG(pos & 0xFFFFFFFF),
                ctypes.byref(hi),
                0,
            )
            buf = ctypes.create_string_buffer(n)
            read = wintypes.DWORD()
            ok = kernel32.ReadFile(
                ctypes.c_void_p(self._handle),
                buf,
                n,
                ctypes.byref(read),
                None,
            )
            if not ok:
                raise MediaError(f"ReadFile falló en {pos} ({ctypes.get_last_error()})")
            return buf.raw[: read.value]
        assert self._file is not None
        self._file.seek(pos)
        return self._file.read(n)

    def file_object(self) -> BinaryIO:
        """Archivo subyacente para APIs que esperan un BinaryIO (ext2py)."""
        if self._file is not None:
            return self._file
        raise MediaError("use pread() en discos físicos abiertos con CreateFile")


def open_media(path: str, sector_size: int = 512) -> ReadOnlyMedia:
    return ReadOnlyMedia(path, sector_size=sector_size)
