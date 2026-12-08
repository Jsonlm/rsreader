"""Genera imágenes de prueba MBR/GPT/FAT (sin mke2fs)."""

from __future__ import annotations

import struct
import uuid
from pathlib import Path
from typing import Tuple

GPT_EFI = uuid.UUID("C12A7328-F81F-11D2-BA4B-00A0C93EC93B")
GPT_LINUX = uuid.UUID("0FC63DAF-8483-4772-8E79-3D69D8477DE4")


def _boot_fat12(total_sectors: int, hidden: int, label: str = "BOOT     ") -> bytes:
    oem = b"MSDOS5.0"
    bps, spc, reserved, nfats, root_ent = 512, 1, 1, 2, 16
    fat_sz = 1
    boot = bytearray(512)
    boot[0:3] = b"\xeb\x3c\x90"
    boot[3:11] = oem
    struct.pack_into("<HBHB", boot, 11, bps, spc, reserved, nfats)
    struct.pack_into("<HH", boot, 17, root_ent, total_sectors if total_sectors < 65536 else 0)
    boot[21] = 0xF8
    struct.pack_into("<H", boot, 22, fat_sz)
    struct.pack_into("<HH", boot, 24, 32, 2)  # spt, heads
    struct.pack_into("<I", boot, 28, hidden)
    if total_sectors >= 65536:
        struct.pack_into("<I", boot, 32, total_sectors)
    boot[38] = 0x29
    boot[39:43] = b"\x12\x34\x56\x78"
    lab = (label.encode("ascii") + b"           ")[:11]
    boot[43:54] = lab
    boot[54:62] = b"FAT12   "
    boot[510:512] = b"\x55\xaa"
    return bytes(boot)


def _fat12_put(fat: bytearray, n: int, value: int) -> None:
    i = n + n // 2
    if n & 1:
        fat[i] = (fat[i] & 0x0F) | ((value << 4) & 0xF0)
        fat[i + 1] = (value >> 4) & 0xFF
    else:
        fat[i] = value & 0xFF
        fat[i + 1] = (fat[i + 1] & 0xF0) | ((value >> 8) & 0x0F)


def make_fat12_volume(payload: bytes, name_83: str = "HELLO   TXT", total_sectors: int = 128, hidden: int = 0) -> bytes:
    bps = 512
    boot = _boot_fat12(total_sectors, hidden)
    fat = bytearray(bps)
    _fat12_put(fat, 0, 0xFF8)
    _fat12_put(fat, 1, 0xFFF)
    _fat12_put(fat, 2, 0xFFF)
    dirent = bytearray(bps)
    nm = name_83.encode("ascii")
    if len(nm) != 11:
        raise ValueError("nombre 8.3 debe tener 11 caracteres")
    dirent[0:11] = nm
    dirent[11] = 0x20
    struct.pack_into("<H", dirent, 26, 2)
    struct.pack_into("<I", dirent, 28, len(payload))
    data = (payload + b"\x00" * bps)[:bps]
    # layout: boot, fat1, fat2, root, cluster2...
    parts = [boot, bytes(fat), bytes(fat), bytes(dirent), data]
    blob = b"".join(parts)
    size = total_sectors * bps
    if len(blob) > size:
        raise ValueError("volumen demasiado pequeño")
    return blob + b"\x00" * (size - len(blob))


def _mbr_slot(status: int, ptype: int, start: int, count: int) -> bytes:
    # CHS dummy zeros
    return struct.pack("<B3sB3sII", status, b"\x00\x00\x00", ptype, b"\x00\x00\x00", start, count)


