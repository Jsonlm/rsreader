"""Lector de solo lectura de discos e imágenes con particionado estilo Linux."""

from diskreader.disks import PhysicalDisk, list_physical_disks
from diskreader.io import ReadOnlyMedia, open_media
from diskreader.partitions import Partition, parse_partition_table

__all__ = [
    "PhysicalDisk",
    "list_physical_disks",
    "ReadOnlyMedia",
    "open_media",
    "Partition",
    "parse_partition_table",
]
