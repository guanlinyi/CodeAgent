/* One state per side. All counters count host frames except fractional phase. */
#include "Rte_Type.h"
#include "generated/timing.h"
typedef struct {
    Instance wave;
    uint8 confirmed, absent, active, lit;
    unsigned phase;
} Side;

static void update_side(Side *s, unsigned present) {
    if (!s->active) {
        s->confirmed = present ? s->confirmed + 1 : 0;
        if (s->confirmed == CONFIRM) {
            s->active = 1;
            s->lit = 1;
            s->wave = FIRST_ON;
        }
        return;
    }
    s->absent = present ? 0 : s->absent + 1;
    if (s->absent == CLEAR) {
        *s = (Side){0};
        return;
    }
    /* Advance the isolated virtual oscillator, at most twice per real tick. */
    s->phase += SOURCE_TICKS;
    while (s->phase >= HALF_TICKS) {
        s->phase -= HALF_TICKS;
        s->lit = SOURCE_STEP(&s->wave);
    }
}

static uint8 extension(uint8 owner, uint8 sw, uint8 hazard,
                       const uint8 *background_commands, uint8 *lamps) {
    static Side side[2];
    static unsigned hold;
    (void)background_commands;
    unsigned visible = lamps[0] | lamps[1] | lamps[2] | lamps[3];
    unsigned trigger = sw || hazard || (!owner && visible);
    unsigned yield = trigger || hold || owner;
    if (trigger) hold = HOLD;
    else if (hold) --hold;

    if (in[2] != 2 || !(extra & 1u)) {
        memset(side, 0, sizeof side);
        return 0;
    }
    update_side(&side[0], extra & 2u);
    update_side(&side[1], extra & 4u);
    if (yield || !(side[0].active || side[1].active)) return 0;
    lamps[0] = lamps[1] = 0;
    lamps[2] = side[0].lit;
    lamps[3] = side[1].lit;
    /* In the host harness the arbiter rewrites all four commands next tick. */
    memcpy(cmd, lamps, 4);
    return 1;
}
