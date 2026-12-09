#!/usr/bin/env python3
"""Build keyboard versions of Bust A Groove 2's button icons from the local disc.

While player 1 plays on the keyboard the runtime replaces the Cross, Circle,
Square and Triangle icons with keycaps showing the key bound to each button
(keybinds.ini; X, S, Z and A by default). This tool draws one keycap per
letter and digit for every icon, reusing the icon's own palette indices, so
each key keeps the colour of the button it stands for. The arrows stay: on the
keyboard they are the arrow keys.

The output, translations/keyboard_prompts.toml, is derived from the game's
artwork and is ignored by version control.

    python3 tools/keyboard_prompts.py                # write the table
    python3 tools/keyboard_prompts.py --preview DIR  # zoomed PNGs (keys XSZA)
"""

import argparse
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from translate_images import CUE, DiscReader, Tim4, render_mask  # noqa: E402

OUTPUT = ROOT / "translations" / "keyboard_prompts.toml"
KEYS = string.ascii_uppercase + string.digits

# Icon boxes in TIM pixels: (button, x0, y0, x1, y1). Each style names the
# palette indices of the icon: keycap border, keycap face, letter, and the
# letter height in pixels.
SHEETS = {
    # Menu prompts (options, memory card): dark disc, light symbol.
    "menu": {
        "source": ("dfs", 11, 2),
        "icons": [("cross", 0, 0, 20, 14), ("circle", 0, 14, 20, 28),
                  ("triangle", 0, 28, 20, 42)],
        "style": {"cross": (8, 4, 14), "circle": (8, 4, 14), "triangle": (8, 4, 14)},
        "letter": 9, "inset": 2, "depth": 0,
    },
    # Dance commands during a song: small sequence icons and the large
    # finishing-button icons. Symbol-only shapes: outer edge + bright core.
    "stage_small": {
        "source": ("dfs", 8, 1),
        "icons": [("circle", 216, 64, 237, 77), ("cross", 129, 77, 148, 89),
                  ("triangle", 182, 77, 203, 89), ("square", 204, 77, 224, 90)],
        "style": {"circle": (11, 7, 11), "square": (11, 7, 11),
                  "cross": (15, 12, 15), "triangle": (15, 12, 15)},
        "letter": 8, "inset": 1, "depth": 1, "bold": 1,
    },
    "stage_large": {
        "source": ("dfs", 8, 1),
        "icons": [("circle", 200, 96, 240, 119), ("cross", 201, 120, 240, 143),
                  ("triangle", 201, 144, 240, 167), ("square", 201, 168, 239, 191)],
        "style": {"circle": (11, 7, 11), "square": (11, 7, 11),
                  "cross": (15, 12, 15), "triangle": (15, 12, 15)},
        "letter": 14, "inset": 6, "depth": 2, "bold": 1,
    },
}


