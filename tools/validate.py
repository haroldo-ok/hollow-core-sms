"""World validation: a coarse platformer reachability model that checks the
abilities unlock in order, that nothing soft-locks, and that every item and
save terminal can be reached. Run by gen.py on every build.

The model (in 16 px cells): a jump rises 2 cells (3 with the Hi-Jump Coil),
the Jet Boots add a second jump, the Grip Claws climb any wall, the Glider
moves 2 cells sideways per cell fallen, Dash Boots pass yellow blocks, the
Heat Suit makes lava walkable, and elevators link their two pads.
Abilities are named after content.py: weapon ids (lower case) and ABILITIES.
"""
import sys
import content
from mapgen import *

# which weapons break which block letters
BREAKERS = {b: {w['id'].lower() for w in content.WEAPONS if b in w['breaks']} for b in 'BRG'}
PAD_AT = {(x, y): i for i, (x, y, partner) in enumerate(elevators)}

def solid_for(c, ab):
    if c == '#' or c.isdigit(): return True
    if c in 'BRG': return not (BREAKERS[c] & ab)
    if c == 'Y': return 'dash' not in ab
    if c == 'D': return 'key' not in ab
    return False

def reach(st, ab):
    J = 3 if 'hijump' in ab else 2
    glide = 'glider' in ab
    def free(x, y):
        c = ch(x, y)
        if solid_for(c, ab) or c == '^': return False
        return c not in '~=' or 'heat' in ab
    def solid(x, y): return solid_for(ch(x, y), ab)
    def ground(x, y):
        b = ch(x, y + 1)
        if b == 'H' and ch(x, y) != 'H': return True
        if b == '-': return True
        return solid(x, y + 1)
    seen = set(); stack = [(st[0], st[1], 0, 0, 1)]; cells = set()
    while stack:
        s = stack.pop()
        if s in seen: continue
        seen.add(s); x, y, rise, drift, air = s
        cells.add((x, y))
        nx = []
        if (x, y + 1) in PAD_AT and rise == 0:                  # ride the elevator
            i = PAD_AT[(x, y + 1)]
            if not elev_boss[i] or BOSS_STAGE[elev_boss[i]] in ab:
                px_, py_, partner = elevators[elevators[i][2]]
                nx.append((px_, py_ - 1, 0, 0, 1))
        if ch(x, y) == 'H' or (ch(x, y + 1) == 'H' and rise == 0):
            for dy in (-1, 1):
                if free(x, y + dy) and (ch(x, y + dy) == 'H' or ch(x, y) == 'H'):
                    nx.append((x, y + dy, 0, 0, 1))
        if 'claws' in ab and (solid(x - 1, y) or solid(x + 1, y)) and free(x, y - 1):
            nx.append((x, y - 1, 1, 2, 1))
        if ground(x, y) and rise == 0:
            for dx in (-1, 1):
                if free(x + dx, y): nx.append((x + dx, y, 0, 0, 1))
            if free(x, y - 1): nx.append((x, y - 1, J - 1, 3, 1))
            for dx in (-1, 1):
                if free(x + dx, y) and free(x + dx, y - 1): nx.append((x + dx, y - 1, J - 1, 2, 1))
            if ch(x, y + 1) == '-' and free(x, y + 1): nx.append((x, y + 1, 0, 1, 1))
        else:
            if rise > 0 and free(x, y - 1): nx.append((x, y - 1, rise - 1, drift, air))
            if drift > 0:
                for dx in (-1, 1):
                    if free(x + dx, y): nx.append((x + dx, y, rise, drift - 1, air))
            if 'boots' in ab and air and free(x, y - 1): nx.append((x, y - 1, J - 1, 3, 0))
            if rise == 0 or not free(x, y - 1):
                fall_drift = 2 if glide else max(drift, 1)
                if free(x, y + 1): nx.append((x, y + 1, 0, fall_drift, air))
                for dx in (-1, 1):
                    if free(x + dx, y + 1) and free(x + dx, y):
                        nx.append((x + dx, y + 1, 0, 2 if glide else max(drift - 1, 0), air))
                if ground(x, y): nx.append((x, y, 0, 0, 1))
        for t in nx:
            if 0 <= t[0] < GW and 0 <= t[1] < GH: stack.append(t)
    return cells

def find(c): return [(x, y) for y in range(GH) for x in range(GW) if rows[y][x] == c]
def findspawn(letter): return [(x, y) for (x, y, tt) in spawns if tt == ENEMY[letter]]

# the intended order: (ability gained, where it is). Bosses are found by their
# letter; reaching a boss means reaching what it guards.
STAGES = [('blaster', find('g')), ('boots', find('b')), ('claws', find('w')),
          ('plasma', findspawn('M')), ('spread', find('s')), ('dash', find('a')),
          ('glider', find('l')), ('missile', findspawn('Q')), ('hijump', find('u')),
          ('heat', findspawn('K')), ('key', find('k')), ('wave', findspawn('Z')),
          ('final', findspawn('X'))]

# beating a boss = the stage named after what it guards
BOSS_STAGE = {ENEMY[letter]: name for letter, name in
              (('M', 'plasma'), ('Q', 'missile'), ('K', 'heat'), ('Z', 'wave'), ('X', 'final'))}

def validate_world(fast=False):
    """Print the stage-by-stage check; return False if the world is broken."""
    ab = set()
    ok = True
    for i, (name, targets) in enumerate([] if fast else STAGES):
        r = reach(start, ab)
        got = any(t in r for t in targets)
        later = [n for n, ts in STAGES[i + 1:] if any(t in r for t in ts)]
        print(f'  with {len(ab):2} upgrades -> {name:8}: {"yes" if got else "NO"}'
              + (f'   (also reachable early: {later})' if later else ''))
        if not got: ok = False; break
        # softlock: from a sample of reachable cells, we must be able to get back to start
        gain = ab | ({name} if name != 'final' else set())
        samp = sorted(r)[::max(1, len(r) // 16)] + [t for t in targets if t in r]
        for cell in samp:
            if start not in reach(cell, gain):
                print('    SOFTLOCK from', cell, 'with', sorted(gain)); ok = False; break
        ab.add(name)
    if fast:
        return True
    allr = reach(start, ab)
    for c in ITEM_CHARS.replace('O', '') + 'S':
        for t in find(c):
            if t not in allr: print('  unreachable', c, t); ok = False
    if ok: print(f'world OK: {len(STAGES)} stages gated in order, no softlocks found, every item reachable')
    return ok
