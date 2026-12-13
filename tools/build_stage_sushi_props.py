#!/usr/bin/env python3
"""Build 4x Sushi Planet scenery materials from the captured PS1 uploads."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_sushi_props"
MANIFEST = ROOT / "assets/remaster/stage_sushi_props_manifest.json"
SCALE = 4

# The first two pairs are overlapping crops of the same backing image. The
# crop's x-offset anchors the added grain to the shared original artwork.
TEXTURES = (
    ("fence_a", "texupload-P4-D3E3034B7392ED95-BBD7DA30ED22CD81-64x256-128-208-128x47-P0-15.png", 0),
    ("fence_b", "texupload-P4-D3E3034B7392ED95-BBD7DA30ED22CD81-64x256-152-208-104x47-P0-15.png", 24),
    ("wall_a", "texupload-P4-D3E3034B7392ED95-D140C554635D2FFC-64x256-112-144-144x64-P1-15.png", 0),
    ("wall_b", "texupload-P4-D3E3034B7392ED95-D140C554635D2FFC-64x256-120-144-120x64-P1-15.png", 8),
    ("stone", "texupload-P4-D9258BCBB95D027C-7641AEBF5999414B-64x256-0-56-56x56-P0-15.png", 0),
    ("arrow_a", "texupload-P4-DF399F50D0440C6B-1CCCBD79E9074BD1-64x256-160-117-40x59-P0-15.png", 0),
    ("arrow_b", "texupload-P4-DF399F50D0440C6B-1CCCBD79E9074BD1-64x256-160-117-40x97-P0-15.png", 0),
    ("neon_sushi", "texupload-P4-DF399F50D0440C6B-2C38B4EB7B5C5EBD-64x256-160-1-40x116-P0-15.png", 0),
)

# Generate overlapping uploads from one 4x image, so adjacent UVs share the
# exact same pixels even along a resampling boundary.
SHARED_CROPS = {
    "fence_b": ("fence_a", 24, 0),
    "wall_b": ("wall_a", 8, 0),
    "arrow_a": ("arrow_b", 0, 0),
}


def overlay_svg(kind: str, width: int, height: int, crop_x: int) -> str:
    w, h, shift = width * SCALE, height * SCALE, crop_x * SCALE
    marks = []
    if kind.startswith("fence") or kind.startswith("wall"):
        for gx in range(0, max(w + shift, 600), 11):
            x = gx - shift
            if x < -5 or x > w + 5:
                continue
            bend = ((gx * 17) % 11) - 5
            marks.append(f'<path d="M{x} 0 Q{x+bend} {h//2} {x+2} {h}" '
                         'fill="none" stroke="#e1a56c" stroke-width="1" opacity=".18"/>')
            if gx % 3 == 0:
                marks.append(f'<path d="M{x+3} 0 Q{x+bend+4} {h//2} {x+5} {h}" '
                             'fill="none" stroke="#1b0e08" stroke-width="1" opacity=".16"/>')
        if kind.startswith("fence"):
            for gx in range(18, 600, 40):
                x = gx - shift
                if 0 <= x < w:
                    for y in (h//3, 2*h//3):
                        marks.append(f'<circle cx="{x}" cy="{y}" r="2" '
                                     'fill="#e8bb83" opacity=".36"/>')
    elif kind == "stone":
        for y in range(7, h, 17):
            for x in range((y * 7) % 13, w, 19):
                marks.append(f'<path d="M{x} {y} l5 -1" stroke="#f0eee8" '
                             'stroke-width="1" opacity=".11"/>')
    elif kind.startswith("arrow"):
        marks.append(f'<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="8" '
                     'fill="none" stroke="#fffbb9" stroke-width="2" opacity=".37"/>')
        for y in range(24, h-20, 44):
            marks.append(f'<path d="M12 {y} H{w-12}" stroke="#fff9b1" '
                         'stroke-width="1" opacity=".14"/>')
    elif kind == "neon_sushi":
        marks.append(f'<path d="M8 8 V{h-8} M{w-8} 8 V{h-8}" '
                     'stroke="#5ffaff" stroke-width="2" opacity=".7"/>')
        marks.append(f'<path d="M12 8 V{h-8} M{w-12} 8 V{h-8}" '
                     'stroke="#aafcff" stroke-width="1" opacity=".45"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(marks)}</svg>')


def build_one(kind: str, filename: str, crop_x: int) -> dict:
    source = PACK / "dumps" / filename
    width, height = image_size(source)
    target = OUT / filename
    with tempfile.TemporaryDirectory(prefix="bag2-sushi-prop-") as directory:
        tmp = Path(directory)
        base, svg, overlay, alpha = [tmp / name for name in
                                     ("base.png", "overlay.svg", "overlay.png", "alpha.png")]
        upscale(source, base, SCALE, "RobidouxSharp", width, height)
        svg.write_text(overlay_svg(kind, width, height, crop_x), encoding="utf-8")
        subprocess.run(["rsvg-convert", "-o", str(overlay), str(svg)], check=True)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", "400%", str(alpha)], check=True)
        subprocess.run(["magick", str(base), str(overlay), "-compose", "Over",
                        "-composite", str(alpha), "-alpha", "off", "-compose",
                        "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
    if image_size(target) != (width * SCALE, height * SCALE) or png_header(target)[2] != 6:
        raise ValueError(f"bad output dimensions or channels: {target}")
    return {"name": f"sushi_{kind}", "asset": f"stage_sushi_props/{filename}",
            "source_dimensions": [width, height], "texture": filename}


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for kind, filename, crop_x in TEXTURES:
        if kind not in SHARED_CROPS:
            results[kind] = build_one(kind, filename, crop_x)
    for kind, filename, _ in TEXTURES:
        if kind not in SHARED_CROPS:
            continue
        parent, x, y = SHARED_CROPS[kind]
        source = PACK / "dumps" / filename
        width, height = image_size(source)
        target = OUT / filename
        parent_filename = next(name for key, name, _ in TEXTURES if key == parent)
        subprocess.run(["magick", str(OUT / parent_filename), "-crop",
                        f"{width*SCALE}x{height*SCALE}+{x*SCALE}+{y*SCALE}",
                        "+repage", "-strip", "-define", "png:color-type=6",
                        f"PNG32:{target}"], check=True)
        if image_size(target) != (width*SCALE, height*SCALE) or png_header(target)[2] != 6:
            raise ValueError(f"bad shared crop: {target}")
        results[kind] = {"name": f"sushi_{kind}",
                         "asset": f"stage_sushi_props/{filename}",
                         "source_dimensions": [width, height], "texture": filename}
    assets = [results[kind] for kind, _, _ in TEXTURES]
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Sushi Planet scenery textures at {SCALE}x")
