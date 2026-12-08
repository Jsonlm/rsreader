"""Tablas de partición MBR (con extendidas/EBR) y GPT. Solo lectura."""

from __future__ import annotations

import struct
import uuid
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from diskreader.io import ReadOnlyMedia

GPT_SIGNATURE = b"EFI PART"
MBR_MAGIC = b"\x55\xaa"
MBR_EXTENDED = {0x05, 0x0F, 0x85}
MBR_GPT_PROTECTIVE = 0xEE
MAX_EBR_DEPTH = 128

GPT_TYPE_NAMES = {
    "00000000-0000-0000-0000-000000000000": "unused",
    "c12a7328-f81f-11d2-ba4b-00a0c93ec93b": "EFI System",
    "ebd0a0a2-b9e5-4433-87c0-68b6b72699c7": "Microsoft basic data",
    "e3c9e316-0b5c-4db8-817d-f92df00215ae": "Microsoft reserved",
    "de94bba4-06d1-4d40-a16a-bfd50179d6ac": "Windows recovery",
    "0fc63daf-8483-4772-8e79-3d69d8477de4": "Linux filesystem",
    "0657fd6d-a4ab-43c4-84e5-0933c84b4f4f": "Linux swap",
    "e6d6d379-f507-44c2-a23c-238f2a3df928": "Linux LVM",
    "a19d880f-05fc-4d3b-a006-743f0f84911e": "Linux RAID",
    "44479540-f297-41b2-9af7-d131d5f0458a": "Linux root x86",
    "4f68bce3-e8cd-4db1-96e7-fbcaf984b709": "Linux root x86-64",
    "933ac7e1-2eb4-4f13-b844-0e14e2aef915": "Linux /home",
    "3b8f2427-eab1-44a2-a5e1-0d2f139ce735": "Linux /srv",
    "7c5229bd-b4e2-4c39-aaa0-d9dd0e9ddc11": "Linux /usr-x86-64",
    "bc13c2ff-59e6-4262-a352-b275fd6f7172": "Linux /boot",
    "21686148-6449-6e6f-744e-656564454649": "BIOS boot",
}

MBR_TYPE_NAMES = {
    0x00: "empty",
    0x01: "FAT12",
    0x04: "FAT16 <32M",
    0x05: "Extended",
    0x06: "FAT16",
    0x07: "NTFS/exFAT/HPFS",
    0x0B: "FAT32",
    0x0C: "FAT32 LBA",
    0x0E: "FAT16 LBA",
    0x0F: "Extended LBA",
    0x11: "FAT12 hidden",
    0x82: "Linux swap",
    0x83: "Linux",
    0x85: "Linux extended",
    0x8E: "Linux LVM",
    0xA5: "FreeBSD",
    0xA6: "OpenBSD",
    0xA8: "macOS",
    0xAF: "HFS/HFS+",
    0xEE: "GPT protective",
    0xEF: "EFI system (MBR)",
    0xFD: "Linux RAID",
}


@dataclass
class Partition:
    number: int
    offset: int
    size: int
    scheme: str  # "mbr", "gpt", "ebr", "whole"
    type_id: str
    type_name: str
    name: str = ""
    bootable: bool = False
    gpt_guid: str = ""
    extra: str = ""
    filesystem: str = ""
    fs_label: str = ""
    fs_detail: str = ""

    @property
    def end(self) -> int:
        return self.offset + self.size


@dataclass
class PartitionTable:
    scheme: str  # "mbr", "gpt", "none"
    sector_size: int
    partitions: List[Partition] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    disk_guid: str = ""


def _mbr_entry(raw: bytes, index: int) -> tuple[int, int, int, int]:
    off = 446 + 16 * index
    status, ptype, start, count = struct.unpack_from("<B3xB3xII", raw, off)
    return status, ptype, start, count


