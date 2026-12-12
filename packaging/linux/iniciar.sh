#!/usr/bin/env bash
# Abre o jogo. No modo jogo (Steam Deck/Bazzite) ele mostra sozinho a tela
# feita para controle; no desktop, use --couch para vê-la.
cd "$(dirname "$(readlink -f "$0")")"
exec ./Bust_A_Groove_2_Recompiled "$@"
