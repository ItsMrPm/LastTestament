"""Screenshot tour for the 2D build: staged scenes rendered headlessly.

Run: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tools/shoot.py
Output: /tmp/shots/*.png
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

import main as M

OUT = "/tmp/shots"
os.makedirs(OUT, exist_ok=True)
pygame.init()
pygame.display.set_mode((1280, 720))
surf = pygame.Surface((1280, 720))
g = M.Game()
n = [0]


def shot(name):
    g.render(surf)
    p = os.path.join(OUT, f"{n[0]:02d}_{name}.png")
    pygame.image.save(surf, p)
    n[0] += 1
    print("shot:", name)


def steps(k, held=(), pressed=()):
    for i in range(k):
        pr = set(pressed) if i == 0 else set()
        g.step(1 / 60, set(held), pr)


# 1 title
shot("title")
steps(1, pressed={"confirm"})
# 2 crypt spawn: marigold + dio nearby
g.px = 420
g.cam_x = max(0, g.px - 640)
steps(30)
shot("crypt_spawn")
# 3 walk right with enemy in view
g.px = 1080
steps(20, held={"right"})
shot("crypt_walk")
# 4 combat: put a skeleton in front and attack mid-swing
g.px = 1120
sk = g.enemies[0]
sk.x = g.px + 90
sk.aggro = True
steps(1, pressed={"attack"})
steps(14)
shot("attack_swing")
steps(40)
# 5 heavy attack + roll pose
steps(1, pressed={"heavy"})
steps(16)
shot("heavy_swing")
steps(30)
steps(1, pressed={"roll"})
steps(10)
shot("roll")
steps(40)
# 6 block pose
steps(1, held={"block"})
steps(20)
shot("block")
# 7 dialogue with Marigold
g.px = 385
g.sub = "explore"
steps(1, pressed={"interact"})
steps(8)
shot("dialogue")
# 8 bonfire menu
if g.dialog:
    g.dialog = None
    g.sub = "explore"
g.px = 720
steps(1, pressed={"interact"})
steps(8)
shot("bonfire_menu")
g.sub = "explore"
# 9 flood level
g.travel("flood", "from_left")
steps(40)
g.fade = 0
g.fade_dir = 0
g.pending = None
steps(20)
g.px = 1500
steps(6)
shot("flood")
# 10 cathedral
g.travel("cathedral", "from_left")
steps(50)
g.fade = 0; g.fade_dir = 0; g.pending = None
g.px = 1500
steps(6)
shot("cathedral")
# 11 castle
g.travel("castle", "from_left")
steps(50)
g.fade = 0; g.fade_dir = 0; g.pending = None
g.px = 700
steps(6)
shot("castle")
# 12 boss arenas
for arena in ("jesus", "buddha", "bach", "omid"):
    g.facing = 1
    g.load_level(arena)
    g.mode = "play"
    g.sub = "explore"
    g.cam_x = max(0, g.px - 640)
    steps(60)
    shot(f"arena_{arena}")
# 13 jesus mid-fight (cast + smite marks)
g.load_level("jesus")
g.cam_x = max(0, g.px - 640)
j = g.boss_ref
j.state = "cast"; j.t = 0.3
g.smite_marks.append(dict(x=g.px + 200, y=606, t=0.5, struck=False))
steps(10)
shot("jesus_fight")
# 14 dead screen
g.mode = "dead"
g.dead_t = 1.0
shot("you_died")
# 15 win screen
g.mode = "win"
shot("win")

print("done ->", OUT)
