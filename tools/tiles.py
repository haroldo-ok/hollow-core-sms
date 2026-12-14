"""8x8 tile helpers and the BG tile-slot allocator (with flip de-duplication).
"""
from palette import *

# ===================================================================== tiles
def tile_bytes(px):
    out = []
    for row in px:
        for p in range(4):
            b = 0
            for c in range(8):
                b |= ((row[c] >> p) & 1) << (7 - c)
            out.append(b)
    return out

def parse(art):
    rows = [r.strip() for r in art.strip('\n').split('\n')]
    for r in rows: assert len(r) == len(rows[0]), (r, len(r))
    return [[0 if ch == '.' else int(ch, 16) for ch in r] for r in rows]

def sub(img, x, y, w, h): return [row[x:x+w] for row in img[y:y+h]]
def mirror(img): return [list(reversed(r)) for r in img]
def vflip(img): return list(reversed([list(r) for r in img]))
def blank(w=16, h=16, c=0): return [[c]*w for _ in range(h)]
def key(t): return tuple(tuple(r) for r in t)

# ===================================================================== BG tile pools
# VRAM has 448 tiles. During play the layout is:
#   0          blank
#   1..95      area tiles   (the font lives here only while a text page is shown)
#   96..       common tiles (specials, items, map icons: always loaded)
#   ..255      more area tiles after the common ones
#   256..      sprites (common sprites, the per-area enemy window, the boss slot)
#   ..447      more area tiles after the sprites
# Common tiles are allocated first; each area then fills the remaining slots
# independently, because only one area's tiles are in VRAM at a time.
FONT_TILES = 96                           # 0..95 are overwritten by the text font on pages
blank_key = key(blank(8, 8))

class TilePool:
    """Allocates 8x8 BG tiles into VRAM slots, re-using identical and flipped tiles.
    A pool may fall back on a parent (the common pool) for de-duplication."""
    def __init__(self, name, slots, parent=None):
        self.name, self.slots, self.parent = name, list(slots), parent
        self.tiles = []                   # (slot, pixels)
        self.index = {blank_key: 0}       # key -> name-table entry (slot | flip bits)
    def _find(self, k):
        if self.parent:
            e = self.parent._find(k)
            if e is not None: return e
        return self.index.get(k)
    def tile(self, px):
        k = key(px)
        e = self._find(k)
        if e is not None: return e
        for flip, f in ((0x200, mirror), (0x400, vflip), (0x600, lambda t: vflip(mirror(t)))):
            e = self._find(key(f(px)))
            if e is not None:
                self.index[k] = e ^ flip
                return e ^ flip
        if not self.slots:
            raise SystemExit(f'out of BG tile slots in the {self.name} pool '
                             f'(simplify some art, or use fewer zones in this area)')
        slot = self.slots.pop(0)
        self.tiles.append((slot, px))
        self.index[k] = slot
        return slot
