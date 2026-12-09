#!/usr/bin/env bash
# Abre Bust A Groove 2 direto no jogo, em tela cheia, sem o launcher.
#   ./jogar.sh            tela cheia sem bordas
#   ./jogar.sh --janela   em janela
#   ./jogar.sh --exclusivo  tela cheia exclusiva (muda a resolução do monitor)
# Idioma: o escolhido no launcher; force com PSX_LANG=pt_br ./jogar.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE=--fullscreen
case "${1:-}" in
    --janela) MODE=--windowed ;;
    --exclusivo) MODE=--exclusive-fullscreen ;;
    "") ;;
    *) echo "uso: $0 [--janela|--exclusivo]" >&2; exit 2 ;;
esac
exec "$ROOT/build-release/Bust_A_Groove_2_Recompiled" --no-launcher "$MODE" \
    --game "$ROOT/game.toml" \
    --disc "$ROOT/Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue"
