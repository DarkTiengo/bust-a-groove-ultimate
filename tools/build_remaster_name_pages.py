#!/usr/bin/env python3
"""Upscale the original shared VRAM pages used for selection names."""

import json
from pathlib import Path
import subprocess
import tempfile

from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source/name_pages"
OUTPUT = ROOT / "assets/remaster/ui/name_pages"
MANIFEST = ROOT / "assets/remaster/name_pages_manifest.json"
SCALE = 6


def main() -> None:
    source_files = sorted(SOURCE.glob("texpage-*.png"))
    if len(source_files) != 7:
        raise SystemExit(f"expected 7 original name pages, found {len(source_files)}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    entries = []
    for source in source_files:
        width, height = image_size(source)
        target = OUTPUT / source.name
        with tempfile.TemporaryDirectory(prefix="bag2-original-name-page-") as temporary:
            intermediate = Path(temporary) / "xbr4.png"
            upscale(source, intermediate, 4, "XBR", width, height,
                    alpha_filter="RobidouxSharp")
            subprocess.run([
                "magick", str(intermediate), "-filter", "Catrom", "-resize",
                "150%", "-strip", "-define", "png:exclude-chunk=time,date",
                "-define", "png:color-type=6", str(target),
            ], check=True)
        entries.append({
            "name": "original character name page",
            "texture": source.name,
            "asset": f"ui/name_pages/{source.name}",
            "source_dimensions": [width, height],
            "scale": SCALE,
        })
        print(f"original name page: {source.name} ({width * SCALE}x{height * SCALE})")
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "assets": entries},
                                   indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
