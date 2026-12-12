#!/usr/bin/env python3
"""Upscale the game's original selection-name artwork without changing its lettering."""

import json
from pathlib import Path
import subprocess
import tempfile

from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets/remaster/ui_manifest.json"
DUMPS = ROOT / "build-release/mods/texture-packs/SLUS-01159/dumps"
SCALE = 6


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = [entry for entry in manifest["assets"]
               if entry["name"] == "character_name_art"]
    if len(entries) != 9:
        raise SystemExit(f"expected 9 character name uploads, found {len(entries)}")
    for entry in entries:
        source = DUMPS / entry["texture"]
        if not source.is_file():
            raise FileNotFoundError(source)
        width, height = image_size(source)
        if [width, height] != entry["source_dimensions"]:
            raise ValueError(f"wrong dimensions: {source}")
        target = MANIFEST.parent / entry["asset"]
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="bag2-original-name-") as temporary:
            intermediate = Path(temporary) / "xbr4.png"
            upscale(source, intermediate, 4, "XBR", width, height,
                    alpha_filter="RobidouxSharp")
            subprocess.run([
                "magick", str(intermediate), "-filter", "Catrom", "-resize",
                "150%", "-strip", "-define", "png:exclude-chunk=time,date",
                "-define", "png:color-type=6", str(target),
            ], check=True)
        entry["scale"] = SCALE
        print(f"original name: {source.name} ({width * SCALE}x{height * SCALE})")
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")


if __name__ == "__main__":
    main()
