"""Lector de solo lectura FAT12 / FAT16 / FAT32 (partición de arranque Raspberry Pi, etc.)."""

from __future__ import annotations

import datetime
import os
import posixpath
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Tuple

from diskreader.io import MediaError, ReadOnlyMedia

ATTR_READ_ONLY = 0x01
ATTR_HIDDEN = 0x02
ATTR_SYSTEM = 0x04
ATTR_VOLUME_ID = 0x08
ATTR_DIRECTORY = 0x10
ATTR_ARCHIVE = 0x20
ATTR_LFN = 0x0F
EOC12, EOC16, EOC32 = 0xFF8, 0xFFF8, 0x0FFFFFF8


@dataclass
class FatEntry:
    name: str
    short_name: str
    is_dir: bool
    size: int
    cluster: int
    mtime: Optional[datetime.datetime]
    attr: int


@dataclass
class FatFS:
    media: ReadOnlyMedia
    offset: int
    bytes_per_sector: int
    sectors_per_cluster: int
    reserved_sectors: int
    num_fats: int
    root_entries: int
    fat_size_sectors: int
    total_sectors: int
    kind: str  # FAT12/FAT16/FAT32
    root_cluster: int
    volume_label: str
    first_data_sector: int
    root_dir_sectors: int
    _fat: Optional[bytes] = None

    @property
    def cluster_size(self) -> int:
        return self.bytes_per_sector * self.sectors_per_cluster

    def close(self) -> None:
        pass

    def _fat_get(self, n: int) -> int:
        fat = self._load_fat()
        if self.kind == "FAT12":
            i = n + n // 2
            val = fat[i] | (fat[i + 1] << 8)
            return (val >> 4) if n & 1 else (val & 0x0FFF)
        if self.kind == "FAT16":
            return struct.unpack_from("<H", fat, n * 2)[0]
        return struct.unpack_from("<I", fat, n * 4)[0] & 0x0FFFFFFF

    def _is_eoc(self, val: int) -> bool:
        if self.kind == "FAT12":
            return val >= EOC12
        if self.kind == "FAT16":
            return val >= EOC16
        return val >= EOC32

    def _load_fat(self) -> bytes:
        if self._fat is None:
            self._fat = self.media.pread(
                self.offset + self.reserved_sectors * self.bytes_per_sector,
                self.fat_size_sectors * self.bytes_per_sector,
            )
        return self._fat

    def cluster_offset(self, cluster: int) -> int:
        return self.offset + (
            self.first_data_sector + (cluster - 2) * self.sectors_per_cluster
        ) * self.bytes_per_sector

    def chain(self, start: int, max_clusters: int = 1_000_000) -> List[int]:
        out = []
        n = start
        seen = set()
        while n >= 2 and not self._is_eoc(n) and n not in seen:
            seen.add(n)
            out.append(n)
            if len(out) > max_clusters:
                raise MediaError("cadena FAT demasiado larga")
            n = self._fat_get(n)
            if n == 1 or n == 0:
                break
        return out

    def _read_chain(self, start: int, size: Optional[int] = None) -> bytes:
        chunks = []
        remaining = size if size is not None else 10**18
        for c in self.chain(start):
            if remaining <= 0:
                break
            data = self.media.pread(self.cluster_offset(c), self.cluster_size)
            take = min(len(data), remaining)
            chunks.append(data[:take])
            remaining -= take
        return b"".join(chunks)

    def _root_bytes(self) -> bytes:
        if self.kind == "FAT32":
            return self._read_chain(self.root_cluster)
        off = self.offset + (self.reserved_sectors + self.num_fats * self.fat_size_sectors) * self.bytes_per_sector
        return self.media.pread(off, self.root_dir_sectors * self.bytes_per_sector)

    def _parse_dir(self, data: bytes) -> List[FatEntry]:
        entries: List[FatEntry] = []
        lfn_parts: List[str] = []
        i = 0
        while i + 32 <= len(data):
            rec = data[i : i + 32]
            i += 32
            first = rec[0]
            if first == 0x00:
                break
            if first == 0xE5:
                lfn_parts.clear()
                continue
            attr = rec[11]
            if attr == ATTR_LFN:
                seq = first
                name = (
                    rec[1:11] + rec[14:26] + rec[28:32]
                ).decode("utf-16-le", "replace")
                name = name.split("\uffff", 1)[0].split("\0", 1)[0]
                if seq & 0x40:
                    lfn_parts = [name]
                else:
                    lfn_parts.insert(0, name)
                continue
            if attr & ATTR_VOLUME_ID and not (attr & ATTR_DIRECTORY):
                lfn_parts.clear()
                continue
            short = _decode_83(rec[:11])
            long = "".join(lfn_parts).strip() if lfn_parts else ""
            lfn_parts.clear()
            name = long or short
            if name in (".", ".."):
                continue
            cluster = struct.unpack_from("<H", rec, 26)[0] | (struct.unpack_from("<H", rec, 20)[0] << 16)
            size = struct.unpack_from("<I", rec, 28)[0]
            t, d = struct.unpack_from("<HH", rec, 22)
            mtime = _dos_datetime(d, t)
            entries.append(
                FatEntry(
                    name=name,
                    short_name=short,
                    is_dir=bool(attr & ATTR_DIRECTORY),
                    size=0 if attr & ATTR_DIRECTORY else size,
                    cluster=cluster,
                    mtime=mtime,
                    attr=attr,
                )
            )
        return entries

    def listdir(self, path: str = "/") -> List[FatEntry]:
        data = self._dir_data(path)
        return self._parse_dir(data)

    def _dir_data(self, path: str) -> bytes:
        parts = [p for p in path.replace("\\", "/").split("/") if p]
        data = self._root_bytes()
        if not parts:
            return data
        for part in parts:
            found = None
            for e in self._parse_dir(data):
                if e.name.lower() == part.lower() or e.short_name.lower() == part.lower():
                    found = e
                    break
            if found is None:
                raise FileNotFoundError(path)
            if not found.is_dir:
                raise NotADirectoryError(path)
            data = self._read_chain(found.cluster)
        return data

    def lookup(self, path: str) -> FatEntry:
        path = "/" + posixpath.normpath("/" + path.replace("\\", "/")).lstrip("/")
        if path == "/":
            return FatEntry("/", "/", True, 0, self.root_cluster if self.kind == "FAT32" else 0, None, ATTR_DIRECTORY)
        parent, name = posixpath.split(path)
        for e in self.listdir(parent or "/"):
            if e.name.lower() == name.lower() or e.short_name.lower() == name.lower():
                return e
        raise FileNotFoundError(path)

    def read_file(self, path: str) -> bytes:
        e = self.lookup(path)
        if e.is_dir:
            raise IsADirectoryError(path)
        return self._read_chain(e.cluster, e.size)

    def iter_read(self, path: str, chunk: int = 1 << 20) -> Iterator[bytes]:
        data = self.read_file(path)
        for i in range(0, len(data), chunk):
            yield data[i : i + chunk]

    def extract(self, path: str, dest: str) -> int:
        entry = self.lookup(path)
        target = Path(dest)
        root = entry.name == "/"
        if not root:
            _validate_extract_name(entry.name)
        if target.is_dir():
            target = target.resolve(strict=True)
            if not root:
                target /= entry.name
        return self._extract_entry(entry, target, set(), reuse_root=root)

    def _extract_entry(
        self, entry: FatEntry, dest: Path, ancestors: set[int], *, reuse_root: bool = False
    ) -> int:
        if not entry.is_dir:
            data = self._read_chain(entry.cluster, entry.size)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as out:
                out.write(data)
            return 1

        if entry.cluster in ancestors:
            raise MediaError("La carpeta FAT contiene un ciclo.")
        data = self._root_bytes() if entry.name == "/" else self._read_chain(entry.cluster)
        children = self._parse_dir(data)
        for child in children:
            _validate_extract_name(child.name)
        dest.mkdir(parents=True, exist_ok=reuse_root)
        ancestors.add(entry.cluster)
        try:
            return 1 + sum(
                self._extract_entry(child, dest / child.name, ancestors)
                for child in children
            )
        finally:
            ancestors.remove(entry.cluster)

    def walk(self, top: str = "/") -> Iterator[Tuple[str, List[str], List[str]]]:
        entries = self.listdir(top)
        dirs = [e.name for e in entries if e.is_dir]
        files = [e.name for e in entries if not e.is_dir]
        yield top, dirs, files
        for d in dirs:
            yield from self.walk(posixpath.join(top, d))


