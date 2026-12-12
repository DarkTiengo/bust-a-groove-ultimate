#!/usr/bin/env python3
"""Create a psxrecomp/DuckStation replacement pack from captured PS1 textures.

This is deterministic image resampling, not a reconstruction of missing detail.
The default Point alpha filter preserves PS1 transparent/opaque/STP classes.
Smooth alpha is opt-in for ordinary 2D cutouts such as character-name art.
"""

import argparse
from collections import deque
from fnmatch import fnmatchcase
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


STEM = re.compile(r"^(?:texupload|texpage)-(?:ST)?(?:P4|P8|C16)-[A-Fa-f0-9]{16}-")
FILTERS = ("RobidouxSharp", "Mitchell", "Point", "XBR")


def image_size(path: Path) -> tuple[int, int]:
    result = subprocess.run(
        ["magick", "identify", "-format", "%w %h", str(path)],
        check=True, text=True, capture_output=True,
    )
    width, height = map(int, result.stdout.split())
    return width, height


def bleed_transparent_color(source: Path, output: Path, width: int, height: int) -> None:
    """Give transparent texels their nearest visible RGB before edge scaling.

    FFmpeg's xBR drops alpha and treats zero-alpha RGB as black. Without this
    padding, the restored hard alpha mask exposes dark specks along cutouts.
    """
    rgba = subprocess.run(
        ["magick", str(source), "-alpha", "on", "-depth", "8", "RGBA:-"],
        capture_output=True, check=True,
    ).stdout
    count = width * height
    if len(rgba) != count * 4:
        raise ValueError(f"unexpected RGBA size in {source}")
    rgb = bytearray(count * 3)
    owner = [-1] * count
    queue = deque()
    for i in range(count):
        if rgba[4 * i + 3]:
            owner[i] = i
            queue.append(i)
    # Multi-source breadth-first fill. A texel's first source is the nearest
    # occupied texel in Manhattan distance, deterministic on ties.
    while queue:
        i = queue.popleft()
        x, y = i % width, i // width
        for neighbor in ((i - 1 if x else -1),
                         (i + 1 if x + 1 < width else -1),
                         (i - width if y else -1),
                         (i + width if y + 1 < height else -1)):
            if neighbor >= 0 and owner[neighbor] < 0:
                owner[neighbor] = owner[i]
                queue.append(neighbor)
    for i, source_index in enumerate(owner):
        if source_index >= 0:
            rgb[3 * i:3 * i + 3] = rgba[4 * source_index:4 * source_index + 3]
    output.write_bytes(f"P6\n{width} {height}\n255\n".encode() + rgb)


def upscale(source: Path, target: Path, scale: int, image_filter: str,
            width: int | None = None, height: int | None = None,
            alpha_filter: str = "Point") -> None:
    with tempfile.TemporaryDirectory(prefix="bag-texture-") as scratch:
        rgb = Path(scratch) / "color.png"
        alpha = Path(scratch) / "alpha.png"
        complete = Path(scratch) / "complete.png"
        size = f"{scale * 100}%"
        if image_filter == "XBR":
            if width is None or height is None:
                width, height = image_size(source)
            padded = Path(scratch) / "padded.ppm"
            bleed_transparent_color(source, padded, width, height)
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-i", str(padded), "-vf", f"xbr=n={scale}",
                 "-frames:v", "1", str(rgb)], check=True,
            )
        else:
            subprocess.run(
                ["magick", str(source), "-alpha", "on", "-filter", image_filter,
                 "-resize", size, str(rgb)], check=True,
            )
        subprocess.run(
            ["magick", str(source), "-alpha", "extract", "-filter", alpha_filter,
             "-resize", size, str(alpha)], check=True,
        )
        subprocess.run(
            ["magick", str(rgb), str(alpha), "-alpha", "off", "-compose",
            "CopyOpacity", "-composite", "-depth", "8", "-strip", str(complete)], check=True,
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(complete, target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dumps", type=Path, help="Directory with runtime-captured PNGs")
    parser.add_argument("replacements", type=Path, help="Output replacements directory")
    parser.add_argument("--scale", type=int, choices=range(2, 9), metavar="2..8", default=4)
    parser.add_argument("--filter", choices=FILTERS, default="RobidouxSharp")
    parser.add_argument("--alpha-filter", choices=("Point", "RobidouxSharp"),
                        default="Point", help="Smooth ordinary cutout edges; Point preserves PS1 alpha classes")
    parser.add_argument("--limit", type=int, default=0, help="Process only the first N images")
    parser.add_argument("--match", action="append", default=[], metavar="GLOB",
                        help="Only process filenames matching this glob (repeatable)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing replacements")
    args = parser.parse_args()
    if not shutil.which("magick"):
        parser.error("ImageMagick 'magick' executable is required")
    if args.filter == "XBR" and not shutil.which("ffmpeg"):
        parser.error("FFmpeg is required for the XBR filter")
    if args.filter == "XBR" and args.scale > 4:
        parser.error("XBR supports scales 2..4; use RobidouxSharp for 5..8")
    if not args.dumps.is_dir():
        parser.error(f"missing dumps directory: {args.dumps}")
    if args.dumps.resolve() == args.replacements.resolve():
        parser.error("input and output directories must differ")
    if args.limit < 0:
        parser.error("--limit must be nonnegative")

    created = skipped = 0
    for source in sorted(args.dumps.rglob("*.png")):
        if (not source.is_file() or source.is_symlink() or not STEM.match(source.name)
                or (args.match and not any(fnmatchcase(source.name, pattern)
                                           for pattern in args.match))):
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
        upscale(source, target, args.scale, args.filter, width, height, args.alpha_filter)
        created += 1
        if args.limit and created >= args.limit:
            break
    print(f"created={created} skipped={skipped} scale={args.scale}x "
          f"filter={args.filter} alpha={args.alpha_filter}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
