#!/usr/bin/env python3
"""Rebuild the confirmed Sushi Planet floor page as a seamless 4x material."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
SOURCE = ROOT / "assets/remaster/source/sushi_floor_page_original.png"
ART = ROOT / "assets/remaster/source/sushi_floor_generated.png"
FILENAME = "texpage-P4-81492B3C52347075-297A1F0891FB5946-64x256-140-200-60x56-P0-8.png"
OUT = ROOT / "assets/remaster/stage_sushi_floor"
MANIFEST = ROOT / "assets/remaster/stage_sushi_floor_manifest.json"
SCALE = 4


def build() -> None:
    native_width, native_height = image_size(SOURCE)
    if (native_width, native_height) != (60, 56):
        raise ValueError("unexpected original floor-page dimensions")
    width, height = native_width*SCALE, native_height*SCALE
    OUT.mkdir(parents=True, exist_ok=True)
    # The installer checks the canonical dump against the replacement. Keep a
    # copy of the captured original in the local pack, even on fresh builds.
    dump = PACK / "dumps" / FILENAME
    dump.parent.mkdir(parents=True, exist_ok=True)
    if dump.exists() and dump.read_bytes() != SOURCE.read_bytes():
        raise ValueError(f"existing dump differs from tracked source: {dump}")
    if not dump.exists():
        shutil.copy2(SOURCE, dump)
    target = OUT / FILENAME
    with tempfile.TemporaryDirectory(prefix="bag2-sushi-floor-") as directory:
        tmp = Path(directory)
        base, art, raw, rgb, alpha = [tmp / name for name in
            ("base.png", "art.png", "detail.rgb", "detail.png", "alpha.png")]
        upscale(SOURCE, base, SCALE, "RobidouxSharp", native_width, native_height)
        subprocess.run(["magick", str(ART), "-filter", "LanczosSharp", "-resize",
                        f"{width}x{height}!", str(art)], check=True)
        original = subprocess.check_output([
            "magick", str(base), "-alpha", "off", "-depth", "8", "RGB:-"])
        painted = subprocess.check_output([
            "magick", str(art), "-alpha", "off", "-depth", "8", "RGB:-"])
        if any(len(data) != width*height*3 for data in (original, painted)):
            raise ValueError("unexpected raw floor texture size")
        # The captured page sets the floor brightness. Its broad low-resolution
        # blotches are retained only faintly so they do not reveal tile repeats.
        original_mean = sum(original[::3]) / (width*height)
        art_mean = sum(painted[::3]) / (width*height)
        values = bytearray(width*height)
        for y in range(height):
            for x in range(width):
                i = y*width+x
                art_value = painted[i*3]
                value = round(original_mean +
                              (original[i*3]-original_mean)*0.18 +
                              (art_value-art_mean)*1.45)
                values[i] = min(112, max(28, value))
        # Crossfade each border with the opposite half of the tile. The outer
        # pixels then come from the source's continuous center, while the
        # original center never sees the source's discontinuous border.
        def border_weight(position: int, size: int) -> float:
            distance = min(position, size-1-position)
            fraction = max(0.0, 1.0-distance/(size/3))
            return fraction*fraction*(3-2*fraction)

        horizontal = bytearray(len(values))
        for y in range(height):
            for x in range(width):
                i = y*width+x
                weight = border_weight(x, width)
                shifted = values[y*width+(x+width//2)%width]
                horizontal[i] = round(values[i]*(1-weight)+shifted*weight)
            left, right = y*width, (y+1)*width-1
            horizontal[left] = horizontal[right] = round(
                (horizontal[left]+horizontal[right])/2)
        for y in range(height):
            weight = border_weight(y, height)
            for x in range(width):
                i = y*width+x
                shifted = horizontal[((y+height//2)%height)*width+x]
                values[i] = round(horizontal[i]*(1-weight)+shifted*weight)
        for x in range(width):
            top, bottom = x, (height-1)*width+x
            values[top] = values[bottom] = round((values[top]+values[bottom])/2)
        if (any(values[y*width] != values[y*width+width-1] for y in range(height)) or
                any(values[x] != values[(height-1)*width+x] for x in range(width))):
            raise ValueError("floor detail is not seamless")
        result = bytearray(width*height*3)
        for i, value in enumerate(values):
            result[i*3:i*3+3] = bytes((value, value, value))
        raw.write_bytes(result)
        with raw.open("rb") as data:
            subprocess.run(["magick", "-size", f"{width}x{height}", "-depth",
                            "8", "RGB:-", str(rgb)], stdin=data, check=True)
        subprocess.run(["magick", str(SOURCE), "-alpha", "extract", "-filter",
                        "Point", "-resize", "400%", str(alpha)], check=True)
        subprocess.run(["magick", str(rgb), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
        actual_alpha = tmp / "actual_alpha.png"
        subprocess.run(["magick", str(target), "-alpha", "extract", str(actual_alpha)],
                       check=True)
        comparison = subprocess.run(["magick", "compare", "-metric", "AE",
                                     str(alpha), str(actual_alpha), "null:"],
                                    capture_output=True, text=True)
        if comparison.returncode:
            raise ValueError(f"floor alpha differs: {comparison.stderr.strip()}")
    if image_size(target) != (width, height) or png_header(target)[2] != 6:
        raise ValueError("bad floor replacement dimensions or channels")
    MANIFEST.write_text(json.dumps({
        "game_serial": "SLUS-01159", "scale": SCALE, "assets": [{
            "name": "sushi_floor", "asset": f"stage_sushi_floor/{FILENAME}",
            "source_dimensions": [native_width, native_height], "texture": FILENAME,
        }]}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    print("built=1 Sushi Planet floor texture at 4x")
