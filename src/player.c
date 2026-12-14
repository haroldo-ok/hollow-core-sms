/* ===========================================================================
 * player.c - movement, abilities, pickups, saves and elevators.
 *
 * Abilities are bits in `abilities` (AB_* from tools/content.py):
 *   AB_BOOTS  air jump          AB_CLAWS  wall slide + wall jump
 *   AB_DASH   double-tap dash   AB_GLIDER hold 2 while falling to glide
 *   AB_HIJUMP higher jumps      AB_HEAT   lava can't hurt
 *   AB_KEY    opens the Core doors (world.c hides them)
 * Their numbers are in config.h.
 *
 * Position: px, py = sprite top-left in world pixels; pxf/pyf = 1/16 px.
 * Hitbox: x+3 .. x+12, y+2 .. y+15 (a 10 x 14 box in the 16 x 16 sprite).
 * Movement is resolved one pixel at a time against the map, so fast falls
 * never tunnel through floors.
 * ======================================================================== */
#include "game.h"

int px, py, pvx, pvy, save_x, save_y;
unsigned char pxf, pyf, facing, grounded, air_jumps, climbing, sliding, kick_t, drop_t, anim;
unsigned char dash_t, gliding;
signed char wall_dir, dash_dir;
static unsigned char tap_t, tap_dir;          /* double-tap detection for the dash */
unsigned char hp, hp_max, invuln, on_save, items_got;
unsigned char abilities;

/* ------------------------------------------------------------------ collision */
static unsigned char blocked_x(int edge) {
    return solid_at(edge, py + 2) || solid_at(edge, py + 8) || solid_at(edge, py + 15);
}
static void move_x(void) {
    int t = (int)pxf + pvx;
    int d = t >> 4;
    pxf = t & 15;
    wall_dir = 0;
    while (d) {
        signed char s = d > 0 ? 1 : -1;
        int edge = s > 0 ? px + 13 : px + 2;
        if (blocked_x(edge)) {
            if (dash_t) {                             /* dashing shatters yellow blocks */
                unsigned char k;
                for (k = 2; k < 16; k += 6)
                    if (prop_at(edge, py + k) == P_BREAKY)
                        break_column((unsigned int)edge >> 4, (unsigned int)(py + k) >> 4, P_BREAKY);
                if (!blocked_x(edge)) continue;
            }
            pxf = s > 0 ? 15 : 0; wall_dir = s; pvx = 0; dash_t = 0; return;
        }
        px += s; d -= s;
    }
}
/* one-way platforms and ladder tops: solid only from above, at a cell's top edge */
static unsigned char oneway_at(int x, int feet) {
    unsigned char p;
    if (feet & 15) return 0;
    p = prop_at(x, feet);
    if (p == P_ONEWAY) return 1;
    if (p == P_LADDER && prop_at(x, feet - 16) != P_LADDER) return 1;
    return 0;
}
static unsigned char feet_support(int feet) {
    if (solid_at(px + 3, feet) || solid_at(px + 12, feet)) return 1;
    if (climbing || drop_t) return 0;
    return oneway_at(px + 3, feet) || oneway_at(px + 12, feet);
}
static void move_y(void) {
    int t = (int)pyf + pvy;
    int d = t >> 4;
    pyf = t & 15;
    while (d) {
        if (d > 0) {
            if (feet_support(py + 16)) { pyf = 0; pvy = 0; return; }
            py++; d--;
        } else {
            if (solid_at(px + 3, py + 1) || solid_at(px + 12, py + 1)) { pyf = 0; pvy = 0; return; }
            py--; d++;
        }
    }
}

/* ------------------------------------------------------------------ damage */
void hurt_player(int from_x, unsigned char dmg) {
    if (invuln || game_state != ST_PLAY) return;
    hp = hp > dmg ? hp - dmg : 0;
    invuln = HURT_INVULN; climbing = 0; sliding = 0; kick_t = 0;
    pvy = -KNOCK_VY;
    pvx = (px + 8 < from_x) ? -KNOCK_VX : KNOCK_VX;
    kick_t = KNOCK_LOCK;
    flash_t = FLASH_HURT_T; flash_col = FLASH_HURT_COL; dash_t = 0;
    sfx(SFX_HURT);
    if (hp == 0) {
        game_state = ST_DEAD; state_timer = DEATH_FRAMES; music_on = 0;
        add_boom(px, py); sfx(SFX_BOOM);
    }
}

