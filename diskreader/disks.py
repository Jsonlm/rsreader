"""Listado de discos físicos de Windows mediante CIM/WMI."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class PhysicalDisk:
    index: int
    device_id: str
    model: str
    size: Optional[int]
    interface: str
    media_type: str
    bytes_per_sector: int
    partitions: Optional[int] = None

    @property
    def path(self) -> str:
        return rf"\\.\PhysicalDrive{self.index}"

    def label(self) -> str:
        size_s = _fmt_size(self.size) if self.size else "?"
        return f"PhysicalDrive{self.index}  {self.model}  {size_s}  {self.interface}"


def _fmt_size(n: Optional[int]) -> str:
    if not n:
        return "?"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            if unit == "B":
                return f"{n} {unit}"
            return f" {n:.1f} {unit}".strip()
        n /= 1024
    return f"{n:.1f} TiB"


def _powershell_output(script: str, timeout: int) -> bytes:
    """Run a PowerShell query without opening a console window over the GUI."""
    return subprocess.check_output(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        stderr=subprocess.STDOUT,
        timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def list_physical_disks() -> List[PhysicalDisk]:
    """Consulta Win32_DiskDrive. No requiere admin; abrir el disco sí."""
    ps = (
        "Get-CimInstance -ClassName Win32_DiskDrive | "
        "Select-Object Index, DeviceID, Model, Size, InterfaceType, MediaType, "
        "PNPDeviceID, BytesPerSector, Partitions | ConvertTo-Json -Compress"
    )
    try:
        raw = _powershell_output(ps, timeout=30)
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"No se pudieron listar discos (WMI/CIM): {exc}") from exc
    text = raw.decode("utf-8-sig", "replace").strip()
    if not text:
        return []
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    disks: List[PhysicalDisk] = []
    for row in data:
        interface = str(row.get("InterfaceType") or "").strip()
        pnp_device_id = str(row.get("PNPDeviceID") or "").upper()
        # Keep internal SATA/NVMe/system disks out of the UI entirely. USB
        # mass-storage devices may be reported as SCSI by their bridge, so use
        # both the interface and Plug-and-Play identifier.
        if interface.upper() != "USB" and "USBSTOR" not in pnp_device_id and not pnp_device_id.startswith("USB\\"):
            continue
        index = int(row.get("Index", 0))
        bps = int(row.get("BytesPerSector") or 512)
        size = row.get("Size")
        disks.append(
            PhysicalDisk(
                index=index,
                device_id=str(row.get("DeviceID") or rf"\\.\PHYSICALDRIVE{index}"),
                model=str(row.get("Model") or "Disco").strip(),
                size=int(size) if size not in (None, "") else None,
                interface=interface or "USB",
                media_type=str(row.get("MediaType") or ""),
                bytes_per_sector=bps if bps > 0 else 512,
                partitions=int(row["Partitions"]) if row.get("Partitions") not in (None, "") else None,
            )
        )
    disks.sort(key=lambda d: d.index)
    return disks


def mounted_fat_partition_root(disk_number: int, partition_number: int) -> Optional[str]:
    """Return a Windows mount path for a FAT partition on a physical disk.

    File writes through this path use Windows' mounted FAT driver; this never
    opens the physical disk for raw writes.
    """
    if os.name != "nt" or disk_number < 0 or partition_number < 1:
        return None
    ps = (
        f"$p = Get-Partition -DiskNumber {int(disk_number)} -PartitionNumber {int(partition_number)} "
        "-ErrorAction SilentlyContinue; "
        "if ($p) { $v = $p | Get-Volume -ErrorAction SilentlyContinue; "
        "[PSCustomObject]@{ DriveLetter=$v.DriveLetter; FileSystem=$v.FileSystem; "
        "AccessPaths=@($p.AccessPaths) } | ConvertTo-Json -Compress }"
    )
    try:
        raw = _powershell_output(ps, timeout=15)
        data = json.loads(raw.decode("utf-8-sig", "replace").strip())
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return None
    # Some valid FAT partitions use a non-standard GPT type GUID. In that
    # case Get-Volume may omit FileSystem even though Windows can mount it.
    # The UI independently verifies that this is the EEROMS FAT32 partition
    # before using this path for any writes.
    if not isinstance(data, dict):
        return None
    letter = str(data.get("DriveLetter") or "").strip().rstrip(":")
    candidates = [f"{letter}:\\"] if re.fullmatch(r"[A-Za-z]", letter) else []
    paths = data.get("AccessPaths") or []
    if isinstance(paths, str):
        paths = [paths]
    candidates.extend(str(path) for path in paths)
    for candidate in candidates:
        if candidate.startswith("\\\\?\\Volume{") and not candidate.endswith("\\"):
            candidate += "\\"
        if os.path.isdir(candidate):
            return candidate
    return None


def assign_fat_partition_letter(disk_number: int, partition_number: int) -> Optional[str]:
    """Assign a free drive letter to a previously verified FAT partition.

    Call only after the UI has confirmed the operation with the user. It relies
    on Windows Storage cmdlets and never writes sectors directly.
    """
    if os.name != "nt" or disk_number < 0 or partition_number < 1:
        return None
    ps = (
        "try { "
        f"$p = Get-Partition -DiskNumber {int(disk_number)} -PartitionNumber {int(partition_number)} -ErrorAction Stop; "
        "if ($p.DriveLetter) { [string]$p.DriveLetter; exit }; "
        "$used = @((Get-Volume -ErrorAction SilentlyContinue | Where-Object DriveLetter | "
        "ForEach-Object { [string]$_.DriveLetter }) + "
        "(Get-PSDrive -PSProvider FileSystem | ForEach-Object { $_.Name })); "
        "$free = 68..90 | ForEach-Object { [string][char]$_ } | "
        "Where-Object { $_ -notin $used } | Select-Object -First 1; "
        "if (-not $free) { throw 'No hay letras de unidad libres.' }; "
        "Set-Partition -InputObject $p -NewDriveLetter $free -ErrorAction Stop | Out-Null; [string]$free "
        "} catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }"
    )
    try:
        raw = _powershell_output(ps, timeout=30)
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as exc:
        detail = getattr(exc, "output", b"") or b""
        message = detail.decode("utf-8-sig", "replace").strip()
        raise RuntimeError(message or f"No se pudo asignar una letra de unidad: {exc}") from exc
    letter = raw.decode("utf-8-sig", "replace").strip().splitlines()[-1:]
    if not letter or not re.fullmatch(r"[A-Za-z]:?", letter[0].strip()):
        return None
    candidate = f"{letter[0].strip().rstrip(':')}:\\"
    for _ in range(10):
        mounted = mounted_fat_partition_root(disk_number, partition_number)
        if mounted:
            return mounted
        if os.path.isdir(candidate):
            return candidate
        time.sleep(0.5)
    raise RuntimeError(f"Windows asigno {candidate}, pero la unidad aun no esta disponible.")
