#!/usr/bin/env python3
"""Build 4x Sushi Planet back-wall and counter materials from original uploads."""

import json
import random
import subprocess
import tempfile
from pathlib import Path

from install_remaster_portraits import png_header
from stage_material_detail import add_material_detail
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_sushi_main"
MANIFEST = ROOT / "assets/remaster/stage_sushi_main_manifest.json"
WOOD_ART = ROOT / "assets/remaster/source/sushi_wood_generated.png"
SCALE = 4
TEXTURES = (
    ("lantern_wall", "texupload-P4-5007C63394CEDBB6-E6E41FB7761FA2DB-64x256-0-153-144x68-P1-15.png"),
    ("stone_counter", "texupload-P4-5007C63394CEDBB6-EA311CFC5C403320-64x256-0-36-128x47-P1-15.png"),
    ("lit_panels", "texupload-P4-5007C63394CEDBB6-F9E81828454B0B9C-64x256-0-84-92x58-P1-15.png"),
)


def svg_overlay(kind: str, width: int, height: int) -> str:
    w, h = width * SCALE, height * SCALE
    rng = random.Random(0x5A5A + width * 19 + height)
    marks = []
    if kind in ("lantern_wall", "lit_panels"):
        # Fine grain follows the existing pillars, leaving the dark recesses
        # and bright light fixtures alone. Coordinates refer to PS1 texels.
        pillars = ((20, 40), (109, 130)) if kind == "lantern_wall" else (
            (0, 7), (39, 53), (78, 91))
        for left, right in pillars:
            left *= SCALE
            right = min(right * SCALE, w)
            marks.append(f'<path d="M{left+3} 0 V{h} M{right-3} 0 V{h}" '
                         'stroke="#3e160c" stroke-width="2" opacity=".22"/>')
            for n in range(15):
                x = rng.randrange(left + 4, max(left + 5, right - 3))
                y0 = rng.randrange(12, max(13, h - 24))
                length = rng.randrange(12, min(56, h - y0 + 1))
                bend = rng.randrange(-4, 5)
                color = "#fac182" if n % 3 == 0 else "#4b1b0e"
                opacity = ".22" if n % 3 == 0 else ".20"
                marks.append(f'<path d="M{x} {y0} q{bend} {length//2} 0 {length}" '
                             f'fill="none" stroke="{color}" stroke-width="1" opacity="{opacity}"/>')
        # Tiny joints and highlights make the wood read as material at 4x.
        for y in range(20, h - 5, 33):
            for left, right in pillars:
                x0, x1 = left*SCALE + 5, min(right*SCALE - 5, w)
                marks.append(f'<path d="M{x0} {y} h{x1-x0}" stroke="#4f2012" '
                             'stroke-width="1" opacity=".17"/>')
        if kind == "lit_panels":
            for y in (7, 14, 23):
                marks.append(f'<path d="M4 {y*SCALE} H{w-4}" stroke="#e9a569" '
                             'stroke-width="1" opacity=".16"/>')
    else:
        # The cream stone face has hand-drawn, broken veins. The lower brown
        # band receives only short highlights, preserving the original layout.
        for n in range(34):
            x = rng.randrange(8, w - 12)
            y = rng.randrange(18, int(h*.62))
            dx = rng.randrange(8, 28)
            dy = rng.randrange(-4, 5)
            tone = "#fff5da" if n % 3 == 0 else "#9c794d"
            marks.append(f'<path d="M{x} {y} q{dx//2} {dy} {dx} {dy//2}" '
                         f'fill="none" stroke="{tone}" stroke-width="1" opacity=".22"/>')
        for n in range(70):
            x = rng.randrange(5, w - 5)
            y = rng.randrange(int(h*.72), h - 5)
            dx = rng.randrange(3, 14)
            tone = "#f8d799" if n % 4 == 0 else "#392819"
            marks.append(f'<path d="M{x} {y} h{dx}" stroke="{tone}" '
                         'stroke-width="1" opacity=".16"/>')
        marks.append(f'<path d="M5 {int(h*.68)} H{w-5}" stroke="#f4d099" '
                     'stroke-width="2" opacity=".26"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(marks)}</svg>')


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    assets = []
    for kind, filename in TEXTURES:
        source, target = PACK / "dumps" / filename, OUT / filename
        width, height = image_size(source)
        with tempfile.TemporaryDirectory(prefix="bag2-sushi-main-") as directory:
            tmp = Path(directory)
            base, svg, overlay, combined, detailed, alpha = [tmp / p for p in
                ("base.png", "overlay.svg", "overlay.png", "combined.png",
                 "detailed.png", "alpha.png")]
            upscale(source, base, SCALE, "RobidouxSharp", width, height)
            svg.write_text(svg_overlay(kind, width, height), encoding="utf-8")
            subprocess.run(["rsvg-convert", "-o", str(overlay), str(svg)], check=True)
            subprocess.run(["magick", str(base), str(overlay), "-compose", "Over",
                            "-composite", str(combined)], check=True)
            surface = combined
            if kind in {"lantern_wall", "lit_panels"}:
                add_material_detail(combined, WOOD_ART, detailed,
                                    width*SCALE, height*SCALE, "wood")
                surface = detailed
            subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                            "Point", "-resize", "400%", str(alpha)], check=True)
            subprocess.run(["magick", str(surface), str(alpha), "-alpha", "off", "-compose",
                            "CopyOpacity", "-composite", "-strip", "-define",
                            "png:color-type=6", f"PNG32:{target}"], check=True)
        if image_size(target) != (width*SCALE, height*SCALE) or png_header(target)[2] != 6:
            raise ValueError(f"bad output dimensions or channels: {target}")
        assets.append({"name": f"sushi_{kind}", "asset": f"stage_sushi_main/{filename}",
                       "source_dimensions": [width, height], "texture": filename})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Sushi Planet main surfaces at {SCALE}x")
