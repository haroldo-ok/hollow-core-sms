/* ===========================================================================
 * HOLLOW CORE - a scrolling metroidvania for the Sega Master System
 * devkitSMS / SMSlib / SDCC.  96 KB ROM: code + tables in the fixed 32 KB,
 * common graphics in bank 2, the 128x120 world map in bank 3 (kept mapped in
 * play), and each area's scenery + enemy sprites in banks 4 and 5.
 *
 * main.c: start-up, the game-state loop and the per-frame order of work.
 * (Music and sound effects are not in the loop: they run from the frame
 * interrupt, see sound.c.)
 * See game.h for where everything else lives.
 * ======================================================================== */
#include "game.h"

unsigned char game_state, frame_ct, state_timer, play_sub;
unsigned int play_seconds;
unsigned int keys, pressed, prev_keys;
unsigned char flash_t, flash_col, shake;
unsigned char item_screen_pending, redraw_all;
static unsigned char rng_s = 0x5A;

const unsigned char bitm[8] = { 1, 2, 4, 8, 16, 32, 64, 128 };
const signed char sin64[64] = {
    0, 6, 12, 19, 24, 30, 36, 41, 45, 49, 53, 56, 59, 61, 63, 64, 64, 64, 63, 61, 59, 56, 53, 49,
    45, 41, 36, 30, 24, 19, 12, 6, 0, -6, -12, -19, -24, -30, -36, -41, -45, -49, -53, -56, -59, -61,
    -63, -64, -64, -64, -63, -61, -59, -56, -53, -49, -45, -41, -36, -30, -24, -19, -12, -6 };

unsigned char rnd(void) {
    rng_s ^= rng_s << 3; rng_s ^= rng_s >> 5; rng_s ^= rng_s << 1;
    return rng_s;
}

/* read the pad once per frame; edges are detected here (not in the IRQ) so a
 * slow frame can never swallow a button press */
static void read_pad(void) {
    keys = SMS_getKeysStatus();
    pressed = keys & ~prev_keys; prev_keys = keys;
}
void frame_tick(void) {
    SMS_waitForVBlank();
    read_pad();
}

/* everything that touches VRAM, right after VBlank starts */
static void vblank_work(void) {
    SMS_copySpritestoSAT();
    stream_vblank();
    boss_upload_vblank();
    if (flash_t) { flash_t--; SMS_setBGPaletteColor(0, flash_t ? flash_col : 0); }
    if ((frame_ct & 15) == 0) {          /* lava / glow shimmer: swap colours 14 and 15 */
        unsigned char a = (frame_ct & 16) ? 15 : 14;
        SMS_setBGPaletteColor(14, bg_palette[a]);
        SMS_setBGPaletteColor(15, bg_palette[a ^ 1]);
    }
}

static void new_game(void) {
    unsigned int i;
    player_reset();
    boss_dead = 0; cur_area = 0;
    for (i = 0; i < sizeof(cleared); i++) cleared[i] = 0;
    for (i = 0; i < sizeof(explored); i++) explored[i] = 0;
    play_seconds = 0; play_sub = 0;
    flash_t = 0; shake = 0;
    reset_actors();
    center_camera();
}

static void respawn(void) {
    px = save_x; py = save_y; pxf = pyf = 0;
    cur_area = area_of(py);
    pvx = pvy = 0; climbing = sliding = kick_t = dash_t = gliding = 0; hp = hp_max; invuln = RESPAWN_INVULN; on_save = 1;
    reset_actors();
    center_camera();
    music_on = 1; music_restart = 1;
    game_state = ST_PLAY;
    back_to_play();
}

/* one frame of play; returns 0 if a full-screen page interrupted it */
static unsigned char play_frame(void) {
    read_pad();
    frame_ct++;
    if (game_state == ST_PLAY) {
        if (SMS_queryPauseRequested()) { SMS_resetPauseRequest(); map_screen(); return 0; }
        update_player();
        if (game_state == ST_WIN) return 0;
        if (item_screen_pending) { unsigned char m = item_screen_pending; item_screen_pending = 0; item_screen(m); return 0; }
        update_enemies();
        update_bullets();
        if (++play_sub == 60) { play_sub = 0; play_seconds++; }
    } else {                                   /* ST_DEAD: let the explosion play out */
        update_bullets();
        if (--state_timer == 0) { respawn(); return 0; }
    }
    update_camera();
    spawn_scan();
    if (shake) shake--;
    if (redraw_all) {                          /* a boss drop appeared: repaint everything */
        redraw_all = 0;
        back_to_play();
        return 0;
    }
    draw_sprites();
    SMS_waitForVBlank();
    vblank_work();
    return 1;
}

void main(void) {
    SMS_displayOff();
    SMS_VRAMmemsetW(0, 0, 16384);
    load_common_gfx();                     /* tiles 96+ and the shared sprites; the font and
                                              each area's scenery take turns in 0..95 */
    SMS_loadBGPalette(bg_palette);
    SMS_loadSpritePalette(spr_palette);
    SMS_setBackdropColor(0);
    SMS_setSpriteMode(SPRITEMODE_TALL);
    SMS_VDPturnOnFeature(VDPFEATURE_LEFTCOLBLANK);   /* hides the column being streamed in */
    SMS_VDPturnOnFeature(VDPFEATURE_SHIFTSPRITES);   /* lets sprites enter at the left edge */
    sound_init();                          /* music + effects now run from the frame interrupt */

    game_state = ST_TITLE;
    music_on = 1;
    title_screen();

    for (;;) {
        switch (game_state) {
        case ST_TITLE:
            frame_tick();
            if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) {
                new_game();
                game_state = ST_PLAY; music_on = 1; music_restart = 1;
                sfx(SFX_SAVE);
                screen_off();
                back_to_play();
            }
            break;
        case ST_WIN:
            if (state_timer == 0) { win_screen(); state_timer = 1; }
            frame_tick();
            if (state_timer < 90) state_timer++;
            else if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) { game_state = ST_TITLE; title_screen(); }
            break;
        default:                               /* ST_PLAY, ST_DEAD */
            play_frame();
        }
    }
}

SMS_EMBED_SEGA_ROM_HEADER(9999, 0);
SMS_EMBED_SDSC_HEADER_AUTO_DATE(2, 0, "Claude", "Hollow Core",
    "A scrolling metroidvania. Built with devkitSMS & SMSlib.");
