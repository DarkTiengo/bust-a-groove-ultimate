#!/usr/bin/env python3
"""Blend fine generated material grain into an existing upscaled stage image."""

import subprocess
import tempfile
from pathlib import Path


def _rgb(path: Path) -> bytes:
    return subprocess.check_output(["magick", str(path), "-alpha", "off",
                                    "-depth", "8", "RGB:-"])


def add_material_detail(base: Path, art: Path, target: Path, width: int,
                        height: int, material: str) -> None:
    """Keep the base image's layout and color; transfer only small-scale relief."""
    with tempfile.TemporaryDirectory(prefix="bag2-material-detail-") as directory:
        tmp = Path(directory)
        scaled, blurred = tmp/"art.png", tmp/"blurred.png"
        subprocess.run(["magick", str(art), "-resize", f"{width}x{height}!",
                        str(scaled)], check=True)
        subprocess.run(["magick", str(scaled), "-blur", "0x5", str(blurred)],
                       check=True)
        color, fine, low = _rgb(base), _rgb(scaled), _rgb(blurred)
        if len(color) != width*height*3 or len(fine) != len(color) or len(low) != len(color):
            raise ValueError("unexpected stage material dimensions")
        out = bytearray(color)
        gain = 0.92 if material == "wood" else 0.78
        for y in range(height):
            for x in range(width):
                i = (y*width+x)*3
                r, g, b = color[i:i+3]
                if material == "wood":
                    selected = r > 48 and r > g*1.17 and g > b*1.06
                elif material == "rust":
                    selected = r > 36 and r > g*1.08 and r > b*1.15
                else:
                    raise ValueError(f"unknown material: {material}")
                if not selected:
                    continue
                high = (fine[i]-low[i]+2*(fine[i+1]-low[i+1])+
                        fine[i+2]-low[i+2])/4
                edge = min(1.0, x/12, y/12, (width-1-x)/12,
                           (height-1-y)/12)
                delta = round(max(-38, min(38, high))*gain*edge)
                out[i:i+3] = bytes(max(0, min(255, value+delta))
                                   for value in (r, g, b))
        with subprocess.Popen(["magick", "-size", f"{width}x{height}", "-depth",
                               "8", "RGB:-", str(target)],
                              stdin=subprocess.PIPE) as process:
            process.communicate(out)
            if process.returncode:
                raise RuntimeError("could not write stage material image")
