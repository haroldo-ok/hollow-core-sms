/* ===========================================================================
 * enemies.c - spawning and the behaviour engine for every enemy and boss.
 *
 * Nothing here is specific to one enemy. Each enemy type is a row in
 * tools/content.py: stats plus one or more PHASES, and each phase is a MOVE
 * and an ATTACK with numbers (speed, period, range...). Bosses switch phase as
 * their energy drops. To make a new enemy, combine existing moves and attacks
 * in content.py. To invent a new kind of move or attack, add an MV_ or AT_
 * case below and its name to MOVES / ATTACKS in content.py.
 *
 * Spawns come from tools/world.py (spawn_x/y/t). A spawn wakes when it comes
 * within SPAWN_MARGIN cells of the screen and sleeps again far off screen.
 * Killed enemies stay dead until their spawn point leaves the screen.
 * ======================================================================== */
#include "game.h"

Enemy en[MAX_EN];
Shot es[MAX_ES];
Boom ex[MAX_EX];
Orb orb[MAX_ORB];
unsigned char spawn_state[NUM_SPAWNS];     /* 0 waiting, 1 active, 2 killed (until off screen) */
unsigned char boss_slot, boss_upload, boss_upload_off, boss_kind, boss_hp, boss_dying;
unsigned char boss_dead;
unsigned char es_live, pb_live, ex_live, orb_live;

/* ------------------------------------------------------------------ helpers */
unsigned char overlap(int ax, int ay, unsigned char aw, unsigned char ah,
                      int bx, int by, unsigned char bw, unsigned char bh) {
    return ax < bx + bw && bx < ax + aw && ay < by + bh && by < ay + ah;
}
void add_boom(int x, int y) {
    unsigned char i;
    for (i = 0; i < MAX_EX; i++) if (!ex[i].t) { ex[i].t = EXPLODE_T; ex[i].x = x; ex[i].y = y; ex_live++; return; }
}
static unsigned char shot_dmg;               /* damage of shots fired this call (phase shot_dmg) */
static void enemy_shot(int x, int y, signed char vx, signed char vy) {
    unsigned char i;
    for (i = 0; i < MAX_ES; i++) if (!es[i].life) {
        Shot *s = &es[i];
        s->life = ENEMY_SHOT_LIFE; s->dmg = shot_dmg; s->x = x; s->y = y; s->vx = vx; s->vy = vy; es_live++; return;
    }
}
/* one of 16 rough directions toward (dx, dy), `sp` px/frame on the main axis */
static void aim(int dx, int dy, signed char sp, signed char *vx, signed char *vy) {
    int ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy;
    signed char sx = dx < 0 ? -1 : 1, sy = dy < 0 ? -1 : 1;
    signed char half = (sp + 1) >> 1;
    if (ax > (ay << 1))      { *vx = sx * sp;   *vy = 0; }
    else if (ax > ay)        { *vx = sx * sp;   *vy = sy * half; }
    else if (ay > (ax << 1)) { *vx = 0;         *vy = sy * sp; }
    else                     { *vx = sx * half; *vy = sy * sp; }
}
static void drop_orb(int x, int y) {          /* ~1 in 3 kills drops an energy orb */
    unsigned char i;
    if ((rnd() & 3) == 0) return;
    if (rnd() > 110) return;
    for (i = 0; i < MAX_ORB; i++) if (!orb[i].life) { orb[i].life = ORB_LIFE; orb[i].x = x + 4; orb[i].y = y; orb_live++; return; }
}
/* The enemy being thought about is copied into E (and its phase into P, the
 * player offset into dx/dy) while it moves: SDCC makes far faster code for
 * fixed globals than for fields reached through a pointer. */
static Enemy E;
static const Phase *P;
static int dx, dy;

