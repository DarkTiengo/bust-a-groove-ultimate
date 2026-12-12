/*
 * Bust A Groove 2: native 16:9 widescreen.
 *
 * Activation selects a fixed 16:9 view. The runtime's native-wide renderer then
 * draws the dance stages with a genuinely wider field of view (nothing is
 * stretched or cropped). The runtime recognizes 2D screens and FMV through
 * [widescreen] gte_game_mode in game.toml; 2D menus fill the wide display,
 * while movies keep their original aspect ratio.
 *
 * Each stage overlay draws its floor as a grid of POLY_FT4 tiles and drops a
 * tile when all four projected X coordinates are left of 0 (a bgez/bgez/bgez/
 * bltz chain) or all are at or past 512 (four slti 0x200 tests). In 16:9 the
 * dropped tiles leave black gaps at both edges. Stage overlays are relocatable
 * and loaded at heap addresses, so instead of fixed sites the plugin recognises
 * that exact instruction shape in RAM and turns its two reject branches into
 * NOPs. The GPU clips whatever lands outside the drawing area, so the change is
 * render-only. The shape occurs exactly once in each of the ten stage overlays
 * in BUST2.BIN and nowhere else on the disc.
 */
#include "mod_plugins.h"

#include <stdint.h>
#include <stdlib.h>

#define SLTI_V0_V0_512 0x28420200u  /* slti $v0, $v0, 0x200 */
#define MIPS_NOP       0x00000000u

/* Guest RAM range that holds stage overlays and their heap. */
#define SCAN_LO 0x80060000u
#define SCAN_HI 0x80200000u
#define SCAN_PERIOD_FRAMES 8u

static uint32_t rd(uint32_t a) { return psx_mod_read_word(a); }

static int32_t branch_target(uint32_t at, uint32_t word) {
    return (int32_t)at + 4 + (int32_t)(int16_t)(word & 0xFFFFu) * 4;
}

/* `a` holds the first `slti $v0,$v0,0x200` (the delay slot of the first bgez). */
static int is_floor_cull(uint32_t a) {
    static const struct { int16_t off; uint32_t word; } exact[] = {
        { -0x04, 0x04410010u },   /* bgez $v0, +0x40   */
        {  0x00, SLTI_V0_V0_512 },
        {  0x0C, 0x04410009u },   /* bgez $v0, +0x28   */
        {  0x1C, 0x04410005u },   /* bgez $v0, +0x18   */
        {  0x3C, SLTI_V0_V0_512 },
        {  0x40, 0x14400010u },   /* bnez $v0, keep    */
        {  0x50, SLTI_V0_V0_512 },
        {  0x54, 0x1440000Bu },
        {  0x64, SLTI_V0_V0_512 },
        {  0x68, 0x14400006u },
        {  0x78, SLTI_V0_V0_512 },
    };
    for (unsigned i = 0; i < sizeof exact / sizeof exact[0]; ++i)
        if (rd(a + (uint32_t)(int32_t)exact[i].off) != exact[i].word) return 0;
    /* lh $v0, 0/4(base): the four projected X values, any base register. */
    static const struct { int16_t off; uint16_t imm; } loads[] = {
        { -0x0C, 0 }, { 0x04, 4 }, { 0x14, 0 }, { 0x24, 4 },
        {  0x34, 0 }, { 0x48, 4 }, { 0x5C, 0 }, { 0x70, 4 },
    };
    for (unsigned i = 0; i < sizeof loads / sizeof loads[0]; ++i)
        if ((rd(a + (uint32_t)(int32_t)loads[i].off) & 0xFC1FFFFFu) !=
            (0x84020000u | loads[i].imm)) return 0;
    const uint32_t left = rd(a + 0x2C), right = rd(a + 0x7C);
    if ((left >> 16) != 0x0440u || (right >> 16) != 0x1040u) return 0;  /* bltz / beqz $v0 */
    return branch_target(0x2C, left) == branch_target(0x7C, right);     /* same reject */
}

static void patch_floor_culls(void) {
    for (uint32_t a = SCAN_LO + 0x0C; a + 0x80 < SCAN_HI; a += 4) {
        if (rd(a) != SLTI_V0_V0_512 || !is_floor_cull(a)) continue;
        psx_mod_write_code_word(a + 0x2C, MIPS_NOP);  /* left-edge reject  */
        psx_mod_write_code_word(a + 0x7C, MIPS_NOP);  /* right-edge reject */
    }
}

static uint32_t s_frames;

static void bag2_widescreen_vblank(void) {
    /* Overlays arrive during loads; a patched site no longer matches, so a
     * periodic scan is idempotent. */
    if (s_frames++ % SCAN_PERIOD_FRAMES == 0) patch_floor_culls();
}

static void bag2_widescreen_activate(void) {
    s_frames = 0;
    /* Stretch 2D menus by default. Generated side art is available as an
     * opt-in experiment for the main menu and Heat selection. */
#ifdef _WIN32
    if (!getenv("PSX_2D_MENU_OUTPAINT"))
        (void)_putenv_s("PSX_2D_MENU_OUTPAINT", "0");
    if (!getenv("PSX_2D_MENU_STRETCH"))
        (void)_putenv_s("PSX_2D_MENU_STRETCH", "1");
#else
    (void)setenv("PSX_2D_MENU_OUTPAINT", "0", 0);
    (void)setenv("PSX_2D_MENU_STRETCH", "1", 0);
#endif
    if (getenv("PSX_2D_MENU_OUTPAINT") &&
        getenv("PSX_2D_MENU_OUTPAINT")[0] == '1')
        (void)psx_mod_set_bezel_artwork("assets/widescreen/scene_outpaint_atlas.png");
    (void)psx_mod_set_fixed_display_aspect(16, 9);
}

PSX_MOD_CONSTRUCTOR(bag2_register_widescreen_plugin) {
    (void)psx_mod_register_activation_plugin("bag2.widescreen",
                                             bag2_widescreen_activate);
    (void)psx_mod_register_vblank_plugin("bag2.widescreen",
                                         bag2_widescreen_vblank);
}
