#!/usr/bin/env python3
"""Rebuild the confirmed Jungle Tours grass, deck, forest and stage sign."""

import json
import math
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source/shorty_pages"
GRASS_ART = ROOT / "assets/remaster/source/shorty_grass_generated.png"
FOLIAGE_ART = ROOT / "assets/remaster/source/shorty_foliage_generated.png"
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_shorty_pages"
MANIFEST = ROOT / "assets/remaster/stage_shorty_pages_manifest.json"
SCALE = 4
HIGHLIGHT_SCALE = 6
HIGHLIGHT_KINDS = {"forest", "tree"}
GROUPS = {
    "D62B253F4ECBE1BC": "grass",
    "9505949AC63523F4": "sign",
    "86F23A6552548079": "deck",
    "E004F78F5474F34F": "forest",
    "D23C9B085812DEDD": "grass_edge",
    "7792ACA2D4889137": "tree",
    "BBD7DA30ED22CD81": "fence",
    "E2D171AE22375361": "bush",
    "F8D4754E953C25B3": "shrub",
    "04BB01E2128F2933": "flowers",
    "E647DE4A1F040760": "canopy",
}
RECT = re.compile(r"-64x256-(\d+)-(\d+)-(\d+)x(\d+)-")


def rect(path: Path) -> tuple[int, int, int, int]:
    match = RECT.search(path.name)
    if not match:
        raise ValueError(f"unrecognized texture page coordinates: {path.name}")
    return tuple(map(int, match.groups()))


def rgb(path: Path) -> bytes:
    return subprocess.check_output(["magick", str(path), "-alpha", "off",
                                    "-depth", "8", "RGB:-"])


def write_rgb(color: bytes | bytearray, width: int, height: int, target: Path) -> None:
    with subprocess.Popen(["magick", "-size", f"{width}x{height}", "-depth", "8",
                           "RGB:-", str(target)], stdin=subprocess.PIPE) as process:
        process.communicate(color)
        if process.returncode:
            raise RuntimeError("could not write Shorty stage RGB")


