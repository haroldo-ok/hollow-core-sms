/* ===========================================================================
 * world.c - the map, areas + elevators, the camera and the scrolling nametable.
 *
 * The world map (bank 3) is WORLD_W x WORLD_H metatiles of 16x16 px, split
 * into NAREAS areas stacked vertically (AREA_H cells each). The camera stays
 * inside the current area; elevators move the player between areas and swap
 * in that area's tiles and enemy sprites (banks AREA_BANK0 + area).
 * Things that change at run time sit on top of the map:
 *   cleared[]   one bit per cell: broken blocks and collected items
 *   AB_KEY opens doors; boss_dead reveals boss drops (content.py ITEMS 'drop')
 *
 * Scrolling: the VDP nametable is 32x28 tiles and is used as a ring buffer.
 * Each frame the camera moves at most CAM_MAX_STEP px, so at most one new
 * 8 px tile column and one tile row are needed. They are built into RAM
 * buffers here (update_camera) and copied in VBlank (stream_vblank).
 * ======================================================================== */
#include "game.h"

unsigned char cleared[WORLD_W * WORLD_H / 8];
unsigned char explored[REG_W * REG_H / 8];
unsigned char cur_area;

int cam_x, cam_y;
unsigned char col_lo, row_lo, row_lo_slot, vscroll;      /* tile column/row range held in VRAM */
unsigned char col_pending, row_pending, pend_col, pend_row, pend_row_slot;
unsigned int colbuf[28];
unsigned int rowbuf[32];
unsigned char redraw_x[6], redraw_y[6], redraw_n;
int vram_cam_x, vram_cam_y;      /* camera the nametable currently reflects (tests read it) */

/* ------------------------------------------------------------------ map lookups */
unsigned char mt_at(unsigned char cx, unsigned char cy) {
    unsigned int i = ((unsigned int)cy << 7) | cx;
    unsigned char m = world_map[i];
    if (m >= MT_SPECIAL) {
        unsigned char hidden = (cleared[i >> 3] & bitm[i & 7]) || (m == MT_DOOR && HAS(AB_KEY));
        if (m >= MT_FIRST_ITEM) {                 /* boss drops stay hidden until the boss falls */
            unsigned char need = item_drop[m - MT_FIRST_ITEM];
            if (need && !(boss_dead & need)) hidden = 1;
        }
        if (hidden) return zone_bg[zone_grid[(scr_row[cy] << 3) + (cx >> 4)]];
    }
    return m;
}

/* prop_at(x, y): the tile property (P_*) at a world pixel; outside the world
 * is solid. It is the hottest function in the game (dozens of calls a
 * frame), so it is hand-written Z80. It does exactly this:
 *
 *     if ((unsigned)x >= WORLD_PW || (unsigned)y >= WORLD_PH) return P_SOLID;
 *     cx = x >> 4;  cy = y >> 4;
 *     m = world_map[cy * 128 + cx];
 *     if (m >= MT_SPECIAL) m = mt_at(cx, cy);
 *     return mt_prop[m];
 *
 * (sdcccall(1): x arrives in HL, y in DE, the result goes back in A.)      */
