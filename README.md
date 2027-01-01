# THE LAST TESTAMENT

A 2D side-view Souls-like in modern smooth vector art — no pixel art.
You are the **Ashen One**, climbing through crypt, flood, cathedral and
castle to take back the **Last Testament** from **Omid Dana** and free
**Prince Reza**. The combat is real-time Souls combat: stamina, dodge-roll
i-frames, guard & guard-break, poise and stagger, Estus flasks, bonfires,
and souls dropped where you died.

```
I  THE ASHEN CRYPT ........ Marigold's counsel, Dio's stones, Moses' ward
II THE FLOODED HALLS ....... Ali Daei's wares, (optional) the Drowned Buddha
III CATHEDRAL OF THE FUGUE .. J.S. Bach, Seal of the Fugue
IV CASTLE OF OMID DANA ..... Navabi's warnings, then Omid himself
V  THE PRINCE'S CELL ....... rescue Reza, restore the Testament
```

## How to play

| Input | Action |
|---|---|
| `A` / `D` or `←` / `→` | move |
| `W` / `SPACE` | jump |
| `J` or left-click | light strike |
| `K` or right-click | heavy strike |
| hold `L` / `Ctrl` | guard (frontal blows only; empty stamina = guard break) |
| `SHIFT` | dodge roll (i-frames; double-tap a direction to roll that way) |
| `R` | drink Estus (interruptible!) |
| `E` | talk / rest / open / traverse fog |
| `1` `2` `3` | at bonfires: raise Vitality / Strength / Endurance |
| `ESC` | pause · `M` mute · `ENTER` confirm |

On death you drop your souls where you fell — a green flame marks the
bloodstain. Reclaim them, or lose them to the dark forever. Bonfires heal,
respawn the world, level you up, and save your pilgrimage (`save.json`
beside the game). **YOU DIED.**

## Bosses

- **JESUS — Seal of the Dawn** (west fog of the Crypt). Smite markers rain
  light where you stand; at half health He mends Himself. Accept **Dio's**
  help and watch stones of moral support fly.
- **THE DROWNED BUDDHA** (optional, flooded halls). Meditates and regains
  health if you keep your distance; casts fans of waves. His chest holds an
  **Estus Shard**.
- **J.S. BACH — Seal of the Fugue**. Five-note fans from his organ; below
  60% he calls cultists to the choir.
- **OMID DANA** (needs both Seals broken). At two-thirds health **Namjoo the
  Jester** bounds in with knives; at one-third, the smile fades.

## Run it

```bash
python -m pip install -r requirements.txt   # pygame-ce
python main.py
```

Windows single-file exe: run `build_exe.bat` (needs Python 3.10+ on PATH).

## Tests & screenshots

```bash
python -m unittest tests.smoke_test        # 21 headless tests (combat, flow, art)
python tools/shoot.py                      # renders a tour to /tmp/shots/
```

## Layout

- `main.py` — game engine: combat, AI, camera, HUD, dialogue, saves
- `art2d.py` — vector renderer: articulated characters, poses, weapons,
  parallax backdrops (crypt / flood / cathedral / castle), props
- `levels.py` — the five floors, four boss arenas, all dialogue
- `audio.py` — synthesized sound effects (no audio files)
