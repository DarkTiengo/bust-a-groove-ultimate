#!/usr/bin/env bash
# Remove o jogo e os atalhos. Os saves e os ajustes ficam na pasta.
set -euo pipefail
PASTA="$(dirname "$(readlink -f "$0")")"
DADOS="${XDG_DATA_HOME:-$HOME/.local/share}"; ID="bust-a-groove-2-recompiled"
[[ -f "$PASTA/Bust_A_Groove_2_Recompiled" && -f "$PASTA/licenses/psxrecomp-LICENSE" ]] ||
    { echo "Esta não parece ser a pasta do jogo: $PASTA" >&2; exit 1; }
rm -f "$DADOS/applications/$ID.desktop" "$DADOS/icons/hicolor/512x512/apps/$ID.png"
cd "$PASTA"
rm -rf assets bios licenses mods postfx translations
rm -f Bust_A_Groove_2_Recompiled Bust_A_Groove_2_Recompiled.execution.json game.toml \
      settings.default.toml LEIA-ME.txt icone.png iniciar.sh desinstalar.sh
echo "Removido. Saves e ajustes continuam em $PASTA"
echo "Se criou o atalho na Steam, remova-o pela própria Steam."