#if WORLD_W != 128 || WORLD_PW != 2048 || WORLD_PH > 4095
#error "prop_at assumes a 128-cell-wide world (2048 px) under 4096 px tall"
#endif
unsigned char prop_at(int x, int y) __naked {
    (void)x; (void)y;
    __asm
        ld      a, h                ; x >= 2048 (or negative)?  -> solid
        cp      #8
        jr      nc, 00090$
        ld      a, e                ; y >= WORLD_PH (or negative)?  -> solid
        sub     a, #<(WORLD_PH)
        ld      a, d
        sbc     a, #>(WORLD_PH)
        jr      nc, 00090$
        ; c = cx = x >> 4
        ld      a, l
        rrca
        rrca
        rrca
        rrca
        and     a, #0x0f
        ld      c, a
        ld      a, h
        add     a, a
        add     a, a
        add     a, a
        add     a, a
        or      a, c
        ld      c, a
        ; b = cy = y >> 4
        ld      a, e
        rrca
        rrca
        rrca
        rrca
        and     a, #0x0f
        ld      b, a
        ld      a, d
        add     a, a
        add     a, a
        add     a, a
        add     a, a
        or      a, b
        ld      b, a
        ; hl = world_map + cy * 128 + cx
        srl     a                   ; a = cy >> 1 (high byte of the offset)
        ld      h, a
        ld      a, b
        rrca                        ; bit 0 of cy -> bit 7
        and     a, #0x80
        or      a, c
        ld      l, a
        ld      de, #_world_map
        add     hl, de
        ld      a, (hl)             ; a = metatile
        cp      a, #MT_SPECIAL
        jr      c, 00080$
        ld      l, b                ; special cell: a = mt_at(cx, cy)
        ld      a, c
        call    _mt_at
00080$:
        ld      e, a                ; return mt_prop[a]
        ld      d, #0
        ld      hl, #_mt_prop
        add     hl, de
        ld      a, (hl)
        ret
00090$:
        ld      a, #P_SOLID
        ret
    __endasm;
}

unsigned char solid_at(int x, int y) { unsigned char p = prop_at(x, y); return IS_SOLID(p); }

/* ------------------------------------------------------------------ streaming */
static unsigned int tile_entry(unsigned char tc, unsigned char tr) {
    unsigned char m = mt_at(tc >> 1, tr >> 1);
    return meta_tiles[((unsigned int)m << 2) + ((tr & 1) << 1) + (tc & 1)];
}
/* the column / row builders walk the map with a pointer instead of calling
 * tile_entry() per tile (same result, several times faster) */
static void build_col(unsigned char c) {
    unsigned char k, slot = row_lo_slot, r = row_lo, cx = c >> 1;
    const unsigned int *mt = meta_tiles + (c & 1);
    const unsigned char *p = &world_map[((unsigned int)(r >> 1) << 7) | cx];
    for (k = 0; k < 28; k++) {
        unsigned char m = *p;
        if (m >= MT_SPECIAL) m = mt_at(cx, r >> 1);
        colbuf[slot] = mt[((unsigned int)m << 2) + ((r & 1) << 1)];
        if (r & 1) p += WORLD_W;
        r++; if (++slot == 28) slot = 0;
    }
}
static void build_row(unsigned char r) {
    unsigned char k, c = col_lo, cy = r >> 1;
    const unsigned int *mt = meta_tiles + ((r & 1) << 1);
    const unsigned char *p = &world_map[((unsigned int)cy << 7) | (c >> 1)];
    for (k = 0; k < 32; k++) {
        unsigned char m = *p;
        if (m >= MT_SPECIAL) m = mt_at(c >> 1, cy);
        rowbuf[c & 31] = mt[((unsigned int)m << 2) + (c & 1)];
        if (c & 1) p++;
        c++;
    }
}
static void write_col(unsigned char c) { SMS_loadTileMapColumnatAddr(XYtoADDR(c & 31, 0), colbuf, 28); }
static void write_row(unsigned char slot) { SMS_loadTileMap(0, slot, rowbuf, 64); }

unsigned char area_of(int y) { return (unsigned int)y / AREA_PH; }

/* the camera never leaves the current area, so areas never show each other */
void clamp_cam(void) {
    int top = (int)cur_area * AREA_PH;
    if (cam_x < 0) cam_x = 0;
    if (cam_x > WORLD_PW - 256) cam_x = WORLD_PW - 256;
    if (cam_y < top) cam_y = top;
    if (cam_y > top + AREA_PH - 192) cam_y = top + AREA_PH - 192;
}
void center_camera(void) {
    cam_x = px - 120; cam_y = py - 96; clamp_cam();
}
static void set_ranges(void) {
    unsigned int c = (cam_x + 8) >> 3;
    if (c > WORLD_W * 2 - 32) c = WORLD_W * 2 - 32;
    col_lo = c;
    c = (unsigned int)cam_y >> 3;
    if (c > WORLD_H * 2 - 28) c = WORLD_H * 2 - 28;
    row_lo = c;
    row_lo_slot = row_lo % 28;
    vscroll = cam_y % 224;
}

