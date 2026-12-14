"""Writes tests/scroll_tour.txt: teleports the player around BOTH areas and
dumps the machine state twice at each stop - 1 frame after the jump (camera
still racing there, rows/columns streaming) and once the camera has settled.
tools/check_scroll.py then compares every visible tile with the world map."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import mapgen as M
def near_item(x, y):          # don't land on a pickup (its page would stop the tour)
    return any(M.ch(x // 16 + dx, y // 16 + dy) in M.ITEM_CHARS for dx in range(-2, 3) for dy in range(-2, 4))
R = random.Random(7)
AREA_PX = 60 * 16
out = ['symbols hollowcore.noi', 'run 100', 'tap 2', 'run 40']
n = 0
for area in (0, 1):
    # enter the area the way the game does after an elevator: jump, then a full
    # repaint (opening and closing the map does one). Heat Suit on, so the deep
    # lava can't kill us and respawn us somewhere else.
    out += [f'poke cur_area {area} w1', f'poke boss_dead {R.choice([0, 5, 31])} w1', 'poke abilities 32 w1',
            'poke px 1000', f'poke py {area * AREA_PX + 400}', 'run 3', 'pause', 'run 20', 'pause', 'run 20']
    stops = []
    while len(stops) < 10:
        x, y = R.randrange(100, 1950), area * AREA_PX + R.randrange(60, AREA_PX - 60)
        if not near_item(x, y): stops.append((x, y))
    stops += [c for c in [(30, area * AREA_PX + 30), (2000, area * AREA_PX + AREA_PX - 40)] if not near_item(*c)]
    for (x, y) in stops:
        for _ in range(2):      # poke twice: the first frame may still push the player out of a wall
            out += [f'poke px {x}', f'poke py {y}', 'poke invuln 200 w1', 'poke hp 50 w1', 'poke pvy 0', 'run 3']
        out += [f'dumpstate /tmp/sc_{n}a.bin', 'run 120', f'dumpstate /tmp/sc_{n}.bin']
        n += 1
with open(os.path.join(HERE, 'scroll_tour.txt'), 'w') as f: f.write('\n'.join(out) + '\n')
print(f'tests/scroll_tour.txt: {n} stops')
