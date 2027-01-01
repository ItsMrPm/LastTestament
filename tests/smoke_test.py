"""Headless smoke tests for The Last Testament 2D.

Run:  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tests/smoke_test.py
(uses stdlib unittest; no display or audio hardware needed)
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest

import pygame

import main as game_main
from main import Game
import world


def step_frames(game, seconds, inp_fn=None):
    dt = 1 / 60
    t = 0.0
    while t < seconds:
        inp = inp_fn(t) if inp_fn else {}
        game.step(dt, inp)
        t += dt


def teleport(game, x, y):
    game.player.pos = pygame.Vector2(x, y)
    game.player.vel = pygame.Vector2(0, 0)
    step_frames(game, 0.25)


def talk_through(game, max_pages=12):
    pages = 0
    while game.mode == "dialogue" and pages < max_pages:
        if game._dlg_choices_now():
            break
        game.advance_dialogue()
        pages += 1
    return pages


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.start_new_game()

    def tearDown(self):
        path = game_main._save_path()
        if os.path.exists(path):
            os.remove(path)

    def test_boot_and_movement(self):
        g = self.game
        self.assertEqual(g.mode, "playing")
        self.assertGreater(len(world.SOLIDS), 10)
        x0 = g.player.pos.x
        step_frames(g, 0.8, lambda t: {"right": True})
        self.assertGreater(g.player.pos.x, x0 + 80)
        # jump leaves the ground and lands again
        gy = g.player.pos.y
        airborne = False
        dt = 1 / 60
        for i in range(90):
            g.step(dt, {"jump": i == 0})
            if not g.player.on_ground:
                airborne = True
            if airborne and g.player.on_ground and i > 10:
                break
        self.assertTrue(airborne)
        self.assertTrue(g.player.on_ground)

    def test_intro_and_moses_quests(self):
        g = self.game
        teleport(g, -190, 420)  # near Marigold
        self.assertEqual(g.near[0], "npc")
        g.try_interact()
        self.assertEqual(g.mode, "dialogue")
        talk_through(g)
        self.assertEqual(g.mode, "playing")
        self.assertTrue(g.flags["intro_done"])
        # Moses at the west bank
        teleport(g, 1400, 445)
        self.assertEqual(g.near[0], "npc")
        g.try_interact()
        talk_through(g)
        self.assertTrue(g.flags["ward_open"])
        # ward solid no longer present
        self.assertNotIn(world.WARD_RECT, g.solids_now())

    def test_merchant_shard(self):
        g = self.game
        p = g.player
        self.assertEqual(p.estus_max, 3)
        teleport(g, 330, 420)  # near Ali Daei
        self.assertEqual(g.near[0], "npc")
        p.souls = 100
        g.try_interact()
        talk_through(g)  # stops at choice page
        self.assertTrue(g._dlg_choices_now())
        g._dialogue_choice(0)  # not enough souls -> no buy
        self.assertEqual(p.estus_max, 3)
        # now afford it
        p.souls = 700
        teleport(g, 330, 420)
        g.try_interact()
        talk_through(g)
        g._dialogue_choice(0)
        self.assertEqual(p.estus_max, 4)
        self.assertEqual(p.souls, 200)

    def test_bonfire_rest_and_level(self):
        g = self.game
        p = g.player
        p.hp = 50.0
        p.estus = 0
        p.souls = 1000
        teleport(g, 95, 420)
        self.assertEqual(g.near[0], "bonfire")
        g.try_interact()
        self.assertEqual(g.mode, "bonfire")
        g.ui_action("bonfire_rest")
        self.assertEqual(p.hp, p.max_hp)
        self.assertEqual(p.estus, p.estus_max)
        vit0, lvl0 = p.vit, p.level
        g.ui_action("bonfire_vit")
        self.assertEqual(p.vit, vit0 + 1)
        self.assertEqual(p.level, lvl0 + 1)
        g.ui_action("bonfire_leave")
        self.assertEqual(g.mode, "playing")

    def test_estus_drink(self):
        g = self.game
        p = g.player
        p.hp = p.max_hp * 0.4
        hp0 = p.hp
        step_frames(g, 1.4, lambda t: {"estus": t < 0.02})
        self.assertGreater(p.hp, hp0 + 100)

    def test_combat_kill_hollow(self):
        g = self.game
        p = g.player
        p.god = True
        souls0 = p.souls
        target = next(e for e in g.enemies if e.kind == "hollow")
        teleport(g, target.pos.x - 46, target.pos.y)
        p.face = 1
        t = 0.0
        while not target.dead and t < 12.0:
            g.step(1 / 60, {"attack_light": int(t * 60) % 30 == 0})
            t += 1 / 60
        p.god = False
        self.assertTrue(target.dead)
        self.assertGreater(p.souls, souls0)

    def test_boss_gate_and_kill(self):
        g = self.game
        p = g.player
        souls0 = p.souls
        teleport(g, -955, 480)  # church fog
        self.assertEqual(g.near[0], "fog")
        g.try_interact()
        self.assertIsNotNone(g.current_boss)
        self.assertEqual(g.current_boss.boss_id, "jesus")
        self.assertFalse(g.current_boss.dormant)
        boss = g.current_boss
        boss.take_damage(99999.0, 50.0, True, p.pos.x, g)
        self.assertTrue(g.flags["jesus_dead"])
        self.assertIsNone(g.current_boss)
        self.assertEqual(p.souls, souls0 + boss.souls_reward)
        # castle still sealed with only one seal
        self.assertFalse(g.castle_open)
        g.flags["bach_dead"] = True
        self.assertTrue(g.castle_open)

    def test_death_drop_and_recover(self):
        g = self.game
        p = g.player
        p.souls = 300
        p.hp = 5.0
        g.damage_player(9999.0, p.pos.x + 20)
        self.assertEqual(g.mode, "dead")
        self.assertEqual(g.dropped["amount"], 300)
        step_frames(g, 3.2)
        self.assertEqual(g.mode, "playing")
        self.assertEqual(p.hp, p.max_hp)
        self.assertEqual(p.souls, 0)
        # walk to the orb (last safe spot, near village start)
        ox, oy = g.dropped["pos"]
        teleport(g, ox, oy)
        self.assertEqual(p.souls, 300)
        self.assertEqual(g.dropped["amount"], 0)

    def test_save_load_roundtrip(self):
        g = self.game
        p = g.player
        p.souls = 777
        p.vit = 15
        p.recompute()
        g.flags["ward_open"] = True
        g.flags["dio_help"] = True
        g.bonfire_zone = "cathedral_road"
        g.dropped = {"amount": 123, "pos": (500, 420)}
        g.save_game()
        # mutate
        p.souls = 0
        p.vit = 10
        g.flags["ward_open"] = False
        g.dropped = {"amount": 0, "pos": (0, 420)}
        self.assertTrue(g._load_into_player())
        self.assertEqual(p.souls, 777)
        self.assertEqual(p.vit, 15)
        self.assertTrue(g.flags["ward_open"])
        self.assertTrue(g.flags["dio_help"])
        self.assertEqual(g.bonfire_zone, "cathedral_road")
        self.assertEqual(g.dropped["amount"], 123)

    def test_render_does_not_crash(self):
        g = self.game
        buf = pygame.Surface((960, 540))
        for mode_setup in ("title", "playing", "pause"):
            if mode_setup == "title":
                g.mode = "title"
            elif mode_setup == "playing":
                g.mode = "playing"
            else:
                g.mode = "pause"
            g.render(buf, (100, 100))
        g.mode = "dialogue"
        teleport(g, -190, 420)
        g.mode = "playing"
        g.try_interact()
        g.render(buf, (100, 100))
        g.mode = "bonfire"
        g.render(buf, (100, 100))


if __name__ == "__main__":
    unittest.main(verbosity=2)
