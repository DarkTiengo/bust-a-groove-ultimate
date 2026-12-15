#!/usr/bin/env bash
# Junta a pasta pronta (stage.sh) e o instalador num único .run.
#   packaging/linux/montar.sh PASTA SAIDA.run
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE="$1"; OUT="$2"; NAME=Bust_A_Groove_2_Recompiled
"${STRIP:-strip}" "$STAGE/$NAME"
cp "$AQUI/../icone.png" "$AQUI/iniciar.sh" "$AQUI/desinstalar.sh" "$STAGE/"
chmod +x "$STAGE/$NAME" "$STAGE/"*.sh
{ cat "$AQUI/instalador.sh"; tar -C "$STAGE" --owner=0 --group=0 -czf - .; } > "$OUT.tmp"
chmod +x "$OUT.tmp"; mv "$OUT.tmp" "$OUT"
