#!/usr/bin/env python3
"""Mirror the three remastered disco floor uploads as texture-page replacements.

The renderer may resolve the same 128x32 floor atlas through either capture
identity. Both original images are pixel-identical, so share the authored 6x
art to avoid a low-resolution fallback or seams between draw paths.
"""

import json
from pathlib import Path
import shutil
import subprocess

from install_remaster_portraits import png_header


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
OUT = ROOT / "assets/remaster/stage_disco_pages"
MANIFEST = ROOT / "assets/remaster/stage_disco_pages_manifest.json"
HASHES = ("3C616A91A610C53D", "70136A2CAA9A3E1C", "75B2BC010CA8B254")
SCALE = 6


def build(pack: Path = PACK, out: Path = OUT, manifest_path: Path = MANIFEST) -> int:
    out.mkdir(parents=True, exist_ok=True)
    assets = []
    for palette in HASHES:
        upload_name = ("texupload-P4-08B755C2D054D2BD-" + palette
                       + "-64x256-96-129-128x32-P0-15.png")
        page_name = ("texpage-P4-4400086A5BB6A9E6-" + palette
                     + "-64x256-96-129-128x32-P0-15.png")
        upload_original = pack / "dumps" / upload_name
        page_original = pack / "dumps" / page_name
        authored = ROOT / "assets/remaster/stage_disco" / upload_name
        if not upload_original.is_file() or not page_original.is_file():
            raise FileNotFoundError(f"floor capture missing: {palette}")
        if png_header(upload_original) != (128, 32, 6) or png_header(page_original) != (128, 32, 6):
            raise ValueError(f"unexpected floor source: {palette}")
        identical = subprocess.run(["magick", "compare", "-metric", "AE",
                                    str(upload_original), str(page_original), "null:"],
                                   capture_output=True, text=True)
        if identical.returncode != 0:
            raise ValueError(f"floor page pixels differ from upload: {palette}: "
                             f"{identical.stderr.strip()}")
        if png_header(authored) != (128*SCALE, 32*SCALE, 6):
            raise ValueError(f"missing {SCALE}x RGBA disco material: {authored}")
        shutil.copyfile(authored, out / page_name)
        assets.append({"name": f"disco_floor_page_{palette}",
                       "asset": f"stage_disco_pages/{page_name}",
                       "source_dimensions": [128, 32], "texture": page_name})
    manifest_path.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                         "assets": assets}, indent=2) + "\n")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} disco floor texture pages at {SCALE}x")
