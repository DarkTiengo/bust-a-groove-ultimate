#!/usr/bin/env bash
# Capturas A/B da iluminação moderna (postfx/modern) na fase 1 com Heat.
#   tools/capture_lighting.sh [saida] [de] [ate] [cada]
# OFFSET=n atrasa os comandos e muda a fase: 7 Kitty-N, 13 Comet, 22 Strike, 45 Hiro.
# PRESET=bag2_modern_leve.pfx captura a versão leve.
# Gera <saida>/off (original), <saida>/on (iluminação) e <saida>/mask
# (depuração: vermelho = 3D, verde = efeitos aditivos, azul = profundidade).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
OUT="${1:-analysis/lighting_ab}"
FROM="${2:-6000}"; TO="${3:-14000}"; EVERY="${4:-250}"
EXE="build-release/Bust_A_Groove_2_Recompiled"
DISC="Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue"
export PSX_INTERNAL_RESOLUTION="${PSX_INTERNAL_RESOLUTION:-3x}"
INPUT="$(mktemp)"; trap 'rm -f "$INPUT"' EXIT
awk -v o="${OFFSET:-0}" '/^[0-9]/ {print $1 + o, $2}' tests/stage1_smoke.input > "$INPUT"
run() {
    local name="$1" shader="$2" depth="$3"
    mkdir -p "$OUT/$name"
    PSX_PGXP_DEPTH="$depth" PSX_POST_SHADER="$shader" "./$EXE" --no-launcher --renderer opengl \
        --game game.toml --disc "$DISC" \
        --capture-out "$OUT/$name" --capture-size "${CAPTURE_SIZE:-960x540}" \
        --capture-from "$FROM" --capture-to "$TO" --capture-every "$EVERY" \
        --input-script "$INPUT" --exit-at-frame "$((TO + 1))" \
        >"$OUT/$name.log" 2>&1
}
# "off" é o jogo como estava (sem buffer de profundidade); "on" liga o
# buffer de profundidade PGXP, que a oclusão de ambiente usa.
run off "" 0
run on "$ROOT/postfx/modern/${PRESET:-bag2_modern.pfx}" 1
if [[ "${MASK:-1}" == 1 ]]; then run mask "$ROOT/postfx/modern/debug_mask.pfx" 1; fi
echo "capturas em $OUT"