def keycap(w, h, key, border, face, ink, letter, inset, depth, bold=0):
    """Palette indices (0 = transparent) of a w x h keycap showing `key`."""
    x0, x1 = inset, w - inset            # key body spans x0..x1-1
    y0, y1 = 0, h
    radius = 2 if h < 16 else 4
    px = [[0] * w for _ in range(h)]

    def inside(x, y):
        if not (x0 <= x < x1 and y0 <= y < y1):
            return False
        dx = max(x0 + radius - x, 0, x - (x1 - 1 - radius))
        dy = max(y0 + radius - y, 0, y - (y1 - 1 - radius))
        return dx * dx + dy * dy <= radius * radius + 1

    for y in range(h):
        for x in range(w):
            if inside(x, y):
                edge = not all(inside(x + dx, y + dy)
                               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                # A thicker bottom edge reads as the side of a key.
                side = depth and y >= y1 - 1 - depth
                px[y][x] = border if edge or side else face
    mask = render_mask(key, letter, bold=bold)
    mw = len(mask[0])
    face_h = h - depth
    lx = x0 + (x1 - x0 - mw + 1) // 2
    ly = (face_h - letter + 1) // 2
    for y, row in enumerate(mask):
        for x, on in enumerate(row):
            if on and 0 <= lx + x < w and 0 <= ly + y < h:
                px[ly + y][lx + x] = ink
    return px


def halfword_hex(rows):
    return bytes(row[i] | (row[i + 1] << 4) for row in rows
                 for i in range(0, len(row), 2)).hex()


def build(reader, previews=None):
    entries = []
    for name, sheet in SHEETS.items():
        tim = Tim4(reader.member(sheet["source"]))
        for button, x0, y0, x1, y1 in sheet["icons"]:
            hx0, hx1 = x0 // 4, (x1 + 3) // 4
            src = [row[hx0 * 4:hx1 * 4] for row in tim.px[y0:y1]]
            border, face, ink = sheet["style"][button]
            variants = {}
            for key in KEYS:
                cap = keycap(x1 - x0, y1 - y0, key, border, face, ink,
                             sheet["letter"], sheet["inset"], sheet["depth"],
                             sheet.get("bold", 0))
                rep = [list(r) for r in src]
                for y in range(y1 - y0):
                    for x in range(x1 - x0):
                        rep[y][x0 - hx0 * 4 + x] = cap[y][x]
                variants[key] = rep
            entries.append({
                "name": f"{name} {button}", "button": button,
                "x": tim.x + hx0, "y": tim.y + y0, "w": hx1 - hx0, "h": y1 - y0,
                "src": src, "keys": variants,
            })
        if previews:
            px = [list(r) for r in tim.px]
            for e in entries[-len(sheet["icons"]):]:
                key = {"cross": "X", "circle": "S", "square": "Z", "triangle": "A"}[e["button"]]
                ox = (e["x"] - tim.x) * 4
                oy = e["y"] - tim.y
                for y, row in enumerate(e["keys"][key]):
                    px[oy + y][ox:ox + len(row)] = row
            ys = [i[2] for i in sheet["icons"]] + [i[4] for i in sheet["icons"]]
            xs = [i[1] for i in sheet["icons"]] + [i[3] for i in sheet["icons"]]
            crop = lambda p: [r[min(xs):max(xs)] for r in p[min(ys):max(ys)]]
            for tag, data in (("orig", tim.px), ("keys", px)):
                view = Tim4.__new__(Tim4)
                view.palette, view.px = tim.palette, crop(data)
                view.w, view.h = len(view.px[0]), len(view.px)
                view.png(Path(previews) / f"{name}_{tag}.png", scale=8,
                         palette=sheet.get("preview_palette", 0))
    return entries


def write_table(entries, path):
    lines = [
        "# Generated by tools/keyboard_prompts.py from the local disc. Do not",
        "# distribute: the pixels are derived from the game's artwork.",
        "schema = 1",
        "",
    ]
    for e in entries:
        lines += [
            f"# {e['name']}",
            "[[key_patch]]",
            f'button = "{e["button"]}"',
            f"x = {e['x']}",
            f"y = {e['y']}",
            f"w = {e['w']}",
            f"h = {e['h']}",
            f'src_hex = "{halfword_hex(e["src"])}"',
            "[key_patch.keys]",
        ]
        lines += [f'{k} = "{halfword_hex(v)}"' for k, v in e["keys"].items()]
        lines.append("")
    path.write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--cue", type=Path, default=CUE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--preview", type=Path, help="write zoomed PNGs here")
    args = parser.parse_args()
    if args.preview:
        args.preview.mkdir(parents=True, exist_ok=True)
    reader = DiscReader(args.cue)
    try:
        entries = build(reader, args.preview)
    finally:
        reader.close()
    write_table(entries, args.output)
    print(f"{len(entries)} icon(s) x {len(KEYS)} keys -> {args.output}")


if __name__ == "__main__":
    main()
