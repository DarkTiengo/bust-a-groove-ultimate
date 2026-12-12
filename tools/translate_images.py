#!/usr/bin/env python3
"""Build PT-BR versions of Bust A Groove 2 menu textures from the local disc.

The game draws its menu labels from 4-bit TIM images. This tool cuts the
letters out of those images, rebuilds Portuguese words with the same glyphs
(same palette indices, outline and shading) and writes a `vram_patch` table
for the runtime translation layer. The runtime checks the original pixels
before replacing them, so a different disc or revision is left untouched.

No game artwork is stored in the repository: the generated TOML is derived
from the user's disc and is ignored by version control.

    python3 tools/translate_images.py                 # write the table
    python3 tools/translate_images.py --inspect NAME  # print glyph segments
    python3 tools/translate_images.py --preview DIR   # zoomed PNGs (EN/PT)
"""

import argparse
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from inspect_disc import Disc  # noqa: E402
from tim_to_png import encode_png, psx_color, section, u16, u32  # noqa: E402

CUE = ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue"
OUTPUT = ROOT / "translations" / "bust2_ptbr_images.toml"


# --------------------------------------------------------------------------
# Disc access
# --------------------------------------------------------------------------

def bpe_decompress(src):
    """Byte-pair decoder for BUST2.BIN `BPE_` members (PSX-SPX, GROOVE type)."""
    if src[:4] != b"BPE_":
        raise ValueError("not a BPE_ file")
    end = int.from_bytes(src[4:8], "big")
    pos, out = 8, bytearray()
    while pos < end:
        left, right, code = list(range(256)), [0] * 256, 0
        while code < 256:
            count = src[pos]
            pos += 1
            if count > 127:
                code += count - 127
                count = 0
            if code == 256:
                break
            for _ in range(count + 1):
                left[code] = src[pos]
                pos += 1
                if left[code] != code:
                    right[code] = src[pos]
                    pos += 1
                code += 1
        size = int.from_bytes(src[pos:pos + 2], "big")
        pos += 2
        block_end, stack = pos + size, []
        while pos < block_end or stack:
            if stack:
                byte = stack.pop()
            else:
                byte = src[pos]
                pos += 1
            if left[byte] == byte:
                out.append(byte)
            else:
                stack.append(right[byte])
                stack.append(left[byte])
    return bytes(out)


def dfs_member(data, index):
    if data[:4] != b"DFS_":
        raise ValueError("not a DFS_ archive")
    offset, size = struct.unpack_from("<II", data, 8 + 8 * index)
    return data[offset:offset + size]


class DiscReader:
    def __init__(self, cue):
        self.disc = Disc(cue)
        self.record = next(i for i in self.disc.iso_records() if i["path"] == "BUST2.BIN;1")
        self.entries = self.disc.archive(self.record)
        self._bpe = {}

    def entry_bytes(self, entry):
        e = self.entries[entry]
        return self.disc.read(self.record["extent"], e["offset"], e["size"], self.record["size"])

    def member(self, source):
        kind, entry, child = source
        if kind == "dfs":
            e = self.entries[entry]
            c = e["children"][child]
            return self.disc.read(self.record["extent"], e["offset"] + c["offset"],
                                  c["size"], self.record["size"])
        if kind == "bpe":
            if entry not in self._bpe:
                self._bpe[entry] = bpe_decompress(self.entry_bytes(entry))
            return dfs_member(self._bpe[entry], child)
        raise ValueError(kind)

    def close(self):
        self.disc.close()


