#!/usr/bin/env python3
"""Build Heat's static metal, wall and floor pages at 4x or 6x."""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from build_stage_shorty_pages import with_original_alpha
from install_remaster_portraits import png_header
from stage_material_detail import add_material_detail
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source/heat_pages"
OUT = ROOT / "assets/remaster/stage_heat_pages"
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
MANIFEST = ROOT / "assets/remaster/stage_heat_pages_manifest.json"
RUST_ART = ROOT / "assets/remaster/source/heat_rust_generated.png"
SCALE = 4
HIGHLIGHT_SCALE = 6
FOCAL_WALL_SCALE = 15  # The tall back-wall panel reaches 3735 px.
FOCAL_WALL_GROUP = "D093735324A304FC"
GROUPS = {
    "D093735324A304FC": "wall",
    "6574EAEC47FE2DC2": "wall",
    "912D365A7D8ABE9B": "wall",
    "1A6DADD18C36FAD4": "brace",
    "71ED31BE785FFCB2": "wall",
    "BA88660ADB5E7B03": "wall",
    "66997A830D645F1C": "floor",
    "3BA6A2C5D003D805": "metal_panel",
    "48B37F9CA0E2A114": "grate",
    "86A77C7ADB404454": "floor",
    "FC1D077CEBF951E0": "metal_panel",
    "14C1374A4647CFEB": "floor",
    "40C219B54F90D961": "rail",
    "4E9D80E2AC3F9B69": "wall_edge",
    "898526A479B3DDF9": "grate",
    "996A3AB100E63BDF": "wall",
    "B3648ED21F253B2B": "metal_panel",
    "F93B06FD628CC27C": "warning_post",
}
RECT = re.compile(r"-64x256-(\d+)-(\d+)-(\d+)x(\d+)-")


def rect(path: Path) -> tuple[int, int, int, int]:
    match = RECT.search(path.name)
    if not match:
        raise ValueError(f"unrecognized texture page coordinates: {path.name}")
    return tuple(map(int, match.groups()))


def exact_crop(parent: Path, source: Path) -> bool:
    px, py, pw, ph = rect(parent)
    x, y, w, h = rect(source)
    if x < px or y < py or x+w > px+pw or y+h > py+ph:
        return False
    with tempfile.TemporaryDirectory(prefix="bag2-heat-crop-") as directory:
        expected = Path(directory) / "expected.png"
        subprocess.run(["magick", str(parent), "-crop",
                        f"{w}x{h}+{x-px}+{y-py}", "+repage", str(expected)], check=True)
        result = subprocess.run(["magick", "compare", "-metric", "AE",
                                 str(source), str(expected), "null:"],
                                capture_output=True, text=True)
        return result.returncode == 0


def build_one(source: Path, target: Path, kind: str, scale: int) -> None:
    with tempfile.TemporaryDirectory(prefix="bag2-heat-page-") as directory:
        color = Path(directory) / "color.png"
        upscale(source, color, scale, "RobidouxSharp")
        surface = color
        if kind in {"wall", "brace"}:
            surface = Path(directory) / "surface.png"
            width, height = image_size(source)
            add_material_detail(color, RUST_ART, surface, width*scale,
                                height*scale, "rust")
        with_original_alpha(surface, source, target, scale)


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pages = sorted(p for p in SOURCE.glob("*.png") if p.name.split("-")[3] in GROUPS)
    if len(pages) != 48:
        raise ValueError(f"expected 48 Heat stage pages, found {len(pages)}")
    grouped = {key: [p for p in pages if p.name.split("-")[3] == key]
               for key in GROUPS}
    for source in pages:
        dump = PACK / "dumps" / source.name
        dump.parent.mkdir(parents=True, exist_ok=True)
        if dump.exists() and dump.read_bytes() != source.read_bytes():
            raise ValueError(f"pack dump differs from captured source: {dump}")
        if not dump.exists():
            shutil.copyfile(source, dump)
    for key, group in grouped.items():
        if not group:
            raise ValueError(f"missing Heat stage group: {key}")
        parent = max(group, key=lambda p: image_size(p)[0]*image_size(p)[1])
        scale = (FOCAL_WALL_SCALE if key == FOCAL_WALL_GROUP else
                 HIGHLIGHT_SCALE if GROUPS[key] in {"wall", "brace"} else SCALE)
        build_one(parent, OUT/parent.name, GROUPS[key], scale)
        px, py, _, _ = rect(parent)
        for source in group:
            if source == parent:
                continue
            target = OUT/source.name
            if exact_crop(parent, source):
                x, y, w, h = rect(source)
                subprocess.run(["magick", str(OUT/parent.name), "-crop",
                                f"{w*scale}x{h*scale}+{(x-px)*scale}+{(y-py)*scale}",
                                "+repage", "-strip", "-define", "png:color-type=6",
                                f"PNG32:{target}"], check=True)
            else:
                build_one(source, target, GROUPS[key], scale)
    assets = []
    for source in pages:
        width, height = image_size(source)
        key = source.name.split('-')[3]
        scale = (FOCAL_WALL_SCALE if key == FOCAL_WALL_GROUP else
                 HIGHLIGHT_SCALE if GROUPS[key] in {"wall", "brace"} else SCALE)
        if png_header(OUT/source.name) != (width*scale, height*scale, 6):
            raise ValueError(f"invalid Heat stage replacement: {source.name}")
        assets.append({"name": f"heat_stage_{GROUPS[source.name.split('-')[3]]}_{source.name.split('-')[2]}",
                       "asset": f"stage_heat_pages/{source.name}",
                       "source_dimensions": [width, height], "texture": source.name,
                       "scale": scale})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2)+"\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Heat stage texture pages with a 4K focal wall")
