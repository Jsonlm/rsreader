"""Detección de sistemas de archivos por firmas (solo lectura)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from diskreader.io import ReadOnlyMedia

EXT_MAGIC = 0xEF53


@dataclass
class FsProbe:
    kind: str
    label: str = ""
    detail: str = ""


def _safe(media: ReadOnlyMedia, offset: int, n: int) -> Optional[bytes]:
    try:
        return media.pread(offset, n)
    except OSError:
        return None


def detect_at(media: ReadOnlyMedia, offset: int = 0) -> FsProbe:
    boot = _safe(media, offset, 512)
    if boot is None:
        return FsProbe("desconocido", detail="no se pudo leer el sector 0")

    oem = boot[3:11]
    if oem == b"NTFS    ":
        label = boot[0x48:0x48 + 16].decode("utf-16-le", "replace").split("\0", 1)[0]
        return FsProbe("NTFS", label=label.strip())
    if oem == b"EXFAT   ":
        return FsProbe("exFAT")

    fat32_fs = boot[82:90]
    fat16_fs = boot[54:62]
    if fat32_fs.startswith(b"FAT32"):
        label = boot[71:82].split(b"\0", 1)[0].decode("ascii", "replace").strip()
        return FsProbe("FAT32", label=label)
    if fat16_fs.startswith(b"FAT16"):
        label = boot[43:54].split(b"\0", 1)[0].decode("ascii", "replace").strip()
        return FsProbe("FAT16", label=label)
    if fat16_fs.startswith(b"FAT12"):
        label = boot[43:54].split(b"\0", 1)[0].decode("ascii", "replace").strip()
        return FsProbe("FAT12", label=label)
    # FAT without explicit type string: jump + 0x55AA + nonzero BPS
    if boot[510:512] == b"\x55\xaa" and boot[0] in (0xEB, 0xE9):
        bps = int.from_bytes(boot[11:13], "little")
        spc = boot[13]
        if bps in (512, 1024, 2048, 4096) and spc in (1, 2, 4, 8, 16, 32, 64, 128):
            fats = boot[16]
            if 1 <= fats <= 4:
                return FsProbe("FAT", detail="BPB presente (tipo no etiquetado)")

    if boot[:4] == b"XFSB":
        label = boot[0x6C:0x6C + 12].split(b"\0", 1)[0].decode("ascii", "replace")
        return FsProbe("XFS", label=label)

    sb = _safe(media, offset + 1024, 1024)
    if sb is not None:
        magic = int.from_bytes(sb[56:58], "little")
        if magic == EXT_MAGIC:
            incompat = int.from_bytes(sb[96:100], "little")
            compat = int.from_bytes(sb[92:96], "little")
            if incompat & (0x40 | 0x80 | 0x200):
                kind = "ext4"
            elif compat & 0x4:
                kind = "ext3"
            else:
                kind = "ext2"
            label = sb[120:136].split(b"\0", 1)[0].decode("utf-8", "replace")
            uuid_hex = sb[104:120].hex()
            uuid_s = f"{uuid_hex[:8]}-{uuid_hex[8:12]}-{uuid_hex[12:16]}-{uuid_hex[16:20]}-{uuid_hex[20:]}"
            return FsProbe(kind, label=label, detail=f"UUID {uuid_s}")
        if sb[0x40:0x48] == b"_BHRfS_M":
            label = sb[0x12B:0x12B + 256].split(b"\0", 1)[0].decode("utf-8", "replace")
            return FsProbe("Btrfs", label=label)
        # Btrfs superblock is at 0x10000 typically; also check offset+0x10000
    btrfs = _safe(media, offset + 0x10000, 0x140)
    if btrfs is not None and btrfs[0x40:0x48] == b"_BHRfS_M":
        label = btrfs[0x12B:0x12B + 64].split(b"\0", 1)[0].decode("utf-8", "replace")
        return FsProbe("Btrfs", label=label)

    lvm = _safe(media, offset + 512, 8)
    if lvm == b"LABELONE":
        return FsProbe("LVM", detail="LABELONE (PV LVM2)")

    # Linux swap: magic at offset 4086 within the partition
    swap = _safe(media, offset + 4086, 10)
    if swap in (b"SWAPSPACE2", b"SWAP-SPACE"):
        return FsProbe("Linux swap", detail=swap.decode("ascii"))

    iso = _safe(media, offset + 32768, 8)
    if iso is not None and iso[1:6] == b"CD001":
        return FsProbe("ISO9660")

    return FsProbe("desconocido")


def detect_partition(media: ReadOnlyMedia, offset: int, size: int) -> FsProbe:
    probe = detect_at(media, offset)
    if probe.kind != "desconocido":
        return probe
    if size <= 0:
        return probe
    # whole-disk ISO sometimes has partition table leftover
    return detect_at(media, 0) if offset == 0 else probe
