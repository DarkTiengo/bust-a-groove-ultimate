#!/usr/bin/env bash
# Abre Bust A Groove 2 direto no jogo, em tela cheia, sem o launcher.
#   ./jogar.sh                   tela cheia sem bordas
#   ./jogar.sh --qhd             renderização interna QHD (1440p)
#   ./jogar.sh --4k              renderização interna 4K (2160p)
#   ./jogar.sh --qhd --janela    QHD interno em janela (tamanho na opção Display)
#   ./jogar.sh --exclusivo       tela cheia exclusiva
#   ./jogar.sh --xbr             força a suavização dos menus e fontes
#   ./jogar.sh --rapido          filtro Stable 3D (menos trabalho para a GPU)
# Idioma: o escolhido no launcher; force com PSX_LANG=pt_br ./jogar.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE=--fullscreen
QUALITY=""
for ARG in "$@"; do
    case "$ARG" in
        --janela) MODE=--windowed ;;
        --exclusivo) MODE=--exclusive-fullscreen ;;
        --qhd) QUALITY=1440p ;;
        --4k) QUALITY=4k ;;
        --xbr) export PSX_TEXTURE_FILTER=3 ;;
        --rapido) export PSX_TEXTURE_FILTER=2 ;;
        *) echo "uso: $0 [--janela|--exclusivo] [--qhd|--4k] [--xbr|--rapido]" >&2; exit 2 ;;
    esac
done
# O executável usa uma cópia empacotada do game.toml no build. A variável
# garante o filtro atual mesmo antes de recompilar essa cópia.
export PSX_TEXTURE_FILTER="${PSX_TEXTURE_FILTER:-3}"
if [[ -n "$QUALITY" ]]; then
    export PSX_INTERNAL_RESOLUTION="$QUALITY"
fi
exec "$ROOT/build-release/Bust_A_Groove_2_Recompiled" --no-launcher "$MODE" \
    --game "$ROOT/game.toml" \
    --disc "$ROOT/Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue"
