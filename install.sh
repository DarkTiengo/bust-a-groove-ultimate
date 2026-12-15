#!/usr/bin/env bash
# Bust A Groove 2 Recompiled: build from your own disc and install (Linux).
# Compila a partir do seu disco e instala (Linux).
#
#   ./install.sh                      asks for what it needs / pergunta o que precisa
#   ./install.sh --disc FILE.cue      US disc, SLUS-01159 / disco americano
#                                     (.cue, .bin or/ou .chd)
#     --yes       no questions / sem perguntas
#     --steam     add a Steam shortcut / cria o atalho na Steam
#     --no-deps   do not install system packages / não instala pacotes do sistema
#     --system-tools  compilers and SDL3 from system packages instead of the
#                 prebuilt kit / compiladores e SDL3 do sistema em vez do kit pronto
#     --dir DIR   install folder / pasta de instalação
#     --jobs N    parallel compile jobs / compilações em paralelo
#
#   ./install.sh --uninstall          remove the game; keeps saves, asks about the rest
#                                     remove o jogo; mantém os saves, pergunta o resto
#     --purge     also saves, build files, disc copy, build kit and Distrobox container
#                 também saves, arquivos de compilação, cópia do disco, kit e Distrobox
set -euo pipefail
ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$ROOT"
[[ "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" == pt* ]] && PT=1 || PT=0
t() { if [[ $PT == 1 ]]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi; }
step() { printf '\n\033[1m==> %s\033[0m\n' "$(t "$1" "$2")"; }
die() { printf '\033[31m%s\033[0m\n' "$(t "$1" "$2")" >&2; exit 1; }

DISC=""; YES=0; STEAM=0; DEPS=1; DIR=""; JOBS=""; UNINSTALL=0; PURGE=0; KIT=1
while [[ $# -gt 0 ]]; do
    case "$1" in
        --disc|--dir|--jobs) [[ $# -ge 2 ]] || die "$1 needs a value" "falta o valor de $1"
            case "$1" in --disc) DISC="$(realpath -- "$2")" ;; --dir) DIR="$(realpath -m -- "$2")" ;; *) JOBS="$2" ;; esac
            shift ;;
        --yes) YES=1 ;;
        --steam) STEAM=1 ;;
        --no-deps) DEPS=0 ;;
        --system-tools) KIT=0 ;;
        --uninstall) UNINSTALL=1 ;;
        --purge) UNINSTALL=1; PURGE=1 ;;
        -h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) die "unknown option: $1" "opção desconhecida: $1" ;;
    esac
    shift
done
[[ -t 0 ]] || YES=1

