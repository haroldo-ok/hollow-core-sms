"""Background art: the eight zone tilesets (procedural), special blocks and item icons.

Each zone gets: two solid fills, solid with an exposed top / bottom / both, two
backgrounds, floor / ceiling / misc decorations and a one-way platform.
Edit the *_top/_bg/_floor/... functions to restyle a zone.
"""
import random, math, zlib
from tiles import *

def noise(im, cols, dens, rng, x0=0, y0=0, x1=16, y1=16):
    for y in range(y0, y1):
        for x in range(x0, x1):
            if rng.random() < dens: im[y][x] = rng.choice(cols)

def rock_blocks(base, dark, light, rng, seams=True):
    im = blank(c=base)
    noise(im, [dark], .10 if base != 2 else .05, rng); noise(im, [light], .06 if base != 2 else .03, rng)
    if seams:   # irregular boulder seams
        for _ in range(3):
            x, y = rng.randrange(16), rng.randrange(16)
            for _ in range(9):
                im[y % 16][x % 16] = dark
                if rng.random() < .5: x += rng.choice((-1, 1))
                else: y += 1
    return im

ZONE = {}
def mk_zone(name, base, dark, light, top_fn, bg_fn, floor_fn, ceil_fn, misc_fn, plat_fn, bot_dark):
    rng = random.Random(zlib.crc32(name.encode()))   # stable across runs
    z = {}
    z['in'] = [rock_blocks(base, dark, light, rng) for _ in range(2)]
    t = rock_blocks(base, dark, light, rng); top_fn(t, rng); z['top'] = t
    b = rock_blocks(base, dark, light, rng)
    for x in range(16):
        b[15][x] = bot_dark; b[14][x] = bot_dark if rng.random() < .6 else b[14][x]
    z['bot'] = b
    tb = rock_blocks(base, dark, light, rng); top_fn(tb, rng)
    for x in range(16): tb[15][x] = bot_dark
    z['tb'] = tb
    z['bg'] = [bg_fn(rng, i) for i in range(2)]
    z['floor'] = floor_fn(rng); z['ceil'] = ceil_fn(rng); z['misc'] = misc_fn(rng)
    z['plat'] = plat_fn(rng)
    ZONE[name] = z

# ---- cave: brown rock, mossy tops, roots, mushrooms
def cave_top(im, rng):
    for x in range(16):
        h = 2 + (rng.random() < .5)
        for y in range(h): im[y][x] = 8 if y < h - 1 else 7
        if rng.random() < .25: im[h][x] = 7
    for x in range(0, 16, 3): im[0][x] = 11 if rng.random() < .2 else im[0][x]
def cave_bg(rng, i):
    im = blank()
    for _ in range(5 + i * 3):
        cx, cy, r = rng.randrange(16), rng.randrange(16), rng.randrange(2, 4)
        for y in range(16):
            for x in range(16):
                if (x - cx) ** 2 + (y - cy) ** 2 < r * r and rng.random() < .85: im[y][x] = 4
    noise(im, [0], .2, rng)
    return im
def cave_floor(rng):
    im = cave_bg(rng, 0)
    for mx in (3, 10):           # mushrooms
        for y in range(11, 16): im[y][mx] = 6; im[y][mx+1] = 6
        for x in range(mx - 2, mx + 4): im[10][x] = 14; im[9][x] = 14 if mx - 1 <= x <= mx + 2 else im[9][x]
        im[10][mx - 1] = 15; im[9][mx + 1] = 15
    for x in range(16):
        if rng.random() < .5: im[15][x] = 8; im[14][x] = 7 if rng.random() < .5 else im[14][x]
    return im
def cave_ceil(rng):
    im = cave_bg(rng, 0)
    for rx in (2, 7, 12):        # hanging roots
        x = rx
        for y in range(rng.randrange(8, 15)):
            im[y][x] = 5 if y % 3 else 6
            if rng.random() < .3: x = max(0, min(15, x + rng.choice((-1, 1))))
    for x in range(5, 10):       # stalactite
        for y in range(0, 6 - abs(x - 7) * 2): im[y][x] = 5 if x != 7 else 6
    return im