class Tim4:
    """A 4-bit TIM as a 2-D list of palette indices."""

    def __init__(self, data):
        flags = u32(data, 4)
        if data[:4] != b"\x10\x00\x00\x00" or flags & 7 != 0 or not flags & 8:
            raise ValueError("expected a 4-bit TIM with a palette")
        (_, _, pw, ph, pal), pos = section(data, 8)
        self.palette = [u16(pal, 2 * i) for i in range(pw * ph)]
        (self.x, self.y, self.ww, self.h, raw), _ = section(data, pos)
        self.w = self.ww * 4
        flat = [v for b in raw for v in (b & 15, b >> 4)]
        self.px = [flat[r * self.w:(r + 1) * self.w] for r in range(self.h)]

    def raw(self, px=None):
        px = px or self.px
        return bytes(row[i] | (row[i + 1] << 4) for row in px for i in range(0, self.w, 2))

    def png(self, path, px=None, scale=4, background=(64, 96, 160), palette=0):
        px = px or self.px
        pal = self.palette[palette * 16:palette * 16 + 16]
        rgba = bytearray()
        for row in px:
            line = bytearray()
            for v in row:
                r, g, b, a = psx_color(pal[v])
                if a == 0:
                    r, g, b = background
                line += bytes((r, g, b, 255)) * scale
            rgba += bytes(line) * scale
        Path(path).write_bytes(encode_png(self.w * scale, self.h * scale, bytes(rgba)))


# --------------------------------------------------------------------------
# Glyph cutting and word composition
# --------------------------------------------------------------------------

def fill_segments(tim, band, is_fill, cuts=()):
    y0, y1 = band
    cols = [any(is_fill(tim.px[y][x]) for y in range(y0, y1)) for x in range(tim.w)]
    segs, start = [], None
    for x, on in enumerate(cols + [False]):
        if on and start is None:
            start = x
        if (not on or x in cuts) and start is not None and x != start:
            segs.append((start, x - 1))
            start = x if on else None
    return segs


class Font:
    def __init__(self, tim, is_fill, margin=3, radius=4):
        self.tim, self.is_fill, self.margin, self.radius = tim, is_fill, margin, radius
        self.glyphs = {}

    def _owner_ok(self, x, y, band, seg):
        """Keep an outline pixel only when its nearest fill pixel is in `seg`."""
        tim, (y0, y1), best = self.tim, band, None
        for r in range(self.radius + 1):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < tim.w and y0 <= yy < y1 and self.is_fill(tim.px[yy][xx]):
                        d = dx * dx + dy * dy
                        inside = seg[0] <= xx <= seg[1]
                        if best is None or d < best[0] or (d == best[0] and inside):
                            best = (d, inside)
            if best:
                break
        return bool(best and best[1])

    def cut(self, name, band, seg):
        y0, y1 = band
        x0, x1 = seg[0] - self.margin, seg[1] + self.margin
        glyph = []
        for y in range(y0, y1):
            row = []
            for x in range(x0, x1 + 1):
                v = self.tim.px[y][x] if 0 <= x < self.tim.w else 0
                if v and not self._owner_ok(x, y, band, seg):
                    v = 0
                row.append(v)
            glyph.append(row)
        self.glyphs.setdefault(name, glyph)

    def compose(self, text, gap, space):
        """Return (rows, width) of `text`, letters overlapping their margins."""
        placed, x = [], 0
        for ch in text:
            if ch == " ":
                x += space
                continue
            glyph = self.glyphs[ch]
            if placed:
                x -= 2 * self.margin - gap
            placed.append((x, glyph))
            x += len(glyph[0])
        width = x
        height = len(next(iter(self.glyphs.values())))
        rows = [[0] * width for _ in range(height)]
        for gx, glyph in placed:
            for y, line in enumerate(glyph):
                for i, v in enumerate(line):
                    if v and 0 <= gx + i < width:
                        rows[y][gx + i] = max(rows[y][gx + i], v)
        return rows, width



def ink_extent(tim, band):
    y0, y1 = band
    xs = [x for x in range(tim.w) if any(tim.px[y][x] for y in range(y0, y1))]
    return (xs[0], xs[-1]) if xs else (0, -1)


# --------------------------------------------------------------------------
# Per-image recipes
# --------------------------------------------------------------------------
# glyphs: (band index, "labels", extra cut columns). One label per fill
# segment, in order; "_" is part of the word but not kept as a glyph, "#" is
# not part of the word (a cursor or other mark that must stay). lines: (band index, PT-BR text);
# the new word is centred on the original word, because the game draws each
# label as a sprite of the original width.

