#!/usr/bin/env python3
"""Add fine surface detail to captured stage objects without changing their UVs."""

import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

from install_remaster_portraits import png_header
from stage_material_detail import add_material_detail
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_objects"
MANIFEST = ROOT / "assets/remaster/stage_objects_manifest.json"
WOOD_ART = ROOT / "assets/remaster/source/sushi_wood_generated.png"
SCALE = 4

# Exact captured uploads: different crops and palettes must retain their own
# identifiers. No shared VRAM page or character atlas is modified here.
MATERIALS = {
    "disco_upholstery": (
        "texupload-P4-08B755C2D054D2BD-C1D3B42A8955A7BA-64x256-96-7-64x94-P1-15.png",
        "texupload-P4-08B755C2D054D2BD-C1D3B42A8955A7BA-64x256-96-8-64x89-P1-15.png",
        "texupload-P4-08B755C2D054D2BD-C1D3B42A8955A7BA-64x256-96-8-64x93-P1-15.png",
        "texupload-P4-08B755C2D054D2BD-D54AAA46ADC26BC6-64x256-96-6-64x39-P1-15.png",
        "texupload-P4-08B755C2D054D2BD-D54AAA46ADC26BC6-64x256-96-6-64x95-P1-15.png",
    ),
    "disco_table": (
        "texupload-P4-08B755C2D054D2BD-D85A9A985BE0E5EB-64x256-40-144-32x56-P1-15.png",
    ),
    "sushi_wood": (
        "texupload-P4-60B6DE31CB9E5A3A-50D7BC803860CF56-64x256-0-168-128x88-P1-15.png",
        "texupload-P4-60B6DE31CB9E5A3A-50D7BC803860CF56-64x256-8-168-120x88-P1-15.png",
    ),
    "industrial_grate": (
        "texupload-P4-4D7CEEE05152FFA5-F0603A96A987672F-64x256-0-0-56x56-P0-15.png",
    ),
    "industrial_wall": (
        "texupload-P4-4D7CEEE05152FFA5-7D08189905CD15EF-64x256-0-193-68x62-P0-15.png",
    ),
    "cage_mesh": (
        "texupload-P4-0210A1878AF51812-12F561D0CED17F3C-64x256-64-191-64x64-P0-13.png",
        "texupload-P4-0210A1878AF51812-48B37F9CA0E2A114-64x256-0-105-120x86-P0-11.png",
        "texupload-P4-0210A1878AF51812-48B37F9CA0E2A114-64x256-32-147-88x44-P0-11.png",
    ),
    "cage_beam": (
        "texupload-P4-0210A1878AF51812-1BBA1FF8CF293094-64x256-8-81-104x24-P1-15.png",
        "texupload-P4-0210A1878AF51812-498892701F4B42CD-64x256-8-83-60x16-P2-15.png",
    ),
    "cage_signal": (
        "texupload-P4-0210A1878AF51812-C4AFDC8BFC17D5A6-64x256-160-1-40x79-P1-15.png",
    ),
    "industrial_concrete": (
        "texupload-P4-87D9017E21C94267-033747C264A8A813-64x256-200-200-56x56-P1-15.png",
        "texupload-P4-87D9017E21C94267-7C683CA8200C0E5A-64x256-200-200-56x56-P1-15.png",
        "texupload-P4-87D9017E21C94267-7F102E9B32A711FF-64x256-200-200-56x56-P1-15.png",
    ),
}


