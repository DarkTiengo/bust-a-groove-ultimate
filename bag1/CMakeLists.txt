cmake_minimum_required(VERSION 3.20)
project(BustAGroove1Recompiled LANGUAGES C CXX)

set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH
    "Shared local PSXRecomp checkout")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR "PSXRecomp is missing at ${PSXRECOMP_ROOT}")
endif()

# Keep the first game's boot path isolated while its stage and character data
# are being compared with Bust A Groove 2.
set(PSX_RECOMP_UI OFF CACHE BOOL "Build the launcher" FORCE)
set(PSX_NETPLAY OFF CACHE BOOL "Build netplay" FORCE)
set(PSX_SETUP_WIZARD OFF CACHE BOOL "Build setup wizard" FORCE)
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

psxrecomp_add_game_runtime(psx-runtime
    PRELOADED_MODS_DIR "NONE"
    WINDOW_TITLE "Bust A Groove Recompiled"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 2
    GEN_MARKER "generated/SCUS_942.63_dispatch.c"
    GEN_FULL_GLOB "generated/SCUS_942.63_full_*.c"
)

add_custom_command(TARGET psx-runtime POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${CMAKE_CURRENT_SOURCE_DIR}/game.toml"
        "$<TARGET_FILE_DIR:psx-runtime>/game.toml"
    VERBATIM)
