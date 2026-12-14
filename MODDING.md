# Modding Hollow Core

Most changes touch **one file**, and `make` rebuilds everything from it.
**Weapons, enemies and bosses are data:** rows in `tools/content.py` that the C engine interprets,
so new ones usually need no C at all.
The asset pipeline checks the world on every build, so you can't accidentally ship a level that can't be finished.
Afterwards, run `make test` to replay the automated playthrough. The test script is regenerated from the world each time.

## Where things live

| I want to change... | Edit | Language |
|---|---|---|
| **Weapons**: speed, damage, fire rate, pattern, what blocks they break | `tools/content.py` → `WEAPONS` | Python data |
| **Enemies**: stats, how they move, how they attack | `tools/content.py` → `ENEMIES` | Python data |
| **Bosses**: energy, phases, attacks, what they're weak to, what they drop | `tools/content.py` → `ENEMIES` (+ `ITEMS[...]['drop']`) | Python data |
| Items: what each one gives, names, item-screen text | `tools/content.py` → `ITEMS` | Python data |
| Title and ending text | `tools/content.py` | Python data |
| Jump height, speeds, ability tuning (dash, glide, hi-jump), timers, camera, pool sizes | `src/config.h` | C `#define`s |
| The level layout, enemy and item placement, elevators | `tools/world.py` | ASCII |
| Zone tile art (8 zones) | `tools/art_tiles.py` | Python (procedural) |
| Player, enemy, boss, shot and HUD sprites | `tools/art_sprites.py` | Python (pixel grids) |
| Colours | `tools/palette.py` | Python |
| Music | `tools/music.py` | Note names |
| Sound effects | `src/sound.c` → `sfx_frame()` | C |
| A brand-new kind of movement, attack or shot pattern | `src/enemies.c` / `src/weapons.c` (see below) | C |
| A brand-new ability | `src/player.c` + `tools/validate.py` (see below) | C + Python |

Files in `src/` whose first line says **generated** (`gen.h`, `fixed.c`, `bank2.c`…`bank5.c`, `content.h`, `content.c`)
are rewritten by `tools/gen.py`. Don't edit them by hand. `tools/content.py` checks your tables when you build
and stops with a plain message (`QUEEN: unknown attack 'rign'`, `two things share a map letter`...).

## Workflow

```sh
make            # regenerate assets (validates the world, ~60 s) and build hollowcore.sms
make fast       # same, skipping the world check (quick art / text / balance iteration)
make preview    # /tmp/world_upper.png + /tmp/world_lower.png
make test       # scripted playthrough + scrolling + music checks (needs smstest)
```

---

## Recipes

### Tune a weapon
Each weapon in `WEAPONS` is one line:

```python
dict(id='SPREAD', name='SPREAD', pattern='spread', speed=4, life=26, dmg=1, cooldown=14, max=6,
     pierce=False, walls=False, breaks='B', sprites=('SPREAD', 'SPREAD', 'SPREAD'), sfx='SHOOT'),
```

* `pattern`: `straight`, `spread` (three shots in a fan), `missile` (starts slow, speeds up, explodes) or `wave` (snakes up and down).
* `speed` px per frame, `life` frames before the shot fades, `dmg` per hit, `cooldown` frames between shots,
  `max` shots of this weapon on screen at once (a spread volley counts as 3).