/* copy an enemy into E and back (LDIR: much faster than SDCC's memcpy) */
#define ENEMY_BYTES 25
typedef char enemy_size_check[sizeof(Enemy) == ENEMY_BYTES ? 1 : -1];   /* fix ENEMY_BYTES if this fails */
static void load_E(Enemy *e) __naked {        /* sdcccall(1): e in HL */
    (void)e;
    __asm
        ld      de, #_E
        ld      bc, #ENEMY_BYTES
        ldir
        ret
    __endasm;
}
static void store_E(Enemy *e) __naked {
    (void)e;
    __asm
        ex      de, hl
        ld      hl, #_E
        ld      bc, #ENEMY_BYTES
        ldir
        ret
    __endasm;
}

/* advance by `speed` eighths of a pixel; returns whole pixels to move this frame */
static unsigned char steps(unsigned char speed) {
    unsigned int a = E.acc + speed;
    E.acc = a & 7;
    return a >> 3;
}

/* ------------------------------------------------------------------ bosses */
static void start_boss(unsigned char kind) {
    boss_kind = kind;
    boss_upload = BOSS_TILES;                   /* stream its art in over a few frames */
    boss_upload_off = 0;
    music_boss = 1; music_restart = 1;
    boss_dying = 0;
}
static void boss_death(void) {
    boss_dead |= enemy_defs[E.type].boss_bit;  /* reveals its drop (content.py 'drop') */
    E.type = 0;
    if (E.sp != 0xFF) spawn_state[E.sp] = 2;
    music_boss = 0;
    redraw_all = 1;                             /* repaint so the drop appears */
}
void boss_upload_vblank(void) {
    if (boss_upload) {
        SMS_mapROMBank(GFX_BANK);
        SMS_loadTiles(boss_tiles + ((unsigned int)(enemy_defs[boss_kind].boss_tiles + boss_upload_off) << 5),
                      256 + S_BOSS + boss_upload_off, BOSS_UPLOAD_STEP * 32);
        SMS_mapROMBank(MAP_BANK);
        boss_upload_off += BOSS_UPLOAD_STEP; boss_upload -= BOSS_UPLOAD_STEP;
    }
}

/* ===================================================================== spawning */
static unsigned char summons;                 /* summoned minions alive */
static Enemy *spawn_enemy(unsigned char t, int x, int y, unsigned char sp) {
    unsigned char i;
    for (i = 0; i < MAX_EN; i++) if (!en[i].type) {
        Enemy *e = &en[i];
        const EnemyDef *d = &enemy_defs[t];
        e->type = t; e->sp = sp; e->flash = 0; e->t = rnd(); e->st = 0; e->a = 0; e->acc = 0;
        e->at = rnd() & 31; e->ph = 0;
        e->x = x; e->y = y; e->bx = x; e->by = y;
        e->dir = (x & 16) ? 1 : -1;
        e->hp = d->hp; e->d = d; e->p = &phases[d->phase0]; e->ground_t = 0;
        if (d->boss_bit) {
            e->hp = 255; boss_hp = d->hp; e->t = 0; e->at = 0; e->dir = -1;
            start_boss(t); boss_slot = i;
        }
        return e;
    }
    return 0;
}
static void activate(unsigned char s) {
    unsigned char t = spawn_t[s];
    if (boss_dead & enemy_defs[t].boss_bit) return;
    /* one boss at a time: they share the boss sprite slot, energy bar and music
     * (the other waits; the scan tries again on a later frame) */
    if (enemy_defs[t].boss_bit && boss_slot != 0xFF && IS_BOSS(en[boss_slot].type)) return;
    if (spawn_enemy(t, spawn_x[s] << 4, spawn_y[s] << 4, s)) spawn_state[s] = 1;
}

