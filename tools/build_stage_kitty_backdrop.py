#!/usr/bin/env python3
"""Slice one coherent 4K Kitty-N backdrop into its 4x4 PS1 atlas."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
ART = ROOT / "assets/remaster/source/kitty_studio_backdrop_generated.png"
OUT = ROOT / "assets/remaster/stage_kitty"
MANIFEST = ROOT / "assets/remaster/stage_kitty_manifest.json"
PREFIX = "texupload-P4-4A7BD1F21B900318-"
TILE_WIDTH, TILE_HEIGHT, SCALE = 64, 44, 16  # Atlas: 4096 x 2816.


def source_position(filename: str) -> tuple[int, int]:
    fields = filename.split("-")
    if len(fields) != 10 or fields[4] != "64x256" or fields[7] != "64x44":
        raise ValueError(f"unexpected backdrop upload name: {filename}")
    x, y = int(fields[5]), int(fields[6])
    if x not in (0, 64, 128, 192) or y not in (0, 44, 88, 132):
        raise ValueError(f"unexpected backdrop crop: {filename}")
    return x, y


def build() -> int:
    sources = sorted((PACK / "dumps").glob(PREFIX + "*.png"))
    positions = {source_position(path.name): path for path in sources}
    expected = {(x, y) for x in (0, 64, 128, 192) for y in (0, 44, 88, 132)}
    if len(sources) != 16 or set(positions) != expected:
        raise ValueError(f"backdrop atlas incomplete: {sorted(positions)}")
    OUT.mkdir(parents=True, exist_ok=True)
    assets = []
    with tempfile.TemporaryDirectory(prefix="bag2-kitty-atlas-") as directory:
        atlas = Path(directory) / "atlas.png"
        subprocess.run(["magick", str(ART), "-filter", "Lanczos", "-resize",
                        f"{256*SCALE}x{176*SCALE}!", "-strip", str(atlas)], check=True)
        for x, y in sorted(positions, key=lambda p: (p[1], p[0])):
            source = positions[x, y]
            if image_size(source) != (TILE_WIDTH, TILE_HEIGHT):
                raise ValueError(f"unexpected source dimensions: {source}")
            target = OUT / source.name
            subprocess.run(["magick", str(atlas), "-crop",
                            f"{TILE_WIDTH*SCALE}x{TILE_HEIGHT*SCALE}+{x*SCALE}+{y*SCALE}",
                            "+repage", "-strip", "-define", "png:color-type=6",
                            f"PNG32:{target}"], check=True)
            if image_size(target) != (TILE_WIDTH*SCALE, TILE_HEIGHT*SCALE) or png_header(target)[2] != 6:
                raise ValueError(f"bad output dimensions or channels: {target}")
            assets.append({"name": f"kitty_backdrop_{x}_{y}",
                           "asset": f"stage_kitty/{source.name}",
                           "source_dimensions": [TILE_WIDTH, TILE_HEIGHT],
                           "texture": source.name})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Kitty-N backdrop tiles at {SCALE}x")
