import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


@unittest.skipUnless(shutil.which("magick"), "ImageMagick not installed")
class KeycapTest(unittest.TestCase):
    """Keycaps must stay inside the icon box and use only the icon's indices."""

    def test_every_sheet_draws_every_key(self):
        import keyboard_prompts as kp
        for name, sheet in kp.SHEETS.items():
            for button, x0, y0, x1, y1 in sheet["icons"]:
                border, face, ink = sheet["style"][button]
                for key in kp.KEYS:
                    with self.subTest(sheet=name, button=button, key=key):
                        cap = kp.keycap(x1 - x0, y1 - y0, key, border, face, ink,
                                        sheet["letter"], sheet["inset"], sheet["depth"],
                                        sheet.get("bold", 0))
                        self.assertEqual(len(cap), y1 - y0)
                        self.assertTrue(all(len(row) == x1 - x0 for row in cap))
                        used = {v for row in cap for v in row}
                        self.assertLessEqual(used, {0, border, face, ink})
                        self.assertIn(ink, used)   # the letter is visible

    def test_icons_do_not_share_halfwords(self):
        import keyboard_prompts as kp
        for name, sheet in kp.SHEETS.items():
            rects = [(x0 // 4, y0, (x1 + 3) // 4, y1) for _, x0, y0, x1, y1 in sheet["icons"]]
            for i, a in enumerate(rects):
                for b in rects[i + 1:]:
                    overlap = a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
                    self.assertFalse(overlap, (name, a, b))


if __name__ == "__main__":
    unittest.main()
