#!/usr/bin/env bash
# Monta a pasta do jogo pronta para instalar, a partir de um build.
#   packaging/stage.sh PASTA_DO_BUILD EXECUTAVEL PASTA_DE_SAIDA
# Nunca entram: imagem do disco, BIOS da Sony, saves ou ajustes pessoais.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$1"; EXE="$2"; OUT="$3"
PACK="${TEXTURE_PACK:-$ROOT/build-release/mods/texture-packs/SLUS-01159/replacements}"
[[ -d "$PACK" ]] || PACK="$ROOT/dist/pack-local/SLUS-01159/replacements"
[[ -f "$BUILD/$EXE" ]] || { echo "falta $BUILD/$EXE" >&2; exit 1; }
[[ -d "$PACK" ]] || { echo "falta o pacote de texturas em $PACK" >&2; exit 1; }
[[ ! -e "$OUT" ]] || { echo "$OUT já existe" >&2; exit 1; }

mkdir -p "$OUT/bios" "$OUT/mods/texture-packs/SLUS-01159" "$OUT/translations" "$OUT/licenses"
cp "$BUILD/$EXE" "$OUT/"
[[ ! -f "$BUILD/$EXE.execution.json" ]] || cp "$BUILD/$EXE.execution.json" "$OUT/"
cp -r "$BUILD/assets" "$OUT/assets"
cp -r "$ROOT/postfx" "$OUT/postfx"
cp "$BUILD/bios/openbios.bin" "$BUILD/bios/OpenBIOS.LICENSE" "$OUT/bios/"
cp -r "$BUILD/mods/bundled" "$OUT/mods/bundled"
cp -r "$PACK" "$OUT/mods/texture-packs/SLUS-01159/replacements"
cp "$ROOT"/translations/*.toml "$OUT/translations/"
# O disco é escolhido pelo jogador; o resto do game.toml vale como está.
sed -e '/^disc = /d' "$ROOT/game.toml" > "$OUT/game.toml"
# HD ligado desde a primeira abertura; a pasta do pacote é a padrão do mod.
cat > "$OUT/mods/state.toml" <<'TOML'
format_version = 2

[[package]]
id = "psx.enhancement.hd-textures"

[[feature]]
package_id = "psx.enhancement.hd-textures"
id = "hd-textures"
enabled = true
[feature.values]
dump = "false"
replacements = "true"

# Não grava um replay a cada partida (encheria a pasta de saves).
[[package]]
id = "psx.integration.playable-replays"

[[feature]]
package_id = "psx.integration.playable-replays"
id = "playable-replays"
enabled = false
TOML
# Este nome também marca a raiz do jogo instalado (find_project_root).
cp "$ROOT/psxrecomp/LICENSE" "$OUT/licenses/psxrecomp-LICENSE"
cp "$ROOT/psxrecomp/PERMISSIONS.md" "$ROOT/psxrecomp/THIRD_PARTY_ATTRIBUTION.md" "$OUT/licenses/"
cp "$ROOT/recomp-ui/LICENSE" "$OUT/licenses/recomp-ui-LICENSE"
cp "$ROOT/packaging/LEIA-ME.txt" "$ROOT/packaging/settings.default.toml" "$OUT/"

# Trava: nada de mídia do jogo, BIOS comercial, saves ou caminhos desta máquina.
bad="$(find "$OUT" -type f \( -iname '*.cue' -o -iname '*.chd' -o -iname '*.iso' -o -iname '*.mcd' \
        -o -iname 'SCPH*' -o -iname 'settings.toml' -o -iname 'SLUS_*' \
        -o \( -iname '*.bin' ! -path '*/bios/openbios.bin' \) \) -print)"
[[ -z "$bad" ]] || { echo "arquivos que não podem ser distribuídos:" >&2; echo "$bad" >&2; exit 1; }
if grep -rIl --include='*.toml' --include='*.json' --include='*.txt' -e "$ROOT" "$OUT" | grep .; then
    echo "caminhos desta máquina no pacote (acima)" >&2; exit 1
fi
echo "pronto: $OUT ($(du -sh "$OUT" | cut -f1))"
