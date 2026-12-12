#!/usr/bin/env python3
"""Build the captured VRAM-page fonts used by game UI screens."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PAGES = (
    ("loading screen blue font",
     "texpage-P4-93FB1686600E56AF-EABAC186F3D790DF-64x256-0-176-240x34-P0-15.png",
     "loading_font_page.png", (240, 34)),
    ("orange UI font",
     "texpage-P4-5440FA8A72EAFE26-9E53A5C19399C626-64x256-0-176-208x34-P0-15.png",
     "selection_font_page.png", (208, 34)),
)
DUMPS = ROOT / "build-release/mods/texture-packs/SLUS-01159/dumps"
SOURCES = ROOT / "assets/remaster/source"
OUTPUT = ROOT / "assets/remaster/fonts"
MANIFEST = ROOT / "assets/remaster/font_pages_manifest.json"
SCALE = 6

def main() -> None:
    entries = []
    for name, texture, source_file, expected_size in PAGES:
        dump = DUMPS / texture
        if not dump.is_file():
            dump.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SOURCES / source_file, dump)
        width, height = image_size(dump)
        if (width, height) != expected_size:
            raise SystemExit(f"unexpected font page dimensions: {width}x{height}")
        output = OUTPUT / texture
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="bag2-font-") as scratch:
            scratch = Path(scratch)
            # Keep every original glyph, including its outline, spacing and
            # symbols. Only resample the captured bitmap page.
            intermediate = scratch / "xbr4.png"
            upscale(dump, intermediate, 4, "XBR", width, height)
            subprocess.run(["magick", str(intermediate), "-filter", "Catrom",
                            "-resize", "150%", "-strip", "-define",
                            "png:exclude-chunk=time,date", "-define", "png:color-type=6",
                            str(output)], check=True)
        entries.append({
            "name": name,
            "texture": texture,
            "asset": f"fonts/{texture}",
            "source_dimensions": [width, height],
            "scale": SCALE,
        })
    MANIFEST.write_text(json.dumps({
        "game_serial": "SLUS-01159",
        "assets": entries,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"built {len(entries)} font pages at {SCALE}x: {MANIFEST}")


if __name__ == "__main__":
    main()