def overlay_svg(kind: str, width: int, height: int) -> str:
    """Small-scale details over the original composition and colours."""
    w, h = width * SCALE, height * SCALE
    marks = []
    if kind == "sushi_wood":
        rng = random.Random(0x51A7)
        for x in range(4, w, 64):
            marks.append(f'<path d="M{x} 0 V{h}" stroke="#241207" '
                         'stroke-width="4" opacity=".30"/>')
            marks.append(f'<path d="M{x+5} 0 V{h}" stroke="#f0c484" '
                         'stroke-width="2" opacity=".22"/>')
            for y in (25, h-25):
                marks.append(f'<circle cx="{x+15}" cy="{y}" r="2" '
                             'fill="#291708" opacity=".34"/>')
        for x in range(4, w, 7):
            sway = rng.randint(-5, 5)
            dark = rng.randrange(3) == 0
            marks.append(
                f'<path d="M{x} 0 Q{x+sway} {h//3} {x-2} {h//2} '
                f'T{x+rng.randint(-3,3)} {h}" fill="none" '
                f'stroke="{"#261207" if dark else "#f1c88f"}" '
                f'stroke-width="{rng.choice((1,1,2))}" opacity="{rng.choice((.10,.16,.21))}"/>'
            )
        for x in range(55, w, 115):
            y = 45 + (x * 37) % max(50, h - 85)
            marks.append(f'<ellipse cx="{x}" cy="{y}" rx="18" ry="9" '
                         'fill="none" stroke="#251306" stroke-width="2" opacity=".16"/>')
    elif kind == "industrial_concrete":
        rng = random.Random(0xC0A7)
        marks.append(f'<rect x="10" y="10" width="{w-20}" height="{h-20}" '
                     'fill="none" stroke="#3b382f" stroke-width="3" opacity=".29"/>')
        marks.append(f'<path d="M14 14 H{w-14} M14 14 V{h-14}" '
                     'fill="none" stroke="#f5f0df" stroke-width="2" opacity=".24"/>')
        for _ in range(260):
            x, y = rng.randrange(18, w-18), rng.randrange(18, h-18)
            radius = rng.choice((1, 1, 2, 2, 3))
            colour = "#413f39" if rng.randrange(3) else "#f5f1e5"
            marks.append(f'<ellipse cx="{x}" cy="{y}" rx="{radius}" ry="{max(1,radius//2)}" '
                         f'fill="{colour}" opacity="{rng.choice((.12,.19,.25))}"/>')
        for _ in range(7):
            x, y = rng.randrange(25, w-45), rng.randrange(25, h-45)
            marks.append(f'<path d="M{x} {y} l{rng.randrange(7,19)} {rng.randrange(-6,7)} '
                         f'l{rng.randrange(4,12)} {rng.randrange(-8,9)}" fill="none" '
                         'stroke="#34312b" stroke-width="1" opacity=".16"/>')
    elif kind == "industrial_grate":
        rng = random.Random(0x61A7E)
        for i in range(-h, w+h, 20):
            marks.append(f'<path d="M{i} 0 L{i+h} {h}" fill="none" '
                         'stroke="#ad7856" stroke-width="1" opacity=".10"/>')
        for _ in range(100):
            x, y = rng.randrange(w), rng.randrange(h)
            marks.append(f'<path d="M{x} {y} l{rng.randrange(2,8)} -1" '
                         'stroke="#c89b75" stroke-width="1" opacity=".12"/>')
    elif kind == "industrial_wall":
        rng = random.Random(0xB7A11)
        for x in range(8, w, 25):
            marks.append(f'<path d="M{x} 0 V{h}" fill="none" '
                         'stroke="#99836e" stroke-width="2" opacity=".18"/>')
        for _ in range(70):
            x, y = rng.randrange(w), rng.randrange(h)
            marks.append(f'<path d="M{x} {y} l{rng.randrange(-4,5)} '
                         f'{rng.randrange(3,15)}" fill="none" stroke="#b68b65" '
                         'stroke-width="1" opacity=".22"/>')
    elif kind == "cage_mesh":
        for x in range(-h, w+h, 17):
            marks.append(f'<path d="M{x} 0 L{x+h} {h} M{x+h} 0 L{x} {h}" '
                         'fill="none" stroke="#ad785a" stroke-width="1" opacity=".13"/>')
        for x in range(8, w, 32):
            for y in range(8, h, 32):
                marks.append(f'<circle cx="{x}" cy="{y}" r="1.5" '
                             'fill="#e3af7e" opacity=".22"/>')
    elif kind == "cage_beam":
        marks.append(f'<path d="M4 7 H{w-4}" stroke="#f0b476" '
                     'stroke-width="3" opacity=".38"/>')
        marks.append(f'<path d="M4 {h-6} H{w-4}" stroke="#170c09" '
                     'stroke-width="4" opacity=".52"/>')
        for x in range(10, w, 35):
            marks.append(f'<path d="M{x} {h//2} l9 1" stroke="#e3a173" '
                         'stroke-width="1" opacity=".22"/>')
    elif kind == "cage_signal":
        for y, rim in ((119, "#ae2119"), (217, "#06759d")):
            marks.append(f'<circle cx="{w//2}" cy="{y}" r="38" fill="none" '
                         f'stroke="{rim}" stroke-width="5" opacity=".62"/>')
            marks.append(f'<ellipse cx="{w//2-11}" cy="{y-13}" rx="13" ry="5" '
                         'fill="#ffffff" opacity=".22"/>')
    elif kind == "disco_upholstery":
        for y in range(3, h, 11):
            for x in range(3 + (y // 11 % 2) * 5, w, 11):
                marks.append(f'<path d="M{x} {y} l2 1" stroke="#f7ffff" '
                             'stroke-width="1" opacity=".13"/>')
        if height > 55:
            seam = round((42 if height < 94 else 44) * SCALE)
            marks.append(f'<rect x="18" y="{seam+6}" width="{w-36}" '
                         f'height="{max(12,h-seam-24)}" rx="38" fill="none" '
                         'stroke="#bce6e9" stroke-width="2" opacity=".24"/>')
            marks.append(f'<path d="M17 {seam} Q{w//2} {seam-13} {w-17} {seam}" '
                         'fill="none" stroke="#d2e9e4" stroke-width="2" opacity=".24"/>')
            marks.append(f'<path d="M18 {seam+4} Q{w//2} {seam-9} {w-18} {seam+4}" '
                         'fill="none" stroke="#061823" stroke-width="2" opacity=".26"/>')
    elif kind == "disco_table":
        marks.append(f'<rect x="9" y="9" width="{w-18}" height="{h-18}" rx="6" '
                     'fill="none" stroke="#8dd8ee" stroke-width="3" opacity=".55"/>')
        marks.append(f'<path d="M14 14 L{w-14} {h-14} M{w-14} 14 L14 {h-14}" '
                     'fill="none" stroke="#a5e3f0" stroke-width="2" opacity=".48"/>')
        marks.append(f'<path d="M17 18 H{w-17} M17 {h-18} H{w-17}" '
                     'fill="none" stroke="#13445c" stroke-width="2" opacity=".7"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(marks)}</svg>')


def build_material(source: Path, target: Path, kind: str) -> tuple[int, int]:
    width, height = image_size(source)
    if kind == "industrial_concrete":
        # These three uploads are also the Kitty-N floor. Keep its later,
        # hand-detailed version when rebuilding the older object bundle.
        floor = ROOT / "assets/remaster/stage_kitty_floor" / source.name
        if not floor.is_file():
            raise FileNotFoundError(
                f"build the Kitty-N floor before stage objects: {floor}")
        shutil.copyfile(floor, target)
        if image_size(target) != (width*6, height*6) or png_header(target)[2] != 6:
            raise ValueError(f"bad Kitty-N floor reuse: {target}")
        return width, height
    with tempfile.TemporaryDirectory(prefix="bag2-stage-object-") as directory:
        tmp = Path(directory)
        base, svg, overlay, combined, alpha = (
            tmp / "base.png", tmp / "overlay.svg", tmp / "overlay.png",
            tmp / "combined.png", tmp / "alpha.png"
        )
        upscale(source, base, SCALE, "RobidouxSharp", width, height)
        svg.write_text(overlay_svg(kind, width, height), encoding="utf-8")
        subprocess.run(["rsvg-convert", "-o", str(overlay), str(svg)], check=True)
        subprocess.run(["magick", str(base), str(overlay), "-compose", "Over",
                        "-composite", str(combined)], check=True)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", "400%", str(alpha)], check=True)
        surface = combined
        if kind == "sushi_wood":
            surface = tmp / "wood-detail.png"
            add_material_detail(combined, WOOD_ART, surface,
                                width*SCALE, height*SCALE, "wood")
        if kind == "industrial_grate":
            edge_alpha, edge_colour, edged = (
                tmp / "edge-alpha.png", tmp / "edge-colour.png", tmp / "edged.png"
            )
            subprocess.run(["magick", str(alpha), "-morphology", "EdgeIn",
                            "Diamond:1", "-evaluate", "Multiply", "0.18",
                            str(edge_alpha)], check=True)
            subprocess.run(["magick", "-size", f"{width*SCALE}x{height*SCALE}",
                            "xc:#ad7856", str(edge_alpha), "-alpha", "off",
                            "-compose", "CopyOpacity", "-composite",
                            str(edge_colour)], check=True)
            subprocess.run(["magick", str(combined), str(edge_colour),
                            "-compose", "Over", "-composite", str(edged)], check=True)
            surface = edged
        subprocess.run(["magick", str(surface), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
    if image_size(target) != (width * SCALE, height * SCALE) or png_header(target)[2] != 6:
        raise ValueError(f"bad output dimensions or channels: {target}")
    return width, height


def build() -> int:
    dumps = PACK / "dumps"
    OUT.mkdir(parents=True, exist_ok=True)
    assets = []
    for kind, filenames in MATERIALS.items():
        for filename in filenames:
            source = dumps / filename
            if not source.is_file():
                raise FileNotFoundError(source)
            width, height = build_material(source, OUT / filename, kind)
            assets.append({"name": f"{kind}_{len(assets)+1:02d}",
                           "asset": f"stage_objects/{filename}",
                           "source_dimensions": [width, height],
                           "texture": filename,
                           "scale": 6 if kind == "industrial_concrete" else SCALE})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} stage object textures at {SCALE}x/6x")