def _parse_gpt(media: ReadOnlyMedia, sector: int, header_lba: int = 1) -> Optional[PartitionTable]:
    try:
        hdr = media.pread(header_lba * sector, 92)
    except OSError:
        return None
    if hdr[:8] != GPT_SIGNATURE:
        return None
    _rev, _hdr_size, _crc, _res, current_lba, backup_lba, first_usable, last_usable, guid = struct.unpack_from(
        "<IIIIQQQQ16s", hdr, 8
    )
    entries_lba, count, entry_size = struct.unpack_from("<QII", hdr, 72)
    disk_guid = str(uuid.UUID(bytes_le=guid))
    diagnostics = [
        f"GPT en LBA {current_lba}, respaldo LBA {backup_lba}: tabla en LBA {entries_lba}, "
        f"{count} entrada(s) declaradas de {entry_size} bytes."
    ]
    if entry_size < 128 or entry_size > 4096 or entry_size % 8 or count == 0 or count > 4096:
        diagnostics.append("La cabecera GPT declara un tamaño o cantidad de entradas no compatible.")
        return PartitionTable("gpt", sector, notes=diagnostics, disk_guid=disk_guid)
    try:
        table = media.pread(entries_lba * sector, count * entry_size)
    except OSError as exc:
        diagnostics.append(f"No se pudo leer la tabla de entradas GPT: {exc}")
        return PartitionTable("gpt", sector, notes=diagnostics, disk_guid=disk_guid)
    if len(table) < count * entry_size:
        diagnostics.append(f"La tabla GPT está incompleta: se leyeron {len(table)} de {count * entry_size} bytes.")
        return PartitionTable("gpt", sector, notes=diagnostics, disk_guid=disk_guid)
    parts: List[Partition] = []
    invalid_entries = 0
    active_entries = 0
    for i in range(count):
        e = table[i * entry_size : (i + 1) * entry_size]
        type_guid = uuid.UUID(bytes_le=e[:16])
        if type_guid.int == 0:
            continue
        active_entries += 1
        part_guid = uuid.UUID(bytes_le=e[16:32])
        first, last = struct.unpack_from("<QQ", e, 32)
        if first > last or first < first_usable or last > last_usable:
            invalid_entries += 1
            continue
        name = e[56:128].decode("utf-16-le", "replace").split("\0", 1)[0]
        tstr = str(type_guid)
        parts.append(
            Partition(
                number=len(parts) + 1,
                offset=first * sector,
                size=(last - first + 1) * sector,
                scheme="gpt",
                type_id=tstr,
                type_name=GPT_TYPE_NAMES.get(tstr.lower(), "GPT"),
                name=name,
                gpt_guid=str(part_guid),
            )
        )
    diagnostics.append(f"Entradas GPT activas: {active_entries} de {count}.")
    if invalid_entries:
        diagnostics.append(f"Se ignoraron {invalid_entries} entrada(s) GPT con límites inválidos.")
    if not parts:
        diagnostics.append("No se encontraron entradas de partición activas en esta tabla GPT.")
    return PartitionTable("gpt", sector, parts, notes=diagnostics, disk_guid=disk_guid)


