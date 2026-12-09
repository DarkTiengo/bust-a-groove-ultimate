#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

EXE="build-release/Bust_A_Groove_2_Recompiled"
DISC="Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue"
if [[ ! -x "$EXE" ]]; then
    echo "Executable missing: $EXE" >&2
    exit 1
fi
if [[ ! -f "$DISC" ]]; then
    echo "Disc missing: $DISC" >&2
    exit 1
fi

if [[ $# -eq 0 ]]; then
    OUT="analysis/stage1_smoke"
    FROM=4550
    TO=6750
    EVERY=200
    EXIT=6850
elif [[ $# -eq 1 && "$1" == "--long" ]]; then
    OUT="analysis/stage1_long"
    FROM=7250
    TO=14250
    EVERY=1000
    EXIT=14350
else
    echo "Usage: $0 [--long]" >&2
    exit 2
fi

export PSX_INTERNAL_RESOLUTION="${PSX_INTERNAL_RESOLUTION:-1x}"
exec "./$EXE" --no-launcher --renderer software \
    --game game.toml --disc "$DISC" \
    --capture-out "$OUT" --capture-size 320x240 \
    --capture-from "$FROM" --capture-to "$TO" --capture-every "$EVERY" \
    --input-script tests/stage1_smoke.input --exit-at-frame "$EXIT"