def make_mbr_image() -> bytes:
    """MBR: p1 FAT12, p2 Linux con magia ext, extendida con lógica 0x83."""
    sector = 512
    fat_start, fat_count = 1, 128
    ext_start, ext_count = 200, 16
    ebr_lba = 400
    logical_rel, logical_count = 1, 32  # logical at 401
    total_lba = 500
    img = bytearray(total_lba * sector)

    mbr = bytearray(512)
    mbr[0:3] = b"\xeb\x00\x90"
    mbr[446:462] = _mbr_slot(0x80, 0x01, fat_start, fat_count)
    mbr[462:478] = _mbr_slot(0x00, 0x83, ext_start, ext_count)
    mbr[478:494] = _mbr_slot(0x00, 0x05, ebr_lba, 80)
    mbr[510:512] = b"\x55\xaa"
    img[0:512] = mbr

    fat = make_fat12_volume(b"hola desde FAT\n", hidden=fat_start)
    img[fat_start * sector : fat_start * sector + len(fat)] = fat

    sb = bytearray(1024)
    struct.pack_into("<I", sb, 0, 32)  # inodes
    struct.pack_into("<I", sb, 4, 64)  # blocks
    struct.pack_into("<I", sb, 20, 1)  # first_data_block
    struct.pack_into("<I", sb, 24, 0)  # log_block_size
    struct.pack_into("<I", sb, 32, 32)  # blocks_per_group
    struct.pack_into("<I", sb, 40, 16)  # inodes_per_group
    struct.pack_into("<H", sb, 56, 0xEF53)
    sb[120:125] = b"demo\x00"
    img[ext_start * sector + 1024 : ext_start * sector + 2048] = sb

    ebr = bytearray(512)
    ebr[446:462] = _mbr_slot(0x00, 0x83, logical_rel, logical_count)
    ebr[510:512] = b"\x55\xaa"
    img[ebr_lba * sector : ebr_lba * sector + 512] = ebr
    img[ (ebr_lba + logical_rel) * sector + 4086 : (ebr_lba + logical_rel) * sector + 4096] = b"SWAPSPACE2"
    return bytes(img)


def make_gpt_image() -> bytes:
    sector = 512
    total = 2048
    img = bytearray(total * sector)
    mbr = bytearray(512)
    mbr[446:462] = _mbr_slot(0x00, 0xEE, 1, total - 1)
    mbr[510:512] = b"\x55\xaa"
    img[0:512] = mbr

    disk_guid = uuid.UUID("12345678-1234-1234-1234-123456789abc")
    hdr = bytearray(512)
    hdr[0:8] = b"EFI PART"
    struct.pack_into("<IIIIQQQQ", hdr, 8, 0x00010000, 92, 0, 0, 1, total - 1, 34, total - 34)
    hdr[56:72] = disk_guid.bytes_le
    struct.pack_into("<QII", hdr, 72, 2, 128, 128)
    img[sector : sector + 512] = hdr

    entries = bytearray(128 * 128)
    def put_entry(i: int, type_guid: uuid.UUID, first: int, last: int, name: str) -> None:
        off = i * 128
        entries[off : off + 16] = type_guid.bytes_le
        entries[off + 16 : off + 32] = uuid.uuid4().bytes_le
        struct.pack_into("<QQ", entries, off + 32, first, last)
        raw = name.encode("utf-16-le")[:72]
        entries[off + 56 : off + 56 + len(raw)] = raw

    put_entry(0, GPT_EFI, 34, 161, "boot")
    put_entry(1, GPT_LINUX, 162, 200, "root")
    img[2 * sector : 2 * sector + len(entries)] = entries

    fat = make_fat12_volume(b"efi boot file\n", name_83="CONFIG  TXT", total_sectors=128, hidden=34)
    img[34 * sector : 34 * sector + len(fat)] = fat

    sb = bytearray(1024)
    struct.pack_into("<H", sb, 56, 0xEF53)
    sb[120:128] = b"rootfs\x00"
    img[162 * sector + 1024 : 162 * sector + 2048] = sb
    return bytes(img)


def write_samples(directory: Path) -> Tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    mbr = directory / "sample_mbr.img"
    gpt = directory / "sample_gpt.img"
    mbr.write_bytes(make_mbr_image())
    gpt.write_bytes(make_gpt_image())
    return mbr, gpt
