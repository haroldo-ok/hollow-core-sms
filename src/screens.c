/* ===========================================================================
 * screens.c - full-screen pages: title, item found, pause map, ending.
 * Text comes from tools/content.py (title_text, item_name, ending_text...).
 * Screen coordinates are 8x8 character cells: 32 columns x 24 rows.
 *
 * The text font lives in tiles 0..95, which in play hold the current area's
 * scenery. screen_off() loads the font; back_to_play() puts the area back.
 * Pages may draw metatiles from the common pool (items, map icons) only.
 * ======================================================================== */
#include "game.h"

static void clear_nametable(void) { SMS_VRAMmemsetW(XYtoADDR(0, 0), 0, 32 * 28 * 2); }

/* blank the display and reset scroll, ready to draw a page */
void screen_off(void) {
    SMS_waitForVBlank();
    SMS_displayOff();
    SMS_initSprites(); SMS_finalizeSprites(); SMS_copySpritestoSAT();
    SMS_setBGScrollX(0); SMS_setBGScrollY(0);
    SMS_autoSetUpTextRenderer();               /* font into tiles 0..95 */
    SMS_loadBGPalette(bg_palette);
}
/* repaint the game view after a page */
void back_to_play(void) {
    SMS_waitForVBlank();
    SMS_displayOff();
    load_area_gfx();                           /* replaces the font */
    SMS_loadBGPalette(bg_palette);
    full_redraw();
    SMS_displayOn();
}

static void print_num(unsigned char x, unsigned char y, unsigned int v, unsigned char digits) {
    char s[6];
    s[digits] = 0;
    while (digits) { s[--digits] = '0' + v % 10; v /= 10; }
    SMS_printatXY(x, y, s);
}
static void print_lines(const TextLine *t, unsigned char n) {
    while (n--) { SMS_printatXY(t->x, t->y, t->s); t++; }
}
static void draw_metatile_at(unsigned char x, unsigned char y, unsigned char m) {
    const unsigned int *t = &meta_tiles[(unsigned int)m << 2];
    SMS_setTileatXY(x, y, t[0]); SMS_setTileatXY(x + 1, y, t[1]);
    SMS_setTileatXY(x, y + 1, t[2]); SMS_setTileatXY(x + 1, y + 1, t[3]);
}
static void wait_button(unsigned char min_frames) {
    unsigned char t = 0;
    for (;;) {
        frame_tick();
        if (t < min_frames) { t++; continue; }
        if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) return;
    }
}

/* ------------------------------------------------------------------ title */
void title_screen(void) {
    unsigned char r;
    screen_off();
    clear_nametable();
    for (r = 0; r < NUM_ITEM_KINDS - 1; r++)  /* a row of the treasures to find */
        draw_metatile_at(3 + r * 2, 10, MT_FIRST_ITEM + r);
    print_lines(title_text, TITLE_LINES);
    SMS_displayOn();
    music_on = 1; music_boss = 0;
}

/* ------------------------------------------------------------------ item found */
void item_screen(unsigned char m) {
    unsigned char k = m - MT_FIRST_ITEM;
    unsigned char len = 0;
    const char *n = item_name[k];
    while (n[len]) len++;
    screen_off();
    clear_nametable();
    draw_metatile_at(15, 6, m);
    SMS_printatXY(16 - (len >> 1), 10, n);
    SMS_printatXY(1, 13, item_line1[k]);
    SMS_printatXY(1, 14, item_line2[k]);
    print_num(10, 18, items_got, 2); SMS_printatXY(12, 18, " / ");
    print_num(15, 18, TOTAL_ITEMS, 2); SMS_printatXY(17, 18, " ITEMS");
    SMS_displayOn();
    sfx(SFX_SAVE);
    wait_button(30);
    back_to_play();
}

/* ------------------------------------------------------------------ pause map */
void map_screen(void) {
    unsigned char rx, ry, blink = 0;
    unsigned int i;
    screen_off();
    clear_nametable();
    unsigned char gx = 1, gy = 19;
    SMS_printatXY(1, 1, cur_area ? "LOWER DEPTHS" : "UPPER CAVES");
    SMS_printatXY(17, 1, "ITEMS");  print_num(23, 1, items_got, 2); SMS_printatXY(25, 1, "/");
    print_num(26, 1, TOTAL_ITEMS, 2);
    SMS_printatXY(17, 2, "TIME");
    print_num(23, 2, play_seconds / 60, 2); SMS_printatXY(25, 2, ":"); print_num(26, 2, play_seconds % 60, 2);
    for (ry = 0; ry < REG_AREA_H; ry++) {     /* one character per 64x64 px region, this area only */
        SMS_setNextTileatXY(0, ry + 4);
        for (rx = 0; rx < REG_W; rx++) {
            unsigned char r = map_regions[i = ((unsigned int)(ry + cur_area * REG_AREA_H) << 5) | rx];
            unsigned int tile = 0;
            if (r != 0xFF && (explored[i >> 3] & bitm[i & 7]))
                tile = r == 0x10 ? MAP_SAVE_TILE : r == 0x11 ? MAP_ELEV_TILE : map_tiles[r];
            SMS_setTile(tile);
        }
    }
    /* the gear you carry, straight from the item table (content.py) */
    for (i = 0; i < NUM_ITEM_KINDS; i++) {
        unsigned char e = item_effect[i], a = item_arg[i], len = 0;
        const char *n = item_name[i];
        if (!((e == FX_WEAPON && (weapons_owned & bitm[a])) || (e == FX_ABILITY && (abilities & a)))) continue;
        while (n[len]) len++;
        if (gx + len + 1 > 31) { gx = 1; gy++; }
        if (e == FX_WEAPON && a == cur_weapon) SMS_printatXY(gx - 1, gy, ">");
        SMS_printatXY(gx, gy, n);
        gx += len + 2;
    }
    SMS_displayOn();
    for (;;) {                                 /* blink the player's position */
        SMS_initSprites();
        if ((++blink >> 3) & 1)
            SMS_addSprite(((px + 8) >> 6) * 8 + 8, ((py - cur_area * (AREA_H * 16) + 8) >> 6) * 8 + 32 - 4 - 1, S_ORB);
        SMS_finalizeSprites();
        frame_tick();
        SMS_copySpritestoSAT();
        if (SMS_queryPauseRequested()) { SMS_resetPauseRequest(); break; }
        if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) break;
    }
    back_to_play();
}

/* ------------------------------------------------------------------ ending */
void win_screen(void) {
    unsigned int pct = (unsigned int)items_got * 100 / TOTAL_ITEMS;
    screen_off();
    clear_nametable();
    draw_metatile_at(15, 4, MT_FIRST_ITEM + NUM_ITEM_KINDS - 1);   /* the win item */
    print_lines(ending_text, ENDING_LINES);
    SMS_printatXY(9, 14, "TIME");
    print_num(16, 14, play_seconds / 60 > 99 ? 99 : play_seconds / 60, 2); SMS_printatXY(18, 14, ":");
    print_num(19, 14, play_seconds % 60, 2);
    SMS_printatXY(9, 15, "ITEMS"); print_num(16, 15, items_got, 2); SMS_printatXY(18, 15, "/");
    print_num(19, 15, TOTAL_ITEMS, 2);
    print_num(15, 16, pct, 3); SMS_printatXY(18, 16, "%");
    SMS_printatXY(8, 20, pct == 100 ? ending_perfect : "  PRESS 1 OR 2");
    SMS_displayOn();
}
