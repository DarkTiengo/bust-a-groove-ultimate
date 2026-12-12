#!/usr/bin/env python3
"""Build remaster UI, preserving the game's original main-menu lettering."""

import json
from pathlib import Path
import subprocess
from xml.sax.saxutils import escape

from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/remaster/ui"
MANIFEST = ROOT / "assets/remaster/ui_manifest.json"
DUMPS = ROOT / "build-release/mods/texture-packs/SLUS-01159/dumps"
SCALE = 6


def svg(width: int, height: int, body: str, defs: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
            f'height="{height}" viewBox="0 0 {width} {height}">'
            f'<defs>{defs}</defs>{body}</svg>')


def select_title() -> str:
    defs = '''<linearGradient id="gold" x2="0" y2="1">
      <stop stop-color="#fff782"/><stop offset="0.52" stop-color="#ffe02a"/>
      <stop offset="1" stop-color="#ffad12"/></linearGradient>'''
    body = ('<rect x="0.5" y="0.5" width="207" height="19" rx="1.6" '
            'fill="#a86b78" stroke="#d99495" stroke-width="0.7"/>'
            '<text x="16" y="15" textLength="174" lengthAdjust="spacingAndGlyphs" '
            'font-family="DejaVu Sans" font-weight="900" font-size="14" '
            'paint-order="stroke fill" stroke="#a62420" stroke-width="1.9" '
            'fill="url(#gold)">Escolha o personagem</text>')
    return svg(208, 20, body, defs)


def options_title() -> str:
    defs = '''<linearGradient id="gold" x2="0" y2="1"><stop stop-color="#fff4a4"/>
      <stop offset="0.55" stop-color="#ffe76e"/><stop offset="1" stop-color="#f3c55f"/>
      </linearGradient>'''
    body = ('<text x="1" y="19" textLength="126" lengthAdjust="spacingAndGlyphs" '
            'font-family="DejaVu Sans" font-weight="900" font-size="18" '
            'font-style="italic" paint-order="stroke fill" stroke="#b34753" '
            'stroke-width="1.7" fill="url(#gold)">Opções</text>')
    return svg(220, 25, body, defs)


def slots(gray: bool) -> str:
    top, bottom, stroke = (("#aeb7c3", "#798595", "#4f5b6b") if gray
                           else ("#ffffff", "#e4eaf2", "#708092"))
    defs = (f'<linearGradient id="face" x2="0" y2="1"><stop stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bottom}"/></linearGradient>')
    parts = []
    for i in range(4):
        x = 32 * i
        parts.append(f'<rect x="{x+2}" y="3" width="29" height="28" rx="2.2" '
                     'fill="#344a5a" opacity="0.5"/>')
        parts.append(f'<rect x="{x+1}" y="1" width="29" height="29" rx="2.2" '
                     f'fill="url(#face)" stroke="{stroke}" stroke-width="0.7"/>')
        parts.append(f'<path d="M{x+3} 4H{x+27}" stroke="#fff" stroke-width="0.6" '
                     'opacity="0.65"/>')
    return svg(128, 32, "".join(parts), defs)


