#!/usr/bin/env python3
"""Build Sushi Planet pages, including crops of the high-res Comet neon signs."""

import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from install_remaster_portraits import png_header
from upscale_texture_pack import image_size, upscale


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "build-release/mods/texture-packs/SLUS-01159"
SOURCE = ROOT / "assets/remaster/source/sushi_pages"
OUT = ROOT / "assets/remaster/stage_sushi_pages"
MANIFEST = ROOT / "assets/remaster/stage_sushi_pages_manifest.json"
SCALE = 4

PAGES = {
    16: "texpage-P4-0CBFD50716D2B125-F9E81828454B0B9C-64x256-0-84-92x58-P1-15.png",
    33: "texpage-P4-2AD16E5A9EDAEBE8-7641AEBF5999414B-64x256-0-56-56x56-P0-15.png",
    34: "texpage-P4-342D1AA96B438FE2-FBC219C6065BA3CA-64x256-0-0-208x31-P0-15.png",
    56: "texpage-P4-560CABD2C1723A12-E6E41FB7761FA2DB-64x256-0-153-144x68-P1-15.png",
    75: "texpage-P4-731A62B0D4289AA6-939942ADABF42D64-64x256-0-80-256x143-P0-15.png",
    80: "texpage-P4-82BA381A4B01BB45-87E62821C1A5DD25-64x256-0-67-160x187-P0-15.png",
    81: "texpage-P4-82BA381A4B01BB45-BB6674740FE6F03A-64x256-0-67-160x187-P0-15.png",
    111: "texpage-P4-AC4AE867278046FA-B56672E59E29EAB2-64x256-136-160-64x31-P0-15.png",
    116: "texpage-P4-AFBAD98ADA5FE874-E7FF935B9C0FD140-64x256-56-56-56x56-P0-15.png",
    119: "texpage-P4-B14638CB84368795-42B0147A8371A79D-64x256-4-220-108x36-P0-8.png",
    124: "texpage-P4-B5E54C295126B18C-905A1CC90AE6A70C-64x256-96-48-40x31-P0-15.png",
    129: "texpage-P4-B840D460CCC78019-A4965BAE657E638C-64x256-136-128-48x31-P0-15.png",
    136: "texpage-P4-C5E0E84B3544E482-F6EC442675661DD5-64x256-156-72-100x180-P0-15.png",
    138: "texpage-P4-CC7A1D2CDF77A529-139235650D7D1A06-64x256-88-160-48x31-P0-15.png",
    141: "texpage-P4-D0FDFD084474D367-EA311CFC5C403320-64x256-0-36-128x47-P1-15.png",
    152: "texpage-P4-DC3BA726E3922A6D-F565EF639E1D0E6F-64x256-0-96-256x159-P0-15.png",
    157: "texpage-P4-DEF4060487FF5686-A18FE042172BC2F6-64x256-140-2-96x60-P0-15.png",
    158: "texpage-P4-E65E549E6CA7E4A2-C4A9208818FABEE8-64x256-0-1-208x55-P0-15.png",
    159: "texpage-P4-E7924C6DEA1F47B3-00A540EE2883D429-64x256-160-83-96x62-P1-15.png",
    168: "texpage-P4-F1E1BFF1109C9322-FBC219C6065BA3CA-64x256-32-0-176x31-P0-15.png",
    169: "texpage-P4-F239C0D38F96A0C1-390AA03484AD3BAC-64x256-192-56-64x23-P0-15.png",
    170: "texpage-P4-F3127DDF0DEDFB15-30C5485254E2FC89-64x256-156-146-100x110-P0-15.png",
    171: "texpage-P4-F3127DDF0DEDFB15-BB6674740FE6F03A-64x256-156-146-100x110-P0-15.png",
    177: "texpage-P4-F6C585DFED8DA085-DEF1D903A441B53B-64x256-76-211-40x18-P0-14.png",
    178: "texpage-P4-FB5AF1389265F8C3-E7FF935B9C0FD140-64x256-56-56-200x128-P0-15.png",
    183: "texpage-P8-699F4326F18B0BB7-346FD11AC6ED58FF-128x256-0-0-186x60-P0-235.png",
}

