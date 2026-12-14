/* ===========================================================================
 * weapons.c - the player's weapons, run from weapon_defs (tools/content.py).
 *
 * A weapon is a pattern plus numbers:
 *   PAT_STRAIGHT  one shot                PAT_SPREAD   three shots in a fan
 *   PAT_MISSILE   one shot that speeds up PAT_WAVE     a shot that snakes
 * Each WeaponDef also gives speed, life, damage, cooldown, how many may be on
 * screen, whether shots pierce enemies or pass through walls, which blocks
 * they break (BRK_* bits) and their sprites. Hold UP to fire upward.
 * Adding a new *pattern* means a case in fire_weapon() and move_shot().
 * ======================================================================== */
#include "game.h"

Bullet pb[MAX_PB];
unsigned char weapons_owned, cur_weapon, fire_cool;

static unsigned char count_shots(unsigned char w) {
    unsigned char i, n = 0;
    for (i = 0; i < MAX_PB; i++) if (pb[i].life && pb[i].w == w) n++;
    return n;
}
static void add_shot(unsigned char w, int x, int y, signed char vx, signed char vy) {
    unsigned char i;
    for (i = 0; i < MAX_PB; i++) if (!pb[i].life) {
        Bullet *b = &pb[i];
        b->life = weapon_defs[w].life; b->w = w; b->t = 0; pb_live++;
        b->x = x; b->y = y; b->ox = vy ? x : y;      /* wave: the line it swings around */
        b->vx = vx; b->vy = vy;
        return;
    }
}

void fire_weapon(unsigned char up) {
    const WeaponDef *d = &weapon_defs[cur_weapon];
    signed char s, sp;
    int x, y;
    if (!(weapons_owned & bitm[cur_weapon]) || fire_cool) return;
    if (count_shots(cur_weapon) + (d->pattern == PAT_SPREAD ? 2 : 0) >= d->max) return;
    fire_cool = d->cooldown;
    sp = d->pattern == PAT_MISSILE ? MISSILE_START : d->speed;
    s = facing ? -1 : 1;
    if (sliding) s = -s;                              /* wall-sliding: fire away from the wall */
    if (up) { x = px + 4; y = py - 10; }
    else    { x = px + (s < 0 ? -4 : 12); y = py + 1; }
    if (up) add_shot(cur_weapon, x, y, 0, -sp);
    else    add_shot(cur_weapon, x, y, s * sp, 0);
    if (d->pattern == PAT_SPREAD) {                   /* the two outer shots of the fan */
        if (up) { add_shot(cur_weapon, x, y, -1, -sp); add_shot(cur_weapon, x, y, 1, -sp); }
        else    { add_shot(cur_weapon, x, y, s * sp, -1); add_shot(cur_weapon, x, y, s * sp, 1); }
    }
    sfx(d->sfx);
}

void next_weapon(void) {                              /* DOWN + 1 */
    unsigned char i, w = cur_weapon;
    for (i = 0; i < NUM_WEAPONS; i++) {
        w = (w + 1 == NUM_WEAPONS) ? 0 : w + 1;
        if (weapons_owned & bitm[w]) break;
    }
    if (w != cur_weapon) { cur_weapon = w; sfx(SFX_PICKUP); }
}

static void move_shot(Bullet *b, const WeaponDef *d) {
    b->t++;
    switch (d->pattern) {
    case PAT_MISSILE:                                 /* accelerate to full speed */
        if ((b->t & 3) == 0) {
            if (b->vx > 0 && b->vx < (signed char)d->speed) b->vx++;
            if (b->vx < 0 && b->vx > -(signed char)d->speed) b->vx--;
            if (b->vy < 0 && b->vy > -(signed char)d->speed) b->vy--;
        }
        b->x += b->vx; b->y += b->vy;
        break;
    case PAT_WAVE:                                    /* swing across its line of travel */
        if (b->vy) { b->y += b->vy; b->x = b->ox + (sin64[(b->t << 2) & 63] >> WAVE_AMP); }
        else       { b->x += b->vx; b->y = b->ox + (sin64[(b->t << 2) & 63] >> WAVE_AMP); }
        break;
    default:
        b->x += b->vx; b->y += b->vy;
    }
}

void update_bullets(void) {
    unsigned char i, j;
    Bullet *b = pb;
    if (fire_cool) fire_cool--;
    if (pb_live) {
    pb_live = 0;
    for (i = MAX_PB; i; i--, b++) {
        const WeaponDef *d;
        int hx, hy;
        unsigned char p;
        if (!b->life) continue;
        d = &weapon_defs[b->w];
        b->life--;
        move_shot(b, d);
        hx = b->x + 4; hy = b->y + 8;
        if (hx < cam_x || hx > cam_x + 256 || hy < cam_y - 8 || hy > cam_y + 200) { b->life = 0; continue; }
        if (!d->walls) {
            p = prop_at(hx, hy);
            if (IS_SOLID(p)) {
                unsigned char brk = p == P_BREAKB ? BRK_B : p == P_BREAKR ? BRK_R : p == P_BREAKG ? BRK_G : 0;
                if (brk & d->breaks) break_column(hx >> 4, hy >> 4, p);
                else add_boom(hx - 8, hy - 8);
                b->life = 0;
                continue;
            }
        }
        {
            Enemy *e = en;
            for (j = MAX_EN; j; j--, e++) {
                unsigned char sz;
                if (!e->type || e->flash) continue;
                sz = e->d->size;
                if ((unsigned int)(hx - e->x) < sz && (unsigned int)(hy - e->y) < sz) {
                    if (!d->pierce) b->life = 0;
                    damage_enemy(e, d->dmg, b->w);
                    if (d->pattern == PAT_MISSILE) add_boom(e->x, e->y);
                    break;
                }
            }
        }
        if (b->life) pb_live++;
    }
    }
    if (ex_live) {
        Boom *x = ex;
        ex_live = 0;
        for (i = MAX_EX; i; i--, x++) if (x->t) { if (--x->t) ex_live++; }
    }
}