def with_original_alpha(color: Path, source: Path, target: Path,
                        scale: int = SCALE) -> None:
    with tempfile.TemporaryDirectory(prefix="bag2-shorty-alpha-") as directory:
        alpha = Path(directory) / "alpha.png"
        actual = Path(directory) / "actual.png"
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", f"{scale * 100}%", str(alpha)], check=True)
        subprocess.run(["magick", str(color), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
        subprocess.run(["magick", str(target), "-alpha", "extract", str(actual)],
                       check=True)
        compare = subprocess.run(["magick", "compare", "-metric", "AE", str(alpha),
                                  str(actual), "null:"], capture_output=True, text=True)
        if compare.returncode:
            raise ValueError(f"alpha changed: {target.name}: {compare.stderr.strip()}")


def periodic_art(pixels: bytes, width: int, height: int) -> bytearray:
    """Move border content to a continuous inner area with smooth crossfades."""
    def weight(position: int, size: int) -> float:
        t = max(0.0, 1.0-min(position, size-1-position)/(size/3))
        return t*t*(3-2*t)

    horizontal = bytearray(len(pixels))
    for y in range(height):
        for x in range(width):
            i = (y*width+x)*3
            shifted = (y*width+(x+width//2)%width)*3
            blend = weight(x, width)
            for c in range(3):
                horizontal[i+c] = round(pixels[i+c]*(1-blend) +
                                        pixels[shifted+c]*blend)
        a, b = y*width*3, (y*width+width-1)*3
        for c in range(3):
            horizontal[a+c] = horizontal[b+c] = round(
                (horizontal[a+c]+horizontal[b+c])/2)
    output = bytearray(len(pixels))
    for y in range(height):
        blend = weight(y, height)
        for x in range(width):
            i = (y*width+x)*3
            shifted = (((y+height//2)%height)*width+x)*3
            for c in range(3):
                output[i+c] = round(horizontal[i+c]*(1-blend) +
                                    horizontal[shifted+c]*blend)
    for x in range(width):
        a, b = x*3, ((height-1)*width+x)*3
        for c in range(3):
            output[a+c] = output[b+c] = round((output[a+c]+output[b+c])/2)
    return output


def build_grass(source: Path, target: Path) -> None:
    width, height = image_size(source)
    width *= SCALE
    height *= SCALE
    with tempfile.TemporaryDirectory(prefix="bag2-shorty-grass-") as directory:
        tmp = Path(directory)
        base, art, color = (tmp/name for name in ("base.png", "art.png", "color.png"))
        upscale(source, base, SCALE, "RobidouxSharp")
        subprocess.run(["magick", str(GRASS_ART), "-filter", "LanczosSharp",
                        "-resize", f"{width}x{height}!", str(art)], check=True)
        original, painted = rgb(base), periodic_art(rgb(art), width, height)
        if len(original) != width*height*3 or len(painted) != len(original):
            raise ValueError("unexpected grass texture dimensions")
        means = [sum(painted[c::3])/(width*height) for c in range(3)]
        result = bytearray(len(original))
        for i, value in enumerate(original):
            channel = i % 3
            gain = (0.52, 0.58, 0.35)[channel]
            result[i] = min(255, max(0, round(value +
                          (painted[i]-means[channel])*gain)))
        write_rgb(result, width, height, color)
        with_original_alpha(color, source, target)


def build_deck(source: Path, target: Path) -> None:
    width, height = image_size(source)
    width *= SCALE
    height *= SCALE
    with tempfile.TemporaryDirectory(prefix="bag2-shorty-deck-") as directory:
        tmp = Path(directory)
        base, color = tmp/"base.png", tmp/"color.png"
        upscale(source, base, SCALE, "RobidouxSharp")
        original = rgb(base)
        result = bytearray(original)
        marks = [0.0]*(width*height)
        rng = random.Random(0x5A075)
        for _ in range(450):
            y = rng.randrange(height)
            x0 = rng.randrange(width)
            length = rng.randrange(9, 90)
            strength = rng.choice((-7, -5, -3, 3, 5, 7))
            for dx in range(length):
                x = (x0+dx)%width
                marks[y*width+x] += strength*math.sin(math.pi*(dx+1)/(length+1))
        for y in range(height):
            for x in range(width):
                i = (y*width+x)*3
                r, g, b = original[i:i+3]
                if r > 100 and r > g*1.20 and g > b*1.35:
                    detail = round(marks[y*width+x])
                    result[i:i+3] = bytes(min(255,max(0,c+detail))
                                           for c in (r,g,b))
        write_rgb(result, width, height, color)
        with_original_alpha(color, source, target)


def build_simple(source: Path, target: Path, kind: str,
                 scale: int = SCALE) -> None:
    width, height = image_size(source)
    with tempfile.TemporaryDirectory(prefix="bag2-shorty-simple-") as directory:
        tmp = Path(directory)
        base, color = tmp/"base.png", tmp/"color.png"
        upscale(source, base, scale, "RobidouxSharp", width, height)
        if kind in {"forest", "tree"}:
            # Add fine foliage detail to the original colors, leaving its shape,
            # layout and alpha mask untouched. The distant forest gets a smaller
            # repeat so that leaves do not read as foreground foliage.
            w, h = width*scale, height*scale
            tile = 256 if kind == "forest" else w
            art, blurred = tmp/"art.png", tmp/"blurred.png"
            subprocess.run(["magick", str(FOLIAGE_ART), "-resize",
                            f"{tile}x{256 if kind == 'forest' else h}!", str(art)], check=True)
            subprocess.run(["magick", str(art), "-blur",
                            "0x3" if kind == "forest" else "0x6", str(blurred)], check=True)
            original = rgb(base)
            fine = rgb(art)
            low = rgb(blurred)
            tile_h = 256 if kind == "forest" else h
            result = bytearray(original)
            gain = 0.58 if kind == "forest" else 0.85
            for y in range(h):
                for x in range(w):
                    i = (y*w+x)*3
                    r, g, b = original[i:i+3]
                    if g <= 45 or g <= r*1.12 or g <= b*1.08:
                        continue
                    j = ((y % tile_h)*tile+(x % tile))*3
                    detail = (fine[j]-low[j]+2*(fine[j+1]-low[j+1])+
                              fine[j+2]-low[j+2])/4
                    detail = max(-32, min(32, detail))*gain
                    edge = min(1.0, x/12, (w-1-x)/12) if kind == "forest" else 1.0
                    delta = round(detail*edge)
                    result[i:i+3] = bytes(max(0, min(255, value+delta))
                                          for value in (r, g, b))
            write_rgb(result, w, h, color)
        else:
            subprocess.run(["magick", str(base), "-alpha", "off", str(color)],
                           check=True)
        with_original_alpha(color, source, target, scale)


def validate_crop(parent: Path, source: Path, target: Path,
                  scale: int = SCALE) -> None:
    px, py, pw, ph = rect(parent)
    x, y, w, h = rect(source)
    if x < px or y < py or x+w > px+pw or y+h > py+ph:
        raise ValueError(f"crop lies outside parent: {source.name}")
    with tempfile.TemporaryDirectory(prefix="bag2-shorty-crop-") as directory:
        expected = Path(directory)/"expected.png"
        subprocess.run(["magick", str(parent), "-crop",
                        f"{w}x{h}+{x-px}+{y-py}", "+repage", str(expected)], check=True)
        result = subprocess.run(["magick", "compare", "-metric", "AE", str(source),
                                 str(expected), "null:"], capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f"original page is not an exact parent crop: {source.name}")
    subprocess.run(["magick", str(OUT/parent.name), "-crop",
                    f"{w*scale}x{h*scale}+{(x-px)*scale}+{(y-py)*scale}",
                    "+repage", "-strip", "-define", "png:color-type=6",
                    f"PNG32:{target}"], check=True)


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pages = sorted(p for p in SOURCE.glob("*.png") if p.name.split("-")[3] in GROUPS)
    if len(pages) != 32:
        raise ValueError(f"expected 32 Shorty stage pages, found {len(pages)}")
    grouped = {key: [p for p in pages if p.name.split("-")[3] == key]
               for key in GROUPS}
    for source in pages:
        dump = PACK/"dumps"/source.name
        dump.parent.mkdir(parents=True, exist_ok=True)
        if dump.exists() and dump.read_bytes() != source.read_bytes():
            raise ValueError(f"pack dump differs from the captured original: {dump}")
        if not dump.exists():
            shutil.copyfile(source, dump)
    for hash_, kind in GROUPS.items():
        group = grouped[hash_]
        if not group:
            raise ValueError(f"missing Shorty {kind} pages")
        parent = max(group, key=lambda p: image_size(p)[0]*image_size(p)[1])
        target = OUT/parent.name
        scale = HIGHLIGHT_SCALE if kind in HIGHLIGHT_KINDS else SCALE
        if kind == "grass":
            build_grass(parent, target)
        elif kind == "deck":
            build_deck(parent, target)
        else:
            build_simple(parent, target, kind, scale)
        for source in group:
            if source != parent:
                validate_crop(parent, source, OUT/source.name, scale)
    assets = []
    for source in pages:
        width, height = image_size(source)
        target = OUT/source.name
        scale = HIGHLIGHT_SCALE if GROUPS[source.name.split('-')[3]] in HIGHLIGHT_KINDS else SCALE
        if png_header(target) != (width*scale, height*scale, 6):
            raise ValueError(f"invalid Shorty stage replacement: {target.name}")
        assets.append({"name": f"shorty_{GROUPS[source.name.split('-')[3]]}_{source.name.split('-')[2]}",
                       "asset": f"stage_shorty_pages/{source.name}",
                       "source_dimensions": [width, height], "texture": source.name,
                       "scale": scale})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2)+"\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Jungle Tours texture pages at {SCALE}x/{HIGHLIGHT_SCALE}x")
