"""Game content that is pure data: weapons, abilities, items, enemies, bosses, text.

Edit this file to add or rebalance weapons, enemies and bosses, rename items or
rewrite the story. `make` turns it into src/content.h + src/content.c; the C
engine interprets these tables, so most changes need no C at all.

Rules
  * ENEMIES order defines the E_* ids. Bosses (size 32) must come last.
  * ITEMS order defines the item metatiles. Their icons are in tools/art_tiles.py
    (ITEM_ART, by id); enemy/boss/projectile art is in tools/art_sprites.py.
  * Text is upper case: the font only has ASCII 32..90 (space to Z).
  * Units: speeds of enemies are 1/8 px per frame (8 = 1 px/frame); weapon
    speeds are whole px per frame; times are frames (60 = 1 second).
"""

# =========================================================================== weapons
# Button 1 fires the current weapon; DOWN + 1 switches to the next one you own;
# hold UP to fire straight up.
#   pattern  straight | spread (3 shots in a fan) | missile (speeds up) | wave (snakes)
#   speed    px/frame        life   frames a shot lives      dmg   damage per hit
#   cooldown frames between shots     max   shots of this weapon on screen at once
#   pierce   passes through enemies   walls passes through walls (and can't break blocks)
#   breaks   block letters it shatters: B blue, R red, G green (see world.py)
#   sprites  (right, left, up) sprite names from tools/art_sprites.py
WEAPONS = [
    dict(id='BLASTER', name='BLASTER', pattern='straight', speed=5, life=40, dmg=1, cooldown=6,  max=3,
         pierce=False, walls=False, breaks='B',   sprites=('BULLET', 'BULLET', 'BULLET'), sfx='SHOOT'),
    dict(id='SPREAD',  name='SPREAD',  pattern='spread',   speed=4, life=26, dmg=1, cooldown=14, max=6,
         pierce=False, walls=False, breaks='B',   sprites=('SPREAD', 'SPREAD', 'SPREAD'), sfx='SHOOT'),
    dict(id='PLASMA',  name='PLASMA',  pattern='straight', speed=6, life=34, dmg=2, cooldown=8,  max=3,
         pierce=True,  walls=False, breaks='BR',  sprites=('PLASMA', 'PLASMA', 'PLASMA_V'), sfx='ZAP'),
    dict(id='MISSILE', name='MISSILE', pattern='missile',  speed=6, life=60, dmg=5, cooldown=28, max=1,
         pierce=False, walls=False, breaks='BRG', sprites=('MISSILE_R', 'MISSILE_L', 'MISSILE_U'), sfx='BOOM'),
    dict(id='WAVE',    name='WAVE',    pattern='wave',     speed=4, life=48, dmg=2, cooldown=10, max=3,
         pierce=True,  walls=True,  breaks='',    sprites=('WAVE', 'WAVE', 'WAVE'), sfx='ZAP'),
]

# =========================================================================== abilities
# Movement upgrades. The engine knows what each one does (src/player.c); their
# numbers are in src/config.h. `key` opens the Core doors (D).
ABILITIES = ['boots', 'claws', 'dash', 'glider', 'hijump', 'heat', 'key']

