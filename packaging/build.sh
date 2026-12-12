#!/usr/bin/env bash
# Compila os executáveis de distribuição dentro de contêineres Docker.
#   packaging/build.sh linux|windows
# Pré-requisito: o projeto já compilado localmente (build-release, ou o
# dist/build-local do install.sh), de onde vem o código gerado do OpenBIOS.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${1:?use linux ou windows}"
BUILD="$ROOT/dist/build-$TARGET"
JOBS="${JOBS:-6}"
case "$TARGET" in
    linux) EXTRA=(-DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
                  "-DCMAKE_EXE_LINKER_FLAGS=-static-libstdc++ -static-libgcc") ;;
    windows) EXTRA=("-DCMAKE_TOOLCHAIN_FILE=$ROOT/packaging/docker/mingw-fedora.cmake") ;;
    *) echo "alvo desconhecido: $TARGET" >&2; exit 2 ;;
esac
docker image inspect "bag2-build-$TARGET" >/dev/null 2>&1 ||
    docker build -t "bag2-build-$TARGET" -f "$ROOT/packaging/docker/$TARGET.Dockerfile" "$ROOT/packaging/docker"
# O mesmo C do OpenBIOS serve aos dois sistemas; com ele pronto, o build não
# precisa rodar o gerador (que, na compilação cruzada, seria um .exe).
mkdir -p "$BUILD/openbios"
for GEN in "$ROOT/build-release" "$ROOT/dist/build-local"; do
    ! compgen -G "$GEN/generated/bios/OpenBIOS*" >/dev/null || break
done
cp "$GEN/generated/bios/"OpenBIOS* "$BUILD/openbios/"
run() { docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$ROOT:$ROOT" -w "$ROOT" "bag2-build-$TARGET" "$@"; }
run cmake -S "$ROOT" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DPSXRECOMP_BIOS_STEMS=OpenBIOS "-DPSXRECOMP_BIOS_GENERATED_DIR=$BUILD/openbios" \
    -DPSX_SDL3_FETCH=ON -DBUILD_TESTING=OFF "${EXTRA[@]}"
run nice cmake --build "$BUILD" -j "$JOBS"
