"""Scripted screenshot tour of The Last Testament (headless).

Run: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tools/shoot.py
Writes /tmp/shots/*.png (1920x1080)."""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pygame
pygame.init()
pygame.display.set_mode((320, 180))

import main as M

OUT = "/tmp/shots"
os.makedirs(OUT, exist_ok=True)


def run(g, secs, held=(), pressed=()):
    steps = max(1, int(secs * 30))
    for i in range(steps):
        g.step(1 / 30, set(held), set(pressed) if i == 0 else set())


def shot(g, name):
    surf = pygame.Surface((960, 540))
    g.render(surf)
    pygame.image.save(pygame.transform.scale(surf, (1920, 1080)), os.path.join(OUT, name))
    print("shot", name)


def main():
    if os.path.exists(M.SAVE_PATH):
        os.remove(M.SAVE_PATH)
    g = M.Game(sfx=None)

    # 1) title
    g.mode = "title"
    run(g, 0.4)
    shot(g, "01_title.png")

    # 2) crypt corridor vs skeleton (windup)
    g.new_game()
    sk = next(e for e in g.enemies if e.kind == "skeleton")
    g.px, g.py = sk.x - 1.15, sk.y
    g.ang = 0.0
    sk.aggro = True
    sk.state = "windup"
    sk.t = 0.12
    run(g, 0.25)
    shot(g, "02_crypt_skeleton.png")

    # 3) mid light-attack swing
    run(g, 0.05, pressed={"attack"})
    run(g, 0.16)
    shot(g, "03_attack_swing.png")

    # 4) Marigold dialogue
    g.new_game()
    g.px, g.py = 2.4, 1.5
    g.ang = math.pi  # face west toward Marigold (1,1)
    run(g, 0.05, pressed={"interact"})
    run(g, 0.2)
    shot(g, "04_marigold_dialogue.png")

    # 5) bonfire rest menu
    for _ in range(6):
        run(g, 0.06, pressed={"confirm"})
    g.souls = 1200
    g.px, g.py = 8.5, 3.5
    g.ang = -math.pi / 2
    run(g, 0.05, pressed={"interact"})
    run(g, 0.2)
    shot(g, "05_bonfire_menu.png")
    run(g, 0.05, pressed={"cancel"})

    # 6) Jesus arena (Dio help on)
    g.flags["dio_help"] = True
    g.enter_arena("jesus", "crypt", 3, 11)
    run(g, 1.8)
    boss = g.boss_ref
    boss.intro_t = 0
    boss.aggro = True
    boss.state = "windup"
    boss.t = 0.15
    g.px, g.py = boss.x - 0.4, boss.y + 2.6
    g.ang = -math.pi / 2
    run(g, 0.3)
    shot(g, "06_jesus_arena.png")

    # 7) flooded halls + Ali Daei
    g._load_area("flood")
    g.in_arena = False
    g.px, g.py = 3.5, 8.5
    g.ang = -math.pi / 2
    run(g, 0.3)
    shot(g, "07_flood_ali.png")

    # 8) Bach arena with cultist choir
    g._load_area("bach")
    g._place_at_start()
    g.ang = -math.pi / 2
    boss = g.boss_ref
    boss.intro_t = 0
    boss.aggro = True
    boss.state = "cast"
    boss.t = 0.2
    for e in g.enemies:
        if e.kind == "cultist":
            e.aggro = True
            e.state = "cast"
    run(g, 0.3)
    shot(g, "08_bach_arena.png")

    # 9) Omid enraged, Namjoo beside him, block pose
    g._load_area("omid")
    g._place_at_start()
    g.ang = -math.pi / 2
    boss = g.boss_ref
    boss.intro_t = 0
    boss.aggro = True
    boss.enraged = True
    boss.state = "strike"
    boss.t = 0.1
    g.px, g.py = boss.x + 0.6, boss.y + 2.4
    g.ang = -math.pi / 2
    g.summon_namjoo(boss)
    run(g, 0.05, held={"block"})
    shot(g, "09_omid_phase2.png")

    # 10) Reza cell
    g._load_area("cell")
    g.px, g.py = 3.5, 4.5
    g.ang = -math.pi / 2
    run(g, 0.3)
    shot(g, "10_reza_cell.png")

    print("done ->", OUT)


if __name__ == "__main__":
    main()
