#!/usr/bin/env python3
"""Build Kitty-N set pieces, including the 8x floor emblem atlas."""

import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from install_remaster_portraits import png_header
from upscale_texture_pack import upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_kitty_environment"
MANIFEST = ROOT / "assets/remaster/stage_kitty_environment_manifest.json"
SCALE = 4
EMBLEM_SCALE = 8
EMBLEM_PALETTE = "4E49D3A4F00E9913"
PAGE_HASHES = (
    "05A475D76F86F53E",  # wooden studio panel
    "0BF3CD5CF88E22FD",  # equipment atlas, right crop
    "1D95E093E7545FFD",  # truss/wall strip
    "33FECFE5FDEBAB06",  # tower frame
    "3EAC8E12414AE085",  # equipment atlas, full crop
    "4221DD8E801B638E",  # dark studio curtain, right crop
    "46A4DDFA849A69EF",  # dark studio curtain
    "4EB20B7C5536EADF",  # structural inset
    "79FE31877F748096",  # truss/wall strip
    "7CD4094F15477F5F",  # truss/wall strip crop
    "826981A4B23425C2",  # beige studio panel
    "9FA76402A90FADFC",  # equipment box
    "BE0D271C4DE7C78A",  # equipment panel
    "BF4CF5B0F37F05A6",  # studio lamp inset
    "C266CCF495A32E0D",  # camera/studio panel
    "DD0898BA5DB17359",  # TV face and studio print
    "E8BD4D83853FA8CD",  # TV color bars
    "F6B273823FC062EB",  # studio lamp panel
    "F977B2875656D7AC",  # stage emblem
)
NAME = re.compile(r"^(texpage|texupload)-P4-([0-9A-F]{16})-([0-9A-F]{16})-"
                  r"64x256-(\d+)-(\d+)-(\d+)x(\d+)-P(\d+)-(\d+)\.png$")


def fields(path: Path) -> tuple[str, int, int, int, int]:
    match = NAME.fullmatch(path.name)
    if not match:
        raise ValueError(f"unexpected texture name: {path.name}")
    palette = match.group(3)
    x, y, w, h = map(int, match.group(4, 5, 6, 7))
    if png_header(path)[:2] != (w, h):
        raise ValueError(f"texture dimensions disagree with name: {path}")
    return palette, x, y, w, h


def same_region(parent: Path, child: Path) -> bool:
    _, px, py, pw, ph = fields(parent)
    _, x, y, w, h = fields(child)
    if not (px <= x and py <= y and x+w <= px+pw and y+h <= py+ph):
        return False
    with tempfile.TemporaryDirectory(prefix="bag2-kitty-compare-") as directory:
        crop = Path(directory) / "crop.png"
        subprocess.run(["magick", str(parent), "-crop",
                        f"{w}x{h}+{x-px}+{y-py}", "+repage", str(crop)], check=True)
        result = subprocess.run(["magick", "compare", "-metric", "AE", str(crop),
                                 str(child), "null:"], capture_output=True, text=True)
        return result.returncode == 0


def scale_for(path: Path) -> int:
    return EMBLEM_SCALE if EMBLEM_PALETTE in path.name else SCALE