def command_panel() -> str:
    defs = '''<linearGradient id="panel" x2="0" y2="1"><stop stop-color="#466982"/>
      <stop offset="1" stop-color="#243b58"/></linearGradient>
      <linearGradient id="active" x2="0" y2="1"><stop stop-color="#fff773"/>
      <stop offset="1" stop-color="#f5a21c"/></linearGradient>'''
    body = '''<rect x="2" y="2" width="108" height="52" rx="6" fill="#14283b"/>
      <rect x="1" y="1" width="108" height="52" rx="6" fill="url(#panel)"
        stroke="#48d8e8" stroke-width="1.2"/>
      <path d="M7 12H103" stroke="#85e4ec" stroke-width="0.6" opacity="0.8"/>
      <text x="56" y="9.5" text-anchor="middle" font-family="DejaVu Sans"
        font-weight="900" font-size="6.8" fill="#efffff">COMANDO</text>
      <text x="56" y="22" text-anchor="middle" font-family="DejaVu Sans"
        font-weight="900" font-size="10.5" fill="#dee6ed">FÁCIL</text>
      <rect x="7" y="25" width="98" height="15" rx="3" fill="#183149"
        stroke="#e5a13a" stroke-width="0.7"/>
      <text x="56" y="36.7" text-anchor="middle" font-family="DejaVu Sans"
        font-weight="900" font-size="12.2" paint-order="stroke fill"
        stroke="#ad3b1c" stroke-width="0.8" fill="url(#active)">NORMAL</text>
      <text x="56" y="49.5" text-anchor="middle" font-family="DejaVu Sans"
        font-weight="900" font-size="9.5" fill="#d2dbe6">MISTO</text>'''
    return svg(112, 56, body, defs)


def icon_base(inner: str) -> str:
    return svg(36, 21, '<rect x="2" y="1" width="31" height="18" rx="2.5" '
               'fill="#738291" opacity="0.55"/><rect x="1" y="0.7" '
               'width="31" height="18" rx="2.5" fill="#f4f7fb" '
               'stroke="#aab5c2" stroke-width="0.7"/>' + inner)


def drum_icon() -> str:
    return icon_base('''<ellipse cx="16.5" cy="7" rx="8.4" ry="3.2" fill="#a6b4c0"
      stroke="#455664" stroke-width="0.8"/><path d="M8.1 7V13.5 Q16.5 18 24.9 13.5V7"
      fill="#728494" stroke="#435360" stroke-width="0.8"/>
      <ellipse cx="16.5" cy="7" rx="6.3" ry="1.65" fill="#eaf2f6"/>
      <path d="M8.8 12.6Q16.5 16.5 24.2 12.6" fill="none" stroke="#d6e4eb"
      stroke-width="0.7"/>''')


def money_icon() -> str:
    return icon_base('''<path d="M6 7.5h5l3-3 2.2 1.4-2.2 4.3 5.8 2.2-1.3 2.2-6.5-1.7-3.2.5z"
      fill="#6d7e89" stroke="#35434d" stroke-width="0.65"/>
      <path d="M20 4.5Q27 2 28 8L29 14Q25 17 20 14L19 9Z" fill="#d6e3ea"
      stroke="#5f6d79" stroke-width="0.8"/>
      <text x="24" y="13.2" text-anchor="middle" font-family="DejaVu Sans"
      font-weight="900" font-size="8.4" fill="#657889">$</text>''')