# --- uninstall ------------------------------------------------------------------
if [[ $UNINSTALL == 1 ]]; then
    ask() {   # --purge: yes. --yes or no terminal: no. Otherwise ask, default no.
        [[ $PURGE == 0 ]] || return 0
        [[ $YES == 0 ]] || return 1
        local r; read -r -p "$(t "$1" "$2") [$(t y/N s/N)] " r; [[ "$r" == [sSyY]* ]]
    }
    DATA="${XDG_DATA_HOME:-$HOME/.local/share}"; ID="bust-a-groove-2-recompiled"
    GAME="${DIR:-$DATA/BustAGroove2}"
    step "Removing the game" "Removendo o jogo"
    if [[ -f "$GAME/desinstalar.sh" ]]; then
        bash "$GAME/desinstalar.sh" >/dev/null
    else
        rm -f "$DATA/applications/$ID.desktop" "$DATA/icons/hicolor/512x512/apps/$ID.png"
    fi
    command -v update-desktop-database >/dev/null && update-desktop-database -q "$DATA/applications" 2>/dev/null || true
    t "Game and menu shortcut removed." "Jogo e atalho do menu removidos."

    if [[ -d "$GAME" ]] && ask "Delete your saves and settings in $GAME too?" "Apagar também os saves e ajustes em $GAME?"; then
        # Only what the game writes there; anything else of yours stays.
        # Só o que o jogo grava lá; qualquer outro arquivo seu fica.
        rm -rf "$GAME/saves" "$GAME/overlay_cache" "$GAME/mods"
        rm -f "$GAME/settings.toml" "$GAME/settings.novo" "$GAME/input.ini" "$GAME/keybinds.ini" "$GAME/psx_crash.txt" "$GAME"/psx_*.json
        if rmdir "$GAME" 2>/dev/null; then t "Saves and settings deleted." "Saves e ajustes apagados."
        else t "Saves deleted; other files of yours in $GAME were kept." "Saves apagados; outros arquivos seus em $GAME foram mantidos."; fi
    elif [[ -d "$GAME" ]]; then
        t "Saves and settings kept in $GAME" "Saves e ajustes mantidos em $GAME"
    fi

    have=()
    for f in dist disc generated psxrecomp recomp-ui toolchain translations/bust2_ptbr_images.toml translations/keyboard_prompts.toml; do
        [[ ! -e "$ROOT/$f" ]] || have+=("$ROOT/$f")
    done
    if (( ${#have[@]} )); then
        size="$(du -sch "${have[@]}" 2>/dev/null | tail -1 | cut -f1)"
        if ask "Delete the build files in this folder ($size)?" "Apagar os arquivos de compilação nesta pasta ($size)?"; then
            rm -rf "${have[@]}" "$ROOT"/.disc.*
            t "Build files deleted." "Arquivos de compilação apagados."
        fi
    fi
    NAME="Bust A Groove 2 (USA)"
    if [[ -d "$ROOT/$NAME" ]] &&
       ask "Delete the copy of your disc in \"$NAME/\"? (Your original file is not touched.)" \
           "Apagar a cópia do seu disco em \"$NAME/\"? (O seu arquivo original não é mexido.)"; then
        rm -rf "${ROOT:?}/$NAME"
        t "Disc copy deleted." "Cópia do disco apagada."
    fi
    KITS="$DATA/retcomm/toolchains/cmake-clang-v1"
    if [[ -d "$KITS" ]]; then
        size="$(du -sh "$KITS" 2>/dev/null | cut -f1)"
        if ask "Delete the build kit in $KITS ($size)? Other PSXRecomp games may use it too." \
               "Apagar o kit de compilação em $KITS ($size)? Outros jogos do PSXRecomp podem usá-lo também."; then
            rm -rf "$KITS"; rmdir -p "$DATA/retcomm/toolchains" 2>/dev/null || true
            t "Build kit deleted." "Kit de compilação apagado."
        fi
    fi
    if command -v distrobox >/dev/null && distrobox list --no-color 2>/dev/null | grep -qw bag2-build &&
       ask "Delete the Distrobox container 'bag2-build' used to compile?" "Apagar o contêiner Distrobox 'bag2-build' usado na compilação?"; then
        distrobox rm --force bag2-build >/dev/null 2>&1 || true
        t "Container deleted." "Contêiner apagado."
    fi
    t "If you added the game to Steam, remove it there (right click > Manage > Remove non-Steam game shortcut)." \
      "Se adicionou o jogo à Steam, remova por lá (botão direito > Gerenciar > Remover atalho de jogo não Steam)."
    exit 0
fi

[[ "$(uname -m)" == x86_64 ]] || die "An x86-64 computer is required." "É preciso um computador x86-64."
[[ $EUID != 0 || -n "${container:-}" || -f /.dockerenv ]] || die "Do not run as root: the game installs for your user." "Não rode como root: o jogo é instalado para o seu usuário."
if [[ -z "$JOBS" ]]; then   # ~2 GB per job: the generated C files are large
    JOBS=$(( $(awk '/MemAvailable/ {print $2}' /proc/meminfo) / 2000000 ))
    (( JOBS <= $(nproc) )) || JOBS="$(nproc)"
    (( JOBS >= 1 )) || JOBS=1
fi

# --- disc -------------------------------------------------------------------
NAME="Bust A Groove 2 (USA)"; LOCAL="$ROOT/$NAME/$NAME.cue"
if [[ -z "$DISC" && ! -f "$LOCAL" ]]; then
    [[ $YES == 0 ]] || die "Use --disc FILE.cue (or .bin/.chd)" "Use --disc ARQUIVO.cue (ou .bin/.chd)"
    read -r -p "$(t "Path to your disc (.cue, .bin or .chd): " "Caminho do seu disco (.cue, .bin ou .chd): ")" DISC
    DISC="${DISC/#\~/$HOME}"; DISC="${DISC#[\'\"]}"; DISC="${DISC%[\'\"]}"
    DISC="$(realpath -- "$DISC")"
fi
[[ -z "$DISC" || -f "$DISC" ]] || die "File not found: $DISC" "Arquivo não encontrado: $DISC"
case "${DISC,,}" in ""|*.cue|*.bin|*.chd) ;; *) die "Give the .cue, .bin or .chd file." "Aponte o arquivo .cue, .bin ou .chd." ;; esac

# --- build tools ----------------------------------------------------------------
# Default: the prebuilt PSXRecomp kit (clang, cmake, ninja, SDL3, zlib, Python),
# so the system only needs git, curl, Python 3, ImageMagick and Liberation Sans.
# Padrão: o kit pronto do PSXRecomp; o sistema só precisa de git, curl, Python 3,
# ImageMagick e da fonte Liberation Sans.
KIT_VER=1.0.14
KIT_SHA256=597c8d343a3cf02ba6f6b2ae7cf6fe2fef125dde8feff62a144e8dd3da3d484e
KIT_URL="https://github.com/RetroPortingToolKit/RetroPorting-Toolchains/releases/download/v$KIT_VER/cmake-clang-v1-linux-x64.zip"
KIT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/retcomm/toolchains/cmake-clang-v1/$KIT_VER"
host_ready() {   # what the kit does not bring / o que o kit não traz
    local c
    for c in git curl python3; do command -v "$c" >/dev/null || return 1; done
    command -v magick >/dev/null || command -v convert >/dev/null || return 1
    { fc-list 2>/dev/null | grep -q 'LiberationSans-Bold'; } ||
        [[ -n "$(find /usr/share/fonts -name LiberationSans-Bold.ttf -print -quit 2>/dev/null)" ]]
}
IMMUTABLE=0
if [[ ! -f /run/.containerenv && ! -f /.dockerenv ]] &&
   { [[ -e /run/ostree-booted ]] || command -v steamos-readonly >/dev/null; }; then IMMUTABLE=1; fi

# --- read-only systems missing tools: build inside a Distrobox --------------------
if [[ $DEPS == 1 && $IMMUTABLE == 1 ]] && { [[ $KIT == 0 ]] || ! host_ready; }; then
    command -v distrobox >/dev/null ||
        die "This system is read-only and lacks git, curl, Python 3, ImageMagick or Liberation Sans, and Distrobox was not found. Install it, or use --no-deps inside your own container." \
            "Este sistema é somente leitura, falta git, curl, Python 3, ImageMagick ou a fonte Liberation Sans, e não achei o Distrobox. Instale-o, ou use --no-deps no seu próprio contêiner."
    step "Read-only system: building in the Distrobox container 'bag2-build'" "Sistema somente leitura: compilando no contêiner Distrobox 'bag2-build'"
    distrobox list --no-color 2>/dev/null | grep -qw bag2-build ||
        distrobox create --yes --name bag2-build --image registry.fedoraproject.org/fedora:42
    extra=(); [[ $KIT == 1 ]] || extra+=(--system-tools)
    distrobox enter bag2-build -- env LANG="${LANG:-C.UTF-8}" BAG2_PACKAGE_ONLY=1 "$ROOT/install.sh" \
        --yes --jobs "$JOBS" ${DISC:+--disc "$DISC"} "${extra[@]}"
    BUILT=1
fi

install_game() {
    step "Installing" "Instalando"
    local args=(--disco "$LOCAL")
    [[ $YES == 0 ]] || args+=(--sim)
    [[ $STEAM == 0 ]] || args+=(--steam)
    [[ -z "$DIR" ]] || args+=(--pasta "$DIR")
    "$ROOT/dist/BustAGroove2-local.run" "${args[@]}"
}
if [[ "${BUILT:-0}" == 1 ]]; then install_game; exit 0; fi

# --- packages -----------------------------------------------------------------
SUDO=(); [[ $EUID == 0 ]] || SUDO=(sudo)
if [[ $KIT == 1 ]]; then
    if [[ $DEPS == 1 ]] && ! host_ready; then
        step "A few system packages (may ask for your password)" "Alguns pacotes do sistema (pode pedir a sua senha)"
        if command -v pacman >/dev/null; then
            "${SUDO[@]}" pacman -S --needed --noconfirm git curl python imagemagick ttf-liberation
        elif command -v dnf >/dev/null; then
            "${SUDO[@]}" dnf install -y git curl python3 ImageMagick liberation-sans-fonts
        elif command -v apt-get >/dev/null; then
            "${SUDO[@]}" apt-get update
            "${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
                git curl python3 ca-certificates imagemagick fonts-liberation
        else
            die "Unknown package manager. Install git, curl, Python 3, ImageMagick and Liberation Sans, then use --no-deps." \
                "Gerenciador de pacotes desconhecido. Instale git, curl, Python 3, ImageMagick e a fonte Liberation Sans e use --no-deps."
        fi
    fi
    host_ready || die "Missing one of: git, curl, python3, ImageMagick, Liberation Sans font." \
                      "Falta um destes: git, curl, python3, ImageMagick, fonte Liberation Sans."
    if [[ ! -x "$KIT_DIR/bin/clang" || ! -f "$KIT_DIR/retcomm-toolchain.json" ]]; then
        step "Downloading the build kit (about 800 MB, only once)" "Baixando o kit de compilação (cerca de 800 MB, só uma vez)"
        mkdir -p "$(dirname "$KIT_DIR")"; zip="$KIT_DIR.zip.part"
        curl -fL --retry 3 -C - --progress-bar -o "$zip" "$KIT_URL"
        echo "$KIT_SHA256  $zip" | sha256sum -c --status ||
            { rm -f "$zip"; die "The build kit download is damaged. Run again." "O download do kit veio corrompido. Rode de novo."; }
        rm -rf "$KIT_DIR.tmp"
        python3 -I - "$zip" "$KIT_DIR.tmp" <<'PY'
import os, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    for info in z.infolist():
        path = z.extract(info, sys.argv[2])
        mode = (info.external_attr >> 16) & 0o777
        if mode and not info.is_dir():
            os.chmod(path, mode)
PY
        rm -rf "$KIT_DIR"; mv "$KIT_DIR.tmp" "$KIT_DIR"; rm -f "$zip"
    fi
    "$KIT_DIR/bin/clang" --version >/dev/null || die "The build kit does not run on this system." "O kit de compilação não roda neste sistema."
elif [[ $DEPS == 1 ]]; then
    step "System packages (may ask for your password)" "Pacotes do sistema (pode pedir a sua senha)"
    if command -v pacman >/dev/null; then
        PKGS=(base-devel clang cmake ninja git python curl pkgconf zlib imagemagick librsvg ttf-liberation
              libglvnd mesa libx11 libxext libxrandr libxcursor libxfixes libxi libxss libxtst libxkbcommon
              wayland wayland-protocols libdecor libdrm alsa-lib libpulse libpipewire systemd-libs dbus libusb)
        # No -y: a partial upgrade can break Arch. / Sem -y: atualização parcial pode quebrar o Arch.
        "${SUDO[@]}" pacman -S --needed --noconfirm "${PKGS[@]}"
    elif command -v dnf >/dev/null; then
        "${SUDO[@]}" dnf install -y gcc gcc-c++ clang cmake ninja-build git python3 curl pkgconf-pkg-config \
            file findutils diffutils binutils which zlib-devel ImageMagick librsvg2-tools liberation-sans-fonts \
            libglvnd-devel mesa-libGL-devel mesa-libEGL-devel mesa-libgbm-devel \
            libX11-devel libXext-devel libXrandr-devel libXcursor-devel libXfixes-devel libXi-devel \
            libXScrnSaver-devel libXtst-devel libxkbcommon-devel wayland-devel wayland-protocols-devel \
            libdecor-devel libdrm-devel alsa-lib-devel pulseaudio-libs-devel pipewire-devel \
            systemd-devel dbus-devel libusb1-devel
    elif command -v apt-get >/dev/null; then
        "${SUDO[@]}" apt-get update
        "${SUDO[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
            build-essential clang cmake ninja-build git python3 curl ca-certificates pkg-config file \
            zlib1g-dev imagemagick librsvg2-bin fonts-liberation \
            libgl-dev libglx-dev libegl-dev libopengl-dev libgles-dev \
            libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxtst-dev \
            libxkbcommon-dev libwayland-dev wayland-protocols libdecor-0-dev libdrm-dev libgbm-dev \
            libasound2-dev libpulse-dev libpipewire-0.3-dev libudev-dev libdbus-1-dev libusb-1.0-0-dev
    else
        die "Unknown package manager. Install the packages listed in this script, then use --no-deps." \
            "Gerenciador de pacotes desconhecido. Instale os pacotes listados neste script e use --no-deps."
    fi
fi
if [[ $KIT == 0 ]]; then
    for c in git cmake ninja python3 curl clang clang++ strip; do
        command -v "$c" >/dev/null || die "Missing program: $c" "Falta o programa: $c"
    done
    command -v magick >/dev/null || command -v convert >/dev/null || die "Missing program: ImageMagick" "Falta o programa: ImageMagick"
fi
# Runs a command with the kit's tools first on PATH (or as is, with --system-tools).
# Roda um comando com as ferramentas do kit (ou do sistema, com --system-tools).
tools() { if [[ $KIT == 1 ]]; then ( source "$KIT_DIR/env.sh"; "$@" ); else "$@"; fi; }

# --- sources at the pinned revisions, plus this project's patches --------------
# Undoes the patches an earlier run applied (an update may add or change one),
# newest first, only those still applied. Succeeds only if that leaves the
# folder clean; any other change is put back exactly and kept.
# Desfaz os patches de uma execução anterior; só segue se a pasta ficar limpa.
unpatch() {   # dir patch...
    local dir="$1" saved i; shift
    local list=("$@")
    saved="$(mktemp)"; git -C "$dir" diff --binary > "$saved"
    for (( i = ${#list[@]} - 1; i >= 0; i-- )); do
        git -C "$dir" apply -R --check "$ROOT/${list[i]}" 2>/dev/null && git -C "$dir" apply -R "$ROOT/${list[i]}"
    done
    if [[ -z "$(git -C "$dir" status --porcelain --ignore-submodules=all)" ]]; then rm -f "$saved"; return 0; fi
    git -C "$dir" checkout -q -- . && git -C "$dir" apply "$saved"
    rm -f "$saved"; return 1
}
fetch() {   # dir url patch...
    local dir="$1" url="$2" rev marker; shift 2
    rev="$(awk -v u="$url" '$0 ~ u {getline; print $2; exit}' framework_pins.txt)"
    [[ -n "$rev" ]] || die "No pinned revision for $url" "Sem revisão fixada para $url"
    marker="$ROOT/$dir/.git/bag2-patches"
    local want; want="$rev $(cat "$@" | sha256sum | cut -d' ' -f1)"
    [[ "$(cat "$marker" 2>/dev/null || true)" != "$want" ]] || { t "$dir: ready" "$dir: pronto"; return; }
    if [[ -d "$dir/.git" && -n "$(git -C "$dir" status --porcelain --ignore-submodules=all)" ]] &&
       ! { [[ -f "$marker" ]] && unpatch "$dir" "$@"; }; then
        # Never discard someone's edits. / Nunca descarta edições.
        die "$dir has local changes that do not match this version. Move that folder away and run again." \
            "$dir tem mudanças locais diferentes desta versão. Tire essa pasta do lugar e rode de novo."
    fi
    [[ -d "$dir/.git" ]] || git clone "$url.git" "$dir"
    git -C "$dir" cat-file -e "$rev^{commit}" 2>/dev/null || git -C "$dir" fetch origin
    git -C "$dir" checkout -q "$rev"
    git -C "$dir" submodule update --init --recursive
    git -C "$dir" apply "${@/#/$ROOT/}"     # all or nothing / tudo ou nada
    echo "$want" > "$marker"
}
step "Downloading PSXRecomp and Recomp UI" "Baixando PSXRecomp e Recomp UI"
fetch psxrecomp https://github.com/RetroPortingToolKit/psxrecomp \
    patches/psxrecomp-{ascii-patch,hd-menu-upload,2d-widescreen-art,postfx-lighting,hd-composition-cache,hd-page-priority,couch-launcher,postfx-emitters,render-thread-exit,hd-preload-2gb,hd-gpu-compose,linux-vblank,ntsc-vblank-rate,alt-tab-turbo}.diff
fetch recomp-ui https://github.com/RetroPortingToolKit/recomp-ui patches/recomp-ui-couch-launcher.diff
bash psxrecomp/tools/ci/vendor_deps.sh psx_libwebp

# --- disc, recompilation, translation -------------------------------------------
if [[ ! -f "$LOCAL" ]]; then
    step "Preparing the disc" "Preparando o disco"
    TMP="$(mktemp -d "$ROOT/.disc.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
    if [[ "${DISC,,}" == *.chd ]]; then
        command -v chdman >/dev/null || die "Reading .chd here needs chdman (mame-tools). Or use the .cue/.bin." "Para ler .chd aqui é preciso o chdman (mame-tools). Ou use o .cue/.bin."
        chdman extractcd -i "$DISC" -o "$TMP/$NAME.cue" -ob "$TMP/$NAME.bin"
    elif [[ "${DISC,,}" == *.bin ]]; then   # single-track image: the .bin alone is the whole disc
        cp --reflink=auto -- "$DISC" "$TMP/$NAME.bin"
    else
        mapfile -t BINS < <(tr -d '\r' < "$DISC" | sed -nE 's/^[[:space:]]*FILE[[:space:]]+"?([^"]*[^" ])"?[[:space:]]+BINARY.*/\1/Ip')
        [[ ${#BINS[@]} == 1 ]] || die "The .cue must have exactly one .bin track." "O .cue precisa ter exatamente um .bin."
        BIN="${BINS[0]}"; [[ "$BIN" == /* ]] || BIN="$(dirname "$DISC")/$BIN"
        [[ -f "$BIN" ]] || die "The .cue points to a missing file: $BIN" "O .cue aponta para um arquivo que não existe: $BIN"
        cp --reflink=auto -- "$BIN" "$TMP/$NAME.bin"
    fi
    echo "451e6a20f719c0cb718c1eea3575f7959627a5bb  $TMP/$NAME.bin" | sha1sum -c --status ||
        die "This is not the supported disc (US version, SLUS-01159, SHA-1 451e6a20…)." \
            "Este não é o disco suportado (versão americana, SLUS-01159, SHA-1 451e6a20…)."
    printf 'FILE "%s.bin" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n' "$NAME" > "$TMP/$NAME.cue"
    mkdir -p "$ROOT/$NAME"; mv "$TMP/$NAME.bin" "$TMP/$NAME.cue" "$ROOT/$NAME/"
fi
step "Recompiling the game code" "Recompilando o código do jogo"
CMAKE_BUILD_PARALLEL_LEVEL="$JOBS" tools python3 psxrecomp/psxrecomp_cli.py generate --config game.toml \
    --project-root . --disc "$LOCAL" --no-toolchain-download
rm -rf "$ROOT/toolchain"    # stamp psxrecomp leaves behind / marca que o psxrecomp deixa
python3 tools/translate_images.py
python3 tools/keyboard_prompts.py

# --- build --------------------------------------------------------------------
STAGE="$ROOT/dist/stage-local"; PACK="$ROOT/dist/pack-local/SLUS-01159"
EXE=Bust_A_Groove_2_Recompiled
step "Compiling ($JOBS jobs; this takes a while)" "Compilando ($JOBS por vez; demora um pouco)"
if [[ $KIT == 1 ]]; then
    # SDL3 and zlib come built in the kit. OpenSSL is optional (file hashes have a
    # portable fallback) and the system's cannot be used with the kit's sysroot.
    # SDL3 e zlib vêm prontas no kit. O OpenSSL é opcional e o do sistema não
    # serve com o sysroot do kit.
    BUILD="$ROOT/dist/build-kit"
    tools cmake -S . -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_C_COMPILER="$KIT_DIR/bin/clang" -DCMAKE_CXX_COMPILER="$KIT_DIR/bin/clang++" \
        -DCMAKE_SYSROOT="$KIT_DIR/sysroot" -DSDL3_DIR="$KIT_DIR/deps/lib/cmake/SDL3" -DZLIB_ROOT="$KIT_DIR/deps" \
        -DPSX_SDL3_FETCH=OFF -DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=ON \
        -DPSXRECOMP_BIOS_STEMS=OpenBIOS -DBUILD_TESTING=OFF
    export STRIP="$KIT_DIR/bin/llvm-strip"
else
    BUILD="$ROOT/dist/build-local"
    cmake -S . -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
        -DPSXRECOMP_BIOS_STEMS=OpenBIOS -DPSX_SDL3_FETCH=ON -DBUILD_TESTING=OFF
fi
tools nice cmake --build "$BUILD" -j "$JOBS"

step "Packaging" "Empacotando"
REPL="$ROOT/build-release/mods/texture-packs/SLUS-01159/replacements"
if [[ ! -d "$REPL" ]]; then     # no captures of your own: the redrawn art in this repository
    rm -rf "$PACK"
    for m in assets/remaster/*manifest.json; do
        python3 tools/install_remaster_portraits.py --no-dumps --pack-root "$PACK" --manifest "$m" | tail -1
    done
    REPL="$PACK/replacements"
fi
rm -rf "$STAGE"
TEXTURE_PACK="$REPL" packaging/stage.sh "$BUILD" "$EXE" "$STAGE"
packaging/linux/montar.sh "$STAGE" "$ROOT/dist/BustAGroove2-local.run"
[[ -z "${BAG2_PACKAGE_ONLY:-}" ]] || exit 0
install_game
