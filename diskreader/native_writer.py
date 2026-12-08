"""Guarded ext4 writes for disk image files through the native lwext4 bridge."""

from __future__ import annotations

import ctypes
import errno
import os
from pathlib import Path

from diskreader.io import ReadOnlyMedia, is_physical_path


class WriteUnavailable(RuntimeError):
    pass


def ext4_write_block_reason(media: ReadOnlyMedia, offset: int) -> str | None:
    """Fail closed when the on-disk ext features are outside lwext4's RW set."""
    try:
        sb = media.pread(offset + 1024, 1024)
    except OSError as exc:
        return f"No se pudo leer el superbloque ext: {exc}"
    if len(sb) < 1024 or int.from_bytes(sb[56:58], "little") != 0xEF53:
        return "La firma del sistema ext no es válida."

    state = int.from_bytes(sb[58:60], "little")
    compat = int.from_bytes(sb[92:96], "little")
    incompat = int.from_bytes(sb[96:100], "little")
    ro_compat = int.from_bytes(sb[100:104], "little")

    if not (state & 0x0001) or (state & (0x0002 | 0x0004)):
        return "La partición está marcada como sucia, con errores o con recuperación pendiente."

    # lwext4's supported feature masks. RECOVER and MMP are rejected even
    # though upstream calls them ignored: safe writes need journal exclusivity.
    compat_supported = 0x0004 | 0x0008 | 0x0020
    incompat_supported = 0x0002 | 0x0010 | 0x0040 | 0x0080 | 0x0200
    ro_supported = 0x0001 | 0x0002 | 0x0008 | 0x0010 | 0x0020 | 0x0040 | 0x0400
    if compat & ~compat_supported:
        return f"Característica ext compatible no soportada (0x{compat & ~compat_supported:08X})."
    if incompat & (0x0004 | 0x0100):
        return "La partición requiere recuperación de diario o usa protección MMP."
    if incompat & ~incompat_supported:
        return f"Característica ext incompatible no soportada (0x{incompat & ~incompat_supported:08X})."
    if ro_compat & ~ro_supported:
        return f"Característica ext de solo lectura no soportada (0x{ro_compat & ~ro_supported:08X})."
    return None


class Ext4ImageWriter:
    def __init__(self) -> None:
        if os.name != "nt":
            raise WriteUnavailable("El escritor nativo está disponible en Windows.")
        dll = Path(__file__).resolve().parents[1] / "native" / "bin" / "rsreader_ext4.dll"
        if not dll.exists():
            raise WriteUnavailable(
                "Falta native/bin/rsreader_ext4.dll. Compila el puente nativo con native/build.ps1."
            )
        try:
            self._lib = ctypes.CDLL(str(dll))
        except OSError as exc:
            raise WriteUnavailable(f"No se pudo cargar el motor ext4: {exc}") from exc
        self._lib.rsreader_ext4_write_file.argtypes = [
            ctypes.c_wchar_p,
            ctypes.c_uint64,
            ctypes.c_uint64,
            ctypes.c_char_p,
            ctypes.c_wchar_p,
        ]
        self._lib.rsreader_ext4_write_file.restype = ctypes.c_int

    def write_file(
        self,
        image_path: str,
        partition_offset: int,
        partition_size: int,
        target_path: str,
        source_path: str,
    ) -> None:
        if is_physical_path(image_path):
            raise WriteUnavailable("Por seguridad, esta versión solo escribe en archivos de imagen, no en discos físicos.")
        if not os.path.isfile(image_path):
            raise WriteUnavailable("El destino debe ser un archivo de imagen .img/.dd/.raw.")
        if os.path.samefile(image_path, source_path):
            raise WriteUnavailable("No puedes importar la imagen de destino dentro de sí misma.")
        target = target_path.encode("utf-8")
        rc = self._lib.rsreader_ext4_write_file(
            os.path.abspath(image_path),
            int(partition_offset),
            int(partition_size),
            target,
            os.path.abspath(source_path),
        )
        if rc:
            message = errno.errorcode.get(rc, f"error nativo {rc}")
            if rc == errno.EEXIST:
                message = "Ya existe un archivo con ese nombre."
            elif rc == errno.ENOSPC:
                message = "No hay espacio disponible en la partición."
            elif rc in (errno.EROFS, errno.ENOTSUP):
                message = "El motor no puede escribir esta partición ext o sus características."
            raise WriteUnavailable(message)
