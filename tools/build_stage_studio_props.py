#!/usr/bin/env python3
"""Remaster captured studio props and one wooden door at four times PS1 resolution."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_studio_props"
MANIFEST = ROOT / "assets/remaster/stage_studio_props_manifest.json"
SCALE = 4

# Each variant is a separate runtime upload. The camera and rail atlases overlap;
# details are anchored to atlas coordinates so overlapping areas remain identical.
TEXTURES = {
    "wooden_door_unmapped": "texupload-P4-1CEDBC250BE70D4A-D5C3F1FC0B8035F5-64x256-0-104-64x104-P4-15.png",
    "studio_monitor": "texupload-P4-237C4DEE0AE70127-210090737321B2A1-64x256-56-112-56x144-P1-15.png",
    "studio_camera_a": "texupload-P4-237C4DEE0AE70127-247BCDDE4174D985-64x256-0-0-136x104-P0-15.png",
    "studio_camera_b": "texupload-P4-237C4DEE0AE70127-247BCDDE4174D985-64x256-0-0-152x144-P0-15.png",
    "studio_rail_a": "texupload-P4-237C4DEE0AE70127-35B595EB729B06DB-64x256-160-161-64x61-P0-15.png",
    "studio_rail_b": "texupload-P4-237C4DEE0AE70127-35B595EB729B06DB-64x256-160-161-64x69-P0-15.png",
    "studio_rail_c": "texupload-P4-237C4DEE0AE70127-35B595EB729B06DB-64x256-160-161-64x70-P0-15.png",
    "studio_on_air_a": "texupload-P4-237C4DEE0AE70127-48F02341BC1BEF88-64x256-112-144-136x111-P0-15.png",
    "studio_on_air_b": "texupload-P4-237C4DEE0AE70127-48F02341BC1BEF88-64x256-112-144-144x111-P0-15.png",
    "studio_wooden_riser": "texupload-P4-237C4DEE0AE70127-69D8999D378B94C0-64x256-8-1-48x31-P1-14.png",
    "studio_support": "texupload-P4-237C4DEE0AE70127-719B1DEAC8081511-64x256-160-33-64x102-P0-15.png",
    "studio_light": "texupload-P4-237C4DEE0AE70127-8E11A1DB09F6DC78-64x256-224-0-32x96-P1-15.png",
    "studio_exit": "texupload-P4-237C4DEE0AE70127-9699E61CDE12E486-64x256-160-136-64x25-P0-15.png",
}

SHARED_CROPS = {
    "studio_camera_a": "studio_camera_b",
    "studio_rail_a": "studio_rail_c",
    "studio_rail_b": "studio_rail_c",
    "studio_on_air_a": "studio_on_air_b",
}


def details(kind: str, width: int, height: int) -> str:
    w, h = width * SCALE, height * SCALE
    marks = []
    if kind == "wooden_door_unmapped":
        for x in range(12, w - 8, 17):
            bend = ((x * 29) % 13) - 6
            marks.append(f'<path d="M{x} 8 Q{x+bend} {h//2} {x} {h-8}" '
                         'fill="none" stroke="#6a3a12" stroke-width="1.5" opacity=".16"/>')
            marks.append(f'<path d="M{x+3} 8 Q{x+bend+3} {h//2} {x+3} {h-8}" '
                         'fill="none" stroke="#fff0b2" stroke-width="1" opacity=".14"/>')
        marks.append(f'<rect x="5" y="5" width="{w-10}" height="{h-10}" '
                     'fill="none" stroke="#fff5b8" stroke-width="2" opacity=".23"/>')
    elif kind == "studio_wooden_riser":
        for y in range(7, h - 4, 13):
            marks.append(f'<path d="M3 {y} H{w-3}" stroke="#42220f" '
                         'stroke-width="1.5" opacity=".18"/>')
            marks.append(f'<path d="M3 {y+2} H{w-3}" stroke="#ffdc8b" '
                         'stroke-width="1" opacity=".17"/>')
    elif kind in ("studio_camera_a", "studio_camera_b"):
        # Both uploads start at (0,0) of the same atlas. Use fixed coordinates.
        for y in range(5, h, 23):
            for x in range(4 + (y * 3) % 17, w, 31):
                marks.append(f'<path d="M{x} {y} l6 0" stroke="#fff4dc" '
                             'stroke-width="1" opacity=".13"/>')
        for x in range(8, w, 33):
            marks.append(f'<path d="M{x} 0 V{h}" stroke="#251d19" '
                         'stroke-width=".7" opacity=".11"/>')
    elif kind in ("studio_rail_a", "studio_rail_b", "studio_rail_c"):
        for x in range(8, w - 6, 36):
            marks.append(f'<circle cx="{x}" cy="{min(14,h-3)}" r="2" '
                         'fill="#cab5a1" opacity=".31"/>')
            marks.append(f'<circle cx="{x}" cy="{min(14,h-3)}" r=".7" '
                         'fill="#211712" opacity=".5"/>')
        marks.append(f'<path d="M4 6 H{w-4}" stroke="#b1a99e" '
                     'stroke-width="1.5" opacity=".32"/>')
    elif kind == "studio_light":
        marks.append(f'<path d="M10 7 V{h-7} M{w-10} 7 V{h-7}" '
                     'stroke="#fffdf0" stroke-width="2" opacity=".47"/>')
        for y in range(18, h-18, 32):
            marks.append(f'<path d="M4 {y} H{w-4}" stroke="#a1a1a0" '
                         'stroke-width="1" opacity=".17"/>')
    elif kind == "studio_exit":
        marks.append(f'<rect x="5" y="5" width="{w-10}" height="{h-10}" rx="5" '
                     'fill="none" stroke="#b0ffe8" stroke-width="2" opacity=".53"/>')
        marks.append(f'<path d="M10 9 H{w-10}" stroke="#edfff4" '
                     'stroke-width="1" opacity=".40"/>')
    else:
        # Fine material relief on monitor, support and ON AIR equipment. The
        # existing labels, controls and UV layout remain the source image.
        for y in range(7, h, 19):
            marks.append(f'<path d="M2 {y} H{w-2}" stroke="#d3d4cf" '
                         'stroke-width=".8" opacity=".09"/>')
        for x in range(12, w, 47):
            for y in range(13, h, 61):
                marks.append(f'<path d="M{x} {y} l4 0" stroke="#f4eadd" '
                             'stroke-width="1" opacity=".14"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(marks)}</svg>')


def build_one(kind: str, filename: str) -> dict:
    source = PACK / "dumps" / filename
    width, height = image_size(source)
    target = OUT / filename
    with tempfile.TemporaryDirectory(prefix="bag2-studio-prop-") as directory:
        tmp = Path(directory)
        base, svg, overlay, alpha = (tmp / "base.png", tmp / "overlay.svg",
                                     tmp / "overlay.png", tmp / "alpha.png")
        upscale(source, base, SCALE, "RobidouxSharp", width, height)
        svg.write_text(details(kind, width, height), encoding="utf-8")
        subprocess.run(["rsvg-convert", "-o", str(overlay), str(svg)], check=True)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", "400%", str(alpha)], check=True)
        subprocess.run(["magick", str(base), str(overlay), "-compose", "Over",
                        "-composite", str(alpha), "-alpha", "off", "-compose",
                        "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
    if image_size(target) != (width * SCALE, height * SCALE) or png_header(target)[2] != 6:
        raise ValueError(f"bad output dimensions or channels: {target}")
    return {"name": kind, "asset": f"stage_studio_props/{filename}",
            "source_dimensions": [width, height], "texture": filename}


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for kind, filename in TEXTURES.items():
        if kind not in SHARED_CROPS:
            results[kind] = build_one(kind, filename)
    for kind, parent in SHARED_CROPS.items():
        filename = TEXTURES[kind]
        width, height = image_size(PACK / "dumps" / filename)
        target = OUT / filename
        subprocess.run(["magick", str(OUT / TEXTURES[parent]), "-crop",
                        f"{width*SCALE}x{height*SCALE}+0+0", "+repage", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
        if image_size(target) != (width*SCALE, height*SCALE) or png_header(target)[2] != 6:
            raise ValueError(f"bad shared crop: {target}")
        results[kind] = {"name": kind, "asset": f"stage_studio_props/{filename}",
                         "source_dimensions": [width, height], "texture": filename}
    assets = [results[kind] for kind in TEXTURES]
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} studio prop and wooden door textures at {SCALE}x")
