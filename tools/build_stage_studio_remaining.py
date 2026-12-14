#!/usr/bin/env python3
"""Complete the captured Kitty-N studio uploads at 4x, preserving PS1 cutouts."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_studio_remaining"
MANIFEST = ROOT / "assets/remaster/stage_studio_remaining_manifest.json"
PREFIX = "texupload-P4-237C4DEE0AE70127-"
SCALE = 4

# The short captures are top-left crops of the same atlas. Build the largest
# once and crop it so alternation between uploads cannot expose a seam.
ITEMS = (
    ("pole_24x93", "19D241FD9E6033FC-64x256-224-161-24x93-P2-11", "pole_32x94"),
    ("pole_24x94", "19D241FD9E6033FC-64x256-224-161-24x94-P2-11", "pole_32x94"),
    ("pole_32x94", "19D241FD9E6033FC-64x256-224-161-32x94-P2-11", None),
    ("countdown_3", "30F4903824BCE161-64x256-64-96-16x16-P2-15", None),
    ("countdown_32", "3DD50912656E3EC2-64x256-12-153-28x22-P2-13", None),
    ("studio_red_atlas", "B95CCEDF3C36BB42-64x256-64-96-160x152-P0-15", None),
    ("studio_red_crop", "B95CCEDF3C36BB42-64x256-64-96-32x16-P0-15", "studio_red_atlas"),
    ("studio_door", "BEB93B8F44A77BA7-64x256-0-176-48x80-P1-15", None),
    ("studio_mono_atlas", "C834CB1F6A16354C-64x256-0-17-256x143-P0-15", None),
    ("studio_monitor_trim", "CE337280808DA1F6-64x256-56-112-56x47-P2-14", None),
    ("studio_monitor_side", "CF3C265ABD027193-64x256-0-153-40x22-P1-13", None),
)


def overlay_svg(kind: str, w: int, h: int) -> str:
    w *= SCALE
    h *= SCALE
    marks = []
    if kind == "pole_32x94":
        # A faint brushed-steel grain; the native vertical highlight remains.
        for y in range(12, h - 8, 17):
            marks.append(f'<path d="M5 {y} H{w-5}" stroke="#e4e5e5" '
                         'stroke-width=".8" opacity=".11"/>')
        for y in range(23, h - 8, 68):
            marks.append(f'<circle cx="{w-11}" cy="{y}" r="2.2" '
                         'fill="#151718" opacity=".40"/>')
            marks.append(f'<circle cx="{w-11}" cy="{y}" r=".7" '
                         'fill="#babfc0" opacity=".50"/>')
    elif kind == "studio_door":
        for x in range(13, w - 10, 19):
            bend = (x * 11) % 13 - 6
            marks.append(f'<path d="M{x} 9 Q{x+bend} {h//2} {x} {h-9}" '
                         'stroke="#292321" stroke-width="1" opacity=".15" fill="none"/>')
        marks.append(f'<rect x="5" y="5" width="{w-10}" height="{h-10}" '
                     'stroke="#f0e4d5" stroke-width="2" opacity=".25" fill="none"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{"".join(marks)}</svg>')


def build_one(kind: str, source: Path, target: Path) -> None:
    w, h = image_size(source)
    with tempfile.TemporaryDirectory(prefix="bag2-studio-extra-") as directory:
        tmp = Path(directory)
        base, alpha = tmp / "base.png", tmp / "alpha.png"
        upscale(source, base, SCALE, "RobidouxSharp", w, h)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", "400%", str(alpha)], check=True)
        if kind in ("pole_32x94", "studio_door"):
            vector, overlay, color = tmp / "detail.svg", tmp / "detail.png", tmp / "color.png"
            vector.write_text(overlay_svg(kind, w, h))
            subprocess.run(["rsvg-convert", "-o", str(overlay), str(vector)], check=True)
            subprocess.run(["magick", str(base), str(overlay), "-compose", "Over",
                            "-composite", str(color)], check=True)
        else:
            color = base
        subprocess.run(["magick", str(color), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)


def assert_same_pixels(a: Path, b: Path, description: str) -> None:
    result = subprocess.run(["magick", "compare", "-metric", "AE", str(a), str(b), "null:"],
                            capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{description}: {result.stderr.strip()}")


def build(pack: Path = PACK, out: Path = OUT, manifest_path: Path = MANIFEST) -> int:
    out.mkdir(parents=True, exist_ok=True)
    by_kind = {kind: PREFIX + suffix + ".png" for kind, suffix, _ in ITEMS}
    for kind, _, parent in ITEMS:
        if parent is None:
            source = pack / "dumps" / by_kind[kind]
            if not source.is_file():
                raise FileNotFoundError(source)
            build_one(kind, source, out / by_kind[kind])
    assets = []
    for kind, _, parent in ITEMS:
        name = by_kind[kind]
        source = pack / "dumps" / name
        w, h = image_size(source)
        target = out / name
        if parent is not None:
            pw, ph = image_size(pack / "dumps" / by_kind[parent])
            if w > pw or h > ph:
                raise ValueError(f"invalid shared crop: {kind}")
            with tempfile.TemporaryDirectory(prefix="bag2-studio-crop-") as directory:
                native_crop = Path(directory) / "crop.png"
                subprocess.run(["magick", str(pack / "dumps" / by_kind[parent]),
                                "-crop", f"{w}x{h}+0+0", "+repage", str(native_crop)],
                               check=True)
                assert_same_pixels(native_crop, source, f"native atlas crop {kind}")
            subprocess.run(["magick", str(out / by_kind[parent]), "-crop",
                            f"{w*SCALE}x{h*SCALE}+0+0", "+repage", "-strip",
                            "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
        if png_header(target) != (w*SCALE, h*SCALE, 6):
            raise ValueError(f"invalid 4x RGBA material: {target}")
        with tempfile.TemporaryDirectory(prefix="bag2-studio-alpha-") as directory:
            native_alpha, remaster_alpha = Path(directory) / "native.png", Path(directory) / "hd.png"
            subprocess.run(["magick", str(source), "-alpha", "extract", "-filter", "Point",
                            "-resize", "400%", str(native_alpha)], check=True)
            subprocess.run(["magick", str(target), "-alpha", "extract", str(remaster_alpha)],
                           check=True)
            assert_same_pixels(native_alpha, remaster_alpha, f"alpha mask {kind}")
        assets.append({"name": kind, "asset": f"stage_studio_remaining/{name}",
                       "source_dimensions": [w, h], "texture": name})
    manifest_path.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                         "assets": assets}, indent=2) + "\n")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} remaining studio textures at {SCALE}x")