void full_redraw(void) {
    unsigned char k, r;
    set_ranges();
    for (k = 0; k < 28; k++) {
        r = row_lo + k;
        build_row(r);
        write_row(r % 28);
    }
    col_pending = row_pending = 0; redraw_n = 0;
    vram_cam_x = cam_x; vram_cam_y = cam_y;
    SMS_setBGScrollX((unsigned char)(0 - cam_x));
    SMS_setBGScrollY(vscroll);
}

/* follow the player inside a dead zone, then queue the tiles that came into view */
void update_camera(void) {
    int nx = cam_x, ny = cam_y, d, oy = cam_y;
    int rx = px - cam_x, ry = py - cam_y;
    if (rx > CAM_RIGHT) nx = px - CAM_RIGHT; else if (rx < CAM_LEFT) nx = px - CAM_LEFT;
    if (ry > CAM_BOTTOM) ny = py - CAM_BOTTOM; else if (ry < CAM_TOP) ny = py - CAM_TOP;
    d = nx - cam_x; if (d > CAM_MAX_STEP) nx = cam_x + CAM_MAX_STEP; if (d < -CAM_MAX_STEP) nx = cam_x - CAM_MAX_STEP;
    d = ny - cam_y; if (d > CAM_MAX_STEP) ny = cam_y + CAM_MAX_STEP; if (d < -CAM_MAX_STEP) ny = cam_y - CAM_MAX_STEP;
    cam_x = nx; cam_y = ny; clamp_cam();
    d = (int)vscroll + (cam_y - oy);           /* vscroll = cam_y mod 224, tracked */
    if (d < 0) d += 224; else if (d >= 224) d -= 224;
    vscroll = d;
    {
        unsigned char needR = (unsigned int)(cam_x + 255) >> 3;
        unsigned char needL = (unsigned int)(cam_x + 8) >> 3;
        unsigned char needB = (unsigned int)(cam_y + 191) >> 3;
        unsigned char needT = (unsigned int)cam_y >> 3;
        if (needR > (unsigned char)(col_lo + 31)) { col_lo++; col_pending = 1; pend_col = col_lo + 31; }
        else if (needL < col_lo) { col_lo--; col_pending = 1; pend_col = col_lo; }
        if (needB > (unsigned char)(row_lo + 27)) {
            row_lo++; if (++row_lo_slot == 28) row_lo_slot = 0;
            row_pending = 1; pend_row = row_lo + 27; pend_row_slot = row_lo_slot ? row_lo_slot - 1 : 27;
        } else if (needT < row_lo) {
            row_lo--; row_lo_slot = row_lo_slot ? row_lo_slot - 1 : 27;
            row_pending = 1; pend_row = row_lo; pend_row_slot = row_lo_slot;
        }
        if (col_pending) build_col(pend_col);
        if (row_pending) build_row(pend_row);
    }
}

/* ------------------------------------------------------------------ changed cells */
static void queue_redraw(unsigned char cx, unsigned char cy) {
    if (redraw_n < sizeof(redraw_x)) { redraw_x[redraw_n] = cx; redraw_y[redraw_n] = cy; redraw_n++; }
}
static void flush_redraws(void) {
    unsigned char i, k;
    for (i = 0; i < redraw_n; i++) {
        unsigned char tc = redraw_x[i] << 1, tr = redraw_y[i] << 1;
        for (k = 0; k < 4; k++) {
            unsigned char c = tc + (k & 1), r = tr + (k >> 1);
            if (c < col_lo || c > (unsigned char)(col_lo + 31) || r < row_lo || r > (unsigned char)(row_lo + 27)) continue;
            SMS_setTileatXY(c & 31, r % 28, tile_entry(c, r));
        }
    }
    redraw_n = 0;
}
void set_cleared(unsigned char cx, unsigned char cy) {
    unsigned int i = ((unsigned int)cy << 7) | cx;
    cleared[i >> 3] |= bitm[i & 7];
    queue_redraw(cx, cy);
}