def threshold(n):
    return lambda v: v >= n


IMAGES = {
    "main_menu": dict(
        source=("dfs", 14, 1), is_fill=threshold(9),
        bands=[(r * 24, r * 24 + 24) for r in range(5)],
        glyphs=[(0, "1playergame", {134}), (1, "2__________", {134}), (2, "practice", {90}),
                (3, "danceview", {103}), (4, "options", {59})],
        derived={"j": ("i", "y", 7, 9, 11)},
        lines=[(0, "1 jogador"), (1, "2 jogadores"), (2, "treino"),
               (3, "ver danca"), (4, "opcoes")],
        gap=1, space=7),
    "options_menu": dict(
        source=("dfs", 11, 1), is_fill=threshold(0xB), margin=4,
        bands=[(r * 24, r * 24 + 24) for r in range(5)],
        glyphs=[(0, "optionmode", {61, 73}), (1, "soundoption", {189}),
                (2, "memorycard", ()), (3, "loadsave", {22, 114, 134, 151}),
                (4, "autosave#", {110, 148})],
        lines=[(0, "opcoes"), (1, "som"), (2, "cartao"), (3, "ler dados"),
               (4, "salvar")],
        gap=1, space=7, align="left"),   # screen titles start at the panel edge

    # ---- synthesised (bold font + the original colours, outline, shading) --
    "select_titles": dict(
        source=("bpe", 13, 4), is_fill=threshold(0xA),
        items=[dict(rect=(0, 0, 207, 19), text="Escolha a fase"),
               # The original second line uses only 11 of its 20 rows. Two
               # extra rows make the longer Portuguese label legible at 1x.
               dict(rect=(0, 20, 207, 39), text="Escolha o personagem", cap=13)]),
    "command_panel": dict(   # drawn whole, so words may use the panel width
        source=("bpe", 13, 10), is_fill=threshold(0xF),
        items=[dict(rect=(4, 1, 105, 10), text="COMANDO", pad=20, bold=1),
               dict(rect=(8, 13, 101, 23), text="FACIL", is_fill=threshold(0xD), pad=20, bold=1),
               dict(rect=(8, 41, 101, 52), text="MISTO", is_fill=lambda v: v == 8, pad=30, bold=1)]),
    "command_type_panel": dict(
        source=("bpe", 13, 9), is_fill=threshold(0xE),
        items=[dict(rect=(3, 0, 89, 7), text="TIPO DE COMANDO", pad=8, bold=1),
               dict(rect=(28, 25, 88, 34), text="MISTO", is_fill=threshold(0xA), pad=30, bold=1)]),
    "callouts": dict(
        source=("dfs", 8, 3), is_fill=threshold(9),
        items=[dict(rect=(0, 113, 163, 150), text="Empate"),  # "time!" stays: it is "Fever Time"
               dict(rect=(0, 151, 87, 183), text="Venceu"),
               dict(rect=(88, 151, 199, 185), text="Vai!"),
               dict(rect=(0, 189, 167, 222), text="Prontos?"),
               dict(rect=(0, 223, 109, 255), text="Voce"),
               # "You" and "Lose" are separate sprites
               dict(rect=(110, 223, 241, 255), text="Perdeu")]),
    "player_count": dict(
        source=("dfs", 8, 9), is_fill=threshold(7),
        # "1 Player" / "2 Player" announce the winner of a two-player match
        # ("... Win"); each line is one sprite, numeral included.
        items=[dict(rect=(0, 0, 239, 36), text="Jogador 1"),
               dict(rect=(0, 37, 239, 71), text="Jogador 2")]),
    "game_over": dict(
        source=("dfs", 8, 8), is_fill=threshold(2),
        items=[dict(rect=(0, 0, 91, 31), text="Fim de"),
               dict(rect=(93, 0, 183, 31), text="Jogo")]),
    "score": dict(
        source=("dfs", 10, 4), is_fill=lambda v: v in (4, 5),
        items=[dict(rect=(0, 120, 126, 141), text="Pontos")]),
    "memory_card_title": dict(
        source=("dfs", 11, 12), is_fill=threshold(0xA),
        items=[dict(rect=(0, 0, 247, 25), text="CARTAO DE MEMORIA")]),
    "cancel_button": dict(
        source=("dfs", 11, 4), is_fill=threshold(0xA),
        items=[dict(rect=(0, 0, 91, 7), text="CANCELAR", pad=10, bold=1)]),
    "exit_button": dict(
        source=("dfs", 11, 11), is_fill=threshold(0xA),
        items=[dict(rect=(0, 0, 91, 7), text="SAIR", bold=1)]),
    "toggles": dict(
        source=("dfs", 11, 7), is_fill=threshold(0xC), align="left",
        items=[dict(rect=(0, 0, 40, 7), text="LIG", bold=1),
               dict(rect=(0, 8, 47, 15), text="DESL", bold=1),
               dict(rect=(0, 24, 100, 31), text="ESTEREO", pad=12, bold=1),
               dict(rect=(0, 32, 50, 39), text="SIM", bold=1),
               dict(rect=(0, 40, 40, 47), text="NAO", pad=8, bold=1)]),
}