* `pierce` passes through enemies; `walls` passes through walls (and then can't break anything).
* `breaks`: which block letters it shatters: `B` blue, `R` red, `G` green. `Y` yellow is for the dash.
* `sprites`: the shot's sprite going right, left and up (names from `art_sprites.py`). `sfx`: its sound.

If you change what a weapon breaks, the world check re-verifies the level against it.

### Add a weapon
1. Add a row to `WEAPONS` (up to 8).
2. Draw its shot in `tools/art_sprites.py` (an 8 × 16 grid) and register it in the common-sprites list
   (`('NEEDLE', NEEDLE)`), or reuse an existing shot sprite.
3. Add an item that gives it: `dict(char='n', id='NEEDLE', name='NEEDLER', effect=('weapon', 'NEEDLE'), text=(...))`,
   with a 16 × 16 icon in `ITEM_ART` in `tools/art_tiles.py`.
4. Put its letter in `world.py`. DOWN + 1 cycles through it automatically, and the pause screen lists it.

### Tune or add an enemy
Every enemy is a **move** plus an **attack**, tuned by numbers:

```python
enemy('SPITTER', 'q', hp=3, dmg=2, hitbox=(2, 4, 12, 12), frames=('SPIT1', 'SPIT2'), anim=4,
      move='still', attack='spread3', period=110, range=120, shot=2),
```

| Move | `param` means | Behaviour |
|---|---|---|
| `still` | – | never moves (drops to the floor if there's none) |
| `walk` | hop period, 0 = none | walks, turns at walls and ledges, can hop now and then |
| `fly` | sight range in px (255 = always) | drifts toward the player when close, bobs otherwise |
| `patrol` | distance in px | flies back and forth around home, bobbing |
| `hop` | wait in frames | waits, then leaps toward the player |
| `sine` | height in px | floats up and down while drifting toward the player |
| `charge` | sight range in px | waits until the player is level, rushes, stuns itself on walls |
| `orbit` | width in px | loops a figure of eight around its home (good for bosses) |

`speed` is in 1/8 px per frame (8 = one pixel a frame).

| Attack | Fires every `period` frames, if the player is within `range` px (0 = anywhere) |
|---|---|
| `none` | – |
| `aimed` | one shot at the player |
| `forward` / `forward3` | horizontally toward the player / plus two angled shots |
| `spread3` | aimed, plus two shots either side |
| `down` | drops a shot when the player is below |
| `ring` | eight directions at once |
| `both` | left and right |
| `summon` | spawns the enemy named in `summon=` (at most `MAX_SUMMONS` alive) |

`shot` is the shot speed (1–3 px per frame) and `shot_dmg` the energy it takes.
`dmg` is touch damage, `hitbox` is `(x, y, w, h)` inside the 16 × 16 sprite.
`anim=n` flips between the two frames every 2ⁿ frames; `anim='state'` shows frame A while hopping or charging.

To add one: add the row **before the bosses**, give it an unused map letter, draw two 16 × 16 frames in
`art_sprites.py` and add them to `ENEMY_ART` (or reuse existing frames), then place the letter in `world.py`.
Each world loads only the sprites of the enemies placed in it, into a 56-tile window, so the two worlds can each
have their own cast.

### Tune or add a boss
A boss is a 32 × 32 enemy with up to three **phases**. Each phase is a move plus an attack, used while the
boss's energy is at or below the phase's `hp`:

```python
boss('QUEEN', 'Q', hp=36, dmg=3, hitbox=(3, 4, 26, 24), art='QUEEN', phases=[
    dict(hp=36, move='fly', speed=5, param=255, attack='summon', period=120, summon='BAT'),
    dict(hp=18, move='fly', speed=8, param=255, attack='spread3', period=50, shot=2)]),
```

* The first phase's `hp` must equal the boss's `hp`. The screen flashes when a new phase starts.
* `weak_to=['WAVE']` makes it immune to every other weapon (hits just clink). Leave it out and everything hurts it.
* To make it **drop** an item, add `drop='QUEEN'` to that item in `ITEMS`. The item stays invisible until the boss falls.
* An elevator pad in the same screen as a boss stays dormant until that boss is beaten.
* Art: write a function returning a 32 × 32 image in `art_sprites.py` (see `crab()`, `queen()`) and add it to the
  `for name, fn in (...)` list beside the others, keyed by the `art=` name. Each boss can have two frames.

Bosses are listed last in `ENEMIES` (up to 8). A boss's art streams into VRAM over a few frames when it wakes,
and its music starts.

### Change what an item does, or item text
Each item's `effect` is `('weapon', id)`, `('ability', name)`, `('tank', +max energy)` or `('win',)`.
`name` and `text` are shown on the item screen. Use upper case, digits and punctuation only; lines are at most 30 characters.
`TOTAL_ITEMS` and the percentage at the end are computed from the map.

### Tune the feel and the abilities
`src/config.h`, in plain units: pixels, frames, and 1/16 px per frame for speeds.
`JUMP_V` / `JUMP_V_HI` (normal / Hi-Jump Coil), `DASH_V` / `DASH_T` / `DASH_TAP_WINDOW`, `GLIDE_FALL` / `GLIDE_VX`, `WAVE_AMP`,
`MISSILE_START`... If you change jump height or the glide, re-run `make`: the world check models jumps of 2 cells
(3 with the Coil), an air jump with the Boots and a 2-cell sideways drift per cell fallen when gliding.

### Add a new ability
Abilities change how the player moves, so they need code:
1. Add its name to `ABILITIES` in `content.py` (up to 8). It becomes the bit `AB_<NAME>`.
2. Give it an item: `effect=('ability', 'name')`.
3. In `src/player.c`, test `HAS(AB_NAME)` where it matters (see the dash, glide and Heat Suit code).
4. Teach `tools/validate.py`: add a stage to `STAGES` and model what it lets you reach in the movement code,
   or the world check will report the areas it opens as unreachable.

### Add a new kind of move, attack or shot pattern
* **Move:** write `static void mv_<name>(void)` in `src/enemies.c`. It works on the enemy copy `E`, its phase `P`
  and the player offset `dx`/`dy`, and can use `steps()`, `fall()`, `wall_ahead()`, `ledge_ahead()`, `solid_at()`.
  Add a `case` to `think()`, and the name to `MOVES` in `content.py` in the same position as the `MV_` enum.
* **Attack:** add a `case AT_<NAME>` to `attack()` (it calls `enemy_shot()`, `aim()`, `summon()`), and the name to `ATTACKS`.
* **Shot pattern:** add a case to `fire_weapon()` and `move_shot()` in `src/weapons.c`, and the name to `PATTERNS`.

### Edit the level
`tools/world.py` holds 8 × 10 screens of 16 × 12 cells: rows 0–4 are the upper world, rows 5–9 the lower world.
The legend is at the top of the file. `ZONES` picks each screen's look:
`C` cave, `T` tech, `R` crystal, `M` magma, `J` jungle, `I` ice, `A` temple, `V` void.
The autotiler adds grass tops, icicles, vines, consoles and so on by itself, so just draw `#` and `.`.

* Screens are stitched into one continuous map per world. A wall that's solid on one side and open on the other is simply a wall.
* `-` platforms you can jump up through, `H` ladders, `^` spikes, `~` lava, `=` deep lava (deadly without the Heat Suit),
  `S` save terminals.
* Blocks: `B` / `R` / `G` break to the weapons whose `breaks` include them, `Y` to a dash, `D` opens with the Core Key.
* **Elevators:** a digit marks a pad. Each digit must appear exactly once in each world; the two pads are linked.
* When you `make`, the check prints, stage by stage, what each ability or boss opens up. It fails the build if:
  * an item becomes reachable too early,
  * a spot can't be escaped, or
  * an item, save terminal or boss can't be reached.

  `--force` builds anyway.
* Gotcha: jumps are about 40 px (2.5 cells), 60 px with the Coil, about 80 px with the Jet Boots.
  A player standing directly under a ledge can't jump onto it; leave a gap beside it.

### Restyle a zone or redraw a sprite
* **Zone tiles:** `tools/art_tiles.py` has one set of functions per zone (`cave_top`, `jungle_bg`, `ice_floor`...).
  They draw 16 × 16 images with palette indices 0–15.
* **Sprites:** `tools/art_sprites.py` uses pixel grids with one hex digit per pixel (`.` is transparent).
  Left-facing player frames are mirrored automatically.
* **Colours:** `tools/palette.py`. BG colours 14 and 15 swap every 16 frames to make the lava shimmer.
* Run `make preview` to look at both worlds, and `make fast` to rebuild quickly.

### Sound: how it runs
The music and sound effects run from the **frame interrupt** (`sound_isr()` in `src/sound.c`), not from the game loop.
They keep exact tempo when the game slows down and keep playing through redraws and full-screen pages.
Only the interrupt writes to the sound chip. Game code posts requests, each a single-byte write:
`sfx(id)`, `music_on`, `music_boss` (which track plays) and `music_restart = 1` (start the track from the top).
Keep it that way. Writing to the PSG from game code could be interrupted halfway through a two-byte tone write.

### Compose music
`tools/music.py`: each track is a bass line (one note per two steps) and a lead line (one note per step, `-` for a rest), 64 steps in a loop.
Write notes as names like `A4` or `C#5`. The playback speed is `MUSIC_EXPLORE_SPEED` / `MUSIC_BOSS_SPEED` in `config.h`.

---

## Limits to keep in mind

| Resource | Limit | Where it's reported |
|---|---|---|
| BG tiles (8 × 8) | 95 shared + per world: 95 + what's left of the shared pool (now 15 and 20 free) | `gen.py` prints it; the build fails with "out of BG tile slots" |
| Sprite tiles | 192: 90 shared, a 56-tile enemy window per world, 32 for the boss | `gen.py` prints it; asserted |
| Metatiles | 256 (now 114) | `gen.py` prints the count |
| Weapons / abilities / bosses | 8 each | `content.py` check |
| Boss phases | 3 | `content.py` check |
| World size | 8 screens wide (128 cells) | `prop_at()` in `world.c` has a compile-time check on the width |
| Active enemies / enemy shots / player shots | `MAX_EN` 8 / `MAX_ES` 10 / `MAX_PB` 6 | `config.h` |
| Sprites on one scanline | 8 (hardware) | crowded rows flicker or drop sprites |
| Fixed ROM (code + tables) | 32 KB, about 87% used | `ihx2sms` prints "bytes used in banks 0,1" |
| Banks 2–5 (graphics, map, worlds) | 16 KB each | the linker fails if one overflows |
| Frame time | about 60k CPU cycles | `make test` still passes if you're slower, but the game slows down |

Six or more enemies awake at once is where frames start to run long: spread big groups out.

## Engine map (`src/`)

| File | Contents |
|---|---|
| `main.c` | Start-up, the state machine, the order of work in each frame, VBlank writes |
| `world.c` | Map lookups (`prop_at`, `mt_at`), camera, nametable streaming, broken blocks, fog of war, graphics loading, elevators |
| `player.c` | Movement and collision, ladders, wall jumps, dash, glide, hazards, pickups, saves, elevator pads |
| `weapons.c` | Firing, shot movement per pattern, shots hitting blocks and enemies |
| `enemies.c` | Spawning; the move / attack / phase engine; damage and immunity; enemy shots; energy orbs |
| `render.c` | The sprite list: HUD, player, actors |
| `screens.c` | Title, item, pause-map and ending pages (and swapping the font in and out) |
| `sound.c` | Music and sound effects on the PSG |
| `game.h` | Shared types, state and functions; a module index |
| `config.h` | Every gameplay number |
