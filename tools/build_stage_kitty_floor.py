#!/usr/bin/env python3
"""Restore the three confirmed Kitty-N studio floor palettes at 6x."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_kitty_floor"
MANIFEST = ROOT / "assets/remaster/stage_kitty_floor_manifest.json"
ART = ROOT / "assets/remaster/source/kitty_floor_generated.png"
PALETTES = ("033747C264A8A813", "7C683CA8200C0E5A", "7F102E9B32A711FF")
SCALE = 6


def names(palette: str) -> tuple[str, str]:
    suffix = f"{palette}-64x256-200-200-56x56-P1-15.png"
    return (f"texpage-P4-5124B6BFF99A68D2-{suffix}",
            f"texupload-P4-87D9017E21C94267-{suffix}")


def same_pixels(a: Path, b: Path, label: str) -> None:
    result = subprocess.run(["magick", "compare", "-metric", "AE", str(a), str(b),
                             "null:"], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{label} differs: {result.stderr.strip()}")


def build_material(source: Path, target: Path) -> None:
    w, h = image_size(source)
    if (w, h) != (56, 56):
        raise ValueError(f"unexpected Kitty-N floor dimensions: {source}")
    width, height = w*SCALE, h*SCALE
    with tempfile.TemporaryDirectory(prefix="bag2-kitty-floor-") as directory:
        tmp = Path(directory)
        base, art, raw, color, alpha = (tmp / item for item in
                                        ("base.png", "art.png", "detail.rgb", "color.png",
                                         "alpha.png"))
        upscale(source, base, SCALE, "RobidouxSharp", w, h)
        subprocess.run(["magick", str(ART), "-filter", "LanczosSharp", "-resize",
                        f"{width}x{height}!", str(art)], check=True)
        pixels = subprocess.check_output(["magick", str(base), "-alpha", "off", "-depth",
                                          "8", "RGB:-"])
        painted = subprocess.check_output(["magick", str(art), "-alpha", "off", "-depth",
                                           "8", "RGB:-"])
        if len(pixels) != width*height*3 or len(painted) != len(pixels):
            raise ValueError("unexpected upscaled floor byte count")
        result = bytearray(pixels)
        margin = 8*SCALE
        center = [sum(pixels[(y*width+x)*3+channel]
                      for y in range(margin, height-margin)
                      for x in range(margin, width-margin)) /
                  ((width-2*margin)*(height-2*margin)) for channel in range(3)]
        art_center = [sum(painted[(y*width+x)*3+channel]
                          for y in range(margin, height-margin)
                          for x in range(margin, width-margin)) /
                      ((width-2*margin)*(height-2*margin)) for channel in range(3)]
        original_luma = sum(center)/3
        art_luma = sum(art_center)/3
        # The generated stone supplies real high-frequency detail. Transfer
        # its luminance into each captured palette, keeping the original tint
        # and border geometry so tiles and lighting states remain consistent.
        for y in range(height):
            for x in range(width):
                edge = min(x, y, width-1-x, height-1-y)
                strength = min(1.0, max(0.0, (edge-17*SCALE/4)/(21*SCALE/4)))
                strength = strength*strength*(3-2*strength)
                i = (y*width+x)*3
                painted_luma = sum(painted[i:i+3])/3
                source_luma = sum(pixels[i:i+3])/3
                grain = ((painted_luma-art_luma)*.91 +
                         (source_luma-original_luma)*.22)
                for channel in range(3):
                    base = pixels[i+channel]
                    border = center[channel] + (base-center[channel])*1.12
                    remastered = (center[channel] + grain +
                                  (painted[i+channel]-painted_luma -
                                   (art_center[channel]-art_luma))*.32)
                    value = round(border*(1-strength) + remastered*strength)
                    result[i+channel] = min(255, max(0, value))
        raw.write_bytes(result)
        with raw.open("rb") as data:
            subprocess.run(["magick", "-size", f"{width}x{height}", "-depth", "8",
                            "RGB:-", str(color)], stdin=data, check=True)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter", "Point",
                        "-resize", f"{SCALE*100}%", str(alpha)], check=True)
        subprocess.run(["magick", str(color), str(alpha), "-alpha", "off", "-compose",
                        "CopyOpacity", "-composite", "-strip", "-define", "png:color-type=6",
                        f"PNG32:{target}"], check=True)
        with tempfile.TemporaryDirectory(prefix="bag2-kitty-alpha-") as alpha_dir:
            actual = Path(alpha_dir) / "actual.png"
            subprocess.run(["magick", str(target), "-alpha", "extract", str(actual)],
                           check=True)
            same_pixels(alpha, actual, "floor alpha")
    if png_header(target) != (width, height, 6):
        raise ValueError(f"bad floor replacement: {target}")


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    assets = []
    for palette in PALETTES:
        page, upload = names(palette)
        source_page, source_upload = PACK / "dumps" / page, PACK / "dumps" / upload
        same_pixels(source_page, source_upload, f"floor page/upload {palette}")
        build_material(source_page, OUT / page)
        shutil.copyfile(OUT / page, OUT / upload)
        for kind, filename in (("page", page), ("upload", upload)):
            assets.append({"name": f"kitty_floor_{palette}_{kind}",
                           "asset": f"stage_kitty_floor/{filename}",
                           "source_dimensions": [56, 56], "texture": filename})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Kitty-N studio floor replacements at {SCALE}x")