def derive_j(font, top, tail, shift, blend_from, copy_from):
    """`j` = the top of `top` (dot and stem) plus the descender of `tail`."""
    a, b = font.glyphs[top], font.glyphs[tail]
    glyph = [row[:] for row in a]
    for y in range(blend_from, len(glyph)):
        for x in range(len(glyph[0])):
            src = x + shift
            v = b[y][src] if 0 <= src < len(b[0]) else 0
            if y >= copy_from:
                glyph[y][x] = v
            elif v:
                glyph[y][x] = max(glyph[y][x], v)
    return glyph


def build(reader, name, recipe, log=print):
    tim = Tim4(reader.member(recipe["source"]))
    font = Font(tim, recipe["is_fill"], margin=recipe.get("margin", 3))
    bands = recipe["bands"]
    extents, keep = {}, {}
    for band_no, labels, cuts in recipe["glyphs"]:
        segs = fill_segments(tim, bands[band_no], recipe["is_fill"], set(cuts))
        letters = labels.replace(" ", "")
        if len(segs) != len(letters):
            raise SystemExit(f"{name}: band {band_no} has {len(segs)} segments "
                             f"{segs}, labels {letters!r}")
        word = [seg for label, seg in zip(letters, segs) if label != "#"]
        keep[band_no] = [(a - font.margin, b + font.margin)
                         for label, (a, b) in zip(letters, segs) if label == "#"]
        extents[band_no] = (max(0, word[0][0] - font.margin),
                            min(tim.w - 1, word[-1][1] + font.margin))
        for label, seg in zip(letters, segs):
            if label not in "_#":
                font.cut(label, bands[band_no], seg)
    for glyph_name, args in recipe.get("derived", {}).items():
        font.glyphs[glyph_name] = derive_j(font, *args)
    new = [row[:] for row in tim.px]
    for band_no, text, *spacing in recipe["lines"]:
        gap, space = spacing if spacing else (recipe["gap"], recipe["space"])
        y0, y1 = bands[band_no]
        left, right = extents.get(band_no) or ink_extent(tim, bands[band_no])
        rows, width = font.compose(text, gap, space)
        room = right - left + 1
        if width > room:
            raise SystemExit(f"{name}: {text!r} is {width}px, original is {room}px")
        x0 = left if recipe.get("align") == "left" else left + (room - width) // 2
        # Neighbouring sprites overlap a row or two into this band, so the new
        # word stays within the rows the original lettering used.
        inked = [y for y in range(y0, y1) if any(tim.px[y])]
        for y in range(y0, y1):
            for x in range(tim.w):   # clear the old word and its stray pixels
                if not any(a <= x <= b for a, b in keep.get(band_no, ())):
                    new[y][x] = 0
            if not inked[0] <= y <= inked[-1]:
                continue
            for i, v in enumerate(rows[y - y0]):
                new[y][x0 + i] = v
        log(f"{name}: {text!r} {width}/{room}px")
    return tim, new



