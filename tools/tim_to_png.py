#!/usr/bin/env python3
"""Preview 4/8/16-bit PlayStation TIM images without external dependencies."""

import argparse
import struct
import zlib
from pathlib import Path


def u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def psx_color(value):
    if value == 0:
        return (0, 0, 0, 0)
    red = value & 31
    green = (value >> 5) & 31
    blue = (value >> 10) & 31
    return (red * 255 // 31, green * 255 // 31, blue * 255 // 31, 255)


def section(data, pos):
    if pos + 12 > len(data):
        raise ValueError("truncated TIM section")
    size = u32(data, pos)
    if size < 12 or pos + size > len(data):
        raise ValueError("invalid TIM section size")
    x, y, width_words, height = struct.unpack_from("<HHHH", data, pos + 4)
    pixels = data[pos + 12 : pos + size]
    if len(pixels) != width_words * height * 2:
        raise ValueError("TIM section dimensions do not match its data")
    return (x, y, width_words, height, pixels), pos + size


def decode_tim(data, palette_index=0):
    if len(data) < 8 or data[:4] != b"\x10\x00\x00\x00":
        raise ValueError("not a TIM image")
    flags = u32(data, 4)
    mode = flags & 7
    if mode not in (0, 1, 2):
        raise ValueError("only 4/8/16-bit TIM images are supported")
    pos = 8
    palette = None
    if flags & 8:
        (_, _, _, _, palette_bytes), pos = section(data, pos)
        colors_per_palette = 16 if mode == 0 else 256 if mode == 1 else 0
        if not colors_per_palette or len(palette_bytes) % (colors_per_palette * 2):
            raise ValueError("invalid TIM palette")
        count = len(palette_bytes) // (colors_per_palette * 2)
        if not 0 <= palette_index < count:
            raise ValueError(f"palette index must be between 0 and {count - 1}")
        start = palette_index * colors_per_palette * 2
        palette = [psx_color(u16(palette_bytes, start + 2 * i)) for i in range(colors_per_palette)]
    elif mode in (0, 1):
        raise ValueError("indexed TIM image has no palette")
    (x, y, width_words, height, raw), pos = section(data, pos)
    width = width_words * (4 if mode == 0 else 2 if mode == 1 else 1)
    if width == 0 or height == 0:
        raise ValueError("TIM contains a palette but no drawable pixels")
    rgba = bytearray()
    if mode == 0:
        for byte in raw:
            rgba.extend(palette[byte & 15])
            rgba.extend(palette[byte >> 4])
    elif mode == 1:
        for byte in raw:
            rgba.extend(palette[byte])
    else:
        for i in range(0, len(raw), 2):
            rgba.extend(psx_color(u16(raw, i)))
    if len(rgba) != width * height * 4:
        raise ValueError("decoded TIM image has the wrong size")
    return width, height, bytes(rgba)


def png_chunk(kind, payload):
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def encode_png(width, height, rgba):
    rows = b"".join(b"\x00" + rgba[y * width * 4 : (y + 1) * width * 4] for y in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(rows, 9))
        + png_chunk(b"IEND", b"")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--palette", type=int, default=0)
    args = parser.parse_args()
    width, height, rgba = decode_tim(args.source.read_bytes(), args.palette)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(encode_png(width, height, rgba))
    print(f"wrote {width}x{height} PNG to {args.output}")


if __name__ == "__main__":
    main()
