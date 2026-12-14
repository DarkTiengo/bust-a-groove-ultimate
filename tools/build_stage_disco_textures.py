#!/usr/bin/env python3
"""Build the first stage-material batch from the captured disco-stage textures.

The club is already 3D: floor, furniture and distant wall are separate planes.
Keeping their native geometry gives camera-driven parallax without a costly
screen-space effect. This script upgrades their surface art only.
"""

import json
from pathlib import Path
import subprocess
import tempfile

from upscale_texture_pack import image_size, upscale
from install_remaster_portraits import png_header


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_disco"
MANIFEST = ROOT / "assets/remaster/stage_disco_manifest.json"
SCALE = 4
HIGHLIGHT_SCALE = 6

# The first upload contains the disco's floor, furniture, steps, wall panels,
# and display. These two additional uploads hold its plants and coloured lamps.
GROUPS = (
    ("texupload-P4-08B755C2D054D2BD-", 25),
    ("texupload-P4-D39CD17542B969E8-A312038C1FD45B25-", 2),
    ("texupload-STP4-E0CDB3725BEB80BD-", 10),
)
FLOOR_HASHES = {"3C616A91A610C53D", "70136A2CAA9A3E1C", "75B2BC010CA8B254"}
STEP_HASHES = {"2100A694536AA57B", "351F3DE07F679C0D"}
# These six CLUT variants, not the four-strip upload above, are the actual
# 56x56 dance-floor tiles. The six variants share geometry and differ in light.
FLOOR_TILE_COLORS = {
    "1A5C2965BE26379B": ("#77640d", "#e6bd21", "#fff07a", "#fffac5"),
    "598E9B8DDDE702EE": ("#74140d", "#de351e", "#ff6b49", "#ffc2a1"),
    "926069BA6CEEF921": ("#696860", "#d7d3c3", "#fffdf1", "#ffffff"),
    "ABBEF23D765A4C9F": ("#763b69", "#dc84c3", "#ffc4eb", "#ffe8fa"),
    "BBF05D98F7ECCA1F": ("#105c8c", "#269bdb", "#83dcff", "#d9f7ff"),
    "CAE8D3C523F20DDA": ("#1d7015", "#52c835", "#a4fa76", "#deffba"),
}


def build_floor_tile(source: Path, target: Path,
                     colors: tuple[str, str, str, str], scale: int) -> None:
    """Repaint the repeating dance-floor panel, keeping its PS1 alpha."""
    rim, body, core, shine = colors
    lenses = []
    for x in (26, 89, 152):
        lenses.append(f'''<g>
          <rect x="{x-5}" y="18" width="56" height="188" rx="25" fill="{body}" opacity=".24"/>
          <rect x="{x-2}" y="19" width="52" height="185" rx="23" fill="{rim}"/>
          <rect x="{x+1}" y="23" width="46" height="177" rx="21" fill="url(#lens)"/>
          <path d="M{x+11} 36 Q{x+24} 27 {x+37} 36 L{x+37} 79
                   Q{x+24} 68 {x+11} 79Z" fill="{shine}" opacity=".42"/>
          <path d="M{x+8} 159 Q{x+24} 172 {x+40} 159" fill="none"
                stroke="{shine}" stroke-width="2" opacity=".32"/>
          <path d="M{x+7} 42 V175" stroke="{shine}" stroke-width="2" opacity=".20"/>
        </g>''')
    svg = (f'''<svg xmlns="http://www.w3.org/2000/svg" width="224" height="224"
       viewBox="0 0 224 224"><defs>
       <linearGradient id="panel" x2="0" y2="1"><stop stop-color="{rim}"/>
         <stop offset=".15" stop-color="{body}"/><stop offset=".85" stop-color="{body}"/>
         <stop offset="1" stop-color="{rim}"/></linearGradient>
       <linearGradient id="lens" x2="1" y2=".2"><stop stop-color="{body}"/>
         <stop offset=".26" stop-color="{core}"/><stop offset=".72" stop-color="{core}"/>
         <stop offset="1" stop-color="{body}"/></linearGradient></defs>
       <rect width="224" height="224" fill="#101114"/>
       <rect x="7" y="7" width="210" height="210" rx="14" fill="#25272b"/>
       <rect x="11" y="11" width="202" height="202" rx="12" fill="url(#panel)"/>
       <rect x="15" y="15" width="194" height="194" rx="10" fill="#121317" opacity=".54"/>
       <path d="M18 17 H206 M18 207 H206" stroke="{shine}" stroke-width="2" opacity=".35"/>
       {''.join(lenses)}</svg>''')
    with tempfile.TemporaryDirectory(prefix="bag2-floor-tile-") as tmp:
        tmp = Path(tmp)
        vector, colour, alpha = tmp / "tile.svg", tmp / "colour.png", tmp / "alpha.png"
        vector.write_text(svg)
        subprocess.run(["rsvg-convert", "-w", str(56*scale), "-h", str(56*scale),
                        "-o", str(colour), str(vector)], check=True)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", f"{scale*100}%", str(alpha)], check=True)
        subprocess.run(["magick", str(colour), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-depth", "8",
                        "-strip", str(target)], check=True)