static unsigned char win_l, win_t, win_w, win_h, scan_phase;   /* activation window, in cells */
void spawn_scan(void) {
    unsigned char i;
    {
        unsigned char cx = (unsigned int)cam_x >> 4, cy = (unsigned int)cam_y >> 4;
        win_l = cx < SPAWN_MARGIN ? 0 : cx - SPAWN_MARGIN; win_w = cx + 15 + SPAWN_MARGIN - win_l;
        win_t = cy < SPAWN_MARGIN ? 0 : cy - SPAWN_MARGIN; win_h = cy + 11 + SPAWN_MARGIN - win_t;
    }
    scan_phase = (scan_phase + 1) & (SPAWN_SCAN_EVERY - 1);   /* part of the list per frame */
    for (i = scan_phase; i < NUM_SPAWNS; i += SPAWN_SCAN_EVERY) {
        unsigned char st = spawn_state[i];
        unsigned char inside = (unsigned char)(spawn_x[i] - win_l) <= win_w &&
                               (unsigned char)(spawn_y[i] - win_t) <= win_h;
        if (st == 2) { if (!inside) spawn_state[i] = 0; }
        else if (st == 0 && inside) activate(i);
    }
}

void reset_actors(void) {
    unsigned char i;
    for (i = 0; i < MAX_EN; i++) en[i].type = 0;
    for (i = 0; i < MAX_PB; i++) pb[i].life = 0;
    for (i = 0; i < MAX_ES; i++) es[i].life = 0;
    for (i = 0; i < MAX_EX; i++) ex[i].t = 0;
    for (i = 0; i < MAX_ORB; i++) orb[i].life = 0;
    es_live = pb_live = ex_live = orb_live = 0;
    for (i = 0; i < NUM_SPAWNS; i++) spawn_state[i] = 0;
    boss_slot = 0xFF; boss_upload = 0; boss_dying = 0; music_boss = 0; summons = 0;
}

/* ===================================================================== moves
 * Each gets the enemy, its def and phase, and the player's offset (dx, dy).  */
static unsigned char sz;                      /* size of the enemy being moved (16 / 32) */

static unsigned char on_floor(void) {
    return solid_at(E.x + 3, E.y + sz) || solid_at(E.x + sz - 4, E.y + sz);
}
static unsigned char wall_ahead(void) {
    int front = E.dir > 0 ? E.x + sz : E.x - 1;
    return solid_at(front, E.y + (sz >> 1)) || solid_at(front, E.y + sz - 4);
}
static unsigned char ledge_ahead(void) {
    int front = E.dir > 0 ? E.x + sz : E.x - 1;
    return !solid_at(front, E.y + sz);
}
/* walkers/chargers/hoppers fall when there is nothing under them; returns 1 while falling.
 * Standing enemies only re-check the floor every 8 frames (a block could break). */
static unsigned char fall(void) {
    if (E.st) return 0;
    if (E.ground_t) { E.ground_t--; return 0; }
    if (!on_floor()) { E.y += 2; return 1; }
    E.ground_t = 7;
    return 0;
}
/* walls only change at cell edges: look ahead only when the front edge enters a new cell */
static unsigned char at_cell_edge(void) {
    return E.dir > 0 ? ((E.x + sz) & 15) == 0 : (E.x & 15) == 0;
}

