#!/usr/bin/env bash
# Abre Bust A Groove 2 direto no jogo, em tela cheia, sem o launcher.
#   ./jogar.sh                   tela cheia sem bordas
#   ./jogar.sh --qhd             renderização interna QHD (1440p)
#   ./jogar.sh --4k              renderização interna 4K (2160p)
#   ./jogar.sh --qhd --janela    QHD interno em janela (tamanho na opção Display)
#   ./jogar.sh --exclusivo       tela cheia exclusiva
#   ./jogar.sh --leve            iluminação moderna na versão leve (placas fracas)
#   ./jogar.sh --classico        sem a iluminação moderna (mais leve)
#   ./jogar.sh --moderno         com a iluminação moderna (já é o padrão)
# Idioma: o escolhido no launcher; force com PSX_LANG=pt_br ./jogar.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE=--fullscreen
MODERNO=1
PRESET=bag2_modern.pfx
QUALITY=""
for ARG in "$@"; do
    case "$ARG" in
        --janela) MODE=--windowed ;;
        --exclusivo) MODE=--exclusive-fullscreen ;;
        --qhd) QUALITY=1440p ;;
        --4k) QUALITY=4k ;;
        --classico) MODERNO=0 ;;
        --moderno) MODERNO=1 ;;
        --leve) MODERNO=1; PRESET=bag2_modern_leve.pfx ;;
        *) echo "uso: $0 [--janela|--exclusivo] [--qhd|--4k] [--moderno|--leve|--classico]" >&2; exit 2 ;;
    esac
done
# O executável usa uma cópia empacotada do game.toml no build. A variável
# mantém as texturas sem filtro também antes de atualizar essa cópia.
export PSX_TEXTURE_FILTER="${PSX_TEXTURE_FILTER:-0}"
# A GPU processa os comandos em paralelo com a emulação. Uma única imagem
# pendente limita a latência adicional de um jogo de ritmo.
export PSX_RENDER_THREAD="${PSX_RENDER_THREAD:-1}"
export PSX_RENDER_THREAD_FRAMES="${PSX_RENDER_THREAD_FRAMES:-1}"
export PSX_PRESENT_THREAD="${PSX_PRESENT_THREAD:-0}"
# Sem gravar um replay a cada partida: a cada 60 quadros a gravação resume o
# estado do jogo, e só isso custa uns 2 ms de CPU nesse quadro. A versão
# instalada também não grava. PSX_REPLAY_RECORD_BOOT=1 ./jogar.sh grava.
export PSX_REPLAY_RECORD_BOOT="${PSX_REPLAY_RECORD_BOOT:-0}"
# Recorte de faces com a geometria precisa do PGXP. Sem ele o jogo decide
# frente/verso pelo triângulo arredondado para pixels inteiros e, nos
# triângulos quase de perfil (rosto, boca, cabelo), desenha faces viradas do
# avesso que piscam a cada quadro, como uma tremulação dos vértices.
# Vale também no --classico, porque corrige a geometria e não a iluminação.
export PSX_PGXP_CULLING="${PSX_PGXP_CULLING:-1}"
# Iluminação moderna ligada por padrão. As quedas de FPS que a tinham
# desligado vinham do cache de texturas HD, já corrigido
# (patches/psxrecomp-hd-composition-cache.diff). --classico desliga.
if [[ "$MODERNO" == 1 ]]; then
    export PSX_POST_SHADER="${PSX_POST_SHADER-$ROOT/postfx/modern/$PRESET}"
    export PSX_PGXP_DEPTH="${PSX_PGXP_DEPTH:-1}"
else
    export PSX_POST_SHADER="" PSX_PGXP_DEPTH=0
fi
if [[ -n "$QUALITY" ]]; then
    export PSX_INTERNAL_RESOLUTION="$QUALITY"
else
    export PSX_INTERNAL_RESOLUTION="${PSX_INTERNAL_RESOLUTION:-4x}"
fi
exec "$ROOT/build-release/Bust_A_Groove_2_Recompiled" --no-launcher "$MODE" \
    --game "$ROOT/game.toml" \
    --disc "$ROOT/Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue"