/* ------------------------------------------------------------------ items */
/* what an item does comes from content.py: item_effect / item_arg */
static void collect(unsigned char cx, unsigned char cy, unsigned char m) {
    unsigned char k = m - MT_FIRST_ITEM, arg = item_arg[k];
    set_cleared(cx, cy);
    sfx(SFX_PICKUP);
    switch (item_effect[k]) {
    case FX_WEAPON:  weapons_owned |= bitm[arg]; cur_weapon = arg; break;
    case FX_ABILITY: abilities |= arg; break;
    case FX_TANK:    hp_max += arg; break;
    case FX_WIN:     game_state = ST_WIN; state_timer = 0; music_on = 0; return;
    }
    items_got++;
    hp = hp_max;
    item_screen_pending = m;                          /* main loop shows the item screen */
}

/* ------------------------------------------------------------------ per frame */
static void update_ladder(int cx, unsigned char dn) {
    pvy = (keys & PORT_A_KEY_UP) ? -CLIMB : dn ? CLIMB : 0;
    if (keys & PORT_A_KEY_LEFT) facing = 1;
    if (keys & PORT_A_KEY_RIGHT) facing = 0;
    move_y();
    if (pvy < 0 && prop_at(cx, py + 15) != P_LADDER) {          /* climbed out the top */
        climbing = 0; py = ((((py + 15) >> 4) + 1) << 4) - 16; pyf = 0;
    } else if (prop_at(cx, py + 8) != P_LADDER && prop_at(cx, py + 15) != P_LADDER) climbing = 0;
    else if (pvy > 0 && solid_at(cx, py + 16)) climbing = 0;     /* reached the floor */
    if (pressed & PORT_A_KEY_2) { climbing = 0; pvy = -LADDER_JUMP_V; sfx(SFX_JUMP); }
    if (pvy) anim++;
}

/* Dash Boots: tap a direction twice quickly while on the ground */
static void check_dash(void) {
    unsigned char d = (pressed & PORT_A_KEY_LEFT) ? 1 : (pressed & PORT_A_KEY_RIGHT) ? 2 : 0;
    if (tap_t) tap_t--;
    if (!d) return;
    if (HAS(AB_DASH) && grounded && tap_t && tap_dir == d) {
        dash_t = DASH_T; dash_dir = d == 1 ? -1 : 1; tap_t = 0; sfx(SFX_ZAP);
    } else { tap_t = DASH_TAP_WINDOW; tap_dir = d; }
}

static unsigned char jump_v;
static void update_platforming(unsigned char dn) {
    /* ---- horizontal: dash, knockback / wall-kick lock, or walking */
    jump_v = HAS(AB_HIJUMP) ? JUMP_V_HI : JUMP_V;
    check_dash();
    if (dash_t) {
        dash_t--; pvx = dash_dir * DASH_V; facing = dash_dir < 0;
        if (!grounded) dash_t = 0;                    /* dashes stay on the ground */
        if ((anim & 3) == 0) add_boom(px - dash_dir * 6, py + 2);
    }
    else if (kick_t) kick_t--;
    else if (keys & PORT_A_KEY_LEFT)  { pvx = gliding ? -GLIDE_VX : -WALK; facing = 1; }
    else if (keys & PORT_A_KEY_RIGHT) { pvx = gliding ? GLIDE_VX : WALK; facing = 0; }
    else pvx = 0;
    move_x();

    /* ---- wall slide (Grip Claws): 1 = wall on the left, 2 = on the right */
    sliding = 0;
    if (HAS(AB_CLAWS) && !grounded && pvy > 0) {
        if ((keys & PORT_A_KEY_LEFT) && blocked_x(px + 2)) sliding = 1;
        else if ((keys & PORT_A_KEY_RIGHT) && blocked_x(px + 13)) sliding = 2;
        if (sliding && pvy > SLIDE_V) pvy = SLIDE_V;
    }

    /* ---- jumping: drop-through, ground jump, wall jump, air jump (Jet Boots) */
    if (pressed & PORT_A_KEY_2) {
        if (grounded && dn && (oneway_at(px + 3, py + 16) || oneway_at(px + 12, py + 16)) &&
            !solid_at(px + 3, py + 16) && !solid_at(px + 12, py + 16)) {
            drop_t = DROP_THROUGH_T; py++;
        } else if (grounded) { pvy = -jump_v; dash_t = 0; sfx(SFX_JUMP); }
        else if (sliding) {
            pvy = -jump_v; pvx = sliding == 1 ? WALLJUMP_VX : -WALLJUMP_VX; facing = sliding == 1 ? 0 : 1;
            kick_t = WALLJUMP_LOCK; air_jumps = 1; sliding = 0; sfx(SFX_JUMP);
            add_boom(px + (facing ? 8 : -8), py);
        } else if (HAS(AB_BOOTS) && air_jumps) {
            pvy = -jump_v; air_jumps = 0; sfx(SFX_JUMP); add_boom(px, py + 10);
        }
    }
    if (!(keys & PORT_A_KEY_2) && pvy < -SHORT_HOP_V && !kick_t) pvy = -SHORT_HOP_V;   /* variable jump */
    if (!grounded) { pvy += GRAV; if (pvy > MAXFALL) pvy = MAXFALL; }
    /* ---- Glider: holding 2 while falling */
    gliding = HAS(AB_GLIDER) && !grounded && !sliding && pvy > 0 && (keys & PORT_A_KEY_2);
    if (gliding && pvy > GLIDE_FALL) pvy = GLIDE_FALL;
    move_y();
    if (pvx) anim++; else anim = 0;
}