def cave_misc(rng):
    im = cave_bg(rng, 1)
    for y in range(4, 12):       # glowing worms / crystal veins
        for x in range(4, 12):
            if (x + y) % 5 == 0 and rng.random() < .6: im[y][x] = 7
    im[7][8] = 8; im[8][7] = 8
    return im
def wood_plat(rng):
    im = blank()
    for y in range(5):
        for x in range(16): im[y][x] = 6 if y in (0, 1) else 5
    for x in (0, 7, 8, 15): im[2][x] = 4; im[3][x] = 4
    for x in range(16): im[4][x] = 4
    for x in (2, 13):
        for y in range(5, 9): im[y][x] = 5
    return im

# ---- crystal: blue stone, crystal shards
def crys_top(im, rng):
    for x in range(16):
        for y in range(2): im[y][x] = 11 if y == 0 else 10
    for sx in (2, 7, 12):        # shards poking up
        for y in range(0, 4):
            im[y][sx] = 11; im[y][sx + 1] = 13 if y > 1 else 11
def crys_bg(rng, i):
    im = blank()
    for _ in range(3):
        x, y = rng.randrange(16), rng.randrange(16)
        for _ in range(12):
            im[y % 16][x % 16] = 9
            x += rng.choice((-1, 0, 1)); y += 1
    for _ in range(2 + i * 2): im[rng.randrange(16)][rng.randrange(16)] = 11
    if i: im[rng.randrange(16)][rng.randrange(16)] = 1
    return im
def shard(im, cx, base_y, h, up=True, c1=11, c2=13, c3=10):
    for k in range(h):
        y = base_y - k if up else base_y + k
        w = max(0, (h - k) // 3)
        for x in range(cx - w, cx + w + 1):
            if 0 <= x < 16 and 0 <= y < 16:
                im[y][x] = c1 if x < cx else c2 if x > cx else c3 if k < h - 2 else 1
def crys_floor(rng):
    im = crys_bg(rng, 0)
    shard(im, 4, 15, 9); shard(im, 9, 15, 13); shard(im, 13, 15, 6, c2=12)
    return im
def crys_ceil(rng):
    im = crys_bg(rng, 0)
    shard(im, 3, 0, 7, up=False); shard(im, 8, 0, 11, up=False); shard(im, 12, 0, 5, up=False, c2=12)
    return im
def crys_misc(rng):
    im = crys_bg(rng, 1)
    for (x, y) in ((4, 4), (11, 9), (7, 13)):
        im[y][x] = 1
        for d in (-1, 1): im[y][x + d] = 11; im[y + d][x] = 11
    return im
def crys_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 11; im[1][x] = 11 if x % 4 else 13; im[2][x] = 10; im[3][x] = 9
    for x in (3, 4, 11, 12): im[4][x] = 10; im[5][x] = 9
    im[6][4] = 9; im[6][11] = 9
    return im

# ---- tech ruins: metal panels, hazard stripes, pipes, lamps, consoles
def panel(base, light, dark, rng):
    im = blank(c=base)
    for i in range(16):
        im[0][i] = light; im[i][0] = light; im[15][i] = dark; im[i][15] = dark
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)): im[y][x] = 1; im[y+1][x] = dark
    for x in range(4, 12): im[7][x] = dark; im[8][x] = light
    noise(im, [dark], .04, rng, 1, 1, 15, 15)
    return im