# =========================================================================== items
# char    letter that places it in tools/world.py
# effect  ('weapon', id) | ('ability', name) | ('tank', +max energy) | ('win',)
# drop    boss id: the item stays hidden until that boss is beaten
# The item screen shows `name` and the two text lines (max 30 characters each).
ITEMS = [
    dict(char='g', id='GUN',     name='BLASTER',      effect=('weapon', 'BLASTER'),
         text=('FIRE WITH BUTTON 1.', 'SHATTERS BLUE CRACKED BLOCKS.')),
    dict(char='b', id='BOOTS',   name='JET BOOTS',    effect=('ability', 'boots'),
         text=('PRESS 2 IN MIDAIR', 'FOR A SECOND JUMP.')),
    dict(char='w', id='CLAWS',   name='GRIP CLAWS',   effect=('ability', 'claws'),
         text=('HOLD TOWARD A WALL TO SLIDE,', 'THEN PRESS 2 TO WALL JUMP.')),
    dict(char='p', id='PLASMA',  name='PLASMA BEAM',  effect=('weapon', 'PLASMA'), drop='CRAB',
         text=('PIERCES FOES. DOUBLE DAMAGE.', 'DOWN+1 SWITCHES WEAPONS.')),
    dict(char='s', id='SPREAD',  name='SPREAD GUN',   effect=('weapon', 'SPREAD'),
         text=('THREE SHOTS IN A FAN.', 'HOLD UP TO FIRE UPWARD.')),
    dict(char='a', id='DASH',    name='DASH BOOTS',   effect=('ability', 'dash'),
         text=('TAP A DIRECTION TWICE TO DASH.', 'DASH THROUGH YELLOW BLOCKS.')),
    dict(char='l', id='GLIDER',  name='GLIDER CAPE',  effect=('ability', 'glider'),
         text=('HOLD 2 WHILE FALLING', 'TO GLIDE ACROSS CHASMS.')),
    dict(char='m', id='MISSILE', name='MISSILES',     effect=('weapon', 'MISSILE'), drop='QUEEN',
         text=('SLOW TO FIRE, HEAVY DAMAGE.', 'BLASTS GREEN BLOCKS.')),
    dict(char='u', id='HIJUMP',  name='HI-JUMP COIL', effect=('ability', 'hijump'),
         text=('ALL YOUR JUMPS', 'GO MUCH HIGHER.')),
    dict(char='h', id='HEAT',    name='HEAT SUIT',    effect=('ability', 'heat'), drop='GOLEM',
         text=('LAVA CAN NO LONGER', 'HURT YOU.')),
    dict(char='k', id='KEY',     name='CORE KEY',     effect=('ability', 'key'),
         text=('IT OPENS THE CORE DOORS', 'GUARDED BY THE WARDEN.')),
    dict(char='v', id='WAVE',    name='WAVE BEAM',    effect=('weapon', 'WAVE'), drop='EYE',
         text=('PASSES THROUGH WALLS.', 'THE CORE HEART FEARS IT.')),
    dict(char='e', id='TANK',    name='ENERGY TANK',  effect=('tank', 2),
         text=('MAXIMUM ENERGY +2.', 'ENERGY FULLY RESTORED.')),
    # the Core ends the game; it appears once the final boss falls (no item screen)
    dict(char='O', id='CORE',    name='THE CORE',     effect=('win',), drop='HEART', text=('', '')),
]

# =========================================================================== enemies
# Each enemy combines a MOVE and an ATTACK, tuned by numbers. No C needed.
#
# MOVES      param meaning
#   still    -                        never moves
#   walk     hop period (0 = no hops) walks, turns at walls and ledges; may hop
#   fly      sight range (px)         drifts toward the player when close
#   patrol   distance (px)            flies back and forth around home, bobbing
#   hop      wait (frames)            waits, then leaps toward the player
#   sine     height (px)              floats up and down, drifting at the player
#   charge   sight range (px)         rests until the player is level, then rushes
#   orbit    width (px)               loops a figure of eight around home (bosses)
# speed: 1/8 px per frame (walk 4 = half a pixel a frame). Walkers fall off ledges.
#
# ATTACKS    (every `period` frames, if the player is within `range` px; 0 = any)
#   none | aimed (at the player) | forward (horizontal toward the player)
#   forward3 (forward + two angled) | spread3 (aimed + two angled) | down (drops)
#   ring (8 directions) | both (left and right) | summon (`summon` = enemy id)
# shot: shot speed 1-3 px/frame.   shot_dmg: energy a shot takes.
#
# Common fields
#   char hp dmg (touch damage) hitbox (x, y, w, h) frames (A, B) anim (frame A when
#   (timer >> anim) & 1; 'state' = while hopping/charging) size 16 or 32
#
# Bosses (size 32, listed last) also have:
#   art      32x32 sprite set in art_sprites.py      phases  list of behaviours; a
#   phase is used while boss energy <= its `hp` (first phase hp = full energy)
#   weak_to  weapon ids that can hurt it (default: all)
def enemy(id, char, hp, dmg, hitbox, frames, anim=3, move='still', speed=0, param=0,
          attack='none', period=0, range=0, shot=2, shot_dmg=2, summon=None):
    return dict(id=id, char=char, hp=hp, dmg=dmg, hitbox=hitbox, frames=frames, anim=anim, size=16,
                phases=[dict(hp=hp, move=move, speed=speed, param=param, attack=attack, period=period,
                             range=range, shot=shot, shot_dmg=shot_dmg, summon=summon)])

