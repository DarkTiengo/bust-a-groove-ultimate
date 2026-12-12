#!/usr/bin/env python3
"""Validate and install curated high-resolution texture replacements."""

import argparse
import filecmp
import json
from pathlib import Path
import shutil
import struct
import tempfile


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets/remaster/manifest.json"
DEFAULT_PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"


def png_header(path: Path) -> tuple[int, int, int]:
    with path.open("rb") as image:
        header = image.read(26)
    if len(header) != 26 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"invalid PNG: {path}")
    width, height, bit_depth, color_type = struct.unpack(">IIBB", header[16:26])
    return width, height, color_type


def install(manifest_path: Path, pack: Path, check: bool = False,
            no_dumps: bool = False) -> tuple[int, int]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["game_serial"] != pack.name:
        raise ValueError(f"wrong texture pack: expected {manifest['game_serial']}, got {pack.name}")
    if not no_dumps and not pack.joinpath("dumps").is_dir():
        raise FileNotFoundError(f"texture dumps missing: {pack / 'dumps'}")
    if not check:
        pack.joinpath("replacements").mkdir(parents=True, exist_ok=True)

    installed = unchanged = 0
    entries = manifest.get("assets", manifest.get("portraits", []))
    for entry in entries:
        texture = entry["texture"]
        if Path(texture).name != texture or not texture.endswith(".png"):
            raise ValueError(f"unsafe texture name: {texture}")
        asset = manifest_path.parent / entry["asset"]
        source_width, source_height = entry.get("source_dimensions", manifest.get("source_dimensions", []))
        scale = entry.get("scale", manifest.get("scale"))
        if not source_width or not source_height or not scale:
            raise ValueError(f"missing dimensions or scale for {entry['name']}")
        if no_dumps and not asset.is_file():
            continue    # derived from the disc: not in the repository
        original = pack / "dumps" / texture
        replacement = pack / "replacements" / texture
        if not no_dumps and not original.is_file():
            raise FileNotFoundError(f"source texture was not captured: {original}")
        if not no_dumps and png_header(original)[:2] != (source_width, source_height):
            raise ValueError(f"unexpected original dimensions: {original}")
        width, height, color_type = png_header(asset)
        if (width, height) != (source_width * scale, source_height * scale):
            raise ValueError(f"unexpected remaster dimensions: {asset}: {width}x{height}")
        if color_type not in (4, 6):
            raise ValueError(f"remaster must have alpha: {asset}")
        if replacement.is_file() and filecmp.cmp(asset, replacement, shallow=False):
            unchanged += 1
            print(f"unchanged {entry['name']}")
            continue
        if check:
            print(f"pending   {entry['name']}")
            installed += 1
            continue
        if replacement.is_file():
            backup = pack / "remaster_backup" / texture
            if not backup.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(replacement, backup)
        with tempfile.NamedTemporaryFile(dir=replacement.parent, suffix=".png", delete=False) as staged:
            staged_path = Path(staged.name)
        try:
            shutil.copyfile(asset, staged_path)
            staged_path.replace(replacement)
        finally:
            staged_path.unlink(missing_ok=True)
        installed += 1
        print(f"installed {entry['name']}")
    return installed, unchanged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack-root", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--check", action="store_true", help="Validate and show pending changes")
    parser.add_argument("--no-dumps", action="store_true",
                        help="Install the art kept in the repository without captured originals")
    args = parser.parse_args()
    installed, unchanged = install(args.manifest, args.pack_root, args.check, args.no_dumps)
    print(f"{'pending' if args.check else 'installed'}={installed} unchanged={unchanged}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