/* shatter the whole vertical run of a breakable block type (P_BREAK*) */
void break_column(unsigned char cx, unsigned char cy, unsigned char p) {
    while (cy > 0 && mt_prop[mt_at(cx, cy - 1)] == p) cy--;
    while (cy < WORLD_H && mt_prop[mt_at(cx, cy)] == p) {
        set_cleared(cx, cy);
        add_boom(cx << 4, cy << 4);
        cy++;
    }
    sfx(SFX_BREAK);
}

/* ------------------------------------------------------------------ graphics */
/* tiles shared by every area: specials, items, map icons, common sprites */
void load_common_gfx(void) {
    unsigned char i;
    SMS_mapROMBank(GFX_BANK);
    for (i = 0; i < COMMON_RUNS; i++)
        SMS_loadTiles(common_bg + common_run_off[i], common_run_slot[i], common_run_count[i] * 32);
    SMS_loadTiles(spr_tiles, 256, SPR_COMMON * 32);
    SMS_mapROMBank(MAP_BANK);
}
/* the current area's zone tiles and enemy sprites (also restores the tiles
 * the text font overwrote while a page was shown) */
void load_area_gfx(void) {
    unsigned char i;
    SMS_mapROMBank(AREA_BANK0 + cur_area);
    for (i = area_run_first[cur_area]; i < area_run_first[cur_area + 1]; i++)
        SMS_loadTiles(area_bg[cur_area] + area_run_off[i], area_run_slot[i], area_run_count[i] * 32);
    SMS_loadTiles(area_spr[cur_area], 256 + SPR_COMMON, area_spr_count[cur_area] * 32);
    SMS_mapROMBank(MAP_BANK);
}

/* ------------------------------------------------------------------ elevators */
/* ride from pad `pad` (index in elev_x/elev_y) to its partner in the other area */
void ride_elevator(unsigned char pad) {
    unsigned char to = elev_partner[pad];
    unsigned char n;
    sfx(SFX_SAVE);
    for (n = 0; n < 20; n++) frame_tick();           /* a short "ride" pause */
    px = elev_x[to] << 4; py = (elev_y[to] - 1) << 4; pxf = pyf = 0;
    pvx = pvy = 0; climbing = sliding = kick_t = dash_t = 0;
    cur_area = area_of(py);
    reset_actors();
    center_camera();
    on_save = 1;
    back_to_play();                                   /* reloads the area's graphics */
}

/* VBlank part: scroll registers, then the queued column/row/cells */
void stream_vblank(void) {
    SMS_setBGScrollX((unsigned char)(0 - cam_x));
    {
        unsigned char v = vscroll;
        if (shake) { v += (shake & 2) ? 2 : 0; if (v >= 224) v -= 224; }
        SMS_setBGScrollY(v);
    }
    if (col_pending) { write_col(pend_col); col_pending = 0; }
    if (row_pending) { write_row(pend_row_slot); row_pending = 0; }
    if (redraw_n) flush_redraws();
    vram_cam_x = cam_x; vram_cam_y = cam_y;
}

/* pause-map fog of war: mark every 64x64 region on screen (every 8 frames) */
void mark_explored(void) {
    if ((frame_ct & 7) == 0) {
        unsigned char rx0 = (unsigned int)cam_x >> 6, rx1 = (unsigned int)(cam_x + 255) >> 6;
        unsigned char ry0 = (unsigned int)cam_y >> 6, ry1 = (unsigned int)(cam_y + 191) >> 6;
        unsigned char rx, ry;
        for (ry = ry0; ry <= ry1; ry++)
            for (rx = rx0; rx <= rx1; rx++) {
                unsigned int r = ((unsigned int)ry << 5) | rx;
                explored[r >> 3] |= bitm[r & 7];
            }
    }
}
