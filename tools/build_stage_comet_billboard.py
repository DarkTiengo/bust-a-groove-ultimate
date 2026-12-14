#!/usr/bin/env python3
"""Restore the prominent Sushi Boy billboard near 4K."""

import json
from pathlib import Path
import subprocess
import tempfile

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
ART = ROOT / "assets/remaster/source/comet_sushi_billboard_generated.png"
OUT = ROOT / "assets/remaster/stage_comet_billboard"
MANIFEST = ROOT / "assets/remaster/stage_comet_billboard_manifest.json"
SCALE = 32  # 112 x 111 becomes 3584 x 3552.
TEXTURES = {
    "sushi_billboard_lit": "texupload-P4-D9258BCBB95D027C-D6A5ECF6FD1E15DA-64x256-0-144-112x111-P1-15.png",
    "sushi_billboard_unlit": "texupload-P4-D9258BCBB95D027C-3CB111394993E113-64x256-0-144-112x111-P1-15.png",
}


def build() -> int:
    if not ART.is_file():
        raise FileNotFoundError(ART)
    OUT.mkdir(parents=True, exist_ok=True)
    sources = {kind: PACK / "dumps" / filename for kind, filename in TEXTURES.items()}
    if {image_size(source) for source in sources.values()} != {(112, 111)}:
        raise ValueError("unexpected billboard dimensions")
    w, h = 112 * SCALE, 111 * SCALE
    assets = []
    with tempfile.TemporaryDirectory(prefix="bag2-comet-billboard-") as directory:
        tmp = Path(directory)
        painted, dark_base, gray, dark, alpha = [tmp / name for name in
            ("painted.png", "dark_base.png", "gray.png", "dark.png", "alpha.png")]
        subprocess.run(["magick", str(ART), "-filter", "Lanczos", "-resize",
                        f"{w}x{h}!", str(painted)], check=True)
        upscale(sources["sushi_billboard_unlit"], dark_base, SCALE,
                "RobidouxSharp", 112, 111)
        subprocess.run(["magick", str(painted), "-colorspace", "Gray",
                        str(gray)], check=True)
        subprocess.run(["magick", str(dark_base), str(gray), "-compose",
                        "Multiply", "-composite", str(dark)], check=True)
        for kind, filename in TEXTURES.items():
            source = sources[kind]
            target = OUT / filename
            layer = painted if kind == "sushi_billboard_lit" else dark
            subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                            "Point", "-resize", f"{SCALE * 100}%", str(alpha)], check=True)
            subprocess.run(["magick", str(layer), str(alpha), "-alpha", "off",
                            "-compose", "CopyOpacity", "-composite", "-strip",
                            "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
            if image_size(target) != (w, h) or png_header(target)[2] != 6:
                raise ValueError(f"bad billboard output: {target}")
            assets.append({"name": kind, "asset": f"stage_comet_billboard/{filename}",
                           "source_dimensions": [112, 111], "texture": filename})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Sushi Boy billboard textures at {SCALE}x")