/* spikes, lava, items and save terminals under the player */
static void touch_cells(void) {
    int cx = px + 8;
    unsigned char p = prop_at(px + 4, py + 14);
    if (p != P_SPIKE && p != P_LAVA && p != P_DEEP) p = prop_at(px + 11, py + 14);
    if ((p == P_LAVA || p == P_DEEP) && HAS(AB_HEAT)) p = P_EMPTY;   /* Heat Suit */
    if (p == P_DEEP) { invuln = 0; hurt_player(cx, 99); }           /* deep lava is deadly */
    else if (p == P_SPIKE || p == P_LAVA) {
        hurt_player(cx + (facing ? -16 : 16), p == P_LAVA ? LAVA_DMG : SPIKE_DMG);
        if (game_state == ST_PLAY) pvy = -HAZARD_BOUNCE;
    }
    p = prop_at(cx, py + 8);
    if (p == P_ITEM) {
        unsigned char tx = (unsigned int)cx >> 4, ty = (unsigned int)(py + 8) >> 4;
        collect(tx, ty, mt_at(tx, ty));
    }
    if (p == P_SAVE) {
        if (!on_save) {
            on_save = 1; hp = hp_max;
            save_x = cx & ~15; save_y = py;
            flash_t = FLASH_SAVE_T; flash_col = FLASH_SAVE_COL; sfx(SFX_SAVE);
        }
    } else on_save = 0;
}

void update_player(void) {
    int cx;
    unsigned char dn;
    if (invuln) invuln--;
    if (drop_t) drop_t--;
    cx = px + 8;
    dn = (keys & PORT_A_KEY_DOWN) != 0;

    /* grab a ladder: UP inside one, DOWN on top of one, DOWN inside a tall one */
    if (!climbing) {
        if ((keys & PORT_A_KEY_UP) && prop_at(cx, py + 8) == P_LADDER) climbing = 1;
        else if (dn && grounded && prop_at(cx, py + 16) == P_LADDER) { climbing = 1; py++; }
        else if (dn && prop_at(cx, py + 8) == P_LADDER && prop_at(cx, py + 24) == P_LADDER) climbing = 1;
        if (climbing) { px = (cx & ~15); pxf = 0; pvx = 0; pvy = 0; sliding = 0; kick_t = 0; }
    }
    if (climbing) update_ladder(cx, dn);
    else update_platforming(dn);

    grounded = !climbing && pvy >= 0 && feet_support(py + 16);
    if (grounded) { pvy = 0; pyf = 0; air_jumps = 1; gliding = 0; }

    /* ---- button 1: fire (UP+1 aims up), DOWN+1 switches weapon */
    if (pressed & PORT_A_KEY_1) {
        if (dn && !climbing) next_weapon();
        else fire_weapon((keys & PORT_A_KEY_UP) && !climbing);
    }

    /* ---- elevator pads: UP or DOWN while standing on one */
    if (grounded && (pressed & (PORT_A_KEY_UP | PORT_A_KEY_DOWN)) && prop_at(cx, py + 16) == P_ELEVATOR) {
        unsigned char i, ecx = (unsigned int)cx >> 4, ecy = (unsigned int)(py + 16) >> 4;
        for (i = 0; i < NUM_ELEV; i++)
            if (elev_x[i] == ecx && elev_y[i] == ecy) {
                unsigned char b = elev_boss[i];
                if (!b || (boss_dead & enemy_defs[b].boss_bit)) { ride_elevator(i); return; }
                sfx(SFX_HIT);                         /* dormant until its boss falls */
            }
    }

    touch_cells();
    if (px < 0) px = 0;
    if (px > WORLD_PW - 16) px = WORLD_PW - 16;
    mark_explored();
}

/* fresh game: start position, no abilities */
void player_reset(void) {
    px = START_X * 16; py = START_Y * 16; pxf = pyf = 0;
    pvx = pvy = 0; facing = 0; grounded = 0; air_jumps = 1; climbing = 0; sliding = 0; kick_t = 0; drop_t = 0;
    hp = hp_max = START_HP; invuln = 0;
    abilities = 0; weapons_owned = 0; cur_weapon = 0; fire_cool = 0;
    dash_t = 0; gliding = 0; tap_t = 0;
    items_got = 0;
    save_x = px; save_y = py; on_save = 1;
}
