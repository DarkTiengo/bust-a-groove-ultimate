"""Check that UI scaling keeps PS1 transparency and padded edge colors."""

import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "tools/upscale_texture_pack.py"
SPEC = importlib.util.spec_from_file_location("upscale_texture_pack", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


@unittest.skipUnless(shutil.which("magick") and shutil.which("ffmpeg"),
                     "requires ImageMagick and FFmpeg")
class UpscaleTexturePackTest(unittest.TestCase):
    def test_xbr_fills_transparent_rgb_without_changing_alpha(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source = base / "source.png"
            target = base / "target.png"
            padded = base / "padded.ppm"
            # Transparent black, red opaque, transparent black. Without edge
            # padding, XBR interpolates the black RGB into the red silhouette.
            source.write_bytes(b"P6\n3 1\n255\n" + bytes([0, 0, 0, 255, 0, 0, 0, 0, 0]))
            subprocess.run(["magick", str(source), "-alpha", "off", str(base / "rgb.png")],
                           check=True)
            subprocess.run(["magick", "-size", "3x1", "xc:none", "-fill", "white",
                            "-draw", "point 1,0", str(base / "mask.png")], check=True)
            subprocess.run(["magick", str(base / "rgb.png"), str(base / "mask.png"),
                            "-alpha", "off", "-compose", "CopyOpacity", "-composite",
                            str(source)], check=True)
            MODULE.bleed_transparent_color(source, padded, 3, 1)
            self.assertEqual(padded.read_bytes().split(b"\n", 3)[3],
                             bytes([255, 0, 0] * 3))
            MODULE.upscale(source, target, 4, "XBR", 3, 1)
            result = subprocess.run(["magick", str(target), "-depth", "8", "RGBA:-"],
                                    check=True, capture_output=True).stdout
            self.assertEqual(len(result), 12 * 4 * 4)
            self.assertEqual([result[4 * i + 3] for i in range(12)],
                             [0] * 4 + [255] * 4 + [0] * 4)
            self.assertEqual(result[4 * 4:4 * 4 + 3], bytes([255, 0, 0]))

    def test_smooth_alpha_is_opt_in_for_2d_art(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.png"
            target = Path(directory) / "target.png"
            subprocess.run(["magick", "-size", "3x1", "xc:none", "-fill", "red",
                            "-draw", "point 1,0", str(source)], check=True)
            MODULE.upscale(source, target, 4, "XBR", 3, 1, "RobidouxSharp")
            pixels = subprocess.run(["magick", str(target), "-depth", "8", "RGBA:-"],
                                    check=True, capture_output=True).stdout
            alpha = [pixels[4 * i + 3] for i in range(12)]
            self.assertEqual(alpha[0], 0)
            self.assertTrue(any(0 < value < 255 for value in alpha))


if __name__ == "__main__":
    unittest.main()