static void mv_walk(void) {
    unsigned char n;
    if (E.st == 0) {
        if (fall()) return;
        for (n = steps(P->speed); n; n--) {
            if (at_cell_edge() && (wall_ahead() || ledge_ahead())) { E.dir = -E.dir; break; }
            E.x += E.dir;
        }
        if (P->param && ++E.a >= P->param) { E.st = 1; E.a = 0; E.by = E.y; }  /* hop */
    } else {                                    /* hop: a parabola from by */
        unsigned char h = ++E.a;
        E.y = E.by - ((h * (BOSS_HOP_FRAMES - h)) >> 3);
        if (!wall_ahead()) E.x += E.dir;
        if (h >= BOSS_HOP_FRAMES) { E.st = 0; E.a = 0; E.y = E.by; if (sz == 32) { shake = 8; sfx(SFX_BREAK); } }
    }
}
static void mv_fly(void) {
    unsigned int r = P->param == 255 ? 999 : P->param, w = r + r - 1;
    if ((unsigned int)(dx + r - 1) < w && (unsigned int)(dy + r - 1) < w) {
        unsigned char n;
        for (n = steps(P->speed); n; n--) {
            E.x += dx > 0 ? 1 : dx < 0 ? -1 : 0;
            if (n & 1) E.y += dy > 0 ? 1 : dy < 0 ? -1 : 0;
        }
    } else if ((E.t & 7) == 0) E.y += (E.t & 64) ? 1 : -1;   /* idle bob */
}
static void mv_patrol(void) {
    unsigned char n;
    for (n = steps(P->speed); n; n--) {
        if ((at_cell_edge() && wall_ahead()) || E.x > E.bx + P->param || E.x < E.bx - P->param) E.dir = -E.dir;
        E.x += E.dir;
    }
    E.y = E.by + (sin64[(E.t >> 1) & 63] >> 3);
}
static void mv_hop(void) {
    if (E.st == 0) {
        if (fall()) return;
        if (++E.a > P->param && dx > -128 && dx < 128) { E.st = 1; E.a = 0; E.by = E.y; E.dir = dx > 0 ? 1 : -1; }
    } else {
        unsigned char h = ++E.a, n;
        int ny = E.by - ((h * (HOP_FRAMES - h)) >> 3);
        for (n = steps(P->speed); n; n--) if (!wall_ahead()) E.x += E.dir;
        if (h < HOP_FRAMES / 2 && solid_at(E.x + (sz >> 1), ny)) E.a = HOP_FRAMES - h;   /* bonked */
        E.y = ny;
        if (h >= HOP_FRAMES) { E.st = 0; E.a = 0; E.y = E.by; }
    }
}
static void mv_sine(void) {
    unsigned char n;
    for (n = steps(P->speed); n; n--)
        if ((dx > 0 && !solid_at(E.x + sz, E.y + 8)) || (dx < 0 && !solid_at(E.x - 1, E.y + 8)))
            E.x += dx > 0 ? 1 : -1;
    E.y = E.by + ((sin64[(E.t >> 1) & 63] * (int)P->param) >> 6);
}
static void mv_charge(void) {
    int r = P->param == 255 ? 999 : P->param;
    if (fall()) return;
    switch (E.st) {
    case 0:                                     /* watching */
        if (dx > -r && dx < r && dy > -40 && dy < 24) { E.st = 1; E.dir = dx > 0 ? 1 : -1; }
        break;
    case 1: {                                   /* rushing */
        unsigned char n;
        for (n = steps(P->speed); n; n--) {
            if (at_cell_edge() && (wall_ahead() || ledge_ahead())) {
                E.st = 2; E.a = CHARGE_REST;
                if (sz == 32) { shake = 10; sfx(SFX_BREAK); }
                break;
            }
            E.x += E.dir;
        }
        break; }
    default:                                    /* stunned after a wall */
        if (--E.a == 0) E.st = 0;
    }
}
static void mv_orbit(void) {
    unsigned char a;
    E.a += steps(P->speed);
    a = E.a;
    E.x = E.bx + ((sin64[a & 63] * (int)P->param) >> 6);
    E.y = E.by + ((sin64[(a << 1) & 63] * (int)P->param) >> 7);
}