def floor_svg(dim: bool) -> bytes:
    outer = "#3d3b3d" if not dim else "#303030"
    rim = "#b5afa9" if not dim else "#6f6d6c"
    face = "#fffef7" if not dim else "#797979"
    top = "#ffffff" if not dim else "#858585"
    marks = "#e7e5df" if not dim else "#686868"
    tiles = []
    for x in range(0, 512, 128):
        tiles.append(f'''<g transform="translate({x})">
          <rect x="0" y="0" width="128" height="128" fill="{outer}"/>
          <rect x="9" y="8" width="110" height="112" rx="7" fill="{rim}"/>
          <rect x="13" y="12" width="102" height="104" rx="6" fill="{face}"/>
          <path d="M19 24 Q64 13 109 24 L109 45 Q64 35 19 45Z"
                fill="{top}" opacity=".70"/>
          <path d="M28 84 Q64 79 100 84 M28 93 Q64 88 100 93"
                stroke="{marks}" stroke-width="2" opacity=".42" fill="none"/>
        </g>''')
    return ('''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="128"
        viewBox="0 0 512 128">''' + "".join(tiles) + "</svg>").encode()


def build_floor(source: Path, target: Path, dim: bool, scale: int) -> None:
    """Render clean light panels, retaining PS1 cutout/STP coverage exactly."""
    with tempfile.TemporaryDirectory(prefix="bag2-floor-") as tmp:
        tmp = Path(tmp)
        svg = tmp / "panel.svg"
        colour = tmp / "colour.png"
        alpha = tmp / "alpha.png"
        svg.write_bytes(floor_svg(dim))
        subprocess.run(["rsvg-convert", "-w", str(128*scale), "-h", str(32*scale),
                        "-o", str(colour), str(svg)], check=True)
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", f"{scale*100}%", str(alpha)], check=True)
        subprocess.run(["magick", str(colour), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-depth", "8",
                        "-strip", str(target)], check=True)


