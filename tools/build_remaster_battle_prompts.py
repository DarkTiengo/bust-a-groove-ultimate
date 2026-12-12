#!/usr/bin/env python3
"""Upscale the original battle button and arrow textures without redrawing them."""

import json
from pathlib import Path
import re
import subprocess
import tempfile

from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source/battle_prompts"
OUTPUT = ROOT / "assets/remaster/battle_prompts"
MANIFEST = ROOT / "assets/remaster/battle_prompts_manifest.json"
SCALE = 6

NAMES = {
    "4D0AD112": "battle up arrow",
    "6F895DC9": "battle circle bright",
    "ADB4FC6F": "battle left arrow",
    "AF211C52": "battle right arrow",
    "B55A5006": "battle down arrow",
    "C8C83CE5": "battle circle shaded",
    "B3442AE8": "battle button atlas",
}


def main() -> None:
    files = sorted(SOURCE.glob("*.png"))
    if len(files) < 10:
        raise SystemExit("battle prompt source pages are missing")
    entries = []
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for source in files:
        match = re.search(r"-(?:P4|STP4)-([0-9A-F]{8})", source.name)
        if not match or match.group(1) not in NAMES:
            raise SystemExit(f"unexpected battle prompt page: {source.name}")
        width, height = image_size(source)
        output = OUTPUT / source.name
        with tempfile.TemporaryDirectory(prefix="bag2-battle-prompt-") as temporary:
            intermediate = Path(temporary) / "xbr4.png"
            # These are cutout sprites. Smooth alpha keeps their original
            # silhouettes legible at QHD without inventing new symbols.
            upscale(source, intermediate, 4, "XBR", width, height,
                    alpha_filter="RobidouxSharp")
            subprocess.run([
                "magick", str(intermediate), "-filter", "Catrom", "-resize",
                "150%", "-strip", "-define", "png:exclude-chunk=time,date",
                "-define", "png:color-type=6", str(output),
            ], check=True)
        entries.append({
            "name": NAMES[match.group(1)],
            "texture": source.name,
            "asset": f"battle_prompts/{source.name}",
            "source_dimensions": [width, height],
            "scale": SCALE,
        })
    MANIFEST.write_text(json.dumps({
        "game_serial": "SLUS-01159", "assets": entries,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"built {len(entries)} original battle prompt pages at {SCALE}x")


if __name__ == "__main__":
    main()