def _validate_extract_name(name: str) -> None:
    stem = name.partition(".")[0].rstrip(" ").upper()
    reserved = stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    numbered_device = stem[:-1] in {"COM", "LPT"} and stem[-1:] in set("123456789¹²³")
    if (
        not name
        or name.endswith((".", " "))
        or any(ord(char) < 32 or char in '<>:"/\\|?*' for char in name)
        or reserved
        or numbered_device
    ):
        raise MediaError(f"Nombre FAT no válido para extraer en Windows: {name!r}")


def _decode_83(raw: bytes) -> str:
    if raw[0] == 0x05:
        raw = b"\xe5" + raw[1:]
    name = raw[:8].decode("ascii", "replace").rstrip(" ")
    ext = raw[8:11].decode("ascii", "replace").rstrip(" ")
    return f"{name}.{ext}" if ext else name


def _dos_datetime(date: int, time: int) -> Optional[datetime.datetime]:
    if date == 0:
        return None
    day = date & 0x1F
    month = (date >> 5) & 0x0F
    year = 1980 + (date >> 9)
    sec = (time & 0x1F) * 2
    minute = (time >> 5) & 0x3F
    hour = time >> 11
    try:
        return datetime.datetime(year, month, day, hour, minute, min(sec, 59))
    except ValueError:
        return None


