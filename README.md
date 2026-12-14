# Hollow Core: a scrolling metroidvania for the Sega Master System

A 96 KB bank-switched `.sms` ROM written in C with devkitSMS/SMSlib and SDCC.
You explore a mine that scrolls in all eight directions: an upper world and a deeper lower world joined by
elevators, eight zones in all. Along the way you find five weapons and seven abilities, beat five bosses
and reclaim the planet's Core.

## Playing

Load `hollowcore.sms` in an SMS emulator (Emulicious, Mesen, Genesis Plus GX, MEKA, RetroArch)
or on a flash cart.

| Input | Action |
|---|---|
| D-pad | Move |
| UP / DOWN | Climb ladders (DOWN on a ladder top climbs down) |
| Button **2** | Jump (hold it longer to jump higher) |
| Button **1** | Fire the current weapon |
| UP + **1** | Fire straight up |
| DOWN + **1** | Switch to the next weapon you own (the HUD shows the current one) |
| DOWN + **2** on a thin platform | Drop through it |
| Tap LEFT or RIGHT twice | Dash (once you have the Dash Boots) |
| Hold **2** while falling | Glide (once you have the Glider Cape) |
| UP or DOWN on an elevator pad | Ride to the other world |
| **PAUSE** | Map of the world you're in, your gear and play time |

In RetroArch / Genesis Plus GX, the SMS buttons 1 and 2 usually sit on two of the face buttons.
If jump and fire feel swapped, remap them in the core's input settings.

* **Save terminals** (green screens) refill your energy and set your respawn point.
* **Energy orbs** sometimes drop from defeated enemies and restore 3 energy.
* The number at the top left is your energy. During a boss fight, the boss's energy appears at the top right.
* **Deep lava** (the dark, bubbling kind) is fatal until you have the Heat Suit.

### The world

80 screens (128 × 120 metatiles) in two worlds:

* **The upper world:** the **Caves**, the **Tech Ruins**, the **Crystal Grotto** and the **Magma Depths**.
* **The lower world:** the **Jungle**, the **Ice Caverns**, the **Ancient Temple** and **the Void**.

Two elevator shafts join them. The second one wakes up only after you beat the boss guarding its upper pad.
The pause map shows the world you're in. It fills in as you explore and marks save terminals and elevators.

### Weapons

| Weapon | Pattern | Breaks |
|---|---|---|
| Blaster | Fast single shots | blue cracked blocks |
| Spread Gun | Three shots in a fan | blue blocks |
| Plasma Beam | Pierces enemies, double damage | blue and red armour blocks |
| Missiles | Slow, accelerating, heavy damage | blue, red and green blocks |
| Wave Beam | Snakes through walls and enemies | nothing |

### Abilities

| Ability | What it does |
|---|---|
| Jet Boots | Press 2 in mid-air for a second jump |
| Grip Claws | Hold toward a wall while falling to slide, then press 2 to wall-jump |
| Dash Boots | Double-tap a direction to dash; dashing smashes **yellow blocks** |
| Glider Cape | Hold 2 while falling to drift across wide chasms |
| Hi-Jump Coil | Every jump goes about 50% higher |
| Heat Suit | Lava, even deep lava, can't hurt you |
| Core Key | Opens the Core doors |

There are also 17 **Energy Tanks** (+2 maximum energy each); 29 items in all.

### Bosses

| Boss | Where | Leaves behind |
|---|---|---|
| Crab Guardian | Tech Ruins | Plasma Beam |
| Hive Queen | Ice Caverns | Missiles |
| Stone Golem | Ancient Temple | Heat Suit |
| The Warden (eye) | Magma Depths | Wave Beam, and the second elevator wakes up |
| The Core Heart | The Void | the Core. Only the **Wave Beam** can hurt it |

Every boss changes its attack pattern as its energy drops.

### Hints (spoilers)

* **Route:** Blaster → Jet Boots → Grip Claws → Crab Guardian → down the first elevator → Spread Gun and Dash Boots →
  Glider Cape → Hive Queen → Hi-Jump Coil → Stone Golem → Core Key (back up, past the deep lava) → the Warden →
  the second elevator → the Core Heart.
* **Blaster:** take the ladder at the far left of the starting cave down, then jump the rock to the right.
* **Getting into the Tech Ruins:** shoot the blue blocks at the east end of the caves. Shooting one block breaks the whole column.
* **Grip Claws:** they sit on a rock ledge in the Crystal Grotto. Go up through the one-tile gap at either end of the ledge.
* **Climbing with the Claws:** hold toward the wall, press 2 to kick off, and keep holding toward it so you swing back and slide again.
* **The first elevator** is in the floor of the Magma Depths, a little west of centre. Stand on the pad and press DOWN.
* **The Glider Cape** waits across the great chasm in the Ice Caverns. Its floor is deep lava, so glide, don't jump.
* **The Hi-Jump hall** in the Temple has spiked walls: no climbing out. You need the Coil to get up the middle.
* **The Core Heart:** switch to the Wave Beam (DOWN + 1) before you go in. It shrugs off everything else.

## Building

You need SDCC ≥ 4.2 and a devkitSMS install (SMSlib, crt0, `ihx2sms`) in `~/.devkitsms`,
plus Python 3 (and Pillow only for the map preview). For the tests you also need the `smstest` emulator.

```sh
make            # regenerate assets (validates the world, ~60 s), then compile hollowcore.sms
make fast       # skip the world check while iterating on art or text
make preview    # /tmp/world_upper.png + /tmp/world_lower.png: pictures of both worlds
make test       # scripted playthrough, scrolling check, music tempo check
make clean
```