def boss(id, char, hp, dmg, hitbox, art, phases, weak_to=None):
    full = []
    for p in phases:
        q = dict(move='still', speed=0, param=0, attack='none', period=0, range=0, shot=2, shot_dmg=3, summon=None)
        q.update(p); full.append(q)
    return dict(id=id, char=char, hp=hp, dmg=dmg, hitbox=hitbox, art=art, anim=3, size=32,
                phases=full, weak_to=weak_to)

ENEMIES = [
    # ---- upper world
    enemy('CRAWL',  'c', hp=2, dmg=2, hitbox=(1, 5, 14, 11), frames=('CRAWL1', 'CRAWL2'), move='walk', speed=4),
    enemy('BAT',    'f', hp=1, dmg=1, hitbox=(2, 2, 12, 9),  frames=('BAT1', 'BAT2'), anim=2, move='fly', speed=6, param=100),
    enemy('TURRET', 't', hp=3, dmg=2, hitbox=(1, 5, 14, 11), frames=('TURRET', 'TURRET'),
          attack='aimed', period=128, range=150),
    enemy('HOP',    'j', hp=3, dmg=2, hitbox=(1, 6, 14, 10), frames=('HOP2', 'HOP1'), anim='state',
          move='hop', speed=8, param=60),
    enemy('DRONE',  'd', hp=2, dmg=2, hitbox=(2, 3, 12, 10), frames=('DRONE1', 'DRONE2'), anim=2,
          move='patrol', speed=8, param=80, attack='down', period=64, range=40),
    # ---- lower world
    enemy('SPITTER', 'q', hp=3, dmg=2, hitbox=(2, 4, 12, 12), frames=('SPIT1', 'SPIT2'), anim=4,
          attack='spread3', period=96, range=140),
    enemy('JELLY',  'i', hp=2, dmg=2, hitbox=(2, 2, 12, 12), frames=('JELLY1', 'JELLY2'), anim=3,
          move='sine', speed=3, param=24, attack='ring', period=150, range=110, shot=1),
    enemy('KNIGHT', 'n', hp=6, dmg=3, hitbox=(2, 1, 12, 15), frames=('KNIGHT2', 'KNIGHT1'), anim='state',
          move='charge', speed=28, param=120),
    enemy('WISP',   'o', hp=2, dmg=2, hitbox=(3, 3, 10, 10), frames=('WISP1', 'WISP2'), anim=2,
          move='fly', speed=10, param=140, attack='aimed', period=110, range=120, shot=3),
    # ---- bosses (keep last)
    boss('CRAB',  'M', hp=24, dmg=3, hitbox=(3, 3, 26, 29), art='CRAB', phases=[
        dict(hp=24, move='walk', speed=8, param=150, attack='forward',  period=70, shot=2),
        dict(hp=12, move='walk', speed=10, param=120, attack='forward3', period=40, shot=2)]),
    boss('EYE',   'Z', hp=40, dmg=3, hitbox=(4, 4, 24, 24), art='EYE', phases=[
        dict(hp=40, move='orbit', speed=4, param=80, attack='aimed',   period=54),
        dict(hp=26, move='orbit', speed=8, param=80, attack='spread3', period=54),
        dict(hp=12, move='orbit', speed=8, param=80, attack='ring',    period=36)]),
    boss('QUEEN', 'Q', hp=36, dmg=3, hitbox=(3, 4, 26, 24), art='QUEEN', phases=[
        dict(hp=36, move='fly', speed=5, param=255, attack='summon', period=120, summon='BAT'),
        dict(hp=18, move='fly', speed=8, param=255, attack='spread3', period=50, shot=2)]),
    boss('GOLEM', 'K', hp=48, dmg=4, hitbox=(2, 2, 28, 30), art='GOLEM', phases=[
        dict(hp=48, move='charge', speed=24, param=255, attack='both',  period=90, shot=2),
        dict(hp=24, move='walk',   speed=12, param=70,  attack='ring',  period=60, shot=2)]),
    boss('HEART', 'X', hp=60, dmg=4, hitbox=(4, 4, 24, 24), art='HEART', weak_to=['WAVE'], phases=[
        dict(hp=60, move='orbit', speed=4, param=56, attack='ring',    period=90, shot=1),
        dict(hp=40, move='orbit', speed=6, param=72, attack='summon',  period=100, summon='WISP'),
        dict(hp=20, move='orbit', speed=10, param=88, attack='spread3', period=30, shot=3)]),
]