def build_steps(target: Path, bright: bool) -> None:
    """Repaint the already-replaceable stage riser lights as small LED lenses."""
    rings = []
    # The 92-pixel source repeats across the riser. Eight intervals of 46 HD
    # pixels fill the 368-pixel tile exactly; the final lens clips at the edge
    # and joins the first lens of the next repeat without a double light.
    for i in range(9):
        x = i * 46
        blue = i % 2 == 1
        edge = "#1c99a9" if blue else "#168e4b"
        core = "#71f6ff" if blue else "#5efa8b"
        if not bright:
            core = "#308f9a" if blue else "#287e4b"
        rings.append(f'''<g>
          <circle cx="{x}" cy="32" r="19" fill="#001b19"/>
          <circle cx="{x}" cy="32" r="16" fill="{edge}"/>
          <circle cx="{x}" cy="32" r="12" fill="#06414a"/>
          <circle cx="{x}" cy="32" r="8" fill="{core}"/>
          <ellipse cx="{x-4}" cy="27" rx="4" ry="2" fill="#ffffff" opacity=".55"/>
        </g>''')
    svg = ('''<svg xmlns="http://www.w3.org/2000/svg" width="368" height="64"
        viewBox="0 0 368 64"><rect width="368" height="64" fill="#001008"/>
        <path d="M0 2H368 M0 61H368" stroke="#064038" stroke-width="2"/>'''
        + "".join(rings) + "</svg>")
    with tempfile.TemporaryDirectory(prefix="bag2-step-") as tmp:
        source = Path(tmp) / "step.svg"
        source.write_text(svg)
        subprocess.run(["rsvg-convert", "-o", str(target), str(source)], check=True)


def build(pack: Path = PACK, out: Path = OUT, manifest_path: Path = MANIFEST) -> int:
    dumps = pack / "dumps"
    if not dumps.is_dir():
        raise FileNotFoundError(dumps)
    selected = []
    for prefix, expected in GROUPS:
        files = sorted(dumps.glob(prefix + "*.png"))
        if len(files) != expected:
            raise ValueError(f"{prefix}: expected {expected} captured textures, got {len(files)}")
        selected.extend(files)
    floor_tiles = sorted(dumps.glob("texupload-P4-D39CD17542B969E8-*-64x256-0-128-56x56-P1-15.png"))
    floor_palettes = {source.stem.split("-")[3] for source in floor_tiles}
    if len(floor_tiles) != len(FLOOR_TILE_COLORS) or floor_palettes != set(FLOOR_TILE_COLORS):
        raise ValueError(f"unexpected dance-floor palettes: {sorted(floor_palettes)}")
    selected.extend(floor_tiles)
    out.mkdir(parents=True, exist_ok=True)
    assets = []
    for source in selected:
        w, h = image_size(source)
        target = out / source.name
        scale = HIGHLIGHT_SCALE if (
            (w, h) == (128, 32) and any(key in source.name for key in FLOOR_HASHES)
            or (w, h) == (56, 56) and source.stem.split("-")[3] in FLOOR_TILE_COLORS
        ) else SCALE
        if w == 128 and h == 32 and any(key in source.name for key in FLOOR_HASHES):
            build_floor(source, target, "75B2BC010CA8B254" in source.name, scale)
        elif w == 92 and h == 16 and any(key in source.name for key in STEP_HASHES):
            build_steps(target, "351F3DE07F679C0D" in source.name)
        elif w == 56 and h == 56 and source.stem.split("-")[3] in FLOOR_TILE_COLORS:
            build_floor_tile(source, target, FLOOR_TILE_COLORS[source.stem.split("-")[3]], scale)
        else:
            upscale(source, target, SCALE, "RobidouxSharp", w, h)
        # Normalize all outputs: rsvg includes a creation-time chunk and
        # ImageMagick may optimize flat panels into indexed PNG. Strip metadata
        # so rebuilding the pack yields byte-identical explicit RGBA files.
        with tempfile.TemporaryDirectory(prefix="bag2-stage-rgba-", dir=out) as tmp:
            rgba = Path(tmp) / "rgba.png"
            subprocess.run(["magick", str(target), "-strip", "-define",
                            "png:color-type=6", f"PNG32:{rgba}"], check=True)
            rgba.replace(target)
        if png_header(target) != (w*scale, h*scale, 6):
            raise ValueError(f"expected RGBA PNG: {target}")
        assets.append({"name": source.stem.split("-")[3],
                       "asset": f"stage_disco/{source.name}",
                       "source_dimensions": [w, h], "texture": source.name,
                       "scale": scale})
    manifest_path.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                         "assets": assets}, indent=2) + "\n")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} stage_disco textures at {SCALE}x/{HIGHLIGHT_SCALE}x")