**Want to change something? See [MODDING.md](MODDING.md):** weapons, enemies and bosses are data tables,
plus step-by-step recipes and limits.

## Project layout

| Path | Contents |
|---|---|
| `tools/content.py` | **Weapons, abilities, items, enemies, bosses**, title and ending text: all data |
| `tools/world.py` | **The level**: 8 × 10 screens of ASCII (two worlds of 8 × 5), plus a zone per screen |
| `src/config.h` | Every gameplay number: physics, ability tuning, timers, camera, pool sizes |
| `src/game.h` | Shared types, state and functions, plus an index of the modules |
| `src/main.c` | Start-up, game states, the per-frame order of work, VBlank |
| `src/world.c` | Map lookups, camera, nametable streaming, broken blocks, graphics loading, elevators |
| `src/player.c` | Movement, abilities, pickups, saves |
| `src/weapons.c` | Firing and moving the player's shots, data-driven from the weapon table |
| `src/enemies.c` | Spawning and the behaviour engine that runs every enemy and boss from its table row |
| `src/render.c` / `src/screens.c` / `src/sound.c` | Sprites + HUD / full-screen pages / music + effects |
| `src/gen.h`, `fixed.c`, `bank2.c`…`bank5.c`, `content.h`, `content.c` | *Generated* by `tools/gen.py`; don't edit |
| `tools/gen.py` | The asset pipeline entry point |
| `tools/art_tiles.py`, `art_sprites.py`, `palette.py` | Zone tilesets, sprites, colours |
| `tools/music.py` | Music tracks |
| `tools/metatiles.py`, `mapgen.py`, `validate.py`, `tiles.py` | Block catalogue, autotiling, world check, tile packing |
| `tools/check_scroll.py`, `check_tempo.py` | Test checkers: streamed nametable vs. the map; music timing |
| `tests/` | `make_playtest.py` and `make_scroll_tour.py` write the `smstest` scripts from the world data |

### Technical notes

* **Scrolling:** the camera moves freely in eight directions. The 32 × 28 nametable is a ring buffer: at most one tile column
  and one tile row are built in RAM each frame and copied during VBlank. The leftmost column is blanked, and sprites
  are shifted 8 px so they can enter from the left edge.
* **Two worlds, one map:** the 128 × 120 map is one array; the camera is clamped to the world you're in.
  Each world has its own background tiles and its own enemy sprites, swapped in when you ride an elevator.
  The text font borrows the same VRAM while a full-screen page is up.
* **Banking:** code and tables sit in the fixed 32 KB. Bank 2 holds the shared graphics and boss art,
  bank 3 the world map (mapped during play), banks 4 and 5 each world's scenery and enemy sprites.
* **Data-driven content:** the engine knows a small set of building blocks (8 movements, 9 attacks, 4 shot patterns,
  7 abilities, 4 item effects). `tools/content.py` combines them into weapons, enemies and multi-phase bosses,
  and `gen.py` writes the tables the C code reads.
* **Map changes:** broken blocks and collected items are a 1920-byte RAM bitset over the ROM map.
  Doors and boss drops are shown or hidden from game flags.
* **Sound:** music and effects play from the frame interrupt, so tempo is exact even when a frame runs long or the screen is being redrawn.
  Game code only posts requests (`sfx()`, `music_on`, `music_boss`, `music_restart`).
* **Speed:** `prop_at()` (the tile lookup behind all collision) is hand-written Z80. Enemies are processed in a fixed
  RAM copy so SDCC can use direct addressing, and enemies off screen think every other frame.
* **Build:** the build is deterministic: tile art uses fixed random seeds, so the same sources give the same ROM.

## Testing

```sh
make test       # or run the pieces:
python3 tests/make_playtest.py && smstest hollowcore.sms tests/playtest.txt   # exit status 0 = all checks passed
python3 tests/make_scroll_tour.py && smstest hollowcore.sms tests/scroll_tour.txt
python3 tools/check_scroll.py /tmp/sc_0.bin hollowcore.noi /tmp/sc_*.bin
```

The playtest is written from the world data, so it follows the level when you edit it. It covers:

* on the controller: walking to the ladder, climbing down, jumping the rock and taking the Blaster;
  a Jet Boots air jump; wall-jumping up the Grip Claws shaft; the pause map
* deep lava killing you and the respawn at the last save
* all 29 items, checking each weapon and ability bit as it's collected
* every weapon firing its own pattern, aiming up, and switching weapons
* dashing, dashing through a yellow block, gliding, the hi-jump and the Heat Suit
* riding an elevator down and back up, and a boss-locked elevator staying dormant
* all five bosses: each spawns, the Core Heart shrugs off the Blaster, each dies to a weapon it's weak to,
  and its drop appears and can be collected
* the ending, and that no VRAM writes happen during active display

It uses scripted shortcuts (moving the player directly in memory, with energy topped up) for everything after the opening.
The scroll tour compares 47 snapshots across both worlds tile-for-tile against the map.
`tests/music_tempo.txt` + `tools/check_tempo.py` log every sound-chip write through a laggy walk, the pause map,
an item screen and a boss fight. They check that every bass note lands exactly 8 frames apart (6 in the boss track).

**Not verified:** a full human playthrough, real hardware, and PAL timing. Busy rooms with six or more awake
enemies, and the Core Heart's last phase, can run at 75–90% speed.

## Credits

Built with [devkitSMS / SMSlib](https://github.com/sverx/devkitSMS) by sverx and the SDCC compiler.
All art, levels and music are generated by `tools/gen.py`.
