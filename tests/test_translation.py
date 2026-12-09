import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "translations" / "bust2_ptbr.toml"
EXE = ROOT / "disc" / "SLUS_011.59"
LOAD_ADDRESS = 0x80010000
TEXT_END = 0x8005E800
HEADER = 0x800


def room(item):
    return item.get("room", len(item["src"]) + 1)


class TranslationTableTest(unittest.TestCase):
    """Each runtime patch must match the original bytes and fit in place."""

    @classmethod
    def setUpClass(cls):
        cls.items = tomllib.loads(TABLE.read_text())["ascii_patch"]

    def test_replacements_are_safe_ascii(self):
        self.assertEqual(len(self.items), 68)
        for item in self.items:
            with self.subTest(src=item["src"], addr=hex(item["addr"])):
                self.assertTrue(item["pt_br"].isascii() and item["pt_br"].isprintable())
                self.assertTrue(item["src"].isascii() and item["src"].isprintable())
                self.assertGreater(room(item), len(item["src"]))
                self.assertLess(len(item["pt_br"]), room(item))
                # The runtime refuses guards shorter than five bytes in total.
                self.assertGreaterEqual(len(item["src"]) + room(item), 5)

    def test_rooms_do_not_overlap(self):
        executable = sorted((i for i in self.items if i["addr"] < TEXT_END),
                            key=lambda i: i["addr"])
        for a, b in zip(executable, executable[1:]):
            self.assertLessEqual(a["addr"] + room(a), b["addr"], (a["src"], b["src"]))

    @unittest.skipUnless(EXE.exists(), "local executable not extracted")
    def test_executable_sources_match(self):
        data = EXE.read_bytes()
        for item in self.items:
            if not LOAD_ADDRESS <= item["addr"] < TEXT_END:
                continue  # overlay labels are checked by the runtime at load time
            with self.subTest(src=item["src"]):
                offset = item["addr"] - LOAD_ADDRESS + HEADER
                source = item["src"].encode("ascii")
                expected = source + b"\0" * (room(item) - len(source))
                self.assertEqual(data[offset:offset + room(item)], expected)


if __name__ == "__main__":
    unittest.main()