def selection_badges() -> str:
    """Two columns by seven rows, matching the original 44x28-cell atlas."""
    ink = "#8f9ca5"
    symbols = [
        # Drum; three flames.
        '<ellipse cx="22" cy="10" rx="10" ry="4" fill="#d5dfe6" stroke="#74838d" stroke-width="1"/>'
        '<path d="M12 10v7q10 6 20 0v-7" fill="#9dabb4" stroke="#74838d" stroke-width="1"/>'
        '<ellipse cx="22" cy="10" rx="7.5" ry="2.2" fill="#ecf2f5"/>',
        '<path d="M9 21q-4-5 2-12l2-5q1 5 4 8 5 5 1 9z M21 21q-4-5 2-12l2-5q1 5 4 8 5 5 1 9z M33 21q-4-5 2-12l2-5q1 5 4 8 5 5 1 9z"/>'
        '',
        # Cash; self-love badge.
        '<path d="M7 10h8l3-4 2 1-1 5 6 2-2 3-7-2-3 3H7z"/>'
        '<path d="M27 8q8-2 9 3l-2 10h-10l-2-9z" fill="#cbd5dc" stroke="#82919a" stroke-width="1"/>'
        '<text x="29" y="19" text-anchor="middle" font-size="10" font-weight="900" fill="#7e8c95">$</text>',
        '<text x="22" y="19" text-anchor="middle" font-size="10.5" font-weight="900" '
        'font-family="DejaVu Sans" letter-spacing="-0.8" fill="#88959e">I♥ME</text>',
        # Connected links; turntable/arrow.
        '<g fill="none" stroke="#8f9ca5" stroke-width="4.6" stroke-linecap="round">'
        '<path d="M10 16l8-8 7 7"/><path d="M20 17l7-7 7 7"/></g>',
        '<path d="M11 8h23l-5-3m5 3-5 3" fill="none" stroke="#8f9ca5" '
        'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="22" cy="19" r="5"/><circle cx="22" cy="19" r="2" fill="#f4f7fb"/>',
        # Music booklet; skull.
        '<rect x="9" y="5" width="26" height="19" rx="2" fill="#e7edf1" '
        'stroke="#8f9ca5" stroke-width="1.3"/><path d="M15 10v8m0-8 7-2v8m0-8 7-2v8" '
        'fill="none" stroke="#8f9ca5" stroke-width="1.4"/>'
        '<circle cx="14" cy="18" r="2"/><circle cx="21" cy="16" r="2"/>',
        '<path d="M10 12q1-9 12-9t12 9q0 7-4 8v4H14v-4q-4-1-4-8z"/>'
        '<circle cx="17" cy="14" r="3" fill="#f4f7fb"/><circle cx="27" cy="14" r="3" fill="#f4f7fb"/>'
        '<path d="M20 20h4m-10 3h16" stroke="#f4f7fb" stroke-width="1.2"/>',
        # Ten-point badge; cocktail.
        '<ellipse cx="22" cy="14" rx="15" ry="10" fill="none" stroke="#8f9ca5" '
        'stroke-width="1.5"/><text x="22" y="20" text-anchor="middle" '
        'font-family="DejaVu Serif" font-size="16" font-weight="700">10</text>',
        '<path d="M9 7h26L23 19h-2z M22 19v4m-7 1h14" fill="none" '
        'stroke="#8f9ca5" stroke-width="1.7" stroke-linecap="round"/>'
        '<path d="M30 8l4-5" stroke="#8f9ca5" stroke-width="1.2"/>'
        '<circle cx="33" cy="5" r="2.5" fill="#aab6be"/>',
        # Female silhouette; unknown badge.
        '<circle cx="22" cy="7.5" r="4.5"/><path d="M17 12h10l4 9H13z M18 20v5m8-5v5" '
        'fill="#8f9ca5" stroke="#8f9ca5" stroke-width="2.3"/>',
        '<circle cx="22" cy="14" r="10.5" fill="none" stroke="#8f9ca5" '
        'stroke-width="1.5"/><text x="22" y="21" text-anchor="middle" '
        'font-family="DejaVu Sans" font-size="19" font-weight="800">?</text>',
        # Dancing figure; empty badge.
        '<circle cx="22" cy="6" r="3.5"/><path d="M18 11l7 2-1 7-4-1z"/>'
        '<path d="M18 12l-7 4m14-3 8-4m-10 10-7 5m8-5 7 5" fill="none" '
        'stroke="#8f9ca5" stroke-width="3.4" stroke-linecap="round"/>',
        '',
    ]
    parts = []
    for row in range(7):
        for col in range(2):
            x, y = col * 44, row * 28
            clip_id = f"badge_face_{row}_{col}"
            parts.append(f'<g transform="translate({x},{y})">'
                         # The game places a 40x24 selection frame over this
                         # atlas. Keep the card face inside that frame; the
                         # previous 41x25 face started down/right of it.
                         f'<defs><clipPath id="{clip_id}">'
                         '<rect x="0.5" y="0.5" width="40" height="24" rx="3"/>'
                         '</clipPath></defs>'
                         '<rect x="1.4" y="1.4" width="40" height="24" rx="3" '
                         'fill="#7e8b91" opacity="0.55"/>'
                         '<rect x="0.5" y="0.5" width="40" height="24" rx="3" '
                         'fill="#f5f7fa" stroke="#aebbc4" stroke-width="0.7"/>'
                         f'<g clip-path="url(#{clip_id})">'
                         f'<g fill="{ink}" font-family="DejaVu Sans" '
                         'transform="translate(1.8 0.7) scale(0.92)">'
                         f'{symbols[row * 2 + col]}</g></g></g>')
    return svg(88, 196, "".join(parts))


