/*
 * Bust A Groove 2: keep what is heard in time with the beats.
 *
 * The game never moves its beats to follow the sound, so audio waiting in the
 * host queue is audio heard late. After a fast-forward (Tab, also by way of
 * Alt+Tab) the queue stayed at its 280 ms ceiling and needed about a minute to
 * drain at the bridge's 0.5 %. The framework's audio sync drops the sound made
 * while the game runs ahead of real time, so the queue is at its target again
 * when play resumes. Guest state and clocks are untouched.
 */
#include "audio_sync.h"
#include "mod_plugins.h"

/* Same as [audio] buffer_ms in game.toml, which this replaces while active.
 * The runtime clears both at each session start, before activation. */
#define TARGET_MS 60

static void bag2_audio_sync_activate(void) {
    psx_audio_sync_set_enabled(1);
    (void)psx_audio_sync_set_target(TARGET_MS);
}

PSX_MOD_CONSTRUCTOR(bag2_register_audio_sync_plugin) {
    (void)psx_mod_register_activation_plugin("bag2.audio-sync",
                                             bag2_audio_sync_activate);
}
