"""Navegación y extracción unificada (ext y FAT)."""

from __future__ import annotations

import os
import posixpath
from dataclasses import dataclass
from typing import Any, List, Optional

from diskreader.ext import open_ext
from diskreader.fat import FatFS, open_fat
from diskreader.fsdetect import detect_at
from diskreader.io import ReadOnlyMedia
from diskreader.partitions import Partition, parse_partition_table


@dataclass
class FileItem:
    name: str
    path: str
    is_dir: bool
    size: int
    kind: str
    extra: str = ""


class VolumeSession:
    def __init__(self, path: str, sector_size: int = 512):
        self.path = path
        self.media = ReadOnlyMedia(path, sector_size=sector_size)
        self.table = parse_partition_table(self.media)
        for p in self.table.partitions:
            probe = detect_at(self.media, p.offset)
            p.filesystem = probe.kind
            p.fs_label = probe.label
            p.fs_detail = probe.detail
        self._fs: Any = None
        self._fs_kind: str = ""
        self.active: Optional[Partition] = None

    def close(self) -> None:
        if self._fs is not None:
            close = getattr(self._fs, "close", None)
            if close:
                close()
            self._fs = None
        self.media.close()

    def open_partition(self, part: Partition) -> str:
        if self._fs is not None:
            close = getattr(self._fs, "close", None)
            if close:
                close()
            self._fs = None
        kind = part.filesystem.lower()
        if kind.startswith("ext"):
            self._fs = open_ext(self.media, part.offset)
            self._fs_kind = "ext"
        elif kind.startswith("fat"):
            self._fs = open_fat(self.media, part.offset)
            self._fs_kind = "fat"
        else:
            self._fs_kind = kind
            self._fs = None
            self.active = part
            return kind
        self.active = part
        return self._fs_kind

    def listdir(self, path: str = "/") -> List[FileItem]:
        if self._fs is None:
            return []
        path = path or "/"
        items: List[FileItem] = []
        if self._fs_kind == "ext":
            for e in self._fs.scandir(path):
                child = posixpath.join(path, e.name) if path != "/" else "/" + e.name
                is_dir = e.is_dir if e.file_type else self._fs.inode(e.inode).is_dir
                size = 0
                extra = e.type_name
                if not is_dir:
                    try:
                        size = self._fs.inode(e.inode).size
                    except Exception:
                        size = 0
                items.append(FileItem(e.name, child, is_dir, size, extra))
        elif self._fs_kind == "fat":
            fs: FatFS = self._fs
            for e in fs.listdir(path):
                child = posixpath.join(path, e.name) if path != "/" else "/" + e.name
                extra = e.mtime.isoformat(sep=" ", timespec="seconds") if e.mtime else ""
                items.append(FileItem(e.name, child, e.is_dir, e.size, "dir" if e.is_dir else "file", extra))
        items.sort(key=lambda x: (not x.is_dir, x.name.lower()))
        return items

    def extract(self, path: str, dest: str) -> int:
        if self._fs is None:
            raise RuntimeError("No hay un sistema de archivos navegable en esta partición")
        os.makedirs(dest, exist_ok=True)
        return int(self._fs.extract(path, dest))

    def read_file(self, path: str) -> bytes:
        if self._fs is None:
            raise RuntimeError("sin FS")
        return self._fs.read_file(path)

    def can_browse(self) -> bool:
        return self._fs_kind in ("ext", "fat") and self._fs is not None