/* ===================================================================== attacks */
static void summon(unsigned char t, int x, int y) {
    Enemy *m;
    if (summons >= MAX_SUMMONS) return;
    m = spawn_enemy(t, x, y, 0xFF);
    if (m) { summons++; add_boom(x, y); }
}
static void attack(void) {
    int cx, cy, r;
    signed char vx, vy, sp, s;
    if (!P->period || ++E.at < P->period) return;     /* (most frames end here) */
    E.at = 0;
    cx = E.x + (sz >> 1) - 4; cy = E.y + (sz >> 1) - 8; /* shot origin: our centre */
    sp = P->shot; s = dx > 0 ? sp : -sp;
    r = (int)P->range8 << 3;
    if (r && (dx < -r || dx > r || dy < -r || dy > r)) return;
    shot_dmg = P->shot_dmg;
    switch (P->attack) {
    case AT_AIMED:    aim(dx, dy, sp, &vx, &vy); enemy_shot(cx, cy, vx, vy); break;
    case AT_FORWARD:  enemy_shot(cx, cy, s, 0); break;
    case AT_FORWARD3: enemy_shot(cx, cy, s, 0); enemy_shot(cx, cy, s, -1); enemy_shot(cx, cy, s, 1); break;
    case AT_SPREAD3:
        aim(dx, dy, sp, &vx, &vy);
        enemy_shot(cx, cy, vx, vy);
        if (vy == 0) { enemy_shot(cx, cy, vx, -1); enemy_shot(cx, cy, vx, 1); }
        else if (vx == 0) { enemy_shot(cx, cy, -1, vy); enemy_shot(cx, cy, 1, vy); }
        else { enemy_shot(cx, cy, vx, 0); enemy_shot(cx, cy, 0, vy); }
        break;
    case AT_DOWN:     if (dy > 0) enemy_shot(cx, cy, 0, sp); break;
    case AT_RING:
        enemy_shot(cx, cy, sp, 0); enemy_shot(cx, cy, -sp, 0); enemy_shot(cx, cy, 0, sp); enemy_shot(cx, cy, 0, -sp);
        enemy_shot(cx, cy, sp, sp); enemy_shot(cx, cy, -sp, sp); enemy_shot(cx, cy, sp, -sp); enemy_shot(cx, cy, -sp, -sp);
        break;
    case AT_BOTH:     enemy_shot(cx, cy, sp, 0); enemy_shot(cx, cy, -sp, 0); break;
    case AT_SUMMON:   summon(P->summon, E.x + (sz >> 2), E.y - 8); break;
    }
}

/* ===================================================================== one enemy */
/* returns 1 if touching it should hurt the player this frame */
static unsigned char think(void) {
    const EnemyDef *d = E.d;
    sz = d->size;
    if (d->boss_bit) {
        if (boss_upload) return 0;              /* still streaming its art in */
        if (boss_dying) {
            if ((boss_dying & 3) == 0) { add_boom(E.x + (rnd() & 15), E.y + (rnd() & 15)); shake = 6; }
            if (--boss_dying == 0) boss_death();
            return 0;
        }
        while (E.ph + 1 < d->nphases && boss_hp <= E.p[1].hp) {
            unsigned char old = E.p->move;
            if (E.st && (old == MV_WALK || old == MV_HOP)) E.y = E.by;   /* land a hop */
            if (old != MV_ORBIT) E.a = 0;
            E.ph++; E.p++; E.st = 0; flash_t = 6; flash_col = 0x11;   /* phase change flash */
        }
    }
    P = E.p;
    switch (P->move) {
    case MV_WALK:   mv_walk(); break;
    case MV_FLY:    mv_fly(); break;
    case MV_PATROL: mv_patrol(); break;
    case MV_HOP:    mv_hop(); break;
    case MV_SINE:   mv_sine(); break;
    case MV_CHARGE: mv_charge(); break;
    case MV_ORBIT:  mv_orbit(); break;
    default:        if (E.st == 0) fall();    /* MV_STILL: just sit (or drop to the floor) */
    }
    if (E.type) attack();
    return 1;
}

/* ===================================================================== damage */
void damage_enemy(Enemy *e, unsigned char dmg, unsigned char weapon) {
    const EnemyDef *d = e->d;
    e->flash = HIT_FLASH;
    if (!(d->weak_mask & bitm[weapon])) { sfx(SFX_BREAK); return; }   /* immune: clink */
    sfx(SFX_HIT);
    if (d->boss_bit) {
        if (boss_upload || boss_dying) return;
        boss_hp = boss_hp > dmg ? boss_hp - dmg : 0;
        if (!boss_hp) { boss_dying = BOSS_DEATH_T; sfx(SFX_BOOM); }
    } else if (e->hp <= dmg) {
        add_boom(e->x, e->y);
        drop_orb(e->x, e->y);
        if (e->sp == 0xFF) summons--; else spawn_state[e->sp] = 2;
        e->type = 0;
    } else e->hp -= dmg;
}

/* ===================================================================== per frame
 * (the hottest code in the game: small functions on fixed globals, pointer
 * walks and unsigned range checks keep SDCC's output tight) */
