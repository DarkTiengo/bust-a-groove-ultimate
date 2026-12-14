#!/usr/bin/env python3
"""Redraw Comet's focal neon sign at near-4K while preserving PS1 atlas crops."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_comet_neon_4k"
MANIFEST = ROOT / "assets/remaster/stage_comet_neon_4k_manifest.json"
PREFIX = "texupload-P4-DF399F50D0440C6B-"
RECT = "64x256-116-3-140x221-P0-15.png"
LIT_PALETTE = "A04B2EE7723C98F0"
UNLIT_PALETTE = "BB6674740FE6F03A"
SCALE = 17  # 140 x 221 atlas -> 2380 x 3757; the sign is 3536 px long.
TOWER_SCALE = 32  # The separate 40 x 116 tower sign becomes 1280 x 3712.


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def sign_svg(lit: bool, side: bool = False) -> str:
    # The original atlas has a long SUSHI PLANET panel and a shorter SUSHI
    # panel. Draw the original wording at output resolution, keeping the
    # cyan frames and every PS1 transparency pixel from the source.
    halo = "#ff2b9c" if lit else "#603453"
    tube = "#ff8dca" if lit else "#76526b"
    core = "#ffe2f6" if lit else "#8e7289"
    opacity = "0.48" if lit else "0.13"
    width, height, size = (1836, 425, 310) if side else (3536, 731, 445)
    wording = "SUSHI" if side else "SUSHI PLANET"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
      <rect x="0" y="0" width="{width}" height="{height}" rx="72" fill="#130628"/>
      <rect x="25" y="25" width="{width-50}" height="{height-50}" rx="55" fill="none" stroke="#4a164d" stroke-width="30"/>
      <g font-family="Liberation Sans" font-weight="bold" font-size="{size}"
         transform="{f'translate(-{width//4} 0) scale(1.5 1)' if side else ''}"
         text-anchor="middle" textLength="{width-170}" lengthAdjust="spacingAndGlyphs">
        <text x="{width//2}" y="{round(height*.70)}" fill="none" stroke="{halo}" stroke-width="{round(size*.23)}" opacity="{opacity}">{wording}</text>
        <text x="{width//2}" y="{round(height*.70)}" fill="none" stroke="{halo}" stroke-width="{round(size*.11)}" opacity="0.72">{wording}</text>
        <text x="{width//2}" y="{round(height*.70)}" fill="none" stroke="{tube}" stroke-width="{round(size*.056)}">{wording}</text>
        <text x="{width//2}" y="{round(height*.70)}" fill="none" stroke="{core}" stroke-width="{round(size*.018)}">{wording}</text>
      </g>
    </svg>'''


def tower_svg(lit: bool) -> str:
    halo = "#ff2b9c" if lit else "#603453"
    tube = "#ff8dca" if lit else "#76526b"
    core = "#ffe2f6" if lit else "#8e7289"
    opacity = "0.48" if lit else "0.13"
    lines = []
    for i, letter in enumerate("SUSHI"):
        y = 700 + 615*i
        for color, width, alpha in ((halo, 118, opacity), (halo, 58, "0.72"),
                                    (tube, 29, "1"), (core, 9, "1")):
            lines.append(f'<text x="640" y="{y}" fill="none" stroke="{color}" '
                         f'stroke-width="{width}" opacity="{alpha}">{letter}</text>')
    lettering = "\n".join(lines)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="3712" viewBox="0 0 1280 3712">
      <rect x="256" y="128" width="768" height="3456" rx="80" fill="#130628"/>
      <rect x="280" y="152" width="720" height="3408" rx="62" fill="none" stroke="#4a164d" stroke-width="34"/>
      <g font-family="Liberation Sans" font-weight="bold" font-size="560" text-anchor="middle">
        {lettering}
      </g>
    </svg>'''


def alpha_matches(source: Path, output: Path, tmp: Path, scale: int = SCALE) -> None:
    expected, actual = tmp / "expected.png", tmp / "actual.png"
    run("magick", str(source), "-alpha", "extract", "-filter", "Point",
        "-resize", f"{scale * 100}%", str(expected))
    run("magick", str(output), "-alpha", "extract", str(actual))
    result = subprocess.run(["magick", "compare", "-metric", "AE", str(expected),
                             str(actual), "null:"], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"neon alpha differs: {output}: {result.stderr.strip()}")


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    assets = []
    with tempfile.TemporaryDirectory(prefix="bag2-neon-4k-") as directory:
        tmp = Path(directory)
        for palette, lit in ((LIT_PALETTE, True), (UNLIT_PALETTE, False)):
            name = PREFIX + palette + "-" + RECT
            source = PACK / "dumps" / name
            base, overlay, rotated, color, alpha = (tmp / filename for filename in
                ("base.png", "overlay.png", "rotated.png", "color.png", "alpha.png"))
            upscale(source, base, SCALE, "RobidouxSharp", 140, 221)
            svg = tmp / "sign.svg"
            for side, x, y in ((False, 1530, 34), (True, 867, 34)):
                svg.write_text(sign_svg(lit, side), encoding="utf-8")
                run("rsvg-convert", "-o", str(overlay), str(svg))
                run("magick", str(overlay), "-rotate", "90", str(rotated))
                run("magick", str(base), str(rotated), "-geometry", f"+{x}+{y}",
                    "-compose", "Over", "-composite", str(color))
                base, color = color, base
            color = base
            run("magick", str(source), "-alpha", "extract", "-filter", "Point",
                "-resize", f"{SCALE * 100}%", str(alpha))
            target = OUT / name
            run("magick", str(color), str(alpha), "-alpha", "off", "-compose",
                "CopyOpacity", "-composite", "-strip", "-define", "png:color-type=6",
                f"PNG32:{target}")
            if png_header(target) != (2380, 3757, 6):
                raise ValueError(f"bad neon atlas: {target}")
            alpha_matches(source, target, tmp)
            assets.append({"name": "comet_front_neon_" + ("lit" if lit else "unlit"),
                           "asset": f"stage_comet_neon_4k/{name}", "texture": name,
                           "source_dimensions": [140, 221]})
            if lit:
                child_name = (PREFIX + palette +
                              "-64x256-116-13-132x98-P0-15.png")
                child_source = PACK / "dumps" / child_name
                child = OUT / child_name
                run("magick", str(target), "-crop",
                    f"{132*SCALE}x{98*SCALE}+0+{10*SCALE}", "+repage",
                    "-strip", "-define", "png:color-type=6", f"PNG32:{child}")
                if png_header(child) != (132*SCALE, 98*SCALE, 6):
                    raise ValueError(f"bad neon crop: {child}")
                alpha_matches(child_source, child, tmp)
                assets.append({"name": "comet_front_neon_lit_crop",
                               "asset": f"stage_comet_neon_4k/{child_name}",
                               "texture": child_name, "source_dimensions": [132, 98]})
        for palette, lit in (("2C38B4EB7B5C5EBD", True),
                             (UNLIT_PALETTE, False)):
            name = PREFIX + palette + "-64x256-160-1-40x116-P0-15.png"
            source = PACK / "dumps" / name
            base, overlay, color, alpha = (tmp / filename for filename in
                ("tower_base.png", "tower_overlay.png", "tower_color.png",
                 "tower_alpha.png"))
            upscale(source, base, TOWER_SCALE, "RobidouxSharp", 40, 116)
            svg = tmp / "tower.svg"
            svg.write_text(tower_svg(lit), encoding="utf-8")
            run("rsvg-convert", "-o", str(overlay), str(svg))
            run("magick", str(base), str(overlay), "-geometry", "+0+0",
                "-compose", "Over", "-composite", str(color))
            run("magick", str(source), "-alpha", "extract", "-filter", "Point",
                "-resize", f"{TOWER_SCALE * 100}%", str(alpha))
            target = OUT / name
            run("magick", str(color), str(alpha), "-alpha", "off", "-compose",
                "CopyOpacity", "-composite", "-strip", "-define", "png:color-type=6",
                f"PNG32:{target}")
            if png_header(target) != (1280, 3712, 6):
                raise ValueError(f"bad tower neon: {target}")
            alpha_matches(source, target, tmp, TOWER_SCALE)
            assets.append({"name": "comet_tower_neon_" + ("lit" if lit else "unlit"),
                           "asset": f"stage_comet_neon_4k/{name}", "texture": name,
                           "source_dimensions": [40, 116], "scale": TOWER_SCALE})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Comet neon atlas replacements at {SCALE}x")