NAMES = {
    16: "painel_iluminado", 33: "piso_lateral", 34: "comida_balcao_a",
    56: "parede_fundo", 75: "panorama_noturno", 80: "logo_neon_aceso",
    81: "logo_neon_apagado", 111: "barraca_a",
    116: "textura_verde_lateral", 119: "detalhes_verdes",
    124: "barraca_b", 129: "barraca_c", 136: "detalhes_estrutura",
    138: "barraca_d", 141: "pedra_balcao", 152: "panorama_azul",
    157: "guarda_sol_esquerdo", 158: "cobertura_balcao",
    159: "guarda_sol_direito", 168: "comida_balcao_b",
    169: "barraca_e",
    170: "placa_sushino_acesa", 171: "placa_sushino_apagada",
    177: "detalhe_decorativo", 178: "atlas_verde", 183: "miniatura_selecao",
}

# These pages contain the same pixels as already curated upload replacements.
# Copying their output keeps them identical wherever the renderer selects a
# page instead of the corresponding upload.
CURATED_UPLOAD = {
    16: "texupload-P4-5007C63394CEDBB6-F9E81828454B0B9C-64x256-0-84-92x58-P1-15.png",
    56: "texupload-P4-5007C63394CEDBB6-E6E41FB7761FA2DB-64x256-0-153-144x68-P1-15.png",
    141: "texupload-P4-5007C63394CEDBB6-EA311CFC5C403320-64x256-0-36-128x47-P1-15.png",
}

GUITAR_PAGE_PALETTE = {80: "87E62821C1A5DD25", 81: "BB6674740FE6F03A"}
SUSHINO_PAGE_PALETTE = {170: "30C5485254E2FC89", 171: "BB6674740FE6F03A"}
PAGE_SCALE = {80: 16, 81: 16, 170: 12, 171: 12}
COMET_NEON = ROOT / "assets/remaster/stage_comet_guitar_neon"