# =========================================================================== text
# (column, row, text) on a 32 x 24 character screen
TITLE_TEXT = [
    (10, 4, 'H O L L O W'),
    (12, 6, 'C O R E'),
    (4, 15, '2 JUMP   1 FIRE   UP+1 AIM'),
    (4, 16, 'DOWN+1 WEAPON   PAUSE MAP'),
    (9, 19, 'PRESS 1 OR 2'),
]
ENDING_TEXT = [
    (8, 8, 'MISSION COMPLETE'),
    (3, 10, 'THE CORE HEART IS STILLED'),
    (3, 11, 'AND THE CORE IS RECLAIMED.'),
]
ENDING_PERFECT = 'PERFECT EXPLORER!'      # shown instead of "PRESS 1 OR 2" at 100%


# =========================================================================== emit
MOVES = ['still', 'walk', 'fly', 'patrol', 'hop', 'sine', 'charge', 'orbit']
ATTACKS = ['none', 'aimed', 'forward', 'forward3', 'spread3', 'down', 'ring', 'both', 'summon']
PATTERNS = ['straight', 'spread', 'missile', 'wave']
SFX = ['NONE', 'JUMP', 'SHOOT', 'HIT', 'HURT', 'PICKUP', 'BREAK', 'BOOM', 'SAVE', 'ZAP']
BLOCKS = 'BRGY'           # breakable block letters -> bit 0..3
EFFECTS = ['weapon', 'ability', 'tank', 'win']


def _cstr(s):
    assert all(32 <= ord(c) <= 90 for c in s), f'font has no glyph in {s!r} (use A-Z 0-9 and punctuation)'
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def check():
    """Catch content mistakes with a clear message before C sees them."""
    ids = [e['id'] for e in ENEMIES]
    assert len(set(ids)) == len(ids), 'duplicate enemy id'
    bosses = [i for i, e in enumerate(ENEMIES) if e['size'] == 32]
    assert bosses and bosses == list(range(bosses[0], len(ENEMIES))), 'bosses (size 32) must be listed last'
    assert len(bosses) <= 8, 'at most 8 bosses'
    wids = [w['id'] for w in WEAPONS]
    assert len(WEAPONS) <= 8, 'at most 8 weapons'
    assert len(ABILITIES) <= 8, 'at most 8 abilities (they are bits in one byte)'
    chars = [e['char'] for e in ENEMIES] + [it['char'] for it in ITEMS]
    assert len(set(chars)) == len(chars), 'two things share a map letter'
    for e in ENEMIES:
        assert 1 <= len(e['phases']) <= 3, f'{e["id"]}: 1-3 phases'
        assert e['phases'][0]['hp'] == e['hp'], f'{e["id"]}: first phase hp must equal hp'
        for p in e['phases']:
            assert p['move'] in MOVES, f'{e["id"]}: unknown move {p["move"]!r} (one of {MOVES})'
            assert p['attack'] in ATTACKS, f'{e["id"]}: unknown attack {p["attack"]!r} (one of {ATTACKS})'
            assert p['attack'] != 'summon' or p['summon'] in ids, f'{e["id"]}: summon needs an enemy id'
            assert 0 <= p['speed'] <= 255 and 0 <= p['period'] <= 255 and 0 <= p['param'] <= 255
        for w in (e.get('weak_to') or []): assert w in wids, f'{e["id"]}: weak_to {w}?'
    for w in WEAPONS:
        assert w['pattern'] in PATTERNS, f'{w["id"]}: pattern one of {PATTERNS}'
        assert w['sfx'] in SFX
        assert all(b in BLOCKS for b in w['breaks'])
    for it in ITEMS:
        eff = it['effect']
        assert eff[0] in EFFECTS, f'{it["id"]}: effect one of {EFFECTS}'
        if eff[0] == 'weapon': assert eff[1] in wids, f'{it["id"]}: no weapon {eff[1]}'
        if eff[0] == 'ability': assert eff[1] in ABILITIES, f'{it["id"]}: no ability {eff[1]}'
        if it.get('drop'): assert it['drop'] in [ENEMIES[b]['id'] for b in bosses], f'{it["id"]}: drop from a boss id'
        for line in it['text']: assert len(line) <= 30, line
    assert ITEMS[-1]['effect'] == ('win',), 'the last item must be the win item (the Core)'


