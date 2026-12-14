/* ===========================================================================
 * config.h - every engine number in one place.
 *
 * Units: positions are pixels; velocities and gravity are 1/16 pixel per
 * frame (so 16 = 1 px/frame); times are frames (60 per second on NTSC).
 * Weapons, enemies and bosses are tuned in tools/content.py instead.
 * ======================================================================== */
#ifndef CONFIG_H
#define CONFIG_H

/* ---------------------------------------------------------------- movement */
#define GRAV              4     /* added to fall speed every frame              */
#define MAXFALL         100     /* terminal fall speed                          */
#define WALK             24     /* run speed (1.5 px/frame)                     */
#define JUMP_V           72     /* jump launch speed: ~40 px high               */
#define JUMP_V_HI        88     /* ...with the Hi-Jump Coil: ~60 px             */
#define SHORT_HOP_V      24     /* releasing jump early caps rise to this       */
#define CLIMB            20     /* ladder climb speed                           */
#define LADDER_JUMP_V    56     /* jumping off a ladder                         */
#define SLIDE_V          20     /* max fall speed while wall-sliding (Claws)    */
#define WALLJUMP_VX      34     /* sideways kick of a wall jump                 */
#define WALLJUMP_LOCK     7     /* frames the kick ignores the D-pad            */
#define DROP_THROUGH_T   12     /* frames one-way platforms are ignored         */
#define GLIDE_FALL       12     /* Glider: fall speed while holding 2           */
#define GLIDE_VX         32     /* Glider: sideways speed while gliding         */
#define DASH_V           56     /* Dash Boots: dash speed (3.5 px/frame)        */
#define DASH_T           18     /* frames a dash lasts                          */
#define DASH_TAP_WINDOW  14     /* second tap within this many frames = dash    */

/* ---------------------------------------------------------------- player */
#define START_HP          6
#define ORB_HEAL          3     /* energy restored by an orb                    */
#define HURT_INVULN      70     /* invulnerability after a hit                  */
#define RESPAWN_INVULN   60
#define KNOCK_VX         32     /* knockback when hit                           */
#define KNOCK_VY         48
#define KNOCK_LOCK       10     /* frames knockback ignores the D-pad           */
#define HAZARD_BOUNCE    70     /* upward bounce off spikes / lava              */
#define SPIKE_DMG         2
#define LAVA_DMG          3     /* deep lava (=) is deadly; the Heat Suit stops both */
#define DEATH_FRAMES    120     /* explosion pause before respawning            */

/* ---------------------------------------------------------------- shots */
#define MAX_PB            6     /* player shots on screen at once (all weapons) */
#define MISSILE_START     2     /* missiles start this slow (px/frame), then speed up */
#define WAVE_AMP          3     /* wave beam: sideways swing (sin64 >> this)     */

/* ---------------------------------------------------------------- enemies */
#define MAX_EN            8     /* active enemies at once (incl. summons)        */
#define MAX_SUMMONS       3     /* summoned minions alive at once                */
#define MAX_ES           10     /* enemy shots at once                           */
#define ENEMY_SHOT_LIFE 150
#define HIT_FLASH         6     /* frames an enemy blinks (and can't be hit)     */
#define BOSS_DEATH_T    100     /* length of a boss's death explosion            */
#define BOSS_UPLOAD_STEP  4     /* boss tiles streamed into VRAM per frame       */
#define HOP_FRAMES       40     /* a hop lasts this long: (h*(40-h))/8 = 50 px high */
#define BOSS_HOP_FRAMES  36
#define CHARGE_REST      45     /* charger: frames stunned after hitting a wall  */
#define SPAWN_MARGIN      4     /* enemies wake up this many cells off screen     */
#define SPAWN_SCAN_EVERY 16     /* check 1/N of the spawn list each frame (power of 2) */
#define DESPAWN_MARGIN   80     /* ...and go back to sleep this many px off screen */

/* ---------------------------------------------------------------- pickups / fx */
#define MAX_ORB           3
#define ORB_LIFE        400
#define ORB_BLINK        90     /* orb blinks during its last N frames           */
#define MAX_EX            6     /* explosions at once                            */
#define EXPLODE_T        16
#define FLASH_HURT_COL 0x01     /* background flash colours (SMS RGB 00bbggrr)   */
#define FLASH_SAVE_COL 0x04
#define FLASH_HURT_T      4
#define FLASH_SAVE_T     12

/* ---------------------------------------------------------------- camera */
#define CAM_LEFT        104     /* player is kept between these screen columns   */
#define CAM_RIGHT       136
#define CAM_TOP          64     /* ...and these screen rows                      */
#define CAM_BOTTOM      112
#define CAM_MAX_STEP      7     /* must stay < 8: one new tile column/row a frame */

/* ---------------------------------------------------------------- music */
#define MUSIC_EXPLORE_SPEED 8   /* frames per music step                         */
#define MUSIC_BOSS_SPEED    6

/* ---------------------------------------------------------------- memory map */
#define GFX_BANK          2     /* common tiles, sprites, boss art (src/bank2.c)  */
#define MAP_BANK          3     /* the world map (src/bank3.c); kept mapped in play */
/* area graphics are in banks AREA_BANK0 + area (src/bank4.c, bank5.c, ...)      */

#endif
