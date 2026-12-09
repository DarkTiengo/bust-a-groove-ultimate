#!/usr/bin/env python3
"""Create a psxrecomp/DuckStation replacement pack from captured PS1 textures.

This is deterministic image resampling, not a reconstruction of missing detail.
It preserves each source pixel's alpha class (transparent, opaque or PS1 STP),
which is important for the runtime's texture replacement shader.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


STEM = re.compile(r"^(?:texupload|texpage)-(?:ST)?(?:P4|P8|C16)-[A-Fa-f0-9]{16}-")
FILTERS = ("RobidouxSharp", "Mitchell", "Point")


def image_size(path: Path) -> tuple[int, int]:
    result = subprocess.run(
        ["magick", "identify", "-format", "%w %h", str(path)],
        check=True, text=True, capture_output=True,
    )
    width, height = map(int, result.stdout.split())
    return width, height


def upscale(source: Path, target: Path, scale: int, image_filter: str) -> None:
    with tempfile.TemporaryDirectory(prefix="bag-texture-") as scratch:
        rgb = Path(scratch) / "color.png"
        alpha = Path(scratch) / "alpha.png"
        complete = Path(scratch) / "complete.png"
        size = f"{scale * 100}%"
        subprocess.run(
            ["magick", str(source), "-alpha", "on", "-filter", image_filter,
             "-resize", size, str(rgb)], check=True,
        )
        subprocess.run(
            ["magick", str(source), "-alpha", "extract", "-filter", "Point",
             "-resize", size, str(alpha)], check=True,
        )
        subprocess.run(
            ["magick", str(rgb), str(alpha), "-alpha", "off", "-compose",
             "CopyOpacity", "-composite", "-depth", "8", str(complete)], check=True,
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(complete, target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dumps", type=Path, help="Directory with runtime-captured PNGs")
    parser.add_argument("replacements", type=Path, help="Output replacements directory")
    parser.add_argument("--scale", type=int, choices=range(2, 9), metavar="2..8", default=4)
    parser.add_argument("--filter", choices=FILTERS, default="RobidouxSharp")
    parser.add_argument("--limit", type=int, default=0, help="Process only the first N images")
    parser.add_argument("--force", action="store_true", help="Overwrite existing replacements")
    args = parser.parse_args()
    if not shutil.which("magick"):
        parser.error("ImageMagick 'magick' executable is required")
    if not args.dumps.is_dir():
        parser.error(f"missing dumps directory: {args.dumps}")
    if args.dumps.resolve() == args.replacements.resolve():
        parser.error("input and output directories must differ")
    if args.limit < 0:
        parser.error("--limit must be nonnegative")

    created = skipped = 0
    for source in sorted(args.dumps.rglob("*.png")):
        if not source.is_file() or source.is_symlink() or not STEM.match(source.name):
            continue
        target = args.replacements / source.relative_to(args.dumps)
        if target.exists() and not args.force:
            skipped += 1
            continue
        width, height = image_size(source)
        if width * args.scale > 8192 or height * args.scale > 8192:
            print(f"skip {source.name}: exceeds 8192 px per side", file=sys.stderr)
            skipped += 1
            continue
        if width * height * args.scale * args.scale * 4 > 64 * 1024 * 1024:
            print(f"skip {source.name}: exceeds 64 MiB decoded RGBA", file=sys.stderr)
            skipped += 1
            continue
        upscale(source, target, args.scale, args.filter)
        created += 1
        if args.limit and created >= args.limit:
            break
    print(f"created={created} skipped={skipped} scale={args.scale}x filter={args.filter}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
