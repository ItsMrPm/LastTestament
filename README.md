# THE LAST TESTAMENT

A first-person pixel-art Souls-like corridor crawler, rendered in one-point
perspective — you look down your own blade (grey steel, green gauntlet) into
torch-lit halls, exactly like that fake-game screenshot that inspired it.
But the combat is real-time Souls combat: stamina, dodge-roll i-frames,
guard breaks, poise, Estus flasks, bonfires, and souls dropped on death.

## The story

The **Ashen One** wakes beneath a castle that has forgotten its bells.
**Omid Dana** — thief, usurper, smiling menace — has stolen the **Last
Testament**, the book that binds heaven's covenant, and caged **Prince Reza**
beyond the throne fog.

Two Seals bar the throne:

- **JESUS, Seal of the Dawn** — west of the Ashen Crypt, past the fog gate
  where young Dio waits, eager to throw rocks of moral support.
- **J.S. BACH, Seal of the Fugue** — in the Cathedral of the Fugue above the
  flooded halls, where the organ never quite stops playing.

Break both Seals and the throne fog dissolves. Then face Omid Dana himself:
bleed him to two-thirds and **Namjoo the Jester** crawls out swinging knives;
at one-third his smile fades, and the thief fights truly.

Along the way: Moses parts a ward (and a sea, once), Ali Daei sells an Estus
Shard of strictly legal provenance, Navabi waits on the castle approach with
warnings, and the Drowned Buddha meditates over a treasure of his own.

## How to play

```
python main.py          (needs pygame-ce:  pip install pygame-ce)
```

| Input | Action |
|---|---|
| `W A S D` / arrows | move forward/back, turn |
| Mouse LMB or `J` | light attack |
| Mouse RMB or `K` | heavy attack |
| Hold `SHIFT` | guard (drains stamina; empty = guard break) |
| `SPACE` | dodge roll (i-frames; direction follows held keys) |
| `R` | drink Estus (interrupted if hit) |
| `E` | talk / rest / open / traverse fog |
| `1 2 3` at bonfires | raise Vitality / Strength / Endurance with souls |
| `ESC` | pause (in bonfire: rise) · `M` mute |

Systems, faithfully Souls: stamina-gated attacks, poise & stagger (break an
enemy's stance for ×1.5 damage), soft lock-on, guard-break stagger, Estus
refilled only at bonfires, multi-phase bosses behind fog gates, souls dropped
where you died (walk back to reclaim them — die twice and they're ash),
bonfires that save/heal/respawn the world, and the twin banners:
**YOU DIED** / **GREAT ENEMY FELLED**.

## The descent (5 floors)

1. **The Ashen Crypt** — Marigold's counsel, the first bonfire, Dio & Moses.
2. **The Flooded Halls** — drowned things, Ali Daei's shop, the Drowned Buddha.
3. **Cathedral of the Fugue** — Bach's organ-loft, knights and a choir of cultists.
4. **Castle of Omid Dana** — Navabi's warning, royal guards, the throne fog.
5. **The Prince's Cell** — lamplight, and the end of the pilgrimage.

## Project structure

| File | What it is |
|---|---|
| `main.py` | game loop, combat, AI, HUD, save system |
| `floors.py` | maps for all 5 floors + 4 boss arenas, dialogue scripts |
| `scene.py` | one-point-perspective corridor/arena painter (4 themes) |
| `art.py` | procedural pixel sprites: enemies, bosses, NPCs, view-model |
| `audio.py` | synthesized SFX (no audio files needed) |
| `tests/smoke_test.py` | headless logic tests (movement, combat, bosses, save) |
| `tools/shoot.py` | scripted screenshot tour (headless) → `/tmp/shots` |

Run the tests:

```
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m unittest tests.smoke_test -v
```

## Build a Windows exe

```
build_exe.bat        (requires Python 3.10+ on PATH)
```

Produces `dist\TheLastTestament.exe` via PyInstaller. Your save file
(`save.json`) is created next to the game on first bonfire rest.

---

*Death is only a delay. Your souls lie where you fell.*