def _parse_ebr(
    media: ReadOnlyMedia,
    first_ebr_lba: int,
    ext_size_lba: int,
    sector: int,
    start_number: int,
) -> List[Partition]:
    parts: List[Partition] = []
    lba = first_ebr_lba
    seen = set()
    n = start_number
    for _ in range(MAX_EBR_DEPTH):
        if lba in seen:
            break
        seen.add(lba)
        try:
            ebr = media.pread(lba * sector, 512)
        except OSError:
            break
        if ebr[510:512] != MBR_MAGIC:
            break
        st0, t0, start0, count0 = _mbr_entry(ebr, 0)
        st1, t1, start1, count1 = _mbr_entry(ebr, 1)
        if t0 and count0:
            parts.append(
                Partition(
                    number=n,
                    offset=(lba + start0) * sector,
                    size=count0 * sector,
                    scheme="ebr",
                    type_id=f"0x{t0:02X}",
                    type_name=MBR_TYPE_NAMES.get(t0, f"tipo 0x{t0:02X}"),
                    bootable=bool(st0 & 0x80),
                    extra=f"EBR @ LBA {lba}",
                )
            )
            n += 1
        if t1 in MBR_EXTENDED and count1:
            lba = first_ebr_lba + start1
            continue
        if t1 and t1 not in MBR_EXTENDED and count1:
            # rare: second entry as another logical
            parts.append(
                Partition(
                    number=n,
                    offset=(first_ebr_lba + start1) * sector,
                    size=count1 * sector,
                    scheme="ebr",
                    type_id=f"0x{t1:02X}",
                    type_name=MBR_TYPE_NAMES.get(t1, f"tipo 0x{t1:02X}"),
                    extra="EBR entrada 2",
                )
            )
        break
    return parts


def parse_partition_table(media: ReadOnlyMedia) -> PartitionTable:
    sector = media.sector_size
    try:
        mbr = media.pread(0, 512)
    except OSError as exc:
        return PartitionTable("none", sector, notes=[str(exc)])

    gpt = None
    for gpt_sector in dict.fromkeys((sector, 512, 4096)):
        gpt = _parse_gpt(media, gpt_sector)
        if gpt is not None:
            if not gpt.partitions:
                backup_lba = int.from_bytes(media.pread(gpt_sector + 32, 8), "little")
                if 1 < backup_lba and (media.size is None or backup_lba * gpt_sector < media.size):
                    backup = _parse_gpt(media, gpt_sector, backup_lba)
                    if backup and backup.partitions:
                        backup.notes.insert(0, "La GPT primaria no tenía entradas válidas; se leyó la copia de respaldo.")
                        gpt = backup
                    elif backup:
                        gpt.notes.append("La copia de respaldo GPT tampoco contiene particiones activas.")
                    else:
                        gpt.notes.append("No se pudo leer la cabecera GPT de respaldo.")
            break
    if gpt is not None:
        if mbr[510:512] == MBR_MAGIC:
            st, ptype, start, count = _mbr_entry(mbr, 0)
            if ptype == MBR_GPT_PROTECTIVE:
                gpt.notes.append("MBR protector GPT (0xEE)")
        return gpt

    if mbr[510:512] != MBR_MAGIC:
        whole = Partition(
            number=1,
            offset=0,
            size=media.size or 0,
            scheme="whole",
            type_id="-",
            type_name="Sin tabla (volumen completo)",
        )
        return PartitionTable("none", sector, [whole], notes=["No hay firma MBR 55AA ni cabecera GPT"])

    parts: List[Partition] = []
    notes: List[str] = []
    for i in range(4):
        status, ptype, start, count = _mbr_entry(mbr, i)
        if ptype == 0 or count == 0:
            continue
        bootable = bool(status & 0x80)
        if ptype in MBR_EXTENDED:
            notes.append(f"Partición extendida primaria {i + 1} (tipo 0x{ptype:02X}) en LBA {start}")
            parts.extend(_parse_ebr(media, start, count, 512, start_number=5))
            continue
        parts.append(
            Partition(
                number=i + 1,
                offset=start * 512,
                size=count * 512,
                scheme="mbr",
                type_id=f"0x{ptype:02X}",
                type_name=MBR_TYPE_NAMES.get(ptype, f"tipo 0x{ptype:02X}"),
                bootable=bootable,
            )
        )
    if not parts:
        parts.append(
            Partition(
                number=1,
                offset=0,
                size=media.size or 0,
                scheme="whole",
                type_id="-",
                type_name="Sin particiones (volumen completo)",
            )
        )
    return PartitionTable("mbr", 512, parts, notes=notes)


def as_sequence(table: PartitionTable) -> Sequence[Partition]:
    return table.partitions
