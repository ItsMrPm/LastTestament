# The Last Testament — a native Windows Souls-like (Godot 4)

A third-person 3D action RPG in the spirit of Dark Souls, built natively for
Windows with the **Godot 4.3** engine (project files only — no web, no bot).

You are the Ashen One. **Omid Dana** stole the Last Testament and caged
**Prince Reza** in his castle. Break the two Seals — **Jesus** at the Church of
Dawn (west) and **Bach** at the Cathedral of the Fugue (north-east) — raise the
portcullis, best **Omid Dana** (with his jester **Namjoo** for company), and
free the Prince.

```text
Ember Village ──► Moses (mist-door east) ──► Cathedral of the Fugue 【BACH】
      │
      └──────────► Church of Dawn 【JESUS】 (+ Dio's moral support)
                         │
                         └──► Omid's Castle 【OMID DANA + Namjoo】 ──► Prince Reza
```

## Run / export on Windows

1. Install **Godot 4.3** (standard, non-Mono build) from godotengine.org.
2. Import this folder (`project.godot`) in the Godot project manager.
3. Press **F5** (or the Play button) to run it.
4. To ship a `.exe`: `Project → Export…`, install the export templates when
   prompted, and export the included **"Windows Desktop"** preset. It writes a
   single self-contained `TheLastTestament.exe` (PCK embedded) to `../build/`
   next to the project folder — adjust the export path if you prefer.

Requires: Windows 10/11 · any DX11/Vulkan-capable GPU · keyboard + mouse.

## Controls

| Action | Key |
|---|---|
| Move | `W A S D` |
| Camera | Mouse (click the game window to capture; `Esc` releases via pause) |
| Light attack (combo) | Left mouse / `J` |
| Heavy attack | Right mouse / `K` |
| Block (hold; drains stamina, guard-breaks if empty) | Middle mouse / `L` |
| Dodge roll (i-frames) | `Space` |
| Sprint | Hold `Shift` |
| Drink Estus | `R` |
| Lock-on | `Tab` (or `F`) |
| Interact / talk / rest | `E` |
| Help | `H` |
| Pause | `Esc` |
| Mute | `M` |

## Systems

- **Souls-like combat** — stamina-gated light/heavy combos with lunges,
  dodge-roll i-frames, directional blocking with guard-break, hyper-armor on
  heavy swings, Estus flask refills at bonfires.
- **Poise & bosses** — enemies have poise; break it to stagger them for bonus
  damage. Three multi-phase bosses with distinct patterns:
  - *Jesus* — ranged miracle smites, a mid-fight self-heal, and Dio pelting
    him with stones if you recruited Dio first.
  - *Bach* — organ-burst ranged pokes; below 50% HP the fugue quickens.
  - *Omid Dana* — summons **Namjoo the Jester** at 66% HP, enrages at 33%.
- **The death loop** — dying drops your souls where you fell (glowing orb);
  reclaim them or lose them forever. Bonfires save, heal, refill Estus and
  respawn the world — and are where you spend souls to level **VIT / STR / END**.
- **Quests & NPCs** — Elder Marigold's briefing, Moses parting the mist-door,
  Dio's "assistance", Ali Daei's haunted Estus Shard, Navabi at the castle
  road, and Prince Reza waiting beyond the final fog.
- **Audio** — all sound effects are synthesized in code (no audio assets).

## Architecture

```text
project.godot            Godot 4.3 project (Forward+, MSAA + TAA)
scenes/main.tscn         root scene
scripts/
  main.gd                game glue: camera, fog gates, bonfires, quests, save/load
  player.gd              Souls-like controller (roll i-frames, combos, block, Estus)
  enemy.gd               data-driven enemy/boss AI (phases, poise, abilities)
  npc.gd                 NPC figures with name labels + idle animation
  hud.gd                 all UI built in code (title, bars, boss bar, dialogue, bonfire menu)
  world_builder.gd       procedural world: heightfield island, village, church,
                         cathedral, castle, river/bridge, bonfires, props
  sfx.gd                 synthesized WAV sound bank (8 pooled players)
export_presets.cfg       Windows Desktop export (x86_64, embedded PCK)
```

Everything is procedural: terrain, buildings, characters and sounds are
generated at runtime — the repo ships zero binary assets besides the icon.

## Validation

```bash
gdparse scripts/*.gd    # syntax (gdtoolkit)
gdlint  scripts/*.gd    # style lint (config in gdlintrc)
```

## Known limitations (v1)

- Movement is manual (no physics collisions): walls/props can be walked
  through; quest-critical barriers (Moses' ward, the castle seal, boss fog
  arenas) are enforced by gameplay clamps instead.
- No gamepad support yet; keyboard + mouse only.
- Windows export requires Godot export templates on the build machine.

© 2027 — fan-made parody RPG. All characters are fictional portrayals.
