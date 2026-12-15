#!/usr/bin/env bash
# Instalador do Bust A Groove 2 Recompiled (Linux, Steam Deck, Bazzite).
# Não pede senha: instala só para o usuário atual.
#   ./BustAGroove2-linux.run                 com janelas (ou perguntas no terminal)
#   ./BustAGroove2-linux.run --sim           sem perguntas
#     --disco ARQUIVO.cue|.bin|.chd já deixa o disco escolhido
#     --steam                    cria o atalho na Steam
#     --pasta PASTA              onde instalar
set -euo pipefail
NOME="Bust A Groove 2"
ID="bust-a-groove-2-recompiled"
EXE="Bust_A_Groove_2_Recompiled"
DADOS="${XDG_DATA_HOME:-$HOME/.local/share}"
DESTINO="$DADOS/BustAGroove2"
SIM=0; DISCO=""; STEAM=0
while [[ $# -gt 0 ]]; do
    case "$1" in
        --sim) SIM=1 ;;
        --steam) STEAM=1 ;;
        --disco) DISCO="$(realpath -- "${2:?falta o arquivo}")"; shift ;;
        --pasta) DESTINO="$(realpath -m -- "${2:?falta a pasta}")"; shift ;;
        -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "opção desconhecida: $1" >&2; exit 2 ;;
    esac
    shift
done

UI=texto
if [[ $SIM == 0 && -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    if command -v kdialog >/dev/null; then UI=kdialog
    elif command -v zenity >/dev/null; then UI=zenity; fi
fi
[[ $UI != texto || -t 0 ]] || SIM=1
aviso() { case $UI in
    kdialog) kdialog --title "$NOME" --msgbox "$1" ;;
    zenity) zenity --info --title "$NOME" --width 420 --text "$1" ;;
    *) printf '%s\n' "$1" ;; esac; }
erro() { case $UI in
    kdialog) kdialog --title "$NOME" --error "$1" ;;
    zenity) zenity --error --title "$NOME" --width 420 --text "$1" ;;
    *) printf 'ERRO: %s\n' "$1" >&2 ;; esac; exit 1; }
pergunta() { [[ $SIM == 0 ]] || return 1
    case $UI in
    kdialog) kdialog --title "$NOME" --yesno "$1" ;;
    zenity) zenity --question --title "$NOME" --width 420 --text "$1" ;;
    *) local r; read -r -p "$1 [s/N] " r; [[ "$r" == [sSyY]* ]] ;; esac; }
escolhe_disco() { case $UI in
    kdialog) kdialog --title "Disco do jogo" --getopenfilename "$HOME" "Disco de PlayStation (*.cue *.bin *.chd)" ;;
    zenity) zenity --file-selection --title "Disco do jogo" --file-filter="Disco de PlayStation | *.cue *.bin *.chd" ;;
    *) local r; read -r -p "Caminho do .cue, .bin ou .chd (vazio para depois): " r; printf '%s' "${r/#\~/$HOME}" ;; esac; }

[[ "$(uname -m)" == x86_64 ]] || erro "Este jogo precisa de um computador x86-64."
if [[ -z "$DISCO" && ! -f "$DESTINO/settings.toml" ]] &&
   pergunta "O jogo precisa do seu disco americano (SLUS-01159) em .cue, .bin ou .chd. Quer apontar o arquivo agora? (Dá para fazer depois, com o controle.)"; then
    DISCO="$(escolhe_disco || true)"
fi
[[ -z "$DISCO" || -f "$DISCO" ]] || erro "Não achei o arquivo $DISCO"

# Numa atualização, ajustes, mods e saves do jogador ficam como estão.
mkdir -p "$DESTINO"
[[ -w "$DESTINO" ]] || erro "Sem permissão para escrever em $DESTINO"
MANTER=()
for f in mods/state.toml; do [[ ! -e "$DESTINO/$f" ]] || MANTER+=("--exclude=./$f"); done
rm -rf "$DESTINO/mods/texture-packs/SLUS-01159/replacements" "$DESTINO/mods/bundled"
LINHA="$(awk '/^__DADOS__$/ { print NR + 1; exit }' "$0")"
tail -n +"$LINHA" "$0" | tar -xz -C "$DESTINO" "${MANTER[@]}" || erro "A cópia dos arquivos falhou (disco cheio?)."

if [[ -n "$DISCO" ]]; then
    c="${DISCO//\\/\\\\}"; c="${c//\"/\\\"}"
    if [[ ! -f "$DESTINO/settings.toml" ]]; then
        cp "$DESTINO/settings.default.toml" "$DESTINO/settings.toml"
        [[ "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" != pt* ]] ||
            sed -i 's/^language = .*/language = "pt_br"/' "$DESTINO/settings.toml"
    fi
    awk -v linha="path = \"${c//\\/\\\\}\"" '
        /^\[/ { if (dentro && !feito) { print linha; feito = 1 } dentro = ($0 == "[disc]") }
        dentro && /^path[ =]/ { print linha; feito = 1; next }
        { print }
        END { if (!feito) { if (!dentro) print "\n[disc]"; print linha } }
    ' "$DESTINO/settings.toml" > "$DESTINO/settings.novo" && mv "$DESTINO/settings.novo" "$DESTINO/settings.toml"
fi

APPS="$DADOS/applications"; mkdir -p "$APPS" "$DADOS/icons/hicolor/512x512/apps"
cp "$DESTINO/icone.png" "$DADOS/icons/hicolor/512x512/apps/$ID.png"
ATALHO="$APPS/$ID.desktop"
cat > "$ATALHO" <<DESKTOP
[Desktop Entry]
Type=Application
Name=$NOME
Comment=Jogo de ritmo, versão recompilada
Exec="$DESTINO/iniciar.sh"
Path=$DESTINO
Icon=$ID
Terminal=false
Categories=Game;
Actions=controle;

[Desktop Action controle]
Name=Abrir na tela de controle
Exec="$DESTINO/iniciar.sh" --couch
DESKTOP
chmod +x "$ATALHO"
command -v update-desktop-database >/dev/null && update-desktop-database -q "$APPS" 2>/dev/null || true

EXTRA=""
if command -v steam >/dev/null || [[ -d "$HOME/.steam" ]]; then
    [[ $STEAM == 1 ]] || { pergunta "Adicionar o jogo à Steam, para abrir pelo modo jogo?" && STEAM=1; } || true
    if [[ $STEAM == 1 ]]; then
        # O mesmo pedido que o menu "Adicionar à Steam" do SteamOS/Bazzite faz.
        if command -v steamos-add-to-steam >/dev/null; then
            steamos-add-to-steam "$ATALHO" >/dev/null 2>&1 || STEAM=2
        else
            url="$(printf '%s' "$ATALHO" | od -An -v -tx1 | tr -d ' \n' | sed 's/../%&/g')"
            touch /tmp/addnonsteamgamefile
            xdg-open "steam://addnonsteamgame/$url" >/dev/null 2>&1 || STEAM=2
        fi
        if [[ $STEAM == 1 ]]; then EXTRA=$'\n\nPedi à Steam para criar o atalho: confirme em Biblioteca > Não Steam.'
        else EXTRA=$'\n\nNão consegui falar com a Steam. Nela, use Jogos > Adicionar um jogo não Steam e marque "'"$NOME"'".'; fi
    fi
fi
aviso "Instalado em $DESTINO

Abra pelo menu de aplicativos: $NOME.$EXTRA"
exit 0
__DADOS__
