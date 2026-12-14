"""The metatile catalogue: every 16x16 block the map can use, its four tiles
and its collision property (P_*), plus the pause-map tiles.

Zone metatiles are allocated in their AREA's tile pool (swapped at elevator
rides); specials, items and map icons go in the COMMON pool (always loaded).
"""
from tiles import *
from art_tiles import *
import art_sprites
import content
import world as W

# ===================================================================== areas and their enemies
WORLD_ROWS = W.build()
NAREAS = W.GY // W.AREA_ROWS
def area_of_cell_row(y): return (y // W.SH) // W.AREA_ROWS

ZONE_LETTERS = 'CTRMJIAV'
ZONE_AREA = {}
for gy, line in enumerate(W.ZONES):
    for z in line:
        a = gy // W.AREA_ROWS
        assert ZONE_AREA.setdefault(z, a) == a, f'zone {z} is used in two areas'

# which enemy frames each area needs (placed enemies + anything their bosses summon)
by_char = {e['char']: e for e in content.ENEMIES}
by_id = {e['id']: e for e in content.ENEMIES}
area_frames = [set() for _ in range(NAREAS)]
def need(e, a):
    if e['size'] == 16: area_frames[a].update(e['frames'])
    for p in e['phases']:
        if p['summon']: need(by_id[p['summon']], a)
for y, row in enumerate(WORLD_ROWS):
    for c in row:
        if c in by_char: need(by_char[c], area_of_cell_row(y))
WINDOW_TILES, area_spr_tiles = art_sprites.layout_enemy_window(area_frames)
S_ = art_sprites.S_
SPR_COMMON = art_sprites.SPR_COMMON
S_['BOSS'] = SPR_COMMON + WINDOW_TILES
SPR_TOTAL = SPR_COMMON + WINDOW_TILES + art_sprites.BOSS_TILES
assert SPR_TOTAL <= 192, f'{SPR_TOTAL} sprite tiles > 192'
TAIL = list(range(256 + SPR_TOTAL, 448))

# ===================================================================== metatiles
MT = []          # list of (name, image, prop, pool) ; pool = 'common' or area number
PROPS = ['EMPTY', 'SOLID', 'ONEWAY', 'LADDER', 'SPIKE', 'LAVA', 'DEEP', 'SAVE', 'ELEVATOR',
         'BREAKB', 'BREAKR', 'BREAKG', 'BREAKY', 'DOOR', 'ITEM']
P = {n: i for i, n in enumerate(PROPS)}
def add_mt(name, im, prop, pool='common'):
    MT.append((name, im, P[prop], pool)); return len(MT) - 1

MTID = {}
MTID['empty'] = add_mt('empty', blank(), 'EMPTY')
for z in ZONE_LETTERS:
    if z not in ZONE_AREA: continue
    zz, a = ZONE[z], ZONE_AREA[z]
    for k, im, prop in (('in0', zz['in'][0], 'SOLID'), ('in1', zz['in'][1], 'SOLID'), ('top', zz['top'], 'SOLID'),
                        ('bot', zz['bot'], 'SOLID'), ('tb', zz['tb'], 'SOLID'), ('bg0', zz['bg'][0], 'EMPTY'),
                        ('bg1', zz['bg'][1], 'EMPTY'), ('floor', zz['floor'], 'EMPTY'), ('ceil', zz['ceil'], 'EMPTY'),
                        ('misc', zz['misc'], 'EMPTY'), ('plat', zz['plat'], 'ONEWAY')):
        MTID[z + k] = add_mt(z + k, im, prop, a)
MTID['ladder'] = add_mt('ladder', ladder(), 'LADDER')
MTID['spike'] = add_mt('spike', spikes(), 'SPIKE')
MTID['lava'] = add_mt('lava', lava(), 'LAVA')
deep = lava()
for x in range(16): deep[0][x] = 14; deep[1][x] = 15 if x % 3 else 14
MTID['deep'] = add_mt('deep', deep, 'DEEP')
MTID['save'] = add_mt('save', SAVE, 'SAVE')
MTID['elev'] = add_mt('elev', elevator_pad(), 'ELEVATOR')
MT_SPECIAL = len(MT)            # everything from here may be cleared/hidden at run time
MTID['B'] = add_mt('B', breakable(10, 11, 9), 'BREAKB')
MTID['R'] = add_mt('R', breakable(14, 15, 4, armour=True), 'BREAKR')
MTID['G'] = add_mt('G', missile_block(), 'BREAKG')
MTID['Y'] = add_mt('Y', dash_block(), 'BREAKY')
MTID['D'] = add_mt('D', door(), 'DOOR')
MT_FIRST_ITEM = len(MT)
for it in content.ITEMS:                      # item order = content.ITEMS order
    MTID[it['char']] = add_mt(it['id'], ITEM_ART[it['id']], 'ITEM')

# ---- tile allocation: common first, then each area in what is left
common = TilePool('common', range(FONT_TILES, 256))
def quads(im): return [sub(im, x, y, 8, 8) for (x, y) in ((0, 0), (8, 0), (0, 8), (8, 8))]
meta_entries = [None] * len(MT)
for i, (name, im, prop, pool) in enumerate(MT):
    if pool == 'common': meta_entries[i] = [common.tile(q) for q in quads(im)]

# ---- minimap tiles (pause screen): 16 border variants + save marker + elevator
def map_tile(mask):        # mask bits: 1 up open, 2 right open, 4 down open, 8 left open
    im = blank(8, 8, 10)
    for i in range(8):
        if not mask & 1: im[0][i] = 11
        if not mask & 4: im[7][i] = 11
        if not mask & 8: im[i][0] = 11
        if not mask & 2: im[i][7] = 11
    return im
MAP_TILES = [common.tile(map_tile(m)) for m in range(16)]
MAP_SAVE_TILE = common.tile(parse("""
33333333
3aaaaaa3
3a8888a3
3a8118a3
3a8118a3
3a8888a3
3aaaaaa3
33333333
"""))
MAP_ELEV_TILE = common.tile(parse("""
33333333
3ffffff3
3f1ff1f3
3ffffff3
3ffffff3
3f1ff1f3
3ffffff3
33333333
"""))
common.slots.extend(TAIL)            # common may spill into the tail too
area_pools = []
for a in range(NAREAS):
    pool = TilePool(f'area {a}', list(range(1, FONT_TILES)) + list(common.slots), parent=common)
    for i, (name, im, prop, p) in enumerate(MT):
        if p == a: meta_entries[i] = [pool.tile(q) for q in quads(im)]
    area_pools.append(pool)
for i, e in enumerate(meta_entries):
    if e is None: meta_entries[i] = [0, 0, 0, 0]    # a zone no area uses
