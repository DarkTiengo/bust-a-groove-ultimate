#!/usr/bin/env python3
"""Mirror curated Kitty-N stage uploads to their exact texture-page aliases."""

import json
import shutil
import subprocess
from pathlib import Path

from install_remaster_portraits import png_header


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
MANIFEST = ROOT / "assets/remaster/stage_kitty_pages_manifest.json"


def same_pixels(a: Path, b: Path, label: str) -> None:
    result = subprocess.run(["magick", "compare", "-metric", "AE", str(a), str(b),
                             "null:"], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{label} differs: {result.stderr.strip()}")


def build() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest["game_serial"] != PACK.name or manifest["scale"] != 4:
        raise ValueError("unexpected Kitty-N page manifest")
    backdrop_scale = json.loads((MANIFEST.parent / "stage_kitty_manifest.json").read_text(
        encoding="utf-8"))["scale"]
    count = 0
    for entry in manifest["assets"]:
        page_name, upload_name = entry["texture"], entry["source_texture"]
        if not page_name.startswith("texpage-") or not upload_name.startswith("texupload-"):
            raise ValueError(f"invalid page/upload pair: {entry['name']}")
        page = PACK / "dumps" / page_name
        upload = PACK / "dumps" / upload_name
        same_pixels(page, upload, entry["name"])
        source = MANIFEST.parent / entry["source_asset"]
        target = MANIFEST.parent / entry["asset"]
        w, h = entry["source_dimensions"]
        scale = backdrop_scale if entry["source_asset"].startswith("stage_kitty/") else 4
        if png_header(source) != (w*scale, h*scale, 6):
            raise ValueError(f"invalid curated Kitty-N replacement: {source}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        entry["scale"] = scale
        count += 1
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return count


if __name__ == "__main__":
    print(f"built={build()} Kitty-N texture-page aliases")
