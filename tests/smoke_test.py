"""Headless smoke tests for The Last Testament (first-person build).

Run:  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m pytest tests/ -q
"""
import math
import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pygame
pygame.init()
pygame.display.set_mode((320, 180))

import main as M


def run(g, secs, held=(), pressed=()):
    """Step the game `secs` seconds; pressed intents fire on frame 0 only."""
    steps = max(1, int(secs * 30))
    for i in range(steps):
        g.step(1 / 30, set(held), set(pressed) if i == 0 else set())


class TestGame(unittest.TestCase):
    def setUp(self):
        if os.path.exists(M.SAVE_PATH):
            os.remove(M.SAVE_PATH)
        self.g = M.Game(sfx=None)
        self.g.new_game()

    def tearDown(self):
        if os.path.exists(M.SAVE_PATH):
            os.remove(M.SAVE_PATH)

    def test_new_game_state(self):
        g = self.g
        self.assertEqual(g.mode, "play")
        self.assertEqual(g.area, "crypt")
        gx, gy = g.player_cell()
        self.assertEqual((gx, gy), (3, 2))
        self.assertGreater(len(g.enemies), 0)  # skeletons spawned
        self.assertTrue(any(n[0] == "marigold" for n in g.npcs))

    def test_move_and_turn(self):
        g = self.g
        x0 = g.px
        run(g, 0.6, held={"fwd"})
        self.assertGreater(g.px, x0)  # walked east
        a0 = g.ang
        run(g, 0.3, held={"turnl"})
        self.assertLess(g.ang, a0)
        # wall collision: run north into wall for a while, y must stay > 1.2
        g.ang = -math.pi / 2
        run(g, 1.5, held={"fwd"})
        self.assertGreater(g.py, 1.2)

    def test_roll_iframes(self):
        g = self.g
        run(g, 0.05, pressed={"roll"})
        self.assertGreater(g.roll_t, 0)
        hp = g.hp
        self.assertFalse(g.damage_player(50))  # i-frames eat the hit
        self.assertEqual(g.hp, hp)
        run(g, 0.6)
        self.assertEqual(g.roll_t, 0)

    def test_kill_skeleton_souls(self):
        g = self.g
        sk = next(e for e in g.enemies if e.kind == "skeleton")
        g.px, g.py = sk.x - 1.3, sk.y
        g.ang = 0.0
        souls0 = g.souls
        sk.aggro = False
        for _ in range(60):
            if sk.dead:
                break
            g.stam = g.stam_max()
            if not g.atk:
                g.step(1 / 30, {"fwd"}, {"attack"})
            else:
                g.step(1 / 30, {"fwd"}, set())
            # keep glued to the skeleton
            g.px, g.py = sk.x - 1.2, sk.y
            g.ang = 0.0
        self.assertTrue(sk.dead)
        self.assertGreater(g.souls, souls0)

    def test_block_reduces(self):
        g = self.g
        g.step(1 / 30, {"block"}, set())
        hp = g.hp
        g.damage_player(40)
        self.assertGreater(g.hp, hp - 15)  # blocked to ~22%
        self.assertLess(g.hp, hp)

    def test_estus(self):
        g = self.g
        g.hp = 10
        e0 = g.estus
        run(g, 0.05, pressed={"estus"})
        run(g, 1.4)
        self.assertGreater(g.hp, 10)
        self.assertEqual(g.estus, e0 - 1)

    def test_bonfire_and_level(self):
        g = self.g
        g.souls = 2000
        g.px, g.py = 8.5, 3.5  # south of bonfire (8,2), face north
        g.ang = -math.pi / 2
        run(g, 0.05, pressed={"interact"})
        self.assertEqual(g.sub, "bonfire")
        self.assertEqual(g.hp, g.hp_max())
        run(g, 0.05, pressed={"num1"})
        self.assertEqual(g.vit, 1)
        run(g, 0.05, pressed={"interact"})
        self.assertEqual(g.sub, "explore")

    def test_moses_ward(self):
        g = self.g
        g.px, g.py = 11.5, 2.5  # west of Moses (12,2)
        g.ang = 0.0
        self.assertTrue(g.is_solid(11, 4))  # ward locked
        run(g, 0.05, pressed={"interact"})
        self.assertEqual(g.sub, "dialogue")
        for _ in range(6):
            run(g, 0.05, pressed={"confirm"})
        self.assertEqual(g.sub, "explore")
        self.assertTrue(g.flags.get("ward_open"))
        self.assertFalse(g.is_solid(11, 4))

    def test_dio_choice_accept(self):
        g = self.g
        dio = next(t for t in g.npcs if t[0] == "dio")
        g.px, g.py = dio[1] - 1.2, dio[2]
        g.ang = 0.0
        run(g, 0.05, pressed={"interact"})
        self.assertEqual(g.sub, "dialogue")
        for _ in range(3):
            run(g, 0.05, pressed={"confirm"})  # to last line (choice page)
        run(g, 0.05, pressed={"num1"})
        self.assertTrue(g.flags.get("dio_help"))
        # accept -> follow-up dialogue; advance to close
        for _ in range(3):
            run(g, 0.05, pressed={"confirm"})
        self.assertEqual(g.sub, "explore")

    def test_jesus_fog_and_boss_kill(self):
        g = self.g
        g.flags["dio_help"] = True
        g.px, g.py = 3.5, 10.5  # north of fog (3,11)
        g.ang = math.pi / 2     # face south
        run(g, 0.05, pressed={"interact"})
        run(g, 1.6)             # fade out/in
        self.assertTrue(g.in_arena)
        self.assertEqual(g.area, "jesus")
        boss = g.boss_ref
        self.assertIsNotNone(boss)
        boss.intro_t = 0
        boss.hp = 5
        g.px, g.py = boss.x, boss.y + 1.3
        g.ang = -math.pi / 2
        g.stam = g.stam_max()
        run(g, 0.05, pressed={"attack"})
        run(g, 0.8)
        self.assertTrue(g.boss_dead.get("jesus"))
        self.assertIn("GREAT ENEMY FELLED", g.banner[0] if g.banner else "")
        # exit: step off P, back on P
        p = g._find_tile("P")
        g.px, g.py = p[0] + 0.5, p[1] - 0.5
        run(g, 0.4)
        g.px, g.py = p[0] + 0.5, p[1] + 0.5
        run(g, 1.6)
        self.assertFalse(g.in_arena)
        self.assertEqual(g.area, "crypt")

    def test_stairs_transition(self):
        g = self.g
        g.px, g.py = 12.5, 9.5  # crypt '>' tile
        run(g, 1.8)
        self.assertEqual(g.area, "flood")
        gx, gy = g.player_cell()
        self.assertEqual(g.tile(gx, gy), "<")
        # standing on '<' must NOT bounce straight back
        run(g, 1.0)
        self.assertEqual(g.area, "flood")

    def test_castle_seal_gate(self):
        g = self.g
        g._load_area("castle")
        self.assertFalse(g.seals_broken())
        g.px, g.py = 7.5, 7.5  # north of fog (7,8)
        g.ang = math.pi / 2
        run(g, 0.05, pressed={"interact"})
        run(g, 1.2)
        self.assertFalse(g.in_arena)  # still sealed
        g.boss_dead["jesus"] = g.boss_dead["bach"] = True
        run(g, 0.05, pressed={"interact"})
        run(g, 1.6)
        self.assertTrue(g.in_arena)
        self.assertEqual(g.area, "omid")

    def test_death_and_bloodstain(self):
        g = self.g
        g.souls = 777
        g.damage_player(9999)
        self.assertEqual(g.mode, "dead")
        self.assertIsNotNone(g.bloodstain)
        self.assertEqual(g.bloodstain["souls"], 777)
        self.assertEqual(g.souls, 0)
        run(g, 3.2, pressed={"confirm"})
        run(g, 0.5)
        self.assertEqual(g.mode, "play")
        bs = g.bloodstain
        g.px, g.py = bs["x"], bs["y"]
        run(g, 0.3)
        self.assertEqual(g.souls, 777)
        self.assertIsNone(g.bloodstain)

    def test_save_load_roundtrip(self):
        g = self.g
        g.souls = 4321
        g.vit = 2
        g.flags["ward_open"] = True
        g.save()
        g2 = M.Game(sfx=None)
        self.assertTrue(g2.load())
        self.assertEqual(g2.souls, 4321)
        self.assertEqual(g2.vit, 2)
        self.assertTrue(g2.flags.get("ward_open"))
        self.assertEqual(g2.hp_max(), 110 + 48)

    def test_chest_shard(self):
        g = self.g
        g._load_area("buddha")
        look = (g.area, 4, 1)
        g.estus_max = 3
        g.px, g.py = 4.5, 2.5
        g.ang = -math.pi / 2
        run(g, 0.05, pressed={"interact"})
        self.assertIn(look, g.chests_opened)
        self.assertEqual(g.estus_max, 4)

    def test_projectile_hits_player(self):
        g = self.g
        g._load_area("crypt")
        cult = next((e for e in g.enemies if e.kind == "cultist"), None)
        if cult is None:
            g._spawn_proj(g.px + 2, g.py, g.px, g.py, 10, "orb")
        else:
            g._spawn_proj(cult.x, cult.y, g.px, g.py, 10, "orb")
        hp = g.hp
        run(g, 1.2)
        self.assertLess(g.hp, hp)

    def test_render_states(self):
        g = self.g
        surf = pygame.Surface((960, 540))
        g.render(surf)  # explore
        # dialogue
        g.px, g.py = 11.5, 2.5
        g.ang = 0.0
        run(g, 0.05, pressed={"interact"})
        g.render(surf)
        for _ in range(4):
            run(g, 0.05, pressed={"confirm"})
        # bonfire menu
        g.px, g.py = 8.5, 3.5
        g.ang = -math.pi / 2
        run(g, 0.05, pressed={"interact"})
        g.render(surf)
        run(g, 0.05, pressed={"cancel"})
        # arena
        g._load_area("jesus")
        g._place_at_start()
        g.render(surf)
        # title
        g.mode = "title"
        g.render(surf)
        self.assertTrue(True)  # just no exceptions


if __name__ == "__main__":
    unittest.main(verbosity=2)
