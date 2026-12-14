"""Turns the ASCII world (world.py) into the metatile map: autotiling, decor,
spawn list, elevators, per-zone tables and the pause-map regions.
"""
import random
import world as W
import content
from metatiles import *

# ===================================================================== world
rows = WORLD_ROWS
GW, GH = W.GX * W.SW, W.GY * W.SH
AREA_H = W.AREA_ROWS * W.SH                    # cells per area (vertical)
def zone_at(x, y): return W.ZONES[y // W.SH][x // W.SW]
def ch(x, y):
    if 0 <= x < GW and 0 <= y < GH: return rows[y][x]
    return '#'
SOLIDISH = set('#BRGYD12')
ITEM_CHARS = ''.join(it['char'] for it in content.ITEMS)
start = None
spawns = []
pads = {}                                      # digit -> [(x, y, area), ...]
ENEMY = {e['char']: i + 1 for i, e in enumerate(content.ENEMIES)}      # letter -> E_* id
wmap = bytearray(GW * GH)
mr = random.Random(77)
for y in range(GH):
    for x in range(GW):
        c = rows[y][x]
        z = zone_at(x, y)
        if c in ENEMY: spawns.append((x, y, ENEMY[c])); c = '.'
        if c == 'P': start = (x, y); c = '.'
        if c == '#':
            up = ch(x, y - 1) in SOLIDISH; dn = ch(x, y + 1) in SOLIDISH
            if not up and not dn: m = MTID[z+'tb']
            elif not up: m = MTID[z+'top']
            elif not dn: m = MTID[z+'bot']
            else: m = MTID[z + ('in0' if (x * 7 + y * 13) % 5 else 'in1')]
        elif c == '.':
            below = ch(x, y + 1) in SOLIDISH; above = ch(x, y - 1) in SOLIDISH
            r = mr.random()
            if below and r < .33: m = MTID[z+'floor']
            elif above and r < .40: m = MTID[z+'ceil']
            elif r < .10: m = MTID[z+'misc']
            else: m = MTID[z + ('bg1' if mr.random() < .3 else 'bg0')]
        elif c == '-': m = MTID[z+'plat']
        elif c == 'H': m = MTID['ladder']
        elif c == '^': m = MTID['spike']
        elif c == '~': m = MTID['lava']
        elif c == '=': m = MTID['deep']
        elif c == 'S': m = MTID['save']
        elif c.isdigit():
            m = MTID['elev']; pads.setdefault(c, []).append((x, y, y // AREA_H))
        elif c in 'BRGYD': m = MTID[c]
        elif c in ITEM_CHARS: m = MTID[c]
        else: raise SystemExit(f'bad char {c!r} at {x},{y}')
        wmap[y * GW + x] = m
assert start, 'no P (player start) in the world'
spawns.sort()
assert len(spawns) <= 255

# elevators: each digit must appear once per area (a pad in each of two areas).
# A pad that shares its screen with a boss stays dormant until that boss falls
# (both pads of the pair).
elevators = []                                 # (x, y, partner index)
elev_boss = []                                 # boss E_ id that must be beaten, or 0
def boss_in_screen(x, y):
    for (sx, sy, t) in spawns:
        if sx // W.SW == x // W.SW and sy // W.SH == y // W.SH and content.ENEMIES[t - 1]['size'] == 32:
            return t
    return 0
for d in sorted(pads):
    p = pads[d]
    assert len(p) == 2 and p[0][2] != p[1][2], f'elevator {d} needs exactly one pad in each of two areas: {p}'
    i = len(elevators)
    elevators.append((p[0][0], p[0][1], i + 1)); elevators.append((p[1][0], p[1][1], i))
    req = boss_in_screen(*p[0][:2]) or boss_in_screen(*p[1][:2])
    elev_boss += [req, req]

# replacement background for cleared/hidden cells, per zone
ZONE_IDX = {z: i for i, z in enumerate(ZONE_LETTERS)}
zone_bg = [MTID[z+'bg0'] if z + 'bg0' in MTID else 0 for z in ZONE_LETTERS]
zone_grid = [ZONE_IDX[W.ZONES[gy][gx]] for gy in range(W.GY) for gx in range(W.GX)]

# minimap regions: 4x4 metatiles each -> 32 x 15 per area
RX, RY = GW // 4, GH // 4
def region_open(rx, ry):
    if not (0 <= rx < RX and 0 <= ry < RY): return False
    if (ry * 4) // AREA_H != ((ry * 4 + 3) // AREA_H): return False
    n = sum(1 for y in range(ry*4, ry*4+4) for x in range(rx*4, rx*4+4) if rows[y][x] not in '#')
    return n >= 3
def region_has(rx, ry, chars):
    return any(rows[y][x] in chars for y in range(ry*4, ry*4+4) for x in range(rx*4, rx*4+4))
regions = []
for ry in range(RY):
    for rx in range(RX):
        if not region_open(rx, ry): regions.append(0xFF); continue
        if region_has(rx, ry, 'S'): regions.append(0x10); continue
        if region_has(rx, ry, '123456789'): regions.append(0x11); continue
        same = lambda a, b: region_open(a, b) and (b * 4) // AREA_H == (ry * 4) // AREA_H
        m = (1 if same(rx, ry-1) else 0) | (2 if same(rx+1, ry) else 0) | \
            (4 if same(rx, ry+1) else 0) | (8 if same(rx-1, ry) else 0)
        regions.append(m)
