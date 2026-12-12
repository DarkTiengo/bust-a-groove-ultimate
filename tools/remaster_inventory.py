#!/usr/bin/env python3
"""Report captured textures and their current replacement coverage."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import struct


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
MANIFEST = ROOT / "assets/remaster/manifest.json"


def dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as image:
        header = image.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"invalid PNG: {path}")
    return struct.unpack(">II", header[16:24])


def inventory(pack: Path, manifest: Path) -> list[dict[str, object]]:
    names = {item["texture"]: item["name"] for item in
             json.loads(manifest.read_text(encoding="utf-8"))["portraits"]}
    rows = []
    for source in sorted(pack.joinpath("dumps").rglob("*.png")):
        relative = source.relative_to(pack / "dumps")
        replacement = pack / "replacements" / relative
        width, height = dimensions(source)
        if replacement.is_file():
            new_width, new_height = dimensions(replacement)
            scale = f"{new_width / width:g}x{new_height / height:g}"
            decoded_mib = round(new_width * new_height * 4 / 1048576, 3)
        else:
            new_width = new_height = 0
            scale = "missing"
            decoded_mib = 0
        rows.append({"texture": str(relative), "group":
                     f"selection portrait: {names[relative.name]}" if relative.name in names
                     else "unclassified", "source_width": width, "source_height": height,
                     "replacement_width": new_width, "replacement_height": new_height,
                     "scale": scale, "decoded_mib": decoded_mib})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack-root", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--csv", type=Path, help="Write one row per texture")
    args = parser.parse_args()
    rows = inventory(args.pack_root, args.manifest)
    counts = Counter(row["scale"] for row in rows)
    print(f"captured={len(rows)} replacement={len(rows) - counts['missing']} "
          f"missing={counts['missing']}")
    for scale, count in sorted(counts.items()):
        print(f"{scale}: {count}")
    print(f"decoded={sum(row['decoded_mib'] for row in rows):.1f} MiB (PNG RGBA estimate)")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]) if rows else
                                    ["texture", "group", "source_width", "source_height",
                                     "replacement_width", "replacement_height", "scale", "decoded_mib"])
            writer.writeheader()
            writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