def emit(sprite_ids, boss_offsets, total_items, item_mt):
    """sprite_ids: name -> sprite tile; boss_offsets: art -> tile offset; item_mt: item id -> metatile."""
    check()
    ids = [e['id'] for e in ENEMIES]
    eid = {e: i + 1 for i, e in enumerate(ids)}
    bosses = [e for e in ENEMIES if e['size'] == 32]
    wid = {w['id']: i for i, w in enumerate(WEAPONS)}
    phases = []
    h = ['/* generated by tools/content.py - edit that file, not this one */',
         '#ifndef CONTENT_H', '#define CONTENT_H', '',
         '/* ---- enemies */',
         'enum { E_NONE, ' + ', '.join('E_' + i for i in ids) + ', E_COUNT };',
         f'#define E_FIRST_BOSS E_{bosses[0]["id"]}',
         '#define IS_BOSS(t) ((t) >= E_FIRST_BOSS)',
         f'#define NUM_BOSSES {len(bosses)}',
         '#define ANIM_STATE 0xFF',
         'enum { ' + ', '.join('MV_' + m.upper() for m in MOVES) + ' };',
         'enum { ' + ', '.join('AT_' + a.upper() for a in ATTACKS) + ' };',
         'typedef struct {',
         '    unsigned char hp;               /* phase is used while energy <= hp */',
         '    unsigned char move, speed, param;',
         '    unsigned char attack, period, range8, shot, shot_dmg, summon;   /* range in 8 px */',
         '} Phase;',
         'typedef struct {',
         '    unsigned char hp, dmg;          /* hit points (boss: boss energy), touch damage */',
         '    unsigned char hx, hy, hw, hh;   /* touch hitbox inside the sprite */',
         '    unsigned char size;             /* 16 or 32 pixels */',
         '    unsigned char frame_a, frame_b; /* sprite tiles */',
         '    unsigned char anim;             /* frame A when (t >> anim) & 1; ANIM_STATE: when st != 0 */',
         '    unsigned char boss_tiles;       /* bosses: offset of their art in boss_tiles[] */',
         '    unsigned char boss_bit;         /* bosses: bit in boss_dead (0 = not a boss) */',
         '    unsigned char weak_mask;        /* weapons that can hurt it (bit per weapon) */',
         '    unsigned char phase0, nphases;  /* its behaviours in phases[] */',
         '} EnemyDef;',
         'extern const EnemyDef enemy_defs[E_COUNT];',
         'extern const Phase phases[];', '',
         '/* ---- weapons */',
         f'#define NUM_WEAPONS {len(WEAPONS)}',
         ''.join(f'#define W_{w["id"]} {i}\n' for i, w in enumerate(WEAPONS)).rstrip(),
         'enum { ' + ', '.join('PAT_' + p.upper() for p in PATTERNS) + ' };',
         ''.join(f'#define BRK_{b} {1 << i}\n' for i, b in enumerate(BLOCKS)).rstrip(),
         'typedef struct {',
         '    unsigned char pattern, speed, life, dmg, cooldown, max;',
         '    unsigned char pierce, walls, breaks;     /* breaks: BRK_* bits */',
         '    unsigned char spr_r, spr_l, spr_u, sfx;',
         '} WeaponDef;',
         'extern const WeaponDef weapon_defs[NUM_WEAPONS];',
         'extern const char *const weapon_name[NUM_WEAPONS];', '',
         '/* ---- abilities (bits in `abilities`) */',
         ''.join(f'#define AB_{a.upper()} {1 << i}\n' for i, a in enumerate(ABILITIES)).rstrip(), '',
         '/* ---- items: metatile MT_FIRST_ITEM + index */',
         f'#define NUM_ITEM_KINDS {len(ITEMS)}',
         f'#define TOTAL_ITEMS {total_items}',
         'enum { ' + ', '.join('FX_' + e.upper() for e in EFFECTS) + ' };',
         'extern const unsigned char item_effect[NUM_ITEM_KINDS], item_arg[NUM_ITEM_KINDS];',
         'extern const unsigned char item_drop[NUM_ITEM_KINDS];   /* boss bit that reveals it, or 0 */',
         'extern const char *const item_name[NUM_ITEM_KINDS];',
         'extern const char *const item_line1[NUM_ITEM_KINDS];',
         'extern const char *const item_line2[NUM_ITEM_KINDS];', '',
         'typedef struct { unsigned char x, y; const char *s; } TextLine;',
         f'#define TITLE_LINES {len(TITLE_TEXT)}',
         f'#define ENDING_LINES {len(ENDING_TEXT)}',
         'extern const TextLine title_text[TITLE_LINES];',
         'extern const TextLine ending_text[ENDING_LINES];',
         'extern const char ending_perfect[];', '',
         '#endif', '']
    c = ['/* generated by tools/content.py - edit that file, not this one */',
         '#include "content.h"', '',
         'const EnemyDef enemy_defs[E_COUNT] = {',
         '    { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },   /* E_NONE */']
    boss_bit = {b['id']: 1 << i for i, b in enumerate(bosses)}
    for e in ENEMIES:
        if e['size'] == 32:
            base = sprite_ids['BOSS']
            fa, fb, bt = base + 16, base, boss_offsets[e['art']]
        else:
            fa, fb, bt = sprite_ids[e['frames'][0]], sprite_ids[e['frames'][1]], 0
        anim = 'ANIM_STATE' if e['anim'] == 'state' else str(e['anim'])
        weak = 0xFF if not e.get('weak_to') else sum(1 << wid[w] for w in e['weak_to'])
        hx, hy, hw, hh = e['hitbox']
        c.append(f'    {{ {e["hp"]}, {e["dmg"]}, {hx}, {hy}, {hw}, {hh}, {e["size"]}, {fa}, {fb}, {anim}, {bt}, '
                 f'{boss_bit.get(e["id"], 0)}, {weak}, {len(phases)}, {len(e["phases"])} }},   /* E_{e["id"]} */')
        for p in e['phases']:
            phases.append((e['id'], p))
    c += ['};', '', 'const Phase phases[] = {']
    for owner, p in phases:
        c.append(f'    {{ {p["hp"]}, MV_{p["move"].upper()}, {p["speed"]}, {p["param"]}, AT_{p["attack"].upper()}, '
                 f'{p["period"]}, {min(255, p["range"] // 8)}, {p["shot"]}, {p["shot_dmg"]}, '
                 f'{eid[p["summon"]] if p["summon"] else 0} }},   /* {owner} */')
    c += ['};', '', 'const WeaponDef weapon_defs[NUM_WEAPONS] = {']
    for w in WEAPONS:
        brk = ' | '.join(f'BRK_{b}' for b in w['breaks']) or '0'
        r, l, u = (sprite_ids[s] for s in w['sprites'])
        c.append(f'    {{ PAT_{w["pattern"].upper()}, {w["speed"]}, {w["life"]}, {w["dmg"]}, {w["cooldown"]}, '
                 f'{w["max"]}, {int(w["pierce"])}, {int(w["walls"])}, {brk}, {r}, {l}, {u}, '
                 f'{SFX.index(w["sfx"])} }},   /* {w["id"]} */')
    c += ['};', 'const char *const weapon_name[NUM_WEAPONS] = { ' + ', '.join(_cstr(w['name']) for w in WEAPONS) + ' };', '']
    eff, arg, drop = [], [], []
    for it in ITEMS:
        e = it['effect']
        eff.append('FX_' + e[0].upper())
        arg.append(str(wid[e[1]] if e[0] == 'weapon' else (1 << ABILITIES.index(e[1])) if e[0] == 'ability'
                       else e[1] if e[0] == 'tank' else 0))
        drop.append(str(boss_bit[it['drop']] if it.get('drop') else 0))
    c.append('const unsigned char item_effect[NUM_ITEM_KINDS] = { ' + ', '.join(eff) + ' };')
    c.append('const unsigned char item_arg[NUM_ITEM_KINDS] = { ' + ', '.join(arg) + ' };')
    c.append('const unsigned char item_drop[NUM_ITEM_KINDS] = { ' + ', '.join(drop) + ' };')
    for arr, key in (('item_name', None), ('item_line1', 0), ('item_line2', 1)):
        vals = [it['name'] if key is None else it['text'][key] for it in ITEMS]
        c.append(f'const char *const {arr}[NUM_ITEM_KINDS] = {{ ' + ', '.join(_cstr(v) for v in vals) + ' };')
    c.append('')
    for arr, lines in (('title_text', TITLE_TEXT), ('ending_text', ENDING_TEXT)):
        c.append(f'const TextLine {arr}[{len(lines)}] = {{')
        c += [f'    {{ {x}, {y}, {_cstr(s)} }},' for x, y, s in lines]
        c.append('};')
    c.append(f'const char ending_perfect[] = {_cstr(ENDING_PERFECT)};')
    c.append('')
    return '\n'.join(h), '\n'.join(c)
