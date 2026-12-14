#!/usr/bin/env python3
"""Upscale complete captured water/lava cycles without changing their timing."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source/liquids"
OUT = ROOT / "assets/remaster/stage_liquids"
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
MANIFEST = ROOT / "assets/remaster/stage_liquids_manifest.json"
GROUPS = {
    "A83791CDA4C254A4": ("shorty_river", 3, "Mitchell", 149),
    "B9D9873E6C9A962C": ("shorty_river_edge", 3, "Mitchell", 32),
    "11803A694A0C1F0F": ("heat_lava", 4, "RobidouxSharp", 7),
}


def alpha_bytes(path: Path, scale: int = 1) -> bytes:
    args = ["magick", str(path), "-alpha", "extract"]
    if scale != 1:
        args += ["-filter", "Point", "-resize", f"{scale * 100}%"]
    args += ["-depth", "8", "gray:-"]
    return subprocess.check_output(args)


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    assets = []
    for hash_, (kind, scale, image_filter, expected_count) in GROUPS.items():
        source_dir = SOURCE / kind
        pages = sorted(source_dir.glob(f"*-{hash_}-*.png"))
        if len(pages) != expected_count:
            raise ValueError(f"expected {expected_count} {kind} frames, found {len(pages)}")
        if len({page.name for page in pages}) != len(pages):
            raise ValueError(f"duplicate {kind} texture identities")
        for source in pages:
            width, height = image_size(source)
            target = OUT / source.name
            with tempfile.TemporaryDirectory(prefix="bag2-liquid-") as directory:
                temporary = Path(directory) / "resampled.png"
                upscale(source, temporary, scale, image_filter, width, height)
                subprocess.run(["magick", str(temporary), "-strip",
                                f"PNG32:{target}"], check=True)
            if png_header(target) != (width*scale, height*scale, 6):
                raise ValueError(f"unexpected liquid texture dimensions: {target.name}")
            if alpha_bytes(source, scale) != alpha_bytes(target):
                raise ValueError(f"liquid alpha mask changed: {target.name}")
            dump = PACK / "dumps" / source.name
            dump.parent.mkdir(parents=True, exist_ok=True)
            if dump.exists() and dump.read_bytes() != source.read_bytes():
                raise ValueError(f"captured liquid differs from pack dump: {dump}")
            if not dump.exists():
                shutil.copyfile(source, dump)
            assets.append({"name": f"{kind}_{source.name.split('-')[2]}",
                           "asset": f"stage_liquids/{source.name}",
                           "texture": source.name,
                           "source_dimensions": [width, height], "scale": scale})
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "assets": assets},
                                   indent=2) + "\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} liquid animation frames")
