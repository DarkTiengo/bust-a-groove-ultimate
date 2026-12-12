#!/usr/bin/env python3
"""Fit the remastered title art to the PlayStation texture regions."""

from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source"
OUTPUT = ROOT / "assets/remaster/title"


def magick(*args: str | Path) -> None:
    subprocess.run(["magick", *(str(arg) for arg in args)], check=True)


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    logo = OUTPUT / "logo_full.png"
    magick(SOURCE / "title_logo_generated.png", "-trim", "+repage",
           "-resize", "1872x300!", "-alpha", "on", "-type", "TrueColorAlpha", logo)
    magick(logo, "-crop", "1056x300+0+0", "+repage", OUTPUT / "logo_left.png")
    magick(logo, "-crop", "816x300+1056+0", "+repage", OUTPUT / "logo_right.png")
    magick(SOURCE / "title_side_generated.png", "-resize", "648x1440!",
           "-alpha", "on", "-type", "TrueColorAlpha", OUTPUT / "side_art.png")


if __name__ == "__main__":
    main()
