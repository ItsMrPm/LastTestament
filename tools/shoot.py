"""Render representative scenes to PNGs for visual inspection.

Run: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tools/shoot.py
Writes /tmp/shot_title.png, /tmp/shot_village.png, /tmp/shot_boss.png,
/tmp/shot_castle.png (2x nearest-neighbor).
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

from main import Game


def save(buf, path):
    big = pygame.transform.scale(buf, (1920, 1080))
    pygame.image.save(big, path)
    print("saved", path)


def main():
    g = Game()
    buf = pygame.Surface((960, 540))
    # title
    g.mode = "title"
    g.title_t = 40.0
    for _ in range(30):
        g.step(1 / 60, {})
    g.render(buf, (0, 0))
    save(buf, "/tmp/shot_title.png")
    # village gameplay
    g.start_new_game()
    g.player.pos = pygame.Vector2(150, 420)
    for _ in range(40):
        g.step(1 / 60, {"right": _ < 10})
    g.render(buf, (0, 0))
    save(buf, "/tmp/shot_village.png")
    # church boss fight
    g.player.pos = pygame.Vector2(-950, 480)
    for _ in range(10):
        g.step(1 / 60, {})
    g.try_interact()
    for _ in range(50):
        g.step(1 / 60, {"right": _ < 20, "attack_light": _ in (30, 31)})
    g.render(buf, (0, 0))
    save(buf, "/tmp/shot_boss.png")
    # castle approach + Omid arena
    g.start_new_game()
    g.flags["jesus_dead"] = True
    g.flags["bach_dead"] = True
    g.player.pos = pygame.Vector2(-1960, 240)
    for _ in range(70):
        g.step(1 / 60, {})
    g.render(buf, (0, 0))
    save(buf, "/tmp/shot_castle_gate.png")
    g.player.pos = pygame.Vector2(-2090, 240)
    for _ in range(70):
        g.step(1 / 60, {})
    g.try_interact()
    for _ in range(30):
        g.step(1 / 60, {"right": _ < 12})
    g.render(buf, (0, 0))
    save(buf, "/tmp/shot_castle.png")


if __name__ == "__main__":
    main()
