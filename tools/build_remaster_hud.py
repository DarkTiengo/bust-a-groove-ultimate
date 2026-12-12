#!/usr/bin/env python3
"""Build 6x replacements for the fight HUD and its loading-route marker."""

import json
from pathlib import Path
import subprocess
import tempfile
from xml.sax.saxutils import escape

from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/remaster/source/hud_pages"
OUTPUT = ROOT / "assets/remaster/hud"
MANIFEST = ROOT / "assets/remaster/hud_manifest.json"
SCALE = 6

PAGES = {
    "P4-665C97": ("score bar outline", "bar"),
    "P4-C46AA4": ("Heat fight label", "Heat"),
    "P4-15197C": ("Kitty-N fight label", "Kitty-N"),
    "P4-831B95": ("Capoeira fight label", "Capoeira"),
    "P4-C35D41": ("Hiro fight label", "Hiro"),
    "P4-7070D3": ("Strike fight label", "Strike"),
    "P4-6EDFF2": ("score and phase glyphs", "resample"),
    "STP4-9D62AF": ("loading route dot", "dot"),
    "STP4-D18018": ("loading I love me badge", "badge"),
    "STP4-EE2A91": ("loading drum badge", "badge_drum"),
    "P4-26D4EC": ("score bar blue gems", "gem"),
    "P4-C5E417": ("score bar colour strips", "resample"),
}