def emblem_detail(source: Path, base: Path, target: Path, width: int, height: int,
                  temporary: Path) -> None:
    """Add polished panel detail to the beige part of the large floor emblem."""
    svg = temporary / "panel.svg"
    detail = temporary / "panel.png"
    mask = temporary / "beige_mask.png"
    detail_alpha = temporary / "panel_alpha.png"
    combined_alpha = temporary / "combined_alpha.png"
    overlay = temporary / "panel_masked.png"
    grain = temporary / "grain.png"
    grain_mix = temporary / "grain_mix.png"
    grain_layer = temporary / "grain_layer.png"
    grainy_base = temporary / "grainy_base.png"
    tile = 64 * EMBLEM_SCALE
    root = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg",
                              "width": str(width), "height": str(height),
                              "viewBox": f"0 0 {width} {height}"})
    defs = ET.SubElement(root, "defs")
    pattern = ET.SubElement(defs, "pattern", {"id": "panel", "width": str(tile),
                                              "height": str(tile),
                                              "patternUnits": "userSpaceOnUse"})
    ET.SubElement(pattern, "path", {
        "d": f"M 0 1 H {tile} M 1 0 V {tile}", "fill": "none",
        "stroke": "#554b43", "stroke-width": "2", "stroke-opacity": ".16"})
    ET.SubElement(pattern, "path", {
        "d": f"M 0 5 H {tile} M 5 0 V {tile}", "fill": "none",
        "stroke": "#ffffff", "stroke-width": "2", "stroke-opacity": ".20"})
    ET.SubElement(pattern, "path", {
        "d": f"M 35 180 l 74 -2 M 225 350 l 41 0 M 390 72 l 58 1",
        "fill": "none", "stroke": "#ffffff", "stroke-width": "3",
        "stroke-linecap": "round", "stroke-opacity": ".14"})
    ET.SubElement(root, "rect", {"width": str(width), "height": str(height),
                                 "fill": "url(#panel)"})
    ET.ElementTree(root).write(svg, encoding="utf-8", xml_declaration=True)
    subprocess.run(["rsvg-convert", "-o", str(detail), str(svg)], check=True)
    # The red and blue logo must stay untouched. The mask is softened only
    # around its existing anti-aliased edge to avoid a new hard silhouette.
    subprocess.run(["magick", str(source), "-alpha", "off", "-fx",
                    "(r > g + 0.16 || b > r + 0.10) ? 0 : 1", "-filter", "Cubic",
                    "-resize", f"{EMBLEM_SCALE * 100}%", "-blur", "0x1",
                    str(mask)], check=True)
    # The former 4x atlas was flat beige. A fixed seed makes the fine surface
    # grain reproducible while its small contrast survives 720p downsampling.
    subprocess.run(["magick", "-seed", "731", "-size",
                    f"{width // EMBLEM_SCALE}x{height // EMBLEM_SCALE}",
                    "xc:gray", "+noise", "Gaussian", "-blur", "0x0.5",
                    "-filter", "LanczosSharp", "-resize", f"{width}x{height}!",
                    "-evaluate", "multiply", "0.4", "-evaluate", "add", "80%",
                    str(grain)], check=True)
    subprocess.run(["magick", str(base), str(grain), "-compose", "Multiply",
                    "-composite", str(grain_mix)], check=True)
    subprocess.run(["magick", str(grain_mix), str(mask), "-compose", "CopyOpacity",
                    "-composite", str(grain_layer)], check=True)
    subprocess.run(["magick", str(base), str(grain_layer), "-compose", "Over",
                    "-composite", str(grainy_base)], check=True)
    subprocess.run(["magick", str(detail), "-alpha", "extract",
                    str(detail_alpha)], check=True)
    subprocess.run(["magick", str(detail_alpha), str(mask), "-compose",
                    "Multiply", "-composite", str(combined_alpha)], check=True)
    subprocess.run(["magick", str(detail), str(combined_alpha), "-compose",
                    "CopyOpacity", "-composite", str(overlay)], check=True)
    subprocess.run(["magick", str(grainy_base), str(overlay), "-compose", "Over",
                    "-composite", "-strip", "-define", "png:color-type=6",
                    f"PNG32:{target}"], check=True)


def upscale_parent(source: Path, target: Path) -> None:
    _, _, _, w, h = fields(source)
    scale = scale_for(source)
    with tempfile.TemporaryDirectory(prefix="bag2-kitty-environment-") as directory:
        tmp = Path(directory)
        base, alpha = tmp / "base.png", tmp / "alpha.png"
        upscale(source, base, scale, "LanczosSharp" if scale == EMBLEM_SCALE else "RobidouxSharp", w, h)
        if scale == EMBLEM_SCALE:
            sharpened = tmp / "sharpened.png"
            subprocess.run(["magick", str(base), "-unsharp", "0x0.75+1.4+0.01",
                            str(sharpened)], check=True)
            emblem_detail(source, sharpened, target, w*scale, h*scale, tmp)
            base = target
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", f"{scale * 100}%", str(alpha)], check=True)
        subprocess.run(["magick", str(base), str(alpha), "-alpha", "off", "-compose",
                        "CopyOpacity", "-composite", "-strip", "-define", "png:color-type=6",
                        f"PNG32:{target}"], check=True)
    if png_header(target) != (w*scale, h*scale, 6):
        raise ValueError(f"bad studio atlas: {target}")


