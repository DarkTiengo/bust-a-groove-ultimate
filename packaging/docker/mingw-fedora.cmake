# O toolchain do PSXRecomp, com a pasta de bibliotecas que o Fedora usa.
include("${CMAKE_CURRENT_LIST_DIR}/../../psxrecomp/cmake/toolchain-mingw-w64.cmake")
set(CMAKE_FIND_ROOT_PATH "/usr/x86_64-w64-mingw32/sys-root/mingw")
set(ENV{PKG_CONFIG_LIBDIR} "/usr/x86_64-w64-mingw32/sys-root/mingw/lib/pkgconfig")
