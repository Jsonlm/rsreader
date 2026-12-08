import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from diskreader.browse import VolumeSession
from diskreader.fat import _validate_extract_name
from diskreader.fsdetect import detect_at
from diskreader.io import MediaError, ReadOnlyMedia
from diskreader.partitions import parse_partition_table
from diskreader.sample import make_gpt_image, make_mbr_image, write_samples


class MbrTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.NamedTemporaryFile(suffix=".img", delete=False)
        self.tmp.write(make_mbr_image())
        self.tmp.close()
        self.path = self.tmp.name

    def tearDown(self) -> None:
        Path(self.path).unlink(missing_ok=True)

    def test_mbr_and_ebr(self) -> None:
        with ReadOnlyMedia(self.path) as media:
            table = parse_partition_table(media)
            self.assertEqual(table.scheme, "mbr")
            types = {p.number: p for p in table.partitions}
            self.assertIn(1, types)
            self.assertEqual(types[1].type_id, "0x01")
            self.assertTrue(types[1].bootable)
            linux = [p for p in table.partitions if p.type_id == "0x83"]
            self.assertGreaterEqual(len(linux), 2)
            ebr = [p for p in table.partitions if p.scheme == "ebr"]
            self.assertEqual(len(ebr), 1)
            fat = detect_at(media, types[1].offset)
            self.assertTrue(fat.kind.startswith("FAT"))
            extp = [p for p in table.partitions if p.scheme == "mbr" and p.type_id == "0x83"][0]
            self.assertTrue(detect_at(media, extp.offset).kind.startswith("ext"))
            self.assertEqual(detect_at(media, ebr[0].offset).kind, "Linux swap")

    def test_fat_browse_extract(self) -> None:
        sess = VolumeSession(self.path)
        try:
            part = sess.table.partitions[0]
            self.assertTrue(part.filesystem.startswith("FAT"))
            sess.open_partition(part)
            names = [i.name for i in sess.listdir("/")]
            self.assertIn("HELLO.TXT", names)
            data = sess.read_file("/HELLO.TXT")
            self.assertEqual(data, b"hola desde FAT\n")
            with tempfile.TemporaryDirectory() as d:
                n = sess.extract("/HELLO.TXT", d)
                self.assertGreaterEqual(n, 1)
                out = Path(d) / "HELLO.TXT"
                self.assertTrue(out.exists())
                self.assertEqual(out.read_bytes(), b"hola desde FAT\n")
        finally:
            sess.close()

    def test_fat_extract_does_not_overwrite_existing_file(self) -> None:
        sess = VolumeSession(self.path)
        try:
            sess.open_partition(sess.table.partitions[0])
            with tempfile.TemporaryDirectory() as dest:
                existing = Path(dest) / "HELLO.TXT"
                existing.write_bytes(b"original")
                with self.assertRaises(FileExistsError):
                    sess.extract("/", dest)
                self.assertEqual(existing.read_bytes(), b"original")
        finally:
            sess.close()

    def test_fat_extraction_validates_windows_names(self) -> None:
        _validate_extract_name("Guía de juego.txt")
        for name in ("CON.txt", "LPT1", "informe.", "informe ", "¿qué?.txt"):
            with self.subTest(name=name), self.assertRaises(MediaError):
                _validate_extract_name(name)


class GptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.NamedTemporaryFile(suffix=".img", delete=False)
        self.tmp.write(make_gpt_image())
        self.tmp.close()
        self.path = self.tmp.name

    def tearDown(self) -> None:
        Path(self.path).unlink(missing_ok=True)

    def test_gpt_and_detection(self) -> None:
        with ReadOnlyMedia(self.path) as media:
            table = parse_partition_table(media)
            self.assertEqual(table.scheme, "gpt")
            self.assertEqual(len(table.partitions), 2)
            self.assertEqual(table.partitions[0].name, "boot")
            self.assertEqual(table.partitions[1].name, "root")
            self.assertTrue(detect_at(media, table.partitions[0].offset).kind.startswith("FAT"))
            self.assertTrue(detect_at(media, table.partitions[1].offset).kind.startswith("ext"))

    def test_sample_files_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            mbr, gpt = write_samples(Path(d))
            self.assertGreater(mbr.stat().st_size, 0)
            self.assertGreater(gpt.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
