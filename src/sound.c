/* ===========================================================================
 * sound.c - music and sound effects on the SN76489 PSG, interrupt driven.
 *
 * sound_isr() runs from the VDP frame interrupt (installed by sound_init),
 * so the music keeps exact tempo no matter how long a game frame takes,
 * and keeps playing through screen redraws and full-screen pages.
 *
 * Only the interrupt writes to the PSG. Game code just posts requests,
 * each one a single-byte write (so the interrupt never sees half of one):
 *   sfx(id)          request an effect (the highest request in a frame wins)
 *   music_on         0 = music silent, 1 = playing
 *   music_boss       0 = exploration track, 1 = boss track
 *   music_restart    set to 1 to restart the current track from the top
 *
 * Channel 0: music bass   Channel 1: music lead (with a decay)
 * Channel 2: effect tone  Channel 3: effect noise
 * Music notes are PSG periods generated from note names in tools/music.py.
 * To add an effect: add an SFX_ id in game.h and a case in sfx_frame().
 * ======================================================================== */
#include "game.h"

__sfr __at 0x7F psg_out;

/* requests (written by the game) */
volatile unsigned char music_on, music_boss, music_restart, sfx_req;
/* player state (interrupt only) */
unsigned char music_step, music_t, lead_att, sfx_id, sfx_t;
unsigned int sound_ticks;          /* interrupts handled (tests read it) */

static void psg_tone(unsigned char ch, unsigned int p) {
    psg_out = 0x80 | (ch << 5) | (p & 0x0F);
    psg_out = (p >> 4) & 0x3F;
}
static void psg_vol(unsigned char ch, unsigned char att) { psg_out = 0x90 | (ch << 5) | (att & 0x0F); }
#define psg_noise(mode) (psg_out = (mode))      /* 0xE4..0xE7: white noise, rate 0..3 */

/* game side: post an effect request; the interrupt picks it up next frame */
void sfx(unsigned char id) { if (id > sfx_req) sfx_req = id; }

static const unsigned int arp[8] = { 254, 202, 170, 127, 101, 85, 64, 50 };

static void music_frame(void) {
    if (music_restart) { music_restart = 0; music_step = 0; music_t = 0; }
    if (music_on) {
        const unsigned int *b = music_boss ? mus_boss_bass : mus_explore_bass;
        const unsigned int *l = music_boss ? mus_boss_lead : mus_explore_lead;
        unsigned char spd = music_boss ? MUSIC_BOSS_SPEED : MUSIC_EXPLORE_SPEED;
        if (music_t == 0) {
            unsigned int lp = l[music_step];
            psg_tone(0, b[music_step]); psg_vol(0, 7);
            if (lp) { psg_tone(1, lp); lead_att = 8; }
        }
        if ((music_t & 1) && lead_att < 15) lead_att++;
        psg_vol(1, lead_att);
        if (++music_t >= spd) { music_t = 0; if (++music_step == MUS_STEPS) music_step = 0; }
    } else { psg_vol(0, 15); psg_vol(1, 15); }
}

/* each effect: what to play on frame sfx_t, and when it ends */
static void sfx_frame(void) {
    unsigned char req = sfx_req;
    if (req) {                                  /* a higher effect, or one near its end, gives way */
        sfx_req = 0;
        if (req >= sfx_id || sfx_t > 6) { sfx_id = req; sfx_t = 0; }
    }
    switch (sfx_id) {
    case SFX_JUMP:  psg_tone(2, 320 - sfx_t * 30); psg_vol(2, 5 + sfx_t); if (++sfx_t > 8) sfx_id = 0; break;
    case SFX_SHOOT: psg_tone(2, 50 + sfx_t * 25); psg_vol(2, 4 + sfx_t * 2); if (++sfx_t > 5) sfx_id = 0; break;
    case SFX_ZAP:   psg_tone(2, 30 + sfx_t * 12); psg_vol(2, 3 + sfx_t); psg_noise(0xE4); psg_vol(3, 8 + sfx_t);
                    if (++sfx_t > 7) sfx_id = 0; break;
    case SFX_HIT:   psg_noise(0xE5); psg_vol(3, 3 + sfx_t * 2); if (++sfx_t > 6) sfx_id = 0; break;
    case SFX_HURT:  psg_tone(2, 300 + sfx_t * 40); psg_vol(2, 2 + (sfx_t >> 1));
                    psg_noise(0xE6); psg_vol(3, 4 + (sfx_t >> 1)); if (++sfx_t > 20) sfx_id = 0; break;
    case SFX_PICKUP: case SFX_SAVE:
        psg_tone(2, arp[(sfx_t >> 2) & 7] >> (sfx_id == SFX_SAVE ? 1 : 0)); psg_vol(2, 4 + (sfx_t >> 3));
        if (++sfx_t > 31) sfx_id = 0; break;
    case SFX_BREAK: psg_noise(0xE6); psg_vol(3, 2 + (sfx_t >> 1)); if (++sfx_t > 20) sfx_id = 0; break;
    case SFX_BOOM:  psg_noise(0xE7); psg_vol(3, 1 + (sfx_t >> 3)); psg_tone(2, 900); psg_vol(2, 6 + (sfx_t >> 3));
                    if (++sfx_t > 70) sfx_id = 0; break;
    default: psg_vol(2, 15); psg_vol(3, 15);
    }
}

/* called by SMSlib's interrupt routine once per frame (after it has
 * acknowledged the VDP and read the pads); touches only the PSG */
static void sound_isr(void) {
    sound_ticks++;
    music_frame();
    sfx_frame();
}

void sound_init(void) {
    psg_vol(0, 15); psg_vol(1, 15); psg_vol(2, 15); psg_vol(3, 15);
    lead_att = 15;
    SMS_setFrameInterruptHandler(sound_isr);
}