# --------------------------------------------------------------------------
# Synthesised words (for fonts that lack the letters a translation needs)
# --------------------------------------------------------------------------
# The word is rendered with a bold TrueType font, scaled to the height of the
# original lettering, and painted with the original image's own palette
# indices: each pixel takes the index the original uses at the same signed
# distance from the letter edge (and, inside the letters, the same row, so
# vertical gradients survive). Outline thickness, shading and the panel
# background therefore come from the game's artwork.

SYNTH_FONT = next((path for path in (
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",           # Arch
    "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",      # Fedora
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",  # Debian, Ubuntu
    "/usr/share/fonts/truetype/LiberationSans-Bold.ttf",             # openSUSE
) if Path(path).is_file()), "Liberation-Sans-Bold")
SYNTH_RADIUS = 6
MAGICK = "magick" if shutil.which("magick") else "convert"   # ImageMagick 7 or 6


def render_mask(text, height, width=None, font=SYNTH_FONT, kerning=10, bold=0):
    import subprocess
    geometry = f"{width}x{height}!" if width else f"x{height}"
    data = subprocess.run(
        [MAGICK, "-background", "black", "-fill", "white", "-font", font,
         "-pointsize", "120", "-kerning", str(kerning), f"label:{text}",
         "-trim", "+repage", "-resize", geometry, "-threshold", "45%",
         "-depth", "8", "gray:-"], capture_output=True, check=True).stdout
    w = len(data) // height
    mask = [[data[y * w + x] > 127 for x in range(w)] for y in range(height)]
    for _ in range(bold):   # thicken small text by one pixel to the right
        mask = [[row[x] or (x > 0 and row[x - 1]) for x in range(w)] + [row[-1]]
                for row in mask]
        w += 1
    return mask


def signed_distance(mask, radius=SYNTH_RADIUS):
    """Rounded-up euclidean distance to the other class; + inside, - outside."""
    import math
    h, w = len(mask), len(mask[0])
    offsets = sorted((dx * dx + dy * dy, dx, dy)
                     for dy in range(-radius, radius + 1)
                     for dx in range(-radius, radius + 1) if dx or dy)
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            me, best = mask[y][x], radius + 1
            for d2, dx, dy in offsets:
                yy, xx = y + dy, x + dx
                other = mask[yy][xx] if 0 <= yy < h and 0 <= xx < w else False
                if other != me:
                    best = math.ceil(math.sqrt(d2))
                    break
            out[y][x] = best if me else -best
    return out


