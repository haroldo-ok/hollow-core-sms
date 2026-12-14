/* ===========================================================================
 * render.c - builds the sprite list each frame (HUD, player, actors).
 *
 * Sprites are 8x16 ("tall" mode); a 16x16 actor is two sprites, a 32x32
 * boss is eight. The VDP shows at most 8 sprites on one scanline, so the
 * HUD is added first to always win that budget. Sprites are shifted 8 px
 * left by the VDP (so they can slide in at the left edge): x + 8 below.
 * ======================================================================== */
#include "game.h"

static int org_x, org_y;                 /* cam - sprite offsets, set once per frame */
static void spr(int x, int y, unsigned char tile) {
    unsigned int sx = x - org_x, sy = y - org_y;             /* on screen: sx 0..255, sy 0..206 */
    if (sx > 255 || sy > 206) return;
    SMS_addSprite((unsigned char)sx, (unsigned char)(sy - 16), tile);
}
static void spr16(int x, int y, unsigned char t) {
    unsigned int sx = x - org_x, sy = y - org_y;
    if (sy > 206) return;
    if (sx <= 255) SMS_addSprite((unsigned char)sx, (unsigned char)(sy - 16), t);
    sx += 8;
    if (sx <= 255) SMS_addSprite((unsigned char)sx, (unsigned char)(sy - 16), t + 2);
}
static void spr32(int x, int y, unsigned char t) {
    unsigned int sx = x - org_x, sy = y - org_y, sy2 = sy + 16;
    if (sx <= 255 - 24) {                     /* fully on screen across: 4 sprites per row in one call */
        if (sy <= 206) SMS_addFourAdjoiningSprites((unsigned char)sx, (unsigned char)(sy - 16), t);
        if (sy2 <= 206) SMS_addFourAdjoiningSprites((unsigned char)sx, (unsigned char)(sy2 - 16), t + 8);
        return;
    }
    {
        unsigned char c;
        for (c = 4; c; c--, sx += 8, t += 2) {
            if (sx > 255) continue;
            if (sy <= 206) SMS_addSprite((unsigned char)sx, (unsigned char)(sy - 16), t);
            if (sy2 <= 206) SMS_addSprite((unsigned char)sx, (unsigned char)(sy2 - 16), t + 8);
        }
    }
}
static void hud_num(unsigned char x, unsigned char v) {          /* two big digits */
    unsigned char tens = 0;
    while (v >= 10) { v -= 10; tens += 2; }
    SMS_addSprite(x, 7, S_DIGIT0 + tens);
    SMS_addSprite(x + 8, 7, S_DIGIT0 + (v << 1));
}

static unsigned char player_frame(void) {
    unsigned char t;
    if (climbing) return S_CLIMB;
    if (sliding) return sliding == 1 ? S_SLIDE_R : S_SLIDE_L;
    if (gliding) return facing ? S_JUMP_L : S_JUMP_R;
    if (!grounded) t = S_JUMP_R;
    else if (pvx) t = ((anim >> 3) & 1) ? S_RUN1_R : S_RUN2_R;
    else t = S_STAND_R;
    if (facing) t += S_STAND_L;                 /* left-facing frames follow the right-facing ones */
    return t;
}

/* each pool gets its own small function: SDCC keeps the walking pointer in
 * registers that way (one big function spills everything to the stack) */
static void draw_bullets(void) {
    Bullet *b = pb;
    unsigned char i;
    for (i = MAX_PB; i; i--, b++) if (b->life) {
        const WeaponDef *w = &weapon_defs[b->w];
        spr(b->x, b->y, b->vx > 0 ? w->spr_r : b->vx < 0 ? w->spr_l : w->spr_u);
    }
}
static void draw_shots(void) {
    Shot *s = es;
    unsigned char i;
    for (i = MAX_ES; i; i--, s++) if (s->life) spr(s->x, s->y, S_ENSHOT);
}
static void draw_orbs(void) {
    Orb *o = orb;
    unsigned char i;
    for (i = MAX_ORB; i; i--, o++)
        if (o->life && (o->life > ORB_BLINK || (o->life & 4))) spr(o->x, o->y, S_ORB);
}
static void draw_enemies(void) {
    Enemy *e = en;
    unsigned char i;
    for (i = MAX_EN; i; i--, e++) {           /* (update_enemies picked each frame) */
        unsigned char t = e->tile;
        if (!t || !e->type) continue;
        if (e->d->size == 32) spr32(e->x, e->y, t);
        else spr16(e->x, e->y, t);
    }
}
static void draw_booms(void) {
    Boom *x = ex;
    unsigned char i;
    for (i = MAX_EX; i; i--, x++) if (x->t & 1) spr16(x->x, x->y, S_EXPLODE);
}

void draw_sprites(void) {
    org_x = cam_x - 8; org_y = cam_y - 15;
    SMS_initSprites();
    if (game_state == ST_PLAY || game_state == ST_DEAD) {
        SMS_addSprite(16, 7, S_EICON);
        hud_num(26, hp);
        if (weapons_owned) SMS_addSprite(48, 7, weapon_defs[cur_weapon].spr_r);   /* current weapon */
        if (boss_slot != 0xFF && IS_BOSS(en[boss_slot].type) && !boss_upload) {
            SMS_addSprite(222, 7, S_EICON); hud_num(232, boss_hp);
        }
    }
    if (game_state != ST_DEAD && (!invuln || (invuln & 2))) spr16(px, py, player_frame());
    if (pb_live) draw_bullets();
    if (es_live) draw_shots();
    if (orb_live) draw_orbs();
    draw_enemies();
    if (ex_live) draw_booms();
    SMS_finalizeSprites();
}
