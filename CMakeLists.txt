cmake_minimum_required(VERSION 3.20)
project(BustAGroove2Recompiled LANGUAGES C CXX)

set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH
    "Local PSXRecomp checkout")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR "PSXRecomp is missing at ${PSXRECOMP_ROOT}")
endif()

# Start with the smallest native runtime. Presentation changes come after
# validating the original game's audio, input timing, and boot path.
set(PSX_RECOMP_UI ON CACHE BOOL "Build the settings launcher" FORCE)
set(PSX_NETPLAY OFF CACHE BOOL "Build netplay" FORCE)
set(PSX_SETUP_WIZARD OFF CACHE BOOL "Build the setup wizard" FORCE)
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

psxrecomp_add_game_runtime(psx-runtime
    PGXP
    PRELOADED_MODS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded"
    EXTRAS_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/src/bag2_widescreen.c"
    WINDOW_TITLE "Bust A Groove 2 Recompiled"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 2
    GEN_MARKER "generated/SLUS_011.59_dispatch.c"
    GEN_FULL_GLOB "generated/SLUS_011.59_full_*.c"
)

add_custom_command(TARGET psx-runtime POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${CMAKE_CURRENT_SOURCE_DIR}/game.toml"
        "$<TARGET_FILE_DIR:psx-runtime>/game.toml"
    VERBATIM)
