#!/usr/bin/env python3
"""Verify the streamed nametable against the world map.

usage: check_scroll.py state.bin hollowcore.noi [state2.bin ...]
Reads a smstest `dumpstate` (VRAM 16K | CRAM 32 | VDP regs 16 | RAM 8K),
takes cam_x/cam_y and game flags from RAM, and checks that every tile cell
visible on screen holds exactly the entry the world map says it should.
"""
import sys, re, os

SRC = os.path.join(os.path.dirname(__file__), '..', 'src')
def carray(fname, name):
    txt = open(os.path.join(SRC, fname)).read()
    m = re.search(r"%s\[\w*\] = \{(.*?)\};" % name, txt, re.S)
    return [int(v) for v in m.group(1).replace('\n', '').split(',') if v.strip()]
meta = carray('fixed.c', 'meta_tiles')
zone_bg = carray('fixed.c', 'zone_bg'); zone_grid = carray('fixed.c', 'zone_grid')
scr_row = carray('fixed.c', 'scr_row')
wmap = carray('bank3.c', 'world_map')
item_drop = carray('content.c', 'item_drop')
hdr = open(os.path.join(SRC, 'gen.h')).read() + open(os.path.join(SRC, 'content.h')).read()
D = dict(re.findall(r'#define (\w+) (\d+)', hdr)); D = {k: int(v) for k, v in D.items()}
WW, WH = D['WORLD_W'], D['WORLD_H']

def syms(noi):
    s = {}
    for line in open(noi):
        p = line.split()
        if len(p) == 3 and p[0] == 'DEF': s[p[1].lstrip('_')] = int(p[2], 16)
    return s

def check(state, S):
    d = open(state, 'rb').read()
    vram, ram = d[:16384], d[16432:16432 + 8192]
    def r8(n): return ram[S[n] - 0xC000]
    def r16(n):
        v = ram[S[n] - 0xC000] | (ram[S[n] - 0xC000 + 1] << 8)
        return v - 65536 if v & 0x8000 else v
    cam_x, cam_y = r16('vram_cam_x'), r16('vram_cam_y')
    abilities, boss_dead = r8('abilities'), r8('boss_dead')
    cl = S['cleared'] - 0xC000
    def mt_at(cx, cy):
        i = cy * WW + cx
        m = wmap[i]
        if m >= D['MT_SPECIAL']:
            hidden = (ram[cl + (i >> 3)] >> (i & 7)) & 1 or (m == D['MT_DOOR'] and abilities & D['AB_KEY'])
            if m >= D['MT_FIRST_ITEM']:
                need = item_drop[m - D['MT_FIRST_ITEM']]
                if need and not boss_dead & need: hidden = True
            if hidden:
                return zone_bg[zone_grid[scr_row[cy] * 8 + (cx >> 4)]]
        return m
    bad = 0
    vs = cam_y % 224
    for sy in range(0, 192, 8):              # screen rows
        for sx in range(8, 256, 8):          # screen cols (col 0 is blanked)
            for fy, fx in ((0, 0), (7, 7)):  # sample both corners of the 8x8 cell
                wx, wy = cam_x + sx + fx, cam_y + sy + fy
                tc, tr = wx >> 3, wy >> 3
                m = mt_at(tc >> 1, tr >> 1)
                exp = meta[(m << 2) + ((tr & 1) << 1) + (tc & 1)]
                ntx = (tc) & 31
                nty = ((vs + sy + fy) >> 3) % 28
                a = 0x3800 + (nty * 32 + ntx) * 2
                got = vram[a] | (vram[a + 1] << 8)
                if got != exp:
                    bad += 1
                    if bad <= 5: print(f'  mismatch screen({sx},{sy}) world tile ({tc},{tr}) got {got:#x} exp {exp:#x}')
    print(f'{state}: cam=({cam_x},{cam_y}) -> {"OK" if not bad else str(bad) + " BAD CELLS"}')
    return bad == 0

if __name__ == '__main__':
    S = syms(sys.argv[2])
    ok = all([check(f, S) for f in [sys.argv[1]] + sys.argv[3:]])
    sys.exit(0 if ok else 1)