def synth_word(tim, rect, is_fill, text, cap=None, kerning=10, pad=0, bold=0, align="center"):
    from collections import Counter
    x0, y0, x1, y1 = rect
    region = [row[x0:x1 + 1] for row in tim.px[y0:y1 + 1]]
    h, w = len(region), len(region[0])
    fill = [[is_fill(v) for v in row] for row in region]
    rows = [y for y in range(h) if any(fill[y])]
    cols = [x for x in range(w) if any(fill[y][x] for y in range(h))]
    top, bottom = rows[0], rows[-1]
    dist = signed_distance(fill)
    by_d, by_row = {}, {}
    for y in range(h):
        for x in range(w):
            d, v = dist[y][x], region[y][x]
            by_d.setdefault(d, Counter())[v] += 1
            if d > 0:
                by_row.setdefault((d, y - top), Counter())[v] += 1
    border = Counter(region[0] + region[-1] + [r[0] for r in region] + [r[-1] for r in region])
    background = border.most_common(1)[0][0]

    def pick(counter, outside):
        # Outside the letters keep the outline wherever it covers 40% of the
        # pixels at that distance; the strict majority makes outlines thin.
        if outside:
            ink = Counter({k: n for k, n in counter.items() if k != background})
            if ink and ink.most_common(1)[0][1] >= 0.4 * sum(counter.values()):
                return ink.most_common(1)[0][0]
            return background
        return counter.most_common(1)[0][0]

    style = {k: pick(c, k < 0) for k, c in by_d.items()}
    row_style = {k: c.most_common(1)[0][0] for k, c in by_row.items()}
    ink_h = cap or (bottom - top + 1)
    # No wider than the original lettering, so it fits the game's sprite.
    outline = max([-k for k, v in style.items() if k < 0 and v != background] or [0])
    room = min(cols[-1] - cols[0] + 1 + (pad or 0), w - 2 * outline)
    mask = render_mask(text, ink_h, kerning=kerning, bold=bold)
    if len(mask[0]) > room:
        mask = render_mask(text, ink_h, width=room - bold, kerning=kerning, bold=bold)
    mw = len(mask[0])
    # Centre on the original word (the game positions the sprite for it).
    left = cols[0] if align == "left" else (cols[0] + cols[-1] + 1 - mw) // 2
    left = max(outline, min(w - outline - mw, left))
    vtop = top + ((bottom - top + 1) - ink_h) // 2
    new_fill = [[False] * w for _ in range(h)]
    for y in range(ink_h):
        for x in range(mw):
            if 0 <= vtop + y < h:
                new_fill[vtop + y][left + x] = mask[y][x]
    nd = signed_distance(new_fill)
    out = [[background] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            d = nd[y][x]
            if d > 0:
                ry = y - vtop + (vtop - top)
                v = row_style.get((d, ry))
                if v is None:
                    v = style.get(d) or style[max(k for k in style if k > 0)]
            else:
                v = style.get(d, background)
            out[y][x] = v
    return out, mw, room


def build_synth(reader, name, recipe, log=print):
    tim = Tim4(reader.member(recipe["source"]))
    new = [row[:] for row in tim.px]
    for item in recipe["items"]:
        rect, text = item["rect"], item["text"]
        out, width, room = synth_word(tim, rect, item.get("is_fill", recipe["is_fill"]), text,
                                      item.get("cap"), item.get("kerning", 10),
                                      item.get("pad"), item.get("bold", 0),
                                      recipe.get("align", "center"))
        x0, y0 = rect[0], rect[1]
        for y, row in enumerate(out):
            new[y0 + y][x0:x0 + len(row)] = row
        log(f"{name}: {text!r} {width}/{room}px")
    return tim, new

def write_table(patches, path):
    lines = [
        "# Generated by tools/translate_images.py from the local disc. Do not",
        "# distribute: the pixels are derived from the game's artwork.",
        "schema = 1",
        "",
    ]
    for name, tim, new in patches:
        lines += [
            f"# {name}",
            "[[vram_patch]]",
            f"x = {tim.x}",
            f"y = {tim.y}",
            f"w = {tim.ww}",
            f"h = {tim.h}",
            f'src_hex = "{tim.raw().hex()}"',
            f'pt_br_hex = "{tim.raw(new).hex()}"',
            "",
        ]
    path.write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cue", type=Path, default=CUE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--only", nargs="*", help="build only these images")
    parser.add_argument("--inspect", help="print fill segments of an image's bands")
    parser.add_argument("--preview", type=Path, help="write zoomed EN/PT PNGs here")
    args = parser.parse_args()

    reader = DiscReader(args.cue)
    try:
        if args.inspect:
            recipe = IMAGES[args.inspect]
            tim = Tim4(reader.member(recipe["source"]))
            for i, band in enumerate(recipe["bands"]):
                print(i, band, fill_segments(tim, band, recipe["is_fill"]))
            return
        patches = []
        for name, recipe in IMAGES.items():
            if args.only and name not in args.only:
                continue
            maker = build_synth if "items" in recipe else build
            tim, new = maker(reader, name, recipe)
            patches.append((name, tim, new))
            if args.preview:
                args.preview.mkdir(parents=True, exist_ok=True)
                tim.png(args.preview / f"{name}_en.png")
                tim.png(args.preview / f"{name}_pt.png", new)
        if not args.preview or not args.only:
            write_table(patches, args.output)
            print(f"{len(patches)} image patch(es) -> {args.output}")
    finally:
        reader.close()


if __name__ == "__main__":
    main()