static void step_enemy(void) {
    const EnemyDef *d;
    unsigned char hit, t = 0;
    E.t++;
    if (E.flash) E.flash--;
    dx = px - E.x; dy = py - E.y;
    hit = think();
    if (!E.type) return;
    d = E.d;
    if (hit) {
        /* touching it? the player's box (px+3, py+2, 10x14) against its hitbox
         * (x+hx, y+hy, hw x hh), written as two unsigned range checks on dx/dy */
        unsigned char ax = d->hx + d->hw - 4, ay = d->hy + d->hh - 3;
        if ((unsigned int)(ax - dx) < (unsigned char)(d->hw + 9) &&
            (unsigned int)(ay - dy) < (unsigned char)(d->hh + 13))
            hurt_player(E.x + (d->size >> 1), d->dmg);
    }
    /* the sprite to draw this frame (render.c just reads it) */
    if (!(E.flash & 2) && !(d->boss_bit && (boss_upload || (boss_dying & 4)))) {
        unsigned char use_a = d->anim == ANIM_STATE ? E.st != 0 : (E.t & bitm[d->anim]);
        t = use_a ? d->frame_a : d->frame_b;
    }
    E.tile = t;
}

/* enemy shots: player box (px+3, py+2, 10x14) vs shot box (x+1, y+5, 6x6) */
static void update_shots(void) {
    Shot *s = es;
    unsigned char i;
    int shot_l = cam_x - 16, shot_t = cam_y - 16;
    es_live = 0;
    for (i = MAX_ES; i; i--, s++) {
        int x, y;
        if (!s->life) continue;
        s->life--;
        x = s->x + s->vx; s->x = x;
        y = s->y + s->vy; s->y = y;
        if ((unsigned int)(x - shot_l) > 280 || (unsigned int)(y - shot_t) > 216 ||
            ((s->life & 1) && solid_at(x + 4, y + 8))) { s->life = 0; continue; }   /* walls: every 2nd frame */
        if ((unsigned int)(x - px + 3) < 15 && (unsigned int)(y - py + 8) < 19) {
            hurt_player(x + 4, s->dmg); s->life = 0; continue;
        }
        es_live++;
    }
}
static void update_orbs(void) {
    Orb *o = orb;
    unsigned char i;
    orb_live = 0;
    for (i = MAX_ORB; i; i--, o++) {
        if (!o->life) continue;
        o->life--;
        if (!solid_at(o->x + 4, o->y + 12)) o->y++;
        if (overlap(px + 2, py, 12, 16, o->x, o->y + 4, 8, 8)) {
            o->life = 0; hp += ORB_HEAL; if (hp > hp_max) hp = hp_max; sfx(SFX_PICKUP); continue;
        }
        if (o->life) orb_live++;
    }
}

void update_enemies(void) {
    unsigned char i;
    Enemy *e = en;
    /* "far off screen" box (enemies leaving it are put back to sleep) */
    int far_l = cam_x - DESPAWN_MARGIN, far_t = cam_y - DESPAWN_MARGIN;
    for (i = MAX_EN; i; i--, e++) {
        if (!e->type) continue;
        if ((unsigned int)(e->x - far_l) > 256 + 2 * DESPAWN_MARGIN ||
            (unsigned int)(e->y - far_t) > 192 + 2 * DESPAWN_MARGIN) {
            if (e->sp == 0xFF) summons--; else spawn_state[e->sp] = 0;   /* sleep */
            if (IS_BOSS(e->type)) music_boss = 0;
            e->type = 0; continue;
        }
        /* off screen, enemies only think every other frame (they are awake
         * SPAWN_MARGIN cells around the view so they're in place when it arrives) */
        if (((frame_ct ^ i) & 1) && ((unsigned int)(e->x - cam_x + 32) > 320 ||
                                    (unsigned int)(e->y - cam_y + 32) > 256)) continue;
        load_E(e);                            /* work on a copy in E (see top) */
        step_enemy();
        store_E(e);
    }
    if (es_live) update_shots();
    if (orb_live) update_orbs();
}
