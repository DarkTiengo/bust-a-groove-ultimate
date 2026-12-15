#!/usr/bin/env python3
"""Remaster Comet's large opening neon and its matching PS1 texture crops."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_comet_guitar_neon"
MANIFEST = ROOT / "assets/remaster/stage_comet_guitar_neon_manifest.json"
PREFIX = "texupload-P4-DF399F50D0440C6B-"
GUITAR_PALETTES = (("87E62821C1A5DD25", True), ("BB6674740FE6F03A", False))
GUITAR_SCALE = 16  # 160 x 254 -> 2560 x 4064.
SUSHINO_SCALE = 12  # Small on screen; 100 x 110 -> 1200 x 1320.


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def require_same_pixels(left: Path, right: Path) -> None:
    check = subprocess.run(["magick", "compare", "-metric", "AE", str(left),
                            str(right), "null:"], capture_output=True, text=True)
    if check.returncode:
        raise ValueError(f"PS1 texture crop differs: {left} vs {right}: "
                         f"{check.stderr.strip()}")


def guitar_text_svg(lit: bool) -> str:
    """Redraw the lettering that cannot gain detail from interpolation alone."""
    yellow = "#fff6a1" if lit else "#a18f58"
    yellow_core = "#ffffdc" if lit else "#b4a46b"
    pink = "#ef8ee9" if lit else "#7b4d80"
    pink_core = "#ffe7ff" if lit else "#947094"
    rows = (("MAGURO", 94, 95.5), ("UNI", 95, 108),
            ("IKURA", 95, 120.5), ("ANAGO", 93, 133),
            ("EBI", 95, 145.5), ("IKA", 101, 158.5))
    menu = []
    for text, x, y in rows:
        menu.append(f'<text x="{x}" y="{y}" fill="{yellow}" '
                    f'stroke="#c9aa4b" stroke-width="0.52" '
                    f'paint-order="stroke">{text}</text>')
        menu.append(f'<text x="{x}" y="{y}" fill="{yellow_core}" '
                    f'opacity="0.56">{text}</text>')
    title = []
    for text, x, y, size in (("SUSHI", 76, 190.5, 19.5),
                             ("PLANET", 81, 216.5, 19.0)):
        title.append(f'<g font-family="Liberation Serif" font-size="{size}" '
                     'font-weight="bold" text-anchor="middle" '
                     'stroke-linejoin="round">'
                     f'<text x="{x}" y="{y}" fill="none" stroke="#b64baf" '
                     f'stroke-width="3.0" opacity="0.55">{text}</text>'
                     f'<text x="{x}" y="{y}" fill="#310b39" stroke="{pink}" '
                     f'stroke-width="1.2" paint-order="stroke">{text}</text>'
                     f'<text x="{x}" y="{y}" fill="none" stroke="{pink_core}" '
                     f'stroke-width="0.27">{text}</text></g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="4064" '
            'viewBox="0 0 160 254">'
            '<g font-family="Liberation Sans" font-weight="bold" font-size="11.4" '
            'letter-spacing="-0.38" text-anchor="middle" stroke-linejoin="round">'
            + ''.join(menu) + '</g>' + ''.join(title) + '</svg>')


def text_erase_mask(source: Path, target: Path, tmp: Path) -> None:
    """Erase the original glyph pixels while preserving both neon contours."""
    rgba = subprocess.check_output(["magick", str(source), "-depth", "8", "RGBA:-"])
    if len(rgba) != 160 * 254 * 4:
        raise ValueError(f"unexpected guitar source: {source}")
    width, height = 160, 254
    yellow = bytearray(width * height)
    title = bytearray(width * height)
    rows = ((66, 82, 123, 95), (67, 95, 99, 108),
            (66, 108, 111, 121), (65, 120, 119, 134),
            (79, 133, 108, 147), (88, 146, 120, 162))
    for x0, y0, x1, y1 in rows:
        for y in range(y0, y1):
            for x in range(x0, x1):
                i = y * width + x
                r, g, b, a = rgba[4*i:4*i+4]
                if a and r >= 240 and g >= 200 and b < 200:
                    yellow[i] = 1
    for x0, y0, x1, y1 in ((38, 172, 110, 191),
                           (38, 194, 129, 213)):
        for y in range(y0, y1):
            for x in range(x0, x1):
                i = y * width + x
                if rgba[4*i+3]:
                    title[i] = 1
    expanded = bytearray(width * height)
    for layer, radius in ((yellow, 1), (title, 2)):
        for i, enabled in enumerate(layer):
            if enabled:
                x, y = i % width, i // width
                for ny in range(max(0, y-radius), min(height, y+radius+1)):
                    for nx in range(max(0, x-radius), min(width, x+radius+1)):
                        expanded[ny*width+nx] = 255
    raw = tmp / "text_mask.pgm"
    raw.write_bytes(f"P5\n{width} {height}\n255\n".encode() + expanded)
    run("magick", str(raw), "-filter", "Point", "-resize", "1600%",
        "-alpha", "copy", str(target))


def asset(name: str, label: str, size: tuple[int, int], scale: int) -> dict:
    result = OUT / name
    if png_header(result) != (size[0] * scale, size[1] * scale, 6):
        raise ValueError(f"invalid neon replacement: {result}")
    return {"name": label, "asset": f"stage_comet_guitar_neon/{name}",
            "texture": name, "source_dimensions": list(size), "scale": scale}


def sushino_svg() -> str:
    """Recreate the red sushi-roll sign at its original layout and palette."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{100*SUSHINO_SCALE}" height="{110*SUSHINO_SCALE}"
      viewBox="0 0 100 110">
      <rect x="4" y="1" width="92" height="108" rx="6" fill="#efafb6"/>
      <rect x="10" y="8" width="80" height="91" rx="9" fill="#280306"
            stroke="#d7868a" stroke-width="3"/>
      <path d="M18 40 C28 52 40 53 48 48 C59 59 75 53 84 37
               L83 47 C74 64 56 69 42 59 C27 57 17 50 18 40Z"
            fill="#f8e9e7" stroke="#765d62" stroke-width="1.5"/>
      <g transform="rotate(-29 49 30)" stroke-linejoin="round">
        <rect x="22" y="13" width="42" height="19" rx="9" fill="#6d0009"
              stroke="#c42132" stroke-width="6"/>
        <rect x="22" y="13" width="42" height="19" rx="9" fill="none"
              stroke="#ff8491" stroke-width="2.4"/>
        <rect x="40" y="30" width="43" height="19" rx="9" fill="#6d0009"
              stroke="#c42132" stroke-width="6"/>
        <rect x="40" y="30" width="43" height="19" rx="9" fill="none"
              stroke="#ff8491" stroke-width="2.4"/>
      </g>
      <g font-family="Liberation Sans" font-size="23" font-weight="bold"
         text-anchor="middle" letter-spacing="-1.0" stroke-linejoin="round">
        <text x="50" y="86" fill="none" stroke="#a2081c"
              stroke-width="6" opacity="0.7">SUSHI</text>
        <text x="50" y="86" fill="#bd1228" stroke="#ff6376"
              stroke-width="2.0" paint-order="stroke">SUSHI</text>
        <text x="50" y="86" fill="none" stroke="#ffd6dc"
              stroke-width="0.35">SUSHI</text>
      </g>
    </svg>'''


def build_guitar(palette: str, lit: bool, tmp: Path) -> list[dict]:
    full_name = PREFIX + palette + "-64x256-0-0-160x254-P0-15.png"
    crop_name = PREFIX + palette + "-64x256-0-0-160x191-P0-15.png"
    source = PACK / "dumps" / full_name
    raw_top = tmp / "raw_top.png"
    raw_page = tmp / "raw_page.png"
    run("magick", str(source), "-crop", "160x191+0+0", "+repage", str(raw_top))
    require_same_pixels(raw_top, PACK / "dumps" / crop_name)
    run("magick", str(source), "-crop", "160x187+0+67", "+repage", str(raw_page))
    page_name = ("texpage-P4-82BA381A4B01BB45-" + palette +
                 "-64x256-0-67-160x187-P0-15.png")
    require_same_pixels(raw_page,
                        ROOT / "assets/remaster/source/sushi_pages" / page_name)
    base, mask, text, erased = (tmp / p for p in
                                ("base.png", "mask.png", "text.png", "erased.png"))
    upscale(source, base, GUITAR_SCALE, "RobidouxSharp", 160, 254,
            alpha_filter="RobidouxSharp")
    full = OUT / full_name
    if lit:
        svg = tmp / "guitar.svg"
        text_erase_mask(source, mask, tmp)
        run("magick", str(base), str(mask), "-compose", "DstOut", "-composite",
            str(erased))
        svg.write_text(guitar_text_svg(lit), encoding="utf-8")
        run("rsvg-convert", "-o", str(text), str(svg))
        run("magick", str(erased), str(text), "-compose", "Over", "-composite",
            "-strip", "-define", "png:color-type=6", f"PNG32:{full}")
    else:
        run("magick", str(base), "-strip", "-define", "png:color-type=6",
            f"PNG32:{full}")
    crop = OUT / crop_name
    run("magick", str(full), "-crop", f"{160*GUITAR_SCALE}x{191*GUITAR_SCALE}+0+0",
        "+repage", "-strip", "-define", "png:color-type=6", f"PNG32:{crop}")
    state = "lit" if lit else "unlit"
    return [asset(full_name, f"comet_guitar_{state}_full", (160, 254), GUITAR_SCALE),
            asset(crop_name, f"comet_guitar_{state}_top", (160, 191), GUITAR_SCALE)]


def build_sushino(palette: str, lit: bool, tmp: Path) -> dict:
    name = ("texupload-P4-5007C63394CEDBB6-" + palette +
            "-64x256-156-146-100x110-P0-15.png")
    source = PACK / "dumps" / name
    page_name = ("texpage-P4-F3127DDF0DEDFB15-" + palette +
                 "-64x256-156-146-100x110-P0-15.png")
    require_same_pixels(source,
                        ROOT / "assets/remaster/source/sushi_pages" / page_name)
    target = OUT / name
    draft = tmp / "sushino.png"
    upscale(source, draft, SUSHINO_SCALE, "RobidouxSharp", 100, 110,
            alpha_filter="RobidouxSharp")
    if lit:
        svg = tmp / "sushino.svg"
        rendered, alpha = tmp / "sushino_rendered.png", tmp / "sushino_alpha.png"
        svg.write_text(sushino_svg(), encoding="utf-8")
        run("rsvg-convert", "-o", str(rendered), str(svg))
        run("magick", str(draft), "-alpha", "extract", str(alpha))
        run("magick", str(rendered), str(alpha), "-alpha", "off", "-compose",
            "CopyOpacity", "-composite", "-strip", "-define", "png:color-type=6",
            f"PNG32:{target}")
    else:
        run("magick", str(draft), "-strip", "-define", "png:color-type=6",
            f"PNG32:{target}")
    return asset(name, f"comet_sushino_{'lit' if lit else 'unlit'}",
                 (100, 110), SUSHINO_SCALE)


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    entries = []
    with tempfile.TemporaryDirectory(prefix="bag2-comet-guitar-") as directory:
        tmp = Path(directory)
        for palette, lit in GUITAR_PALETTES:
            entries.extend(build_guitar(palette, lit, tmp))
        for palette, lit in (("30C5485254E2FC89", True),
                             ("BB6674740FE6F03A", False)):
            entries.append(build_sushino(palette, lit, tmp))
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159",
                                    "assets": entries}, indent=2) + "\n",
                        encoding="utf-8")
    return len(entries)


if __name__ == "__main__":
    print(f"built={build()} Comet neon upload replacements")