def crop_parent(source: Path, parent: Path, child: Path, target: Path) -> None:
    _, px, py, pw, ph = fields(parent)
    _, x, y, w, h = fields(child)
    scale = scale_for(parent)
    if (x, y, w, h) == (px, py, pw, ph):
        shutil.copyfile(source, target)
    else:
        subprocess.run(["magick", str(source), "-crop",
                        f"{w*scale}x{h*scale}+{(x-px)*scale}+{(y-py)*scale}",
                        "+repage", "-strip", "-define", "png:color-type=6",
                        f"PNG32:{target}"], check=True)
    if png_header(target) != (w*scale, h*scale, 6):
        raise ValueError(f"bad studio crop: {target}")


def build() -> int:
    dump_dir = PACK / "dumps"
    OUT.mkdir(parents=True, exist_ok=True)
    uploads = list(dump_dir.glob("texupload-P4-*.png"))
    pages = []
    for hash_value in PAGE_HASHES:
        matches = list(dump_dir.glob(f"texpage-P4-{hash_value}-*.png"))
        if len(matches) != 1:
            raise ValueError(f"expected one original studio page for {hash_value}")
        pages.append(matches[0])
    parent_for = {}
    for page in pages:
        palette = fields(page)[0]
        candidates = [upload for upload in uploads if
                      NAME.fullmatch(upload.name) and fields(upload)[0] == palette and
                      same_region(upload, page)]
        if not candidates:
            raise ValueError(f"no matching source atlas for {page.name}")
        parent_for[page] = max(candidates, key=lambda p: fields(p)[3]*fields(p)[4])
    parents = set(parent_for.values())
    for parent in parents:
        upscale_parent(parent, OUT / parent.name)
    by_parent = dict(parent_for)
    # Include all captured upload crops from each atlas, so switching between
    # page and upload cannot restore an older version at an adjacent boundary.
    for upload in uploads:
        if upload in parents or not NAME.fullmatch(upload.name):
            continue
        palette = fields(upload)[0]
        candidates = [parent for parent in parents if fields(parent)[0] == palette and
                      same_region(parent, upload)]
        if candidates:
            by_parent[upload] = max(candidates, key=lambda p: fields(p)[3]*fields(p)[4])
    for child, parent in by_parent.items():
        if child == parent:
            continue
        crop_parent(OUT / parent.name, parent, child, OUT / child.name)
    all_textures = sorted(set(by_parent) | parents, key=lambda p: p.name)
    assets = []
    for ordinal, original in enumerate(all_textures):
        _, _, _, w, h = fields(original)
        scale = scale_for(original)
        with tempfile.TemporaryDirectory(prefix="bag2-kitty-alpha-") as directory:
            expected, actual = Path(directory) / "expected.png", Path(directory) / "actual.png"
            subprocess.run(["magick", str(original), "-alpha", "extract", "-filter",
                            "Point", "-resize", f"{scale * 100}%", str(expected)], check=True)
            subprocess.run(["magick", str(OUT / original.name), "-alpha", "extract",
                            str(actual)], check=True)
            comparison = subprocess.run(["magick", "compare", "-metric", "AE",
                                         str(expected), str(actual), "null:"],
                                        capture_output=True, text=True)
            if comparison.returncode:
                raise ValueError(f"studio alpha mismatch: {original.name}")
        assets.append({"name": f"kitty_environment_{ordinal:02d}",
                       "asset": f"stage_kitty_environment/{original.name}",
                       "source_dimensions": [w, h], "texture": original.name,
                       "scale": scale})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} studio environment textures at {SCALE}x (emblem {EMBLEM_SCALE}x)")
