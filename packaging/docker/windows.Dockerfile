# Compilação cruzada Linux -> Windows x64, mais o NSIS que gera o instalador.
FROM fedora:43
RUN dnf -y install gcc gcc-c++ cmake ninja-build git python3 pkgconf-pkg-config curl findutils \
    mingw64-gcc mingw64-gcc-c++ mingw64-winpthreads-static mingw64-SDL3 mingw64-SDL3-static \
    mingw64-zlib mingw64-zlib-static mingw32-nsis && dnf clean all
