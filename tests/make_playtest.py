"""Writes tests/playtest.txt: the end-to-end smstest script.

Positions come from the world itself (tools/world.py via mapgen), so moving an
item, a boss or an elevator in the world doesn't break the test - rerun
`python3 tests/make_playtest.py` (make test does it for you).

What it covers:
  * boot, title, the opening route on the controller (ladder, jump, Blaster)
  * breaking blue blocks, the Jet Boots air jump, a Grip Claws wall climb
  * deep lava kills and respawns you at the last save
  * every item in the world (teleport + pick up + item screen), with the
    ability / weapon bits checked after each one
  * every weapon fires its own pattern; DOWN+1 switches; UP+1 aims up
  * dash (and dashing through yellow blocks), glide, hi-jump, heat suit
  * elevators: ride down and up, and a boss-locked pad stays dormant
  * every boss: spawns, is immune to weapons it isn't weak to, dies to one it
    is, and its drop appears
  * the ending
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import content as C
import mapgen as M

ENEMY_SIZE = 25                       # sizeof(Enemy) in game.h (ENEMY_BYTES in enemies.c)
EN_X, EN_Y, EN_A, EN_BX, EN_BY = 10, 12, 6, 14, 16
MAX_EN = 8
BULLET_SIZE = 11                      # sizeof(Bullet): life, w, t, x, y, ox, vx, vy
GW = M.GW

out = []
def L(*lines): out.extend(lines)

def find(chars):
    return [(x, y) for y in range(M.GH) for x in range(GW) if M.ch(x, y) in chars]
def free(x, y): return M.ch(x, y) in '.PS' or M.ch(x, y) in M.ITEM_CHARS or M.ch(x, y).isalpha() and M.ch(x, y) not in 'BRGYDH'
def floor(x, y): return M.ch(x, y) in M.SOLIDISH or M.ch(x, y) == '-'
def area(y): return y // M.AREA_H

weapon_id = {w['id']: i for i, w in enumerate(C.WEAPONS)}
abil_bit = {a: 1 << i for i, a in enumerate(C.ABILITIES)}
boss_ids = [e['id'] for e in C.ENEMIES if e['size'] == 32]
boss_bit = {b: 1 << i for i, b in enumerate(boss_ids)}
etype = {e['id']: i + 1 for i, e in enumerate(C.ENEMIES)}
item_by_char = {it['char']: it for it in C.ITEMS}

state = dict(items=0, weapons=0, abil=0, dead=0, area=0)

def teleport(x, y, px_off=0, settle=True):
    L(f'poke cur_area {area(y)} w1', f'poke px {x * 16 + px_off}', f'poke py {y * 16}',
      'poke pvx 0', 'poke pvy 0', 'poke climbing 0 w1', 'poke invuln 250 w1', 'poke hp 30 w1')
    if settle and area(y) != state['area']:
        # a test-only jump between areas: let the camera catch up, then open and
        # close the map so the new area's graphics load (in play only elevators
        # cross areas, and they do this themselves)
        L('run 240', 'pause', 'run 20', 'pause', 'run 20')
    state['area'] = area(y)

def collect(x, y):
    it = item_by_char[M.ch(x, y)]
    L(f'echo == item {it["name"]} at {x},{y}')
    moved = area(y) != state['area']
    teleport(x, y, settle=False)
    state['items'] += 1
    L(f'waituntil items_got == {state["items"]} 400 w1', 'run 45')
    kind, arg = (it['effect'] + (None,))[:2]
    if kind == 'weapon': state['weapons'] |= 1 << weapon_id[arg]
    if kind == 'ability': state['abil'] |= abil_bit[arg]
    L('tap 1', 'run 30', 'expect game_state == 1 w1',
      f'expect weapons_owned == {state["weapons"]} w1', f'expect abilities == {state["abil"]} w1')
    if moved: L('run 200')                # (the item screen already loaded the new area's art)

def stand_spot(x0, y0, need_right=0, radius=6):
    """a free cell with ground under it near (x0, y0), with `need_right` free cells beside it"""
    best = None
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            x, y = x0 + dx, y0 + dy
            if area(y) != area(y0): continue
            if not (free(x, y) and floor(x, y + 1)): continue
            if any(not free(x + k, y) or not free(x + k, y - 1) for k in range(1, need_right + 1)): continue
            d = abs(dx) + abs(dy)
            if best is None or d < best[0]: best = (d, x, y)
    assert best, f'nowhere to stand near {x0},{y0}'
    return best[1], best[2]

# ----------------------------------------------------------------- the opening
with open(os.path.join(HERE, 'opening.txt')) as f:    # hand-written controller route
    out.extend(l.rstrip('\n') for l in f)
state['items'] = 1; state['weapons'] = 1

# ----------------------------------------------------------------- deep lava
dx, dy = find('=')[0]
L('echo == deep lava is deadly without the Heat Suit',
  f'poke cur_area {area(dy)} w1', f'poke px {dx * 16}', f'poke py {dy * 16 - 4}', 'poke invuln 0 w1', 'poke pvy 0',
  'waituntil game_state == 2 30 w1', 'waituntil game_state == 1 300 w1', 'run 30',
  'expect hp == 6 w1', 'screenshot shots/08_respawn.ppm')

# ----------------------------------------------------------------- items (no boss drop)
order = 'bwsaluke'
for c in order:
    for (x, y) in find(c):
        collect(x, y)
        if c == 'b' and (x, y) == find('b')[0]:
            L('screenshot shots/09_item_boots.ppm')

# ----------------------------------------------------------------- claws, on the controller
teleport(*M.start)
L('run 60')
with open(os.path.join(HERE, 'wallclimb.txt')) as f:
    out.extend(l.rstrip('\n') for l in f)

# ----------------------------------------------------------------- weapons
sx, sy = M.start
L('echo == weapons: each pattern', f'poke weapons_owned {(1 << len(C.WEAPONS)) - 1} w1')
teleport(sx, sy)
L('waituntil grounded == 1 200 w1', 'run 200', 'poke invuln 0 w1')
for w in C.WEAPONS:
    i = weapon_id[w['id']]
    L(f'echo -- {w["id"]}', f'poke cur_weapon {i} w1', 'poke facing 0 w1', 'run 70',
      'tap 1', 'run 2', 'expect pb > 0 w1', f'expect pb+1 == {i} w1')
    if w['pattern'] == 'spread':
        L(f'expect pb+{BULLET_SIZE * 2} > 0 w1')            # three shots in the fan
    L(f'screenshot shots/10_weapon_{w["id"].lower()}.ppm')
L('echo -- UP+1 aims up', 'poke cur_weapon 0 w1', 'run 70', 'hold up', 'run 1', 'hold up+1', 'run 1', 'hold none', 'run 1',
  f'expect pb+{BULLET_SIZE - 1} < 0 s8', 'run 60',
  'echo -- DOWN+1 switches weapon', 'hold down', 'run 2', 'hold down+1', 'run 1', 'hold none', 'run 2',
  'expect cur_weapon == 1 w1', 'poke cur_weapon 0 w1',
  f'poke weapons_owned {state["weapons"]} w1')

# ----------------------------------------------------------------- abilities
L('echo == dash: double-tap', 'waituntil grounded == 1 100 w1', 'tap left', 'run 3', 'tap left', 'run 1',
  'expect dash_t > 0 w1', 'run 30')
# a yellow block with flat ground leading up to it
for (bx, by) in find('Y'):
    for side in (-1, 1):
        if all(free(bx + side * k, by) and floor(bx + side * k, by + 1) for k in range(1, 4)):
            break
    else: continue
    break
else: raise SystemExit('no yellow block with a run-up')
L(f'echo == dash breaks the yellow block at {bx},{by}')
teleport(bx + side * 3, by)
L('waituntil grounded == 1 100 w1', 'run 120')
key = 'left' if side > 0 else 'right'
L(f'tap {key}', 'run 3', f'hold {key}', 'run 20', 'hold none', 'run 10',
  f'expect cleared+{((by << 7) | bx) >> 3} != 0 w1', 'screenshot shots/11_dash.ppm')
# glide: fall from high in an open space (pressing 2 in the air also air-jumps first)
gx, gy = next((x, y) for (x, y) in sorted(find('.'), key=lambda c: abs(c[0] - sx) + abs(c[1] - sy))
              if area(y) == 0 and floor(x, y + 1) and all(free(x, y - k) and free(x + 1, y - k) for k in range(1, 7)))
L('echo == glider')
teleport(gx, gy)
L('waituntil grounded == 1 100 w1', 'run 120', f'poke py {(gy - 5) * 16}', 'poke pvy 0', 'hold 2', 'run 40',
  'expect gliding == 1 w1', 'expect pvy <= 12 s16', 'screenshot shots/11b_glide.ppm', 'hold none', 'run 40')
L('echo == hi-jump coil', 'waituntil grounded == 1 100 w1', 'run 10', 'hold 2', 'run 3',
  'expect pvy < -72 s16', 'hold none', 'run 60')

# ----------------------------------------------------------------- elevators
e0 = M.elevators
free_pad = [i for i in range(len(e0)) if not M.elev_boss[i] and area(e0[i][1]) == 0][0]
locked = [i for i in range(len(e0)) if M.elev_boss[i] and area(e0[i][1]) == 0][0]
px_, py_, partner = e0[free_pad]
L(f'echo == elevator {free_pad}: ride down')
teleport(px_, py_ - 1)
L('waituntil grounded == 1 100 w1', 'run 30', 'tap down', 'waituntil cur_area == 1 120 w1', 'run 60',
  f'expect px == {e0[partner][0] * 16} s16', f'expect py == {(e0[partner][1] - 1) * 16} s16',
  'poke invuln 0 w1', 'run 4', 'screenshot shots/12_lower.ppm', 'pause', 'run 30', 'screenshot shots/13_lower_map.ppm', 'pause', 'run 30',
  'waituntil grounded == 1 100 w1', 'tap up', 'waituntil cur_area == 0 120 w1', 'run 30',
  f'expect py == {(py_ - 1) * 16} s16')
lx, ly, _ = e0[locked]
L(f'echo == elevator {locked} stays dormant until its boss falls')
teleport(lx, ly - 1)
L('waituntil grounded == 1 100 w1', 'run 30', 'tap down', 'run 60', 'expect cur_area == 0 w1')

# ----------------------------------------------------------------- bosses (in validate's order)
def fight(bid):
    e = C.ENEMIES[etype[bid] - 1]
    (bx, by) = [(x, y) for (x, y, t) in M.spawns if t == etype[bid]][0]
    weak = e['weak_to'] or [w['id'] for w in C.WEAPONS]
    immune = [w for w in C.WEAPONS if w['id'] not in weak and w['id'] in [x['id'] for x in C.WEAPONS]]
    L(f'echo == boss {bid} at {bx},{by}', f'poke boss_dead {state["dead"]} w1', 'poke boss_hp 0 w1',
      f'poke weapons_owned {state["weapons"]} w1')
    x, y = stand_spot(bx, by + 1, need_right=3)
    teleport(x, y)
    L(f'waituntil boss_hp == {e["hp"]} 600 w1', 'waituntil boss_upload == 0 60 w1', 'run 60',
      f'screenshot shots/14_boss_{bid.lower()}.ppm')
    def volley(weapon, n):
        L(f'poke cur_weapon {weapon_id[weapon]} w1')
        for _ in range(n):
            teleport(x, y, settle=False)
            for s in range(MAX_EN):
                base = s * ENEMY_SIZE
                L(f'poke en+{base + EN_X} {x * 16 + 24}', f'poke en+{base + EN_Y} {y * 16 - 16}',
                  f'poke en+{base + EN_BX} {x * 16 + 24}', f'poke en+{base + EN_BY} {y * 16 - 16}',
                  f'poke en+{base + EN_A} 0 w1')
            L('poke facing 0 w1', 'poke fire_cool 0 w1', 'tap 1', 'run 10')
    if immune:
        w = immune[0]['id']
        if state['weapons'] >> weapon_id[w] & 1:
            L(f'echo -- {bid} shrugs off the {w}')
            volley(w, 2)
            L(f'expect boss_hp == {e["hp"]} w1')
    L('poke boss_hp 3 w1')
    owned = [w for w in C.WEAPONS if w['id'] in weak and state['weapons'] >> weapon_id[w['id']] & 1]
    best = max(owned, key=lambda w: (w['pattern'] in ('straight', 'wave'), w['dmg']))   # fast, reliable hits
    volley(best['id'], 6)
    state['dead'] |= boss_bit[bid]
    L(f'waituntil boss_dead == {state["dead"]} 300 w1', 'run 30')
    # its drop
    for it in C.ITEMS:
        if it.get('drop') == bid:
            for (ix, iy) in find(it['char']):
                if it['effect'][0] == 'win':
                    L('echo == touch the heart of the core')
                    teleport(ix, iy)
                    L('waituntil game_state == 3 120 w1', 'run 30', 'expectcolors 4',
                      'screenshot shots/16_ending.ppm', 'run 90', 'tap 1', 'run 60', 'expect game_state == 0 w1')
                else:
                    collect(ix, iy)
    if bid == 'GOLEM':                    # it guards the Heat Suit
        lx, ly = find('=')[0]
        L('echo == heat suit: even deep lava is harmless', f'poke cur_area {area(ly)} w1', f'poke px {lx * 16}',
          f'poke py {ly * 16 - 4}', 'poke invuln 250 w1', 'poke hp 6 w1', 'run 40',
          'expect game_state == 1 w1')

for bid in ['CRAB', 'QUEEN', 'GOLEM', 'EYE', 'HEART']:
    fight(bid)

L('expectpace 0', 'spmin')
assert state['items'] == sum(1 for it in C.ITEMS if it['effect'][0] != 'win' for _ in find(it['char'])), 'missed an item'
with open(os.path.join(HERE, 'playtest.txt'), 'w') as f:
    f.write('\n'.join(out) + '\n')
print(f'tests/playtest.txt: {len(out)} lines, {state["items"]} items, {len(boss_ids)} bosses')
