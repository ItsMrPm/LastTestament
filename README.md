# The Last Testament 2D — a modern pixel-art Souls-like for Windows

A side-view 2D action RPG in the spirit of *Salt & Sanctuary* and *Dark Souls*,
drawn in chunky hand-authored pixel art. You are the Ashen One. **Omid Dana**
stole the Last Testament and caged **Prince Reza** in his castle. Break the two
Seals — **Jesus** at the Church of Dawn (west) and **Bach** at the Cathedral of
the Fugue (north-east) — lift the castle seal, best **Omid Dana** and his jester
**Namjoo**, and free the Prince.

```text
Ember Village ──► Moses (mist-door east) ──► Cathedral of the Fugue 【BACH】
      │  ▲
      │  └──── castle stairway (slabs) ──► ? ? ? (sealed until both Seals break)
      └──────────► Church of Dawn 【JESUS】 (+ Dio's moral support)
```

## Run it (Windows)

Requirements: **Python 3.10+** and a keyboard + mouse.

```bat
pip install -r requirements.txt
python main.py
```

## Build a single-file .exe

Easiest: double-click **`build_exe.bat`** (installs PyInstaller + pygame-ce,
then builds). Or manually:

```bat
pip install pygame-ce pyinstaller
pyinstaller --onefile --windowed --name TheLastTestament2D main.py
```

Output: `dist\TheLastTestament2D.exe` — double-click and play. Your save file
(`save.json`) is created next to the game.

## Controls

| Action | Key |
|---|---|
| Move | `A` / `D` or `←` / `→` |
| Jump | `Space` |
| Light attack (combo) | `J` or Left Mouse |
| Heavy attack | `K` or Right Mouse |
| Roll (i-frames) | `Shift` tap (also cancels attack recovery) |
| Sprint | Hold `Shift` while moving |
| Block (hold; guard-breaks if stamina empties) | `L` or Middle Mouse |
| Drink Estus | `R` |
| Lock-on | `Tab` or `Q` |
| Interact / talk / rest / traverse fog | `E` |
| Help | `H` |
| Pause | `Esc` |
| Mute | `M` |

## Systems

- **Souls-like combat** — stamina light/heavy combos with forward steps,
  dodge rolls with i-frames and attack-recovery cancels, directional blocking
  with guard-break, Estus flask refills at bonfires, hitstop + screen shake.
- **Poise & bosses** — break an enemy's poise to stagger it (+30% damage taken).
  - *Jesus* — staff swings, telegraphed miracle smites (lightning columns),
    self-heals mid-fight, sermon combo in phase 2. Recruit **Dio** first and he
    pelts the boss with stones from the cheap seats.
  - *Bach* — sword slashes and organ-wave projectiles; below 50% HP the fugue
    quickens (faster combos, double projectiles).
  - *Omid Dana* — huge cleaves and arena dashes; summons **Namjoo the Jester**
    at 66% HP and enrages at 33%.
- **The death loop** — dying drops your souls where you fell (glowing orb);
  reclaim them or lose them. Bonfires save the game, heal, refill Estus,
  respawn the world — and are where you spend souls to level **VIT / STR / END**.
- **Quest chain** — Elder Marigold's briefing → Moses parts the mist-door →
  two Seals → the castle seal lifts → Omid → Prince Reza. Ali Daei sells a
  haunted Estus Shard; Navabi waits at the castle approach.
- **Presentation** — procedural pixel-art sprites (knights, hollows, bosses,
  NPCs), parallax dusk backdrop with moon and dead trees, fog gates, animated
  bonfire flames with embers, and fully synthesized sound effects (no assets).

## Architecture

```text
main.py        game loop, camera, fog gates, bonfires, dialogue, quests, save/load, rendering
entities.py    physics AABB movement, Player (roll/combo/block/Estus), Enemy/Boss AI, NPCs, projectiles
sprites.py     pixel-map sprite factory (characters, bosses, weapons, outlines)
world.py       level geometry: segments, fog gates, bonfires, NPC/enemy spawns
hud.py         Souls-style UI: HP/stamina/Estus, boss bar, dialogue, bonfire menu, title/pause/help
audio.py       synthesized WAV SFX (swing, hit, chimes, roar, smite…)
tests/smoke_test.py   headless end-to-end tests (dialogue, combat, bosses, death loop, save/load)
tools/shoot.py        renders scenes to PNGs for visual checks
build_exe.bat         one-click Windows .exe build (PyInstaller)
```

Everything is generated in code — the repo ships zero binary assets.

## Tests

```bash
python -m pip install pygame-ce
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tests/smoke_test.py   # Linux/macOS
set SDL_VIDEODRIVER=dummy & set SDL_AUDIODRIVER=dummy & python tests\smoke_test.py   # Windows cmd
```

## Known limitations (v1)

- Keyboard + mouse only (no gamepad yet).
- Solid blocks are simple AABBs; ledges of ~30px need a jump.
- Save lives in `save.json` next to the game (created automatically).

© 2027 — fan-made parody RPG. All characters are fictional portrayals.