def svg(name: str, width: int, height: int, texture: str = "") -> str:
    if name in ("badge", "badge_drum"):
        body = '''<rect x=".6" y=".6" width="34.8" height="19.8" rx="4.2"
                    fill="#f6f7f8" stroke="#cbd6dc" stroke-width=".7"/>
          <path d="M4.8 3.3h26.5" stroke="#fff" stroke-width=".65"
                stroke-linecap="round" opacity=".9"/>'''
        if name == "badge":
            body += '''<g fill="#687078" font-family="Noto Sans" font-weight="900"
             font-size="9.5"><text x="5.2" y="14">I</text>
             <text x="20.5" y="14">ME</text></g>
          <path d="M16.1 14.7 C13.7 12.9 11.9 11.3 11.9 9.1
                    C11.9 7 14.5 6.7 16.1 8.6
                    C17.6 6.7 20.2 7 20.2 9.1
                    C20.2 11.3 18.4 12.9 16.1 14.7 Z" fill="#8b9298"/>'''
        else:
            body += '''<path d="M10 9 C12 6.5 24 6.5 26 9 L24.5 14.8
                        C21.4 17 14.6 17 11.5 14.8 Z" fill="#aeb8bf"
                        stroke="#687680" stroke-width=".65"/>
              <ellipse cx="18" cy="9" rx="8" ry="2.9" fill="#dce5e9"
                       stroke="#687680" stroke-width=".7"/>
              <ellipse cx="18" cy="9" rx="5.2" ry="1.35" fill="#87949c"/>
              <path d="M12.7 13.5q5.3 2 10.6 0" fill="none"
                    stroke="#edf4f7" stroke-width=".55"/>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{width * SCALE}" height="{height * SCALE}" '
                f'viewBox="0 0 {width} {height}">{body}</svg>')
    if name == "gem":
        # Four palette variants animate the same two gems. Keep their relative
        # brightness while replacing the stepped native edges with curves.
        shades = {
            "70A17B38CA78ED7C": ("#0067aa", "#16a9df"),
            "86CB4986AD975400": ("#13addd", "#9dffff"),
            "C8AF30DEA629D55F": ("#078cc3", "#53e5f4"),
            "DFAF3B13CF74C267": ("#007cb6", "#2ac5e7"),
        }
        variant = next((shade for key, shade in shades.items() if key in texture), None)
        if variant is None:
            raise ValueError(f"unknown gem palette variant: {texture}")
        edge, light = variant
        body = f'''<defs><linearGradient id="shine" x1="0" y1="1" x2="1" y2="0">
            <stop stop-color="{edge}"/><stop offset="1" stop-color="{light}"/>
          </linearGradient></defs>
          <path fill="#00508e" d="M 8,0.1 C 13,0.1 17.8,2.2 18.4,5.2
            C 18.8,7.5 15.4,9.4 11.8,9.8 L 6.8,9.3
            C 3,8.8 0.5,6.8 0.5,4.8 C 0.5,2.4 3.9,0.3 8,0.1 Z"/>
          <path fill="url(#shine)" d="M 8.1,1.1 C 12.5,1.1 16.4,2.9 16.8,5
            C 17.1,6.6 14.3,8.2 11.4,8.3 L 7,8
            C 3.8,7.8 2.2,6.4 2.2,4.8 C 2.2,3 4.9,1.3 8.1,1.1 Z"/>
          <path fill="#00508e" d="M 20.4,6 C 24.5,6 27.5,7.6 27.5,10.2
            C 27.5,12.3 25.2,13.8 21.7,13.9 L 17.5,13.6
            C 14.5,13.3 12.7,11.5 12.7,9.6 C 12.7,7.7 16,6 20.4,6 Z"/>
          <path fill="url(#shine)" d="M 20.2,7 C 23.4,7 26,8.2 26,10
            C 26,11.7 23.8,12.6 21.2,12.6 L 17.9,12.4
            C 15.8,12.2 14.5,11.1 14.5,9.6 C 14.5,8.2 17,7 20.2,7 Z"/>
          <ellipse cx="6.6" cy="2.9" rx=".8" ry=".55" fill="#fff"/>
          <ellipse cx="18.4" cy="8.3" rx=".65" ry=".5" fill="#fff"/>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{width * SCALE}" height="{height * SCALE}" '
                f'viewBox="0 0 {width} {height}">{body}</svg>')
    if name == "bar":
        # Preserve the 200x20 texture's silhouette and the dark opening; the
        # game's vertex colour supplies the blue/cyan rim during the fight.
        body = '''<path fill="#fff" d="M 1.5,6.5 C 3,3 7,1 12,0.5
            C 20,-0.5 26,2 30,4.7 L 169,4.7
            C 180,4.7 192,8 198.5,12.5
            C 201,15 199,17.7 195,18.6
            C 190,19.6 181,19.5 174,19.5 L 33,19.5
            C 23,19.5 16,17.5 13,15.4
            C 7,14.6 2,11.7 1.5,6.5 Z"/>
          <path fill="#000008" d="M 38,9 L 168,9
            C 176,9 183,11.1 184,13.5
            C 185,15.5 181,17.6 176,17.9 L 46,17.9
            C 35,17.9 31.5,16.4 31.5,13.7
            C 31.5,11.7 33,9.5 38,9 Z"/>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{width * SCALE}" height="{height * SCALE}" '
                f'viewBox="0 0 {width} {height}">{body}</svg>')
    if name == "dot":
        # The game samples only the left 14 texels of this 20-texel page.
        # Keep the complete oval inside that rectangle to avoid a cut edge.
        body = '''<ellipse cx="7" cy="6" rx="6.7" ry="5.1"
                    fill="#92c9e8" opacity=".7"/>
          <ellipse cx="7" cy="5.7" rx="5.8" ry="4.2" fill="#eefaff"/>
          <ellipse cx="7" cy="5.5" rx="5.1" ry="3.5" fill="#fff"/>'''
        return (f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{width * SCALE}" height="{height * SCALE}" '
                f'viewBox="0 0 {width} {height}">{body}</svg>')
    label = escape(name)
    body = f'''<g font-family="URW Gothic" font-style="italic"
                  font-weight="900" font-size="52" text-anchor="middle"
                  stroke-linejoin="round" paint-order="stroke fill">
        <text x="400" y="73" fill="#24150f" stroke="#24150f"
              stroke-width="15">{label}</text>
        <text x="397" y="70" fill="#ffd029" stroke="#aa4f13"
              stroke-width="8">{label}</text>
        <text x="397" y="65" fill="none" stroke="#fff180"
              stroke-width="1.8" opacity=".55">{label}</text>
      </g>'''
    width, height = 800, 120
    return (f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{width * SCALE}" height="{height * SCALE}" '
            f'viewBox="0 0 {width} {height}">{body}</svg>')


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    entries = []
    with tempfile.TemporaryDirectory(prefix="bag2-hud-") as scratch:
        scratch = Path(scratch)
        for source in sorted(SOURCE.glob("texpage-*.png")):
            matched = [(name, kind) for key, (name, kind) in PAGES.items()
                       if source.name.startswith(f"texpage-{key}")]
            if len(matched) != 1:
                raise SystemExit(f"unknown HUD page: {source.name}")
            name, kind = matched[0]
            width, height = image_size(source)
            output = OUTPUT / source.name
            if kind == "resample":
                upscale(source, output, SCALE, "Mitchell", width, height,
                        alpha_filter="RobidouxSharp")
            elif kind in ("Heat", "Kitty-N", "Capoeira", "Hiro", "Strike"):
                # Character labels are lettering from the game, so retain
                # their original strokes instead of using the vector font.
                intermediate = scratch / "original_label_xbr4.png"
                upscale(source, intermediate, 4, "XBR", width, height,
                        alpha_filter="RobidouxSharp")
                subprocess.run(["magick", str(intermediate), "-filter", "Catrom",
                                "-resize", "150%", "-strip", "-define",
                                "png:color-type=6", str(output)], check=True)
            else:
                vector = OUTPUT / f"{kind.lower().replace('-', '_')}.svg"
                vector.write_text(svg(kind, width, height, source.name), encoding="utf-8")
                raw = scratch / "raw.png"
                subprocess.run(["rsvg-convert", str(vector), "-o", str(raw)],
                               check=True)
                if kind in ("dot", "badge", "badge_drum"):
                    subprocess.run(["magick", str(raw), "-strip", "-define",
                                    "png:color-type=6", str(output)], check=True)
                else:
                    subprocess.run([
                        "magick", str(raw), "-trim", "+repage", "-filter",
                        "Lanczos", "-resize",
                        f"{(width - 2) * SCALE}x{(height - 1) * SCALE}!",
                        "-gravity", "center", "-background", "none", "-extent",
                        f"{width * SCALE}x{height * SCALE}", "-strip",
                        "-define", "png:color-type=6", str(output),
                    ], check=True)
            normalized = OUTPUT / f".{source.name}.normalized.png"
            subprocess.run(["magick", str(output), "-strip", "-define",
                            "png:exclude-chunk=time,date", "-define",
                            "png:color-type=6", str(normalized)], check=True)
            normalized.replace(output)
            entries.append({"name": name, "texture": source.name,
                            "asset": f"hud/{source.name}",
                            "source_dimensions": [width, height], "scale": SCALE})
            print(f"{name}: {source.name} ({width * SCALE}x{height * SCALE})")
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159",
                                    "assets": entries}, indent=2) + "\n",
                        encoding="utf-8")


if __name__ == "__main__":
    main()
