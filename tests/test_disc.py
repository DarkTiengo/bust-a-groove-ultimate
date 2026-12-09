import hashlib
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from inspect_disc import Disc, extract, inspect  # noqa: E402
from tim_to_png import decode_tim, encode_png  # noqa: E402

CUE = ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue"


class DiscTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = inspect(CUE)

    def test_disc_catalog_and_boot(self):
        self.assertEqual(self.manifest["image"]["sha256"], "b0384d6210808da733275f3909947ac990ee13e73748df51cdf8ac7b70814d30")
        self.assertEqual(self.manifest["boot"]["pc"], "0x80038270")
        self.assertEqual(len(self.manifest["archive"]["entries"]), 501)
        self.assertEqual(sum(len(e.get("children", [])) for e in self.manifest["archive"]["entries"]), 1467)
        self.assertIn("XA/BUST2E01.XA;1", {f["path"] for f in self.manifest["files"]})

    def test_form2_is_not_treated_as_iso_file_data(self):
        disc = Disc(CUE)
        try:
            with self.assertRaisesRegex(ValueError, "Form 2"):
                disc.form1(39392)
        finally:
            disc.close()

    def test_extracted_tim_matches_known_disc_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "first.tim"
            self.assertEqual(extract(CUE, 0, 0, output), 31264)
            self.assertEqual(hashlib.sha256(output.read_bytes()).hexdigest(), "1fcfd885b754298f0861056f4afaa9b1f83bc08b002e30a65dba1aa050d5de0d")
            width, height, rgba = decode_tim(output.read_bytes())
            self.assertEqual((width, height, len(rgba)), (256, 240, 256 * 240 * 4))
            self.assertTrue(encode_png(width, height, rgba).startswith(b"\x89PNG\r\n\x1a\n"))

    def test_invalid_archive_indices_do_not_extract(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "invalid.bin"
            with self.assertRaisesRegex(ValueError, "DF2 entry"):
                extract(CUE, -1, None, output)
            with self.assertRaisesRegex(ValueError, "not a DFS"):
                extract(CUE, 2, 0, output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
