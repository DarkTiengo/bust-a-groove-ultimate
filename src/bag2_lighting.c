/*
 * Bust A Groove 2: what the modern lighting (postfx/modern) needs to know
 * about each dance stage.
 *
 * The post effect sees only the picture, the depth and the renderer's marks.
 * It cannot tell a lit neon sign from a white shirt. The game can: stage
 * textures use CLUT rows 32..63 of VRAM and dancers rows 0..31, and every
 * material has its own CLUT. Per stage this file lists the CLUTs of the things
 * that shine (signs, lamps, screens, lit floors), plus the strength of the
 * reflections and of the shadows. The game's own shadows are 3D polygons of
 * one fixed colour blended subtractively; the renderer hands them to the
 * effect, which draws them once with a soft edge.
 *
 * Presentation only: guest memory is read, never written. With the lighting
 * off, nothing here is called.
 */
#include "host_overlay.h"
#include "mod_plugins.h"

#include <stddef.h>

#define STAGE_ID 0x8005FB56u       /* u16: owner of the stage being danced */

#define SHADOW_SEMI   2            /* B - F */
#define SHADOW_COLOUR 0x18C6u      /* (48, 48, 48) in 15 bits */

typedef struct {
    float refl, rough;             /* floor reflection: strength, blur */
    float halo, emit;              /* lit objects: own halo, light they cast */
    float fx;                      /* glow of additive effects */
    float shade[3];                /* colour left where a shadow falls */
    const PsxPostEmitter *lamp; int lamps;
} StageLight;

#define LAMPS(a) (a), (int)(sizeof(a) / sizeof (a)[0])

#include "bag2_stage_lights.h"

static void bag2_lighting_frame(void) {
    static int current = -1;
    int id = (int)psx_mod_read_half(STAGE_ID);
    if (id < 0 || id >= STAGES) id = STAGES;       /* neutral */
    if (id == current) return;
    current = id;
    const StageLight *s = id < STAGES && k_stage[id].emit > 0.0f ? &k_stage[id] : &k_neutral;
    psx_host_set_post_emitters(s->lamp, s->lamps);
    psx_host_set_post_uniform("u_refl", s->refl, 0, 0, 0);
    psx_host_set_post_uniform("u_rough", s->rough, 0, 0, 0);
    psx_host_set_post_uniform("u_halo", s->halo, 0, 0, 0);
    psx_host_set_post_uniform("u_emit", s->emit, 0, 0, 0);
    psx_host_set_post_uniform("u_fx", s->fx, 0, 0, 0);
    psx_host_set_post_uniform("u_shade", s->shade[0], s->shade[1], s->shade[2], 0);
}

PSX_MOD_CONSTRUCTOR(bag2_register_lighting) {
    psx_host_set_post_shadow(SHADOW_SEMI, SHADOW_COLOUR);
    psx_host_set_post_frame_cb(bag2_lighting_frame);
}
