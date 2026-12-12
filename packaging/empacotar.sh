#!/usr/bin/env bash
# Gera os instaladores em dist/:
#   packaging/empacotar.sh            Linux e Windows
#   packaging/empacotar.sh linux      só um deles
# Uso pessoal: os pacotes levam código e arte derivados do jogo. Não publique.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG="$ROOT/packaging"; DIST="$ROOT/dist"; NAME=Bust_A_Groove_2_Recompiled
[[ $# -gt 0 ]] || set -- linux windows
for T in "$@"; do
    "$PKG/build.sh" "$T"
    STAGE="$DIST/stage-$T"; rm -rf "$STAGE"
    if [[ "$T" == linux ]]; then
        "$PKG/stage.sh" "$DIST/build-linux" "$NAME" "$STAGE"
        OUT="$DIST/BustAGroove2-linux.run"
        "$PKG/linux/montar.sh" "$STAGE" "$OUT"
    else
        "$PKG/stage.sh" "$DIST/build-windows" "$NAME.exe" "$STAGE"
        OUT="$DIST/BustAGroove2-windows.exe"
        D=(docker run --rm --user "$(id -u):$(id -g)" -v "$ROOT:$ROOT" -w "$PKG/windows" bag2-build-windows)
        "${D[@]}" x86_64-w64-mingw32-strip "$STAGE/$NAME.exe"
        # Nenhuma DLL que não venha com o Windows.
        if "${D[@]}" x86_64-w64-mingw32-objdump -p "$STAGE/$NAME.exe" | grep "DLL Name" |
            grep -iE "libgcc|libstdc|winpthread|SDL|zlib"; then echo "DLL externa no .exe" >&2; exit 1; fi
        "${D[@]}" makensis -V2 -INPUTCHARSET UTF8 "-DORIGEM=$STAGE" "-DSAIDA=$OUT" instalador.nsi
    fi
    (cd "$DIST" && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256")
    ls -lh "$OUT"
done
