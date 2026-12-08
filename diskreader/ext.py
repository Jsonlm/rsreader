"""Adaptador de solo lectura sobre ext2py para un desplazamiento de partición."""

from __future__ import annotations

from typing import BinaryIO, Optional

from ext2py.reader import ExtFS, Source

from diskreader.io import ReadOnlyMedia


class _MediaFile:
    """BinaryIO mínimo que ext2py.Source puede usar (seek + read)."""

    def __init__(self, media: ReadOnlyMedia):
        self.media = media
        self._pos = 0

    def seek(self, pos: int, whence: int = 0) -> int:
        if whence == 0:
            self._pos = pos
        elif whence == 1:
            self._pos += pos
        elif whence == 2:
            size = self.media.size or 0
            self._pos = size + pos
        return self._pos

    def read(self, n: int = -1) -> bytes:
        if n < 0:
            if self.media.size is None:
                raise OSError("tamaño desconocido")
            n = self.media.size - self._pos
        data = self.media.pread(self._pos, n)
        self._pos += len(data)
        return data

    def fileno(self) -> int:
        raise OSError("sin fileno")


def open_ext(media: ReadOnlyMedia, offset: int = 0) -> ExtFS:
    """Abre ext2/3/4 en `offset` usando el mismo medio de solo lectura.

    Si hay un archivo Python real (imágenes), ext2py lo usa directo.
    En discos físicos con CreateFile, se adapta pread alineado.
    """
    try:
        f: Optional[BinaryIO] = media.file_object()
    except OSError:
        f = None
    if f is not None:
        fs = ExtFS(f, offset)
        fs._owns_file = False
        return fs
    wrapper = _MediaFile(media)
    fs = ExtFS(wrapper, offset)  # type: ignore[arg-type]
    fs._owns_file = False
    # Forzar Source sin pread de OS (Windows no tiene os.pread)
    fs._src = Source(wrapper, offset)  # type: ignore[arg-type]
    return fs
