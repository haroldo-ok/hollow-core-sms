/* ===========================================================================
 * game.h - shared types, state and functions of the Hollow Core engine.
 *
 *   main.c     start-up, the frame loop, VBlank work
 *   world.c    map lookups, areas + elevators, camera, nametable streaming,
 *              graphics loading
 *   player.c   movement and abilities, pickups, saves
 *   weapons.c  firing and moving the player's shots (data: weapon_defs)
 *   enemies.c  spawning; the behaviour engine that runs every enemy and boss
 *              from its MOVE / ATTACK / phases (data: enemy_defs, phases);
 *              enemy shots, energy orbs, explosions
 *   render.c   sprites and the HUD
 *   screens.c  title, item, map and ending screens
 *   sound.c    music and sound effects, played from the frame interrupt
 *
 * Tuning numbers: config.h.  Weapons, abilities, items, enemies, bosses, text:
 * tools/content.py (-> content.h).  Art, level and music: tools/ (-> gen.h).
 * ======================================================================== */
#ifndef GAME_H
#define GAME_H

#include "SMSlib.h"
#include "gen.h"
#include "content.h"
#include "config.h"

#define WORLD_PW  (WORLD_W * 16)     /* world size in pixels */
#define WORLD_PH  (WORLD_H * 16)
#define AREA_PH   (AREA_H * 16)      /* one area's height in pixels */

enum { ST_TITLE, ST_PLAY, ST_DEAD, ST_WIN };
/* higher numbers win when two effects want the sound channel (order = content.SFX) */
enum { SFX_NONE, SFX_JUMP, SFX_SHOOT, SFX_HIT, SFX_HURT, SFX_PICKUP, SFX_BREAK, SFX_BOOM, SFX_SAVE, SFX_ZAP };

/* ------------------------------------------------------------------ types */
typedef struct {
    unsigned char type;          /* E_* (content.h); 0 = free slot */
    unsigned char sp;            /* spawn point it came from; 0xFF = summoned */
    unsigned char hp, flash, t;  /* hit points, hit-blink timer, frame counter */
    unsigned char st;            /* move state (hopping, charging...) */
    unsigned char a;             /* move counter (hop frame, orbit angle...) */
    unsigned char acc;           /* sub-pixel speed accumulator (1/8 px) */
    unsigned char at;            /* attack timer */
    unsigned char ph;            /* current phase (bosses) */
    int x, y;                    /* sprite top-left, world pixels */
    int bx, by;                  /* home position */
    signed char dir;
    unsigned char ground_t;      /* frames until the floor under it is checked again */
    unsigned char tile;          /* sprite tile to draw this frame (0 = hidden), set by update_enemies */
    const EnemyDef *d;           /* its row in enemy_defs */
    const Phase *p;              /* its current phase in phases[] */
} Enemy;
typedef struct { unsigned char life, w, t; int x, y, ox; signed char vx, vy; } Bullet;
typedef struct { unsigned char life, dmg; int x, y; signed char vx, vy; } Shot;
typedef struct { unsigned char t; int x, y; } Boom;
typedef struct { unsigned int life; int x, y; } Orb;
/* how many of each pool were alive at their last update (0 = the loops skip them) */
extern unsigned char es_live, pb_live, ex_live, orb_live;

/* ------------------------------------------------------------------ main.c */
extern unsigned char game_state, frame_ct, state_timer, play_sub;
extern unsigned int play_seconds;
extern unsigned int keys, pressed, prev_keys;
extern unsigned char flash_t, flash_col, shake;
extern unsigned char item_screen_pending, redraw_all;
unsigned char rnd(void);
void frame_tick(void);                       /* wait a frame and read the pad */
extern const unsigned char bitm[8];
extern const signed char sin64[64];

/* ------------------------------------------------------------------ sound.c */
/* the player runs in the frame interrupt; the game only posts these requests */
extern volatile unsigned char music_on, music_boss, music_restart, sfx_req;
extern unsigned int sound_ticks;
void sfx(unsigned char id);                  /* request an effect */
void sound_init(void);                       /* silence the PSG and install the interrupt player */

/* ------------------------------------------------------------------ world.c */
extern unsigned char cleared[WORLD_W * WORLD_H / 8];
extern unsigned char explored[REG_W * REG_H / 8];
extern unsigned char cur_area;
extern int cam_x, cam_y, vram_cam_x, vram_cam_y;
extern unsigned char vscroll, col_pending, row_pending, redraw_n;
#define IS_SOLID(p) ((p) == P_SOLID || ((p) >= P_ELEVATOR && (p) <= P_DOOR))
unsigned char mt_at(unsigned char cx, unsigned char cy);     /* metatile at a cell */
unsigned char prop_at(int x, int y);                         /* P_* at a world pixel */
unsigned char solid_at(int x, int y);
void set_cleared(unsigned char cx, unsigned char cy);        /* break a block / take an item */
void break_column(unsigned char cx, unsigned char cy, unsigned char p);
void clamp_cam(void);
void center_camera(void);
void update_camera(void);
void full_redraw(void);                                      /* display must be off */
void stream_vblank(void);                                    /* VBlank: scroll + pending tiles */
void mark_explored(void);
void load_common_gfx(void);                                  /* display off */
void load_area_gfx(void);                                    /* display off: tiles of cur_area */
unsigned char area_of(int y);
void ride_elevator(unsigned char pad);

/* ------------------------------------------------------------------ player.c */
extern int px, py, pvx, pvy, save_x, save_y;
extern unsigned char pxf, pyf, facing, grounded, air_jumps, climbing, sliding, kick_t, drop_t, anim;
extern unsigned char dash_t, gliding;
extern signed char wall_dir;
extern unsigned char hp, hp_max, invuln, on_save, items_got;
extern unsigned char abilities;              /* AB_* bits (content.h) */
#define HAS(ab) (abilities & (ab))
void update_player(void);
void hurt_player(int from_x, unsigned char dmg);
void player_reset(void);

/* ------------------------------------------------------------------ weapons.c */
extern Bullet pb[MAX_PB];
extern unsigned char weapons_owned, cur_weapon, fire_cool;  /* weapons_owned: bit per W_* */
void fire_weapon(unsigned char up);
void next_weapon(void);
void update_bullets(void);

/* ------------------------------------------------------------------ enemies.c */
extern Enemy en[MAX_EN];
extern Shot es[MAX_ES];
extern Boom ex[MAX_EX];
extern Orb orb[MAX_ORB];
extern unsigned char spawn_state[NUM_SPAWNS];
extern unsigned char boss_slot, boss_upload, boss_upload_off, boss_kind, boss_hp, boss_dying;
extern unsigned char boss_dead;              /* bit per boss (EnemyDef.boss_bit) */
void add_boom(int x, int y);
void damage_enemy(Enemy *e, unsigned char dmg, unsigned char weapon);
void update_enemies(void);
void spawn_scan(void);
void reset_actors(void);
void boss_upload_vblank(void);
unsigned char overlap(int ax, int ay, unsigned char aw, unsigned char ah,
                      int bx, int by, unsigned char bw, unsigned char bh);

/* ------------------------------------------------------------------ render.c */
void draw_sprites(void);

/* ------------------------------------------------------------------ screens.c */
void screen_off(void);
void back_to_play(void);
void title_screen(void);
void item_screen(unsigned char m);
void map_screen(void);
void win_screen(void);

#endif