def selection_pointer() -> str:
    body = '''<path d="M2 14 24 11 39 4 58 8 85 6 73 13 94 16 67 20 46 24
      25 18Z" fill="#111b2a" stroke="#080d16" stroke-width="1.2"/>
      <path d="M7 14 27 11 43 6 57 10 80 9 66 14 86 16 62 18 45 22
      25 16Z" fill="#d62032" stroke="#6e1524" stroke-width="0.8"/>
      <text x="45" y="19.8" text-anchor="middle" font-family="DejaVu Sans"
        font-size="18" font-weight="900" font-style="italic" paint-order="stroke fill"
        stroke="#121523" stroke-width="1.5" fill="#ffe536">1P</text>'''
    return svg(96, 28, body)


def selection_marker() -> str:
    body = '''<rect x="1" y="1" width="39" height="22" rx="2" fill="none"
      stroke="#f7f9fa" stroke-width="2"/>
      <rect x="40.5" y="1" width="18" height="10" rx="1.3" fill="#d93774"
      stroke="#812a62" stroke-width="0.7"/>
      <text x="49.5" y="9" text-anchor="middle" font-family="DejaVu Sans"
      font-size="7.5" font-weight="900" fill="white">1P</text>
      <rect x="40.5" y="12" width="18" height="10" rx="1.3" fill="#634cbd"
      stroke="#3e3383" stroke-width="0.7"/>
      <text x="49.5" y="20" text-anchor="middle" font-family="DejaVu Sans"
      font-size="7.5" font-weight="900" fill="white">2P</text>'''
    return svg(60, 24, body)


DESIGNS = {
    "select_title": select_title(),
    "options_title": options_title(),
    "slot_white": slots(False),
    "slot_gray": slots(True),
    "command_panel": command_panel(),
    "icon_drum": drum_icon(),
    "icon_money": money_icon(),
    "selection_badges": selection_badges(),
    "selection_pointer": selection_pointer(),
    "selection_marker": selection_marker(),
}

ORIGINAL_MENU_NAMES = (
    "main_menu_selected", "main_menu_other",
    "main_menu_full_muted", "main_menu_full_bright",
)


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name in ORIGINAL_MENU_NAMES:
        entry = next(item for item in manifest["assets"] if item["name"] == name)
        width, height = entry["source_dimensions"]
        target = ROOT / "assets/remaster" / entry["asset"]
        original = DUMPS / entry["texture"]
        if image_size(original) != (width, height):
            raise ValueError(f"unexpected menu texture dimensions: {original}")
        upscale(original, target, 4, "XBR", width, height,
                alpha_filter="RobidouxSharp")
        entry["scale"] = 4
        print(f"{name}: original lettering {width * 4}x{height * 4}")
    for name, markup in DESIGNS.items():
        entry = next(item for item in manifest["assets"] if item["name"] == name)
        width, height = entry["source_dimensions"]
        target = ROOT / "assets/remaster" / entry["asset"]
        source = ASSETS / f"{name}.svg"
        source.write_text(markup + "\n", encoding="utf-8")
        entry["scale"] = SCALE
        subprocess.run(["rsvg-convert", "--width", str(width * SCALE),
                        "--height", str(height * SCALE), "--output", str(target),
                        str(source)], check=True)
        print(f"{name}: {width * SCALE}x{height * SCALE}")
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")


if __name__ == "__main__":
    main()