def detail_color(base: Path, source: Path, target: Path, style: str) -> None:
    """Add small, color-aware material detail without changing the PS1 alpha."""
    w, h = image_size(base)
    rgb = bytearray(subprocess.check_output([
        "magick", str(base), "-alpha", "off", "-depth", "8", "RGB:-"]))
    if len(rgb) != w*h*3:
        raise ValueError(f"unexpected RGB size: {base}")
    for y in range(h):
        for x in range(w):
            p = (y*w+x)*3
            r, g, b = rgb[p:p+3]
            if style == "stone":
                if 24 < r < 180 and abs(r-g) < 17 and abs(g-b) < 17:
                    # Thin, directional chips continue the texture's own
                    # grey streaks, including at its repeated tile edges.
                    grain = (((x*37+y*131) ^ (x*y*17)) & 7)-3
                    streak = 2*math.sin(y/13 + math.sin(x/53))
                    d = round(grain*.55 + streak)
                    rgb[p:p+3] = bytes(max(0, min(255, c+d)) for c in (r,g,b))
            elif style == "green":
                if g > 25 and g > r*1.18 and g > b*1.10:
                    # Fine fibres and highlights give the seaweed-themed
                    # surfaces texture while preserving their native palette.
                    fibre = math.sin((x + 4*math.sin(y/23))/12)
                    grain = (((x*13+y*29) ^ (x*y*3)) & 7)-3
                    d = round(fibre*2.5 + grain*.5)
                    rgb[p:p+3] = bytes((max(0,min(255,r+d//3)),
                                        max(0,min(255,g+d)),
                                        max(0,min(255,b+d//3))))
            elif style == "food":
                if max(r,g,b) > 45:
                    # Restrained specular grain follows the existing food
                    # colors; the sprite silhouette and arrangement stay put.
                    grain = (((x*19+y*11) ^ (x*y*5)) & 15)-7
                    d = round(grain*.27)
                    rgb[p:p+3] = bytes(max(0,min(255,c+d)) for c in (r,g,b))
            elif style == "city":
                if r > 35 and r > g*1.1 and r > b*1.15:
                    # Sparse warm glints break up the distant PS1 light blobs
                    # without moving any sign or changing the city silhouette.
                    glint = 7 if ((x*37+y*43) % 127 < 2) else 0
                    d = round(1.5*math.sin(x/9+y/21)) + glint
                    rgb[p:p+3] = bytes((max(0,min(255,r+d)),
                                        max(0,min(255,g+d//2)), b))
    with tempfile.TemporaryDirectory(prefix="bag2-sushi-rgb-") as directory:
        tmp = Path(directory)
        color = tmp / "color.png"
        alpha = tmp / "alpha.png"
        with subprocess.Popen(["magick", "-size", f"{w}x{h}", "-depth", "8",
                               "RGB:-", str(color)], stdin=subprocess.PIPE) as process:
            process.communicate(rgb)
            if process.returncode:
                raise RuntimeError("failed to write remastered RGB")
        subprocess.run(["magick", str(source), "-alpha", "extract", "-filter",
                        "Point", "-resize", "400%", str(alpha)], check=True)
        subprocess.run(["magick", str(color), str(alpha), "-alpha", "off",
                        "-compose", "CopyOpacity", "-composite", "-strip",
                        "-define", "png:color-type=6", f"PNG32:{target}"], check=True)


def build_one(page: int) -> None:
    name = PAGES[page]
    source, target = SOURCE/name, OUT/name
    if page in GUITAR_PAGE_PALETTE:
        palette = GUITAR_PAGE_PALETTE[page]
        full = COMET_NEON / ("texupload-P4-DF399F50D0440C6B-" + palette +
                             "-64x256-0-0-160x254-P0-15.png")
        if not full.is_file():
            raise FileNotFoundError(f"build stage_comet_guitar_neon first: {full}")
        scale = PAGE_SCALE[page]
        subprocess.run(["magick", str(full), "-crop",
                        f"{160*scale}x{187*scale}+0+{67*scale}", "+repage",
                        "-strip", "-define", "png:color-type=6",
                        f"PNG32:{target}"], check=True)
        return
    if page in SUSHINO_PAGE_PALETTE:
        palette = SUSHINO_PAGE_PALETTE[page]
        full = COMET_NEON / ("texupload-P4-5007C63394CEDBB6-" + palette +
                             "-64x256-156-146-100x110-P0-15.png")
        if not full.is_file():
            raise FileNotFoundError(f"build stage_comet_guitar_neon first: {full}")
        shutil.copyfile(full, target)
        return
    if page in CURATED_UPLOAD:
        reference = ROOT/"assets/remaster/stage_sushi_main"/CURATED_UPLOAD[page]
        if not reference.is_file():
            raise FileNotFoundError(f"build stage_sushi_main first: {reference}")
        shutil.copyfile(reference, target)
        return
    if page in (116, 168):
        parent, x = (178, 0) if page == 116 else (34, 32)
        width, height = image_size(source)
        subprocess.run(["magick", str(OUT/PAGES[parent]), "-crop",
                        f"{width*SCALE}x{height*SCALE}+{x*SCALE}+0", "+repage",
                        "-strip", "-define", "png:color-type=6", f"PNG32:{target}"], check=True)
        return
    width, height = image_size(source)
    with tempfile.TemporaryDirectory(prefix="bag2-sushi-page-") as directory:
        base = Path(directory)/"base.png"
        upscale(source, base, SCALE, "RobidouxSharp", width, height)
        if page == 33:
            detail_color(base, source, target, "stone")
        elif page in (119, 136, 158, 177, 178):
            detail_color(base, source, target, "green")
        elif page == 34:
            detail_color(base, source, target, "food")
        elif page in (75, 152):
            detail_color(base, source, target, "city")
        else:
            # Neon signs and the stage thumbnail need crisp original lettering.
            # Keep their color and arrangement instead of repainting the text.
            subprocess.run(["magick", str(base), "-unsharp", "0x0.65+0.35+0.02",
                            "-strip", "-define", "png:color-type=6",
                            f"PNG32:{target}"], check=True)


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for page, name in PAGES.items():
        source, dump = SOURCE/name, PACK/"dumps"/name
        if not source.is_file():
            raise FileNotFoundError(f"missing captured original: {source}")
        dump.parent.mkdir(parents=True, exist_ok=True)
        if dump.exists() and dump.read_bytes() != source.read_bytes():
            raise ValueError(f"captured original differs from pack dump: {dump}")
        if not dump.exists():
            shutil.copyfile(source, dump)
    # Parent pages must be completed before their matching UV crops.
    for page in sorted(PAGES, key=lambda p: p in (116, 168)):
        build_one(page)
    assets = []
    for page, name in PAGES.items():
        size = image_size(SOURCE/name)
        target = OUT/name
        scale = PAGE_SCALE.get(page, SCALE)
        if image_size(target) != (size[0]*scale, size[1]*scale) or png_header(target)[2] != 6:
            raise ValueError(f"invalid RGBA page: {target}")
        entry = {"name": f"sushi_{NAMES[page]}",
                 "asset": f"stage_sushi_pages/{name}",
                 "source_dimensions": list(size), "texture": name}
        if scale != SCALE:
            entry["scale"] = scale
        assets.append(entry)
    MANIFEST.write_text(json.dumps({"game_serial": "SLUS-01159", "scale": SCALE,
                                    "assets": assets}, indent=2)+"\n", encoding="utf-8")
    return len(assets)


if __name__ == "__main__":
    print(f"built={build()} Sushi Planet texture pages (base {SCALE}x, neon 16x/12x)")
