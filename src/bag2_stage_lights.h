/* Per-stage lighting data for bag2_lighting.c. CLUT coordinates in VRAM, as
 * { tpage x or -1, CLUT x, first CLUT y, last CLUT y }. Stage numbers are the
 * owner's character number. */
static const PsxPostEmitter k_heat[]    = { { -1, 992, 38, 38 } };                    /* signal lights */
static const PsxPostEmitter k_strike[]  = { { -1, 976, 37, 37 },                      /* ceiling tubes */
                                            { -1, 976, 38, 38 } };                    /* panel lamps */
static const PsxPostEmitter k_comet[]   = { { -1, 992, 33, 35 }, { -1, 1008, 36, 36 },/* neon signs */
                                            { -1, 1008, 38, 38 },                     /* lit restaurant */
                                            { -1, 976, 42, 42 }, { -1, 1008, 43, 43 } };/* bowling, billboard */
static const PsxPostEmitter k_tsutomu[] = { { -1, 1008, 39, 39 } };                   /* paper lanterns */
static const PsxPostEmitter k_kelly[]   = { { -1, 976, 41, 42 }, { -1, 1008, 33, 34 },/* signs */
                                            { -1, 1008, 37, 37 }, { -1, 1008, 43, 44 },
                                            { -1, 992, 36, 38 }, { -1, 992, 42, 42 }, /* car lights, siren */
                                            { -1, 960, 40, 40 }, { -1, 960, 45, 45 }, /* shop windows */
                                            { -1, 1008, 45, 49 } };
static const PsxPostEmitter k_pander[]  = { { -1, 960, 50, 50 }, { 768, 1008, 49, 49 } };/* screens */
static const PsxPostEmitter k_kitty[]   = { { 512, 960, 40, 41 },                      /* ON AIR, exit sign */
                                            { 832, 992, 39, 39 } };                   /* TV colour bars */
static const PsxPostEmitter k_hiro[]    = { { -1, 1008, 50, 54 }, { -1, 1008, 56, 56 },/* columns, LED steps */
                                            { -1, 976, 48, 55 },                      /* lit floor, every colour */
                                            { -1, 992, 47, 47 } };                    /* screen */
static const PsxPostEmitter k_robo[]    = { { -1, 1008, 32, 33 }, { -1, 1008, 39, 39 },/* city, runway lights */
                                            { -1, 992, 33, 33 }, { -1, 992, 40, 40 },
                                            { -1, 992, 43, 44 } };
static const PsxPostEmitter k_columbo[] = { { -1, 992, 36, 37 } };                    /* stage lamps */

/*  refl: floor reflection, rough: its blur, halo: of the lit objects, emit: the
 *  light they cast, fx: glow of additive effects (low where the floor itself is
 *  drawn additively), then the shadow colour and the emitters. */
static const StageLight k_neutral =
                  { 0.0f, 0.25f, 0.45f, 1.5f, 1.6f, { 0.50f, 0.50f, 0.55f }, NULL, 0 };
enum { STAGES = 13 };
static const StageLight k_stage[STAGES] = {
    [0]  = { 0.00f, 0.30f, 0.60f, 3.0f, 1.6f, { 0.45f, 0.42f, 0.45f }, LAMPS(k_heat) },
    [1]  = { 0.00f, 0.30f, 0.35f, 2.0f, 1.6f, { 0.42f, 0.43f, 0.48f }, LAMPS(k_strike) },
    [2]  = { 0.45f, 0.30f, 0.90f, 5.0f, 1.6f, { 0.24f, 0.24f, 0.32f }, LAMPS(k_comet) },
    [3]  = { 0.00f, 0.30f, 0.60f, 3.0f, 1.6f, { 0.45f, 0.45f, 0.52f }, LAMPS(k_tsutomu) },
    [4]  = { 0.40f, 0.30f, 0.80f, 4.0f, 1.6f, { 0.26f, 0.26f, 0.34f }, LAMPS(k_kelly) },
    [5]  = { 0.00f, 0.30f, 0.45f, 2.0f, 1.6f, { 0.50f, 0.48f, 0.55f }, NULL, 0 },
    [6]  = { 0.25f, 0.25f, 0.10f, 0.4f, 0.2f, { 0.62f, 0.60f, 0.70f }, LAMPS(k_pander) },
    [7]  = { 0.30f, 0.25f, 0.45f, 2.0f, 1.6f, { 0.55f, 0.52f, 0.58f }, LAMPS(k_kitty) },
    [8]  = { 0.70f, 0.25f, 0.30f, 2.5f, 1.6f, { 0.50f, 0.48f, 0.56f }, LAMPS(k_hiro) },
    [9]  = { 0.12f, 0.40f, 0.45f, 1.5f, 1.6f, { 0.45f, 0.46f, 0.54f }, NULL, 0 },
    [10] = { 0.00f, 0.30f, 0.45f, 1.5f, 1.6f, { 0.45f, 0.44f, 0.48f }, NULL, 0 },
    [11] = { 0.00f, 0.30f, 0.50f, 2.0f, 1.6f, { 0.45f, 0.45f, 0.54f }, LAMPS(k_robo) },
    [12] = { 0.20f, 0.30f, 0.50f, 2.5f, 1.6f, { 0.48f, 0.47f, 0.55f }, LAMPS(k_columbo) },
};