def open_fat(media: ReadOnlyMedia, offset: int = 0) -> FatFS:
    boot = media.pread(offset, 512)
    bps = struct.unpack_from("<H", boot, 11)[0]
    spc = boot[13]
    reserved = struct.unpack_from("<H", boot, 14)[0]
    nfats = boot[16]
    root_ent = struct.unpack_from("<H", boot, 17)[0]
    tot16 = struct.unpack_from("<H", boot, 19)[0]
    fat16 = struct.unpack_from("<H", boot, 22)[0]
    tot32 = struct.unpack_from("<I", boot, 32)[0]
    fat32 = struct.unpack_from("<I", boot, 36)[0]
    root_cluster = struct.unpack_from("<I", boot, 44)[0]
    if bps not in (512, 1024, 2048, 4096) or spc == 0 or nfats == 0:
        raise MediaError("BPB FAT inválido")
    tot = tot16 or tot32
    fat_sz = fat16 or fat32
    root_dir_sectors = ((root_ent * 32) + (bps - 1)) // bps
    first_data = reserved + nfats * fat_sz + root_dir_sectors
    data_sec = tot - first_data
    clusters = data_sec // spc if spc else 0
    if clusters < 4085:
        kind = "FAT12"
    elif clusters < 65525:
        kind = "FAT16"
    else:
        kind = "FAT32"
    if kind != "FAT32":
        root_cluster = 0
        label = boot[43:54].split(b"\0", 1)[0].decode("ascii", "replace").strip()
    else:
        if root_cluster < 2:
            root_cluster = 2
        label = boot[71:82].split(b"\0", 1)[0].decode("ascii", "replace").strip()
    return FatFS(
        media=media,
        offset=offset,
        bytes_per_sector=bps,
        sectors_per_cluster=spc,
        reserved_sectors=reserved,
        num_fats=nfats,
        root_entries=root_ent,
        fat_size_sectors=fat_sz,
        total_sectors=tot,
        kind=kind,
        root_cluster=root_cluster,
        volume_label=label,
        first_data_sector=first_data,
        root_dir_sectors=root_dir_sectors,
    )
