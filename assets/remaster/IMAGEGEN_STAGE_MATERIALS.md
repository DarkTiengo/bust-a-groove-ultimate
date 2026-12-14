# Materiais de destaque dos cenários

Estas três artes foram criadas com a ferramenta integrada `image_gen`. Elas são
fontes de detalhe; os construtores mantêm a composição, as dimensões de 4× e
o alfa das texturas originais. Refaça os lotes nesta ordem, com o disco legal
e os dumps já capturados:

```sh
python3 tools/build_stage_kitty_floor.py
python3 tools/build_stage_object_textures.py
python3 tools/build_stage_shorty_pages.py
python3 tools/build_stage_heat_pages.py
python3 tools/build_stage_sushi_main.py
python3 tools/build_stage_sushi_pages.py
python3 tools/build_stage_liquids.py
```

Instale os respectivos manifestos com `tools/install_remaster_portraits.py`.
`stage_objects/` reutiliza os três uploads mais recentes do piso da Kitty-N;
`stage_sushi_pages/` copia as duas páginas da barraca de `stage_sushi_main/`.
O A/B no jogo e as limitações estão descritos em `docs/DESENVOLVIMENTO.md`.

## Folhagem da Jungle Tours

Arquivo: `source/shorty_foliage_generated.png`.

```text
Use case: stylized-concept
Asset type: seamless material detail for an upscaled late-1990s rhythm game jungle stage, to be blended into existing tree canopy and distant forest textures.
Primary request: a dense, edge-to-edge tropical foliage texture with many small individually readable leaves and vines, varied leaf shapes and sizes, primarily deep emerald, lime and olive green with a few warm brown branch glimpses.
Style/medium: crisp hand-painted arcade game environment texture, vivid saturated colors, clean edges, fine leaf veins and clustered highlights, no photorealism.
Composition/framing: flat front-facing orthographic material tile, uniform detail across the full square image, repeatable borders. No sky, horizon, ground, characters, signs, flowers or text.
Lighting/mood: even bright daylight with subtle leaf shading.
Constraints: no large isolated objects, no logos, no lettering, no borders, no frame, no perspective.
```

## Metal oxidado do Heat

Arquivo: `source/heat_rust_generated.png`.

```text
Use case: stylized-concept
Asset type: repeatable fine-detail material for enlarged textures of a late-1990s arcade game's industrial stage.
Primary request: dark oxidized steel with warm copper-brown rust, dense fine directional scuffs, rubbed metallic edges, tiny scratches, mottled patches and subtle surface pitting.
Style/medium: crisp hand-painted game texture, colorful but restrained, readable at small size, no photorealistic scene.
Composition/framing: flat orthographic square material tile, evenly distributed small-scale details, repeatable edges, no objects, no perspective.
Color palette: deep brown-red, dark charcoal, muted copper highlights. Avoid bright orange lava or flame.
Constraints: no text, no symbols, no rivets, no large graphic elements, no border.
```

## Madeira da barraca do Sushi Planet

Arquivo: `source/sushi_wood_generated.png`.

```text
Use case: stylized-concept
Asset type: repeatable wood material detail for an upscaled late-1990s arcade game's Sushi Planet wooden market booth.
Primary request: warm reddish-brown lacquered wood with clearly readable fine grain, gentle lengthwise lines, subtle tool marks and uneven varnish, rich but restrained surface detail.
Style/medium: clean hand-painted arcade environment material, saturated warm brown, fine detail sized for game texture blending, no photorealistic scene.
Composition/framing: flat orthographic square material tile with vertical grain across the full image, repeatable edges, evenly lit.
Constraints: no planks, furniture, food, text, icons, borders or large knots.
```