def tech_top(im, rng):
    for y in range(3):
        for x in range(16):
            im[y][x] = 15 if ((x + y) // 2) % 2 == 0 else 0
    for x in range(16): im[3][x] = 2
def tech_bg(rng, i):
    im = blank()
    for y in range(16):
        for x in range(16):
            if x in (0, 8) or y in (0, 8): im[y][x] = 2
    if i:
        for y in range(3, 6):
            for x in range(10, 14): im[y][x] = 9
        im[4][11] = 10
    return im
def tech_floor(rng):
    im = tech_bg(rng, 0)          # console with screen
    for y in range(6, 16):
        for x in range(2, 14): im[y][x] = 3 if y > 8 else 2
    for y in range(7, 11):
        for x in range(4, 12): im[y][x] = 8 if (x + y) % 3 else 11
    for x in (5, 8, 11): im[13][x] = 14
    im[13][6] = 15
    return im
def tech_ceil(rng):
    im = tech_bg(rng, 0)          # hanging lamp
    for y in range(0, 6): im[y][7] = 3; im[y][8] = 2
    for x in range(4, 12): im[6][x] = 3; im[7][x] = 2
    for x in range(5, 11): im[8][x] = 15
    for x in range(6, 10): im[9][x] = 6
    return im
def tech_misc(rng):
    im = tech_bg(rng, 0)          # vertical pipe with valve
    for y in range(16):
        im[y][5] = 2; im[y][6] = 3; im[y][7] = 1 if y % 5 == 0 else 3; im[y][8] = 3; im[y][9] = 2
    for x in range(3, 12): im[10][x] = 14 if x in (3, 11) else 2
    return im
def tech_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 1 if x % 4 == 0 else 3; im[1][x] = 3; im[2][x] = 2
        im[3][x] = 2 if x % 2 == 0 else 0; im[4][x] = 2
    for i in range(5):   # truss
        im[3 + 0][i * 3 % 16] = 3
    return im

# ---- magma: basalt with glowing cracks, embers, drips
def magma_top(im, rng):
    for x in range(16):
        im[0][x] = 15 if rng.random() < .4 else 14
        im[1][x] = 14
        im[2][x] = 4 if rng.random() < .7 else 14
def magma_bg(rng, i):
    im = blank()
    for _ in range(4 + 2 * i):
        cx, cy, r = rng.randrange(16), rng.randrange(16), rng.randrange(2, 4)
        for y in range(16):
            for x in range(16):
                if (x - cx) ** 2 + (y - cy) ** 2 < r * r and rng.random() < .8: im[y][x] = 4
    for _ in range(2 + i): im[rng.randrange(16)][rng.randrange(16)] = 14
    return im
def magma_floor(rng):
    im = magma_bg(rng, 0)
    for x in range(16):
        h = rng.randrange(1, 5)
        for y in range(16 - h, 16): im[y][x] = 2 if rng.random() < .7 else 14
    for x in (4, 11): im[12][x] = 15; im[11][x] = 14
    return im
def magma_ceil(rng):
    im = magma_bg(rng, 0)
    for dx in (3, 9, 13):
        for y in range(rng.randrange(5, 11)): im[y][dx] = 14 if y % 2 else 15
    return im
def magma_misc(rng):
    im = magma_bg(rng, 1)
    x = 3
    for y in range(16):          # glowing fissure
        im[y][x] = 14;
        if y % 4 == 0: im[y][min(15, x + 1)] = 15
        x = max(1, min(14, x + rng.choice((-1, 0, 1))))
    return im
def magma_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 14 if x % 5 else 15; im[1][x] = 2; im[2][x] = 2; im[3][x] = 4; im[4][x] = 2 if x % 3 else 4
    return im

mk_zone('C', 5, 4, 6, cave_top, cave_bg, cave_floor, cave_ceil, cave_misc, wood_plat, 4)
mk_zone('R', 10, 9, 11, crys_top, crys_bg, crys_floor, crys_ceil, crys_misc, crys_plat, 9)
mk_zone('M', 2, 0, 4, magma_top, magma_bg, magma_floor, magma_ceil, magma_misc, magma_plat, 0)
rngT = random.Random(9)
ZONE['T'] = {}
mk_zone('T', 3, 2, 1, tech_top, tech_bg, tech_floor, tech_ceil, tech_misc, tech_plat, 2)
ZONE['T']['in'] = [panel(3, 1, 2, rngT), panel(3, 1, 2, rngT)]
for k in ('top', 'tb'):
    p = panel(3, 1, 2, rngT); tech_top(p, rngT); ZONE['T'][k] = p
p = panel(3, 1, 2, rngT)
for x in range(16): p[15][x] = 0; p[14][x] = 2
ZONE['T']['bot'] = p
# magma solid: add glowing cracks to basalt interior
for k in ('top', 'tb'):
    ims = ZONE['M'][k] if isinstance(ZONE['M'][k], list) and isinstance(ZONE['M'][k][0][0], list) else [ZONE['M'][k]]
    for im in ims:
        r2 = random.Random(len(k))
        x, y = r2.randrange(4, 12), 4
        for _ in range(8):
            if im[y][x] not in (14, 15): im[y][x] = 14
            y += 1; x = max(0, min(15, x + r2.choice((-1, 1))))

# ---- jungle: earth under thick grass, vines, ferns, flowers
def jungle_top(im, rng):
    for x in range(16):
        h = 3 + (rng.random() < .5)
        for y in range(h): im[y][x] = 8 if y < h - 1 else 7
    for x in (2, 9, 13): im[0][x] = 13 if x != 9 else 15
def jungle_bg(rng, i):
    im = blank()
    for _ in range(6 + 3 * i):           # leaf clusters
        cx, cy = rng.randrange(16), rng.randrange(16)
        for d in range(4):
            x, y = cx + rng.choice((-1, 0, 1)) * d, cy + d // 2
            if 0 <= x < 16 and 0 <= y < 16: im[y][x] = 7
    if i:
        for y in range(16): im[y][11] = 7 if y % 3 else 8
    return im
def jungle_floor(rng):
    im = jungle_bg(rng, 0)
    for fx in (3, 8, 12):                # ferns
        for k in range(6):
            im[15 - k][fx] = 8
            if k > 1: im[15 - k][fx - (k % 2) * 2 + 1] = 7 if k % 2 else 8
    im[9][8] = 13; im[10][3] = 15
    return im
def jungle_ceil(rng):
    im = jungle_bg(rng, 0)
    for vx in (2, 7, 13):                # hanging vines with leaves
        for y in range(rng.randrange(9, 16)):
            im[y][vx] = 8 if y % 4 else 7
            if y % 4 == 2: im[y][vx + 1 if vx < 15 else vx - 1] = 8
    return im
def jungle_misc(rng):
    im = jungle_bg(rng, 1)
    for y in range(4, 13):               # broad leaf
        w = 4 - abs(y - 8) // 2
        for x in range(8 - w, 8 + w): im[y][x] = 8 if x != 8 else 7
    return im
def log_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 6; im[1][x] = 5; im[2][x] = 5 if x % 5 else 4; im[3][x] = 4
    for x in (1, 14): im[1][x] = 8; im[0][x] = 8
    return im

# ---- ice: blue ice blocks under snow, icicles, frost
def ice_top(im, rng):
    for x in range(16):
        h = 2 + (rng.random() < .4)
        for y in range(h): im[y][x] = 1
        im[h][x] = 11
def ice_bg(rng, i):
    im = blank(c=0)
    x, y = rng.randrange(16), 0
    for _ in range(14):                  # a faint crack through dark ice
        im[y % 16][x % 16] = 9
        x += rng.choice((-1, 0, 1)); y += 1
    for _ in range(1 + 2 * i): im[rng.randrange(16)][rng.randrange(16)] = 10
    return im
def icicle(im, cx, length, up=False):
    for k in range(length):
        y = 15 - k if up else k
        im[y][cx] = 1 if k < 2 else 11
        if k < length // 2: im[y][cx + 1] = 11 if not up else 10
def ice_floor(rng):
    im = ice_bg(rng, 0)
    for x in range(16): im[15][x] = 1; im[14][x] = 1 if rng.random() < .6 else im[14][x]
    icicle(im, 5, 6, up=True); icicle(im, 11, 4, up=True)
    return im
def ice_ceil(rng):
    im = ice_bg(rng, 0)
    icicle(im, 2, 10); icicle(im, 7, 13); icicle(im, 12, 7)
    return im
def ice_misc(rng):
    im = ice_bg(rng, 1)
    for y in range(3, 13):               # frozen crystal
        w = 3 - abs(y - 8) // 2
        for x in range(8 - w, 8 + w + 1): im[y][x] = 11 if x < 8 else 10
    im[6][7] = 1
    return im
def ice_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 1; im[1][x] = 11; im[2][x] = 10; im[3][x] = 9
    icicle(im, 4, 7); icicle(im, 11, 5)
    for x in range(16): im[0][x] = 1
    return im

# ---- temple: sandstone bricks, gold trim, urns, banners, glyphs
def bricks(rng, base=6, mortar=5, hi=15):
    im = blank(c=base)
    for y in range(16):
        for x in range(16):
            if y % 5 == 4 or (x + (4 if (y // 5) % 2 else 0)) % 8 == 7: im[y][x] = mortar
    noise(im, [mortar], .05, rng); noise(im, [hi], .02, rng)
    return im
def temple_top(im, rng):
    for x in range(16):
        im[0][x] = 15; im[1][x] = 6 if x % 4 else 15; im[2][x] = 5
def temple_bg(rng, i):
    im = blank()
    for y in range(16):
        for x in range(16):
            if y % 5 == 4 or (x + (4 if (y // 5) % 2 else 0)) % 8 == 7: im[y][x] = 4
    if i:
        for (x, y) in ((4, 6), (5, 6), (4, 7), (10, 11), (11, 11)): im[y][x] = 5
    return im
def temple_floor(rng):
    im = temple_bg(rng, 0)
    for y in range(7, 16):               # urn
        w = 2 + (y > 9) + (y > 11) - (y > 14)
        for x in range(8 - w, 8 + w): im[y][x] = 6 if x < 8 else 5
    for x in range(6, 10): im[7][x] = 15
    return im
def temple_ceil(rng):
    im = temple_bg(rng, 0)
    for y in range(0, 12):               # hanging banner
        for x in range(5, 11):
            im[y][x] = 14 if (x + y) % 6 else 15
    for x in (5, 7, 9): im[12][x] = 14
    return im
def temple_misc(rng):
    im = temple_bg(rng, 1)
    for y in range(3, 13):               # glyph panel
        for x in range(4, 12): im[y][x] = 5
    for (x, y) in ((6, 5), (7, 5), (6, 6), (9, 8), (9, 9), (8, 9), (6, 11), (7, 10)): im[y][x] = 15
    return im
def temple_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 15; im[1][x] = 6; im[2][x] = 6 if x % 8 else 5; im[3][x] = 5; im[4][x] = 4
    return im

# ---- void: violet stone, starfield, tendrils, runes
def void_top(im, rng):
    for x in range(16):
        im[0][x] = 13; im[1][x] = 1 if rng.random() < .25 else 13; im[2][x] = 12
def void_bg(rng, i):
    im = blank()
    for _ in range(3 + 3 * i): im[rng.randrange(16)][rng.randrange(16)] = rng.choice((1, 13, 9))
    return im
def void_floor(rng):
    im = void_bg(rng, 0)
    shard(im, 4, 15, 7, c1=13, c2=12, c3=13); shard(im, 11, 15, 10, c1=13, c2=12, c3=13)
    return im
def void_ceil(rng):
    im = void_bg(rng, 0)
    for tx in (3, 9, 13):                # tendrils
        x = tx
        for y in range(rng.randrange(8, 14)):
            im[y][x] = 12 if y % 3 else 13
            x = max(0, min(15, x + rng.choice((-1, 0, 1))))
    return im
def void_misc(rng):
    im = void_bg(rng, 1)
    for a in range(0, 360, 30):          # rune ring
        x = int(8 + 5 * math.cos(math.radians(a))); y = int(8 + 5 * math.sin(math.radians(a)))
        im[y][x] = 13
    im[8][8] = 1; im[7][8] = 13; im[8][7] = 13
    return im
def void_plat(rng):
    im = blank()
    for x in range(16):
        im[0][x] = 13; im[1][x] = 12; im[2][x] = 12 if 2 < x < 13 else 0; im[3][x] = 9 if 4 < x < 11 else 0
    return im

mk_zone('J', 5, 4, 8, jungle_top, jungle_bg, jungle_floor, jungle_ceil, jungle_misc, log_plat, 4)
mk_zone('I', 10, 9, 11, ice_top, ice_bg, ice_floor, ice_ceil, ice_misc, ice_plat, 9)
mk_zone('V', 12, 0, 13, void_top, void_bg, void_floor, void_ceil, void_misc, void_plat, 0)
mk_zone('A', 6, 5, 15, temple_top, temple_bg, temple_floor, temple_ceil, temple_misc, temple_plat, 4)
rngA = random.Random(31)
ZONE['A']['in'] = [bricks(rngA), bricks(rngA)]
for k in ('top', 'tb'):
    b = bricks(rngA); temple_top(b, rngA); ZONE['A'][k] = b
b = bricks(rngA)
for x in range(16): b[15][x] = 4
ZONE['A']['bot'] = b

# ---- shared specials
def ladder():
    im = blank()
    for y in range(16):
        for x in (3, 12): im[y][x] = 6; im[y][x + 1] = 5
        if y % 4 == 1:
            for x in range(4, 12): im[y][x] = 6
        if y % 4 == 2:
            for x in range(4, 12): im[y][x] = 4
    return im
def breakable(c_base, c_hi, c_lo, armour=False):
    im = blank(c=c_base)
    for i in range(16):
        im[0][i] = c_hi; im[i][0] = c_hi; im[15][i] = c_lo; im[i][15] = c_lo
    if armour:
        for i in range(2, 14): im[i][i] = 15; im[i][15 - i] = 15
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)): im[y][x] = 1
    else:
        for (x, y) in [(3,2),(4,3),(4,4),(5,5),(6,5),(7,6),(8,7),(8,8),(9,9),(10,10),(11,10),(12,11),
                       (8,6),(9,5),(10,4),(11,3),(5,8),(4,9),(3,10),(3,11)]: im[y][x] = 0
    return im
def door():
    im = blank(c=3)
    for y in range(16):
        im[y][0] = 2; im[y][15] = 2; im[y][7] = 2; im[y][8] = 1
    for x in range(16): im[0][x] = 15 if x % 2 else 0; im[15][x] = 15 if x % 2 == 0 else 0
    for y in range(5, 11):
        for x in range(5, 11): im[y][x] = 14 if y in (5, 10) or x in (5, 10) else 4
    im[7][7] = 15; im[8][8] = 15
    return im
def spikes():
    im = blank()
    for s in range(4):
        cx = s * 4 + 1
        for y in range(6, 16):
            hw = (y - 6) // 5
            for x in range(cx - hw, cx + hw + 2):
                if 0 <= x < 16: im[y][x] = 3 if x <= cx else 2
        im[6][cx] = 1
    return im
def lava():
    im = blank(c=14)
    for x in range(16):
        h = 3 + int(2 * math.sin(x / 2.5))
        for y in range(h): im[y][x] = 0
        im[h][x] = 15
    for (x, y) in ((3, 10), (10, 8), (12, 13), (6, 12)): im[y][x] = 15
    return im


def missile_block():                     # green: only Missiles break it
    im = blank(c=8)
    for i in range(16):
        im[0][i] = 11; im[i][0] = 11; im[15][i] = 7; im[i][15] = 7
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** .5
            if 3.5 < d < 5: im[y][x] = 7
            if d < 1.6: im[y][x] = 1
    return im
def dash_block():                        # yellow: dash through it
    im = blank(c=15)
    for i in range(16):
        im[0][i] = 1; im[i][0] = 1; im[15][i] = 5; im[i][15] = 5
    for k, cx in enumerate((4, 9)):      # >> chevrons
        for d in range(4):
            im[4 + d][cx + d] = 5; im[11 - d][cx + d] = 5
    return im
def elevator_pad():                      # stand on it, press UP or DOWN to ride
    im = blank()
    for x in range(16):
        im[10][x] = 1; im[11][x] = 3; im[12][x] = 3 if x % 4 else 15; im[13][x] = 2
        im[14][x] = 2; im[15][x] = 3
    for k in range(3):                   # up / down arrows
        for x in range(5 - k, 6 + k): im[2 + k][x] = 15
        for x in range(10 - k, 11 + k): im[7 - k][x] = 15
    return im

SAVE = parse("""
...3333333333...
..322222222223..
..320000000023..
..320888888023..
..320811118023..
..320888888023..
..320777777023..
..320888888023..
..320777777023..
..320888888023..
..320000000023..
..322222222223..
.33333333333333.
.32222222222223.
3333333333333333
3333333333333333
""")
GUN = parse("""
................
................
................
................
....3333333333..
...3222222222211
...32bbbbbb223..
...3222222222211
...3332233333...
.....3223.......
.....3223.......
.....3333.......
................
...ffffffffff...
................
................
""")
BOOTS = parse("""
................
................
................
....5555........
....5ee5........
....5ee5........
....5ee5..5555..
....5ee5..5ee5..
....5ee55.5ee5..
...5eeee5.5ee5..
..5eeeee5.5ee55.
..5555555.eeeee5
.........5eeeee5
.........5555555
...ffffffffff...
................
""")
CLAWS = parse("""
................
................
..1...1...1.....
..3...3...3.....
..3...3...3.....
..33..33..33....
...3...3...3....
..d3ddd3ddd3d...
.dd333333333dd..
.d33333333333d..
.d3333333333d...
..dddddddddd....
................
...ffffffffff...
................
................
""".replace('d', 'c'))
PLASMA = parse("""
................
................
................
....dddddddd....
...d11111111d...
..d1ddddddd11d..
..d1d......d1d..
..d1d.1111.d1d..
..d1d.1111.d1d..
..d1d......d1d..
..d11ddddddd1d..
...d11111111d...
....dddddddd....
...ffffffffff...
................
................
""")
KEY = parse("""
................
................
.....ffff.......
....fe..ef......
...fe.ff.ef.....
...fef..fef.....
...fe.ff.ef.....
....fe..ef......
.....feef.......
.....feef.......
.....feefff.....
.....feefeef....
.....feefff.....
.....feefeef....
......fffff.....
................
""")
TANK = parse("""
................
.....444444.....
....4eeeeee4....
...4eee11eee4...
...4ee1111ee4...
...4eee11eee4...
...4eeeeeeee4...
...4333333334...
...4222222224...
...4eeeeeeee4...
...4eeeeeeee4...
...4ee1111ee4...
....4eeeeee4....
.....444444.....
................
................
""")
CORE = parse("""
.....eeeeee.....
...eeffffffee...
..efff1111fffe..
.eff11111111ffe.
.ef1111111111fe.
eff1111ff1111ffe
ef111ffffff111fe
ef11ffeeeeff11fe
ef11ffeeeeff11fe
ef111ffffff111fe
eff1111ff1111ffe
.ef1111111111fe.
.eff11111111ffe.
..efff1111fffe..
...eeffffffee...
.....eeeeee.....
""")


SPREAD = parse("""
................
.............f..
...........ff...
....33333333f...
...3222222222fff
...3bbbbbb22....
...3222222222fff
....3332233333f.
.....3223.....f.
.....3223.......
.....3333.......
................
................
...ffffffffff...
................
................
""")
DASH = parse("""
................
................
................
....5555........
....5ff5........
.1..5ff5..5555..
1...5ff5..5ff5..
.1..5ff5..5ff5..
1..5ffff5.5ff5..
.15fffff5.5ff55.
1.5555555.fffff5
.........5fffff5
.1.......5555555
1...............
...dddddddddd...
................
""")
GLIDER = parse("""
................
.......dd.......
......d11d......
.....dddddd.....
....dcccccd.....
...dccccccccd...
..dcccccccccd...
.dcccccdcccccd..
dcccccd.dccccccd
dccccd...dcccccd
dcccd.....dccccd
dccd.......dcccd
ddd.........dddd
................
...ffffffffff...
................
""")
MISSILE = parse("""
................
................
................
................
....33..........
...3e33333333...
..3ee111111113..
.3eee111111111f.
..3ee111111113..
...3e33333333...
....33..........
................
................
...ffffffffff...
................
................
""")
HIJUMP = parse("""
................
......ffff......
.....f1111f.....
......ffff......
.....333333.....
....3......3....
.....333333.....
....3......3....
.....333333.....
....3......3....
.....333333.....
....3......3....
...3333333333...
...2222222222...
................
................
""")
HEAT = parse("""
.......f........
......fef.......
.....fe1ef......
.....fe1ef......
....feeeeef.....
...44444444.....
..4eeeeeeee4....
..4e111111e4....
..4e1eeee1e4....
..4e111111e4....
..4eeeeeeee4....
...4ee44ee4.....
...4ee4.4ee4....
...444..444.....
................
................
""")
WAVE = parse("""
................
................
................
..dd.......dd...
.d11d.....d11d..
d1..1d...d1..1d.
d....1d.d1....1d
......1d1.......
.......d........
................
...bbbbbbbbbb...
..b1111111111b..
...bbbbbbbbbb...
................
................
................
""")

# item icons by the id used in content.ITEMS
ITEM_ART = {'GUN': GUN, 'BOOTS': BOOTS, 'CLAWS': CLAWS, 'PLASMA': PLASMA, 'KEY': KEY, 'TANK': TANK, 'CORE': CORE,
            'SPREAD': SPREAD, 'DASH': DASH, 'GLIDER': GLIDER, 'MISSILE': MISSILE, 'HIJUMP': HIJUMP, 'HEAT': HEAT, 'WAVE': WAVE}
