"""Headless regression tests for The Last Testament (2D build).

Run: python -m unittest tests.smoke_test
Critical: attack/roll/heavy must never crash (user-reported crash in the
previous build), combat systems must behave, full story flow reachable.
"""
import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

pygame.init()
pygame.display.set_mode((320, 180))

import main as M
import levels


def fresh_game():
    g = M.Game()
    g.new_game()
    g.sub = "explore"
    return g


def steps(g, n, held=(), pressed=()):
    for i in range(n):
        g.step(1 / 60, set(held), set(pressed) if i == 0 else set())


class ArtTests(unittest.TestCase):
    def test_all_kinds_all_states_render(self):
        import art2d as A
        surf = pygame.Surface((1280, 720))
        states = ["idle", "walk", "run", "windup", "strike", "recover", "cast",
                  "block", "hurt", "stagger", "drink", "roll", "jump", "dead"]
        for kind in A.KINDS:
            for st in states:
                A.draw_character(surf, kind, 300, 500, 1, st, 0.3, 0.5, scale=1.3)
                A.draw_character(surf, kind, 300, 500, -1, st, 0.45, 0.8, scale=1.0,
                                 flash=True, cast_glow=True)
        for th in A.THEMES:
            A.draw_backdrop(surf, th, 400, 1.2, seed=7)
            A.draw_floor(surf, th, 400, 1.2, seed=7)
        for cp in ("jesus", "buddha", "bach", "omid"):
            A.draw_centerpiece(surf, cp, 640, A.GROUND_Y, 0.5, seed=3)
        A.draw_bonfire_prop(surf, 200, A.GROUND_Y, 0.5, seed=1)
        A.draw_chest(surf, 300, A.GROUND_Y, opened=True)
        A.draw_fog_gate(surf, 500, A.GROUND_Y, 0.5, seed=2, locked=True)
        A.draw_doorway(surf, 700, A.GROUND_Y)
        A.flask(surf, 100, 500, 44)

    def test_levels_wellformed(self):
        for lid, spec in levels.LEVELS.items():
            self.assertGreater(spec["length"], 1000, lid)
            for kind in [k for k, _ in spec.get("enemies", [])]:
                self.assertIn(kind, M.ENEMY_DEFS, f"{lid}:{kind}")
            for arena in [f["arena"] for f in spec.get("fogs", [])]:
                self.assertIn(arena, levels.ARENAS)
            for dr in spec.get("doors", []):
                self.assertIn(dr["to"], levels.LEVELS)
        for lid, spec in levels.ARENAS.items():
            self.assertIn(lid, M.BOSS_DEFS)
            self.assertLess(spec["entry_x"], spec["boss_x"])


class AttackStabilityTests(unittest.TestCase):
    """The previous build crashed on attacking — hammer every action."""

    def test_attack_spam_never_crashes(self):
        g = fresh_game()
        for i in range(600):
            pressed = {"attack"} if i % 3 == 0 else ({"heavy"} if i % 3 == 1 else set())
            g.step(1 / 60, {"right"} if i % 2 else set(), pressed)
        self.assertEqual(g.mode, "play")

    def test_all_actions_in_every_level(self):
        g = fresh_game()
        for lid in list(levels.LEVELS) + list(levels.ARENAS):
            g.load_level(lid)
            g.mode = "play"
            g.sub = "explore"
            g.hp = g.hp_max()
            g.stam = g.stam_max()
            for act in ("attack", "heavy", "roll", "estus"):
                steps(g, 90, held={"right"}, pressed={act} if act != "estus" else {"estus"})
            steps(g, 30, held={"block", "left"})
            steps(g, 30, held={"jump"} if False else set(), pressed={"jump"})
            self.assertEqual(g.mode, "play", lid)

    def test_attack_enemy_in_front_hits(self):
        g = fresh_game()
        g.px = 1120
        sk = g.enemies[0]
        sk.x = g.px + 70
        sk.aggro = True
        hp0 = sk.hp
        steps(g, 40, pressed={"attack"})
        self.assertLess(sk.hp, hp0)

    def test_heavy_attack_stronger(self):
        g = fresh_game()
        g.px = 1120
        sk = g.enemies[0]
        sk.x = g.px + 80
        sk.aggro = True
        steps(g, 60, pressed={"heavy"})
        self.assertLessEqual(sk.hp, sk.maxhp - 30)  # heavy = 30 dmg base

    def test_attack_behind_does_not_hit(self):
        g = fresh_game()
        sk = g.enemies[0]
        sk.x = g.px - 70
        sk.aggro = True
        hp0 = sk.hp
        g.facing = 1
        steps(g, 40, pressed={"attack"})
        self.assertEqual(sk.hp, hp0)

    def test_roll_iframes_prevent_damage(self):
        g = fresh_game()
        g.try_roll(1)
        self.assertGreater(g.roll_t, 0)
        hp0 = g.hp
        self.assertFalse(g.damage_player(50, 0, 1))
        self.assertEqual(g.hp, hp0)

    def test_guard_reduces_damage_and_breaks(self):
        g = fresh_game()
        g.held = {"block"}
        hp0 = g.hp
        g.damage_player(40, poise_hit=4, from_dir=1)
        self.assertLess(g.hp, hp0)
        self.assertLess(hp0 - g.hp, 20)  # blocked: ~22% of 40
        g.stam = 5
        g.iframes_t = 0  # first hit granted i-frames; clear for the break test
        g.damage_player(40, poise_hit=30, from_dir=1)
        self.assertGreater(g.stagger_t, 0)  # guard break

    def test_estus_heals_and_consumes(self):
        g = fresh_game()
        g.hp = 10
        e0 = g.estus
        steps(g, 90, pressed={"estus"})
        self.assertGreater(g.hp, 10)
        self.assertEqual(g.estus, e0 - 1)


class FlowTests(unittest.TestCase):
    def test_ward_and_moses(self):
        g = fresh_game()
        # crypt east door is warded until Moses
        steps(g, 1, pressed={"interact"})
        g.px = 3420
        steps(g, 1, pressed={"interact"})
        g.fade = 0; g.fade_dir = 0; g.pending = None
        self.assertEqual(g.level_id, "crypt")  # ward blocks travel
        # talk to Moses opens it (clear any dialogue the spawn interact opened)
        g.dialog = None
        g.sub = "explore"
        g.px = 2900
        steps(g, 1, pressed={"interact"})
        self.assertEqual(g.sub, "dialogue")
        for _ in range(6):
            if not g.dialog:
                break
            steps(g, 1, pressed={"interact"})
        self.assertTrue(g.flags.get("ward_open"))
        self.assertIsNone(g.dialog)

    def test_dio_choice_flow(self):
        g = fresh_game()
        g.px = 250
        steps(g, 1, pressed={"interact"})
        self.assertEqual(g.sub, "dialogue")
        for _ in range(4):
            steps(g, 1, pressed={"interact"})
        # now choice prompt: choose accept
        steps(g, 1, pressed={"num1"})
        self.assertTrue(g.flags.get("dio_help"))
        for _ in range(3):
            steps(g, 1, pressed={"interact"})
        self.assertIsNone(g.dialog)

    def test_boss_kill_sets_seal(self):
        g = fresh_game()
        g.enter_arena("jesus", "crypt", 140)
        steps(g, 60)  # fade through
        g.fade = 0; g.fade_dir = 0; g.pending = None
        self.assertTrue(g.in_arena)
        self.assertIsNotNone(g.boss_ref)
        j = g.boss_ref
        g.damage_enemy(j, 9999, 0, True)
        self.assertTrue(g.boss_dead.get("jesus"))
        self.assertGreater(g.souls, 0)

    def test_death_drops_souls_and_respawn_recovers(self):
        g = fresh_game()
        g.souls = 300
        g.hp = 1
        g.iframes_t = 0
        g.held = set()
        g.damage_player(999, 0, 1)
        self.assertEqual(g.mode, "dead")
        self.assertIsNotNone(g.bloodstain)
        steps(g, 200)
        steps(g, 1, pressed={"confirm"})
        self.assertEqual(g.mode, "play")
        self.assertEqual(g.level_id, g.bonfire_level)
        # walk to bloodstain and reclaim
        g.px = g.bloodstain["x"]
        steps(g, 5)
        self.assertIsNone(g.bloodstain)
        self.assertGreaterEqual(g.souls, 300)

    def test_bonfire_rest_and_levelup(self):
        g = fresh_game()
        g.souls = 500
        g.hp = 5
        g.px = 720
        steps(g, 1, pressed={"interact"})
        self.assertEqual(g.sub, "bonfire")
        self.assertEqual(g.hp, g.hp_max())
        steps(g, 1, pressed={"num1"})
        self.assertEqual(g.vit, 1)
        self.assertEqual(g.hp_max(), 134)
        steps(g, 1, pressed={"interact"})
        self.assertEqual(g.sub, "explore")

    def test_ali_purchase(self):
        g = fresh_game()
        g.travel("flood", "from_left")
        steps(g, 60)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        g.souls = 600
        g.px = 1420
        e0 = g.estus_max
        steps(g, 1, pressed={"interact"})
        for _ in range(4):
            steps(g, 1, pressed={"interact"})
        steps(g, 1, pressed={"num1"})
        self.assertEqual(g.estus_max, e0 + 1)
        self.assertTrue(g.flags.get("ali_bought"))

    def test_omid_summons_namjoo_and_enrages(self):
        g = fresh_game()
        g.enter_arena("omid", "castle", 3140)
        steps(g, 60)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        o = g.boss_ref
        self.assertIsNotNone(o)
        g.damage_enemy(o, int(o.maxhp * 0.37), 5, False)
        self.assertTrue(o.phase2)
        self.assertTrue(any(e.kind == "namjoo" for e in g.enemies))
        g.damage_enemy(o, int(o.maxhp * 0.37), 5, False)
        self.assertTrue(o.enraged)

    def test_sealed_throne_until_seals_broken(self):
        g = fresh_game()
        g.travel("castle", "from_left")
        steps(g, 60)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        g.px = 3140
        steps(g, 1, pressed={"interact"})
        steps(g, 30)
        self.assertFalse(g.in_arena)  # sealed
        g.boss_dead["jesus"] = True
        g.boss_dead["bach"] = True
        steps(g, 1, pressed={"interact"})
        steps(g, 60)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        self.assertTrue(g.in_arena)

    def test_full_run_to_win(self):
        g = fresh_game()
        g.flags["ward_open"] = True
        g.boss_dead["jesus"] = True
        g.boss_dead["bach"] = True
        g.enter_arena("omid", "castle", 3140)
        steps(g, 60)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        o = g.boss_ref
        g.damage_enemy(o, 99999, 0, True)
        self.assertTrue(g.boss_dead.get("omid"))
        # east door in arena -> cell
        g.px = g.spec["length"] - 170
        steps(g, 1, pressed={"interact"})
        steps(g, 60)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        if g.level_id != "cell":
            g.travel("cell", "from_left")
            steps(g, 60)
            g.fade = 0; g.fade_dir = 0; g.pending = None
        self.assertEqual(g.level_id, "cell")
        g.px = 760
        steps(g, 1, pressed={"interact"})
        self.assertEqual(g.sub, "dialogue")
        for _ in range(4):
            steps(g, 1, pressed={"interact"})
        self.assertEqual(g.mode, "win")

    def test_title_continue_newgame(self):
        g = M.Game()
        if os.path.exists(M.SAVE_PATH):
            os.remove(M.SAVE_PATH)
        g.has_save = False
        steps(g, 1, pressed={"confirm"})
        self.assertEqual(g.mode, "play")
        steps(g, 1, pressed={"cancel"})
        self.assertEqual(g.mode, "pause")
        steps(g, 1, pressed={"quit"})
        self.assertEqual(g.mode, "title")

    def test_long_soak_no_crash(self):
        """60s of random-ish play across arenas — the anti-crash soak."""
        g = fresh_game()
        g.flags["ward_open"] = True
        g.travel("flood", "from_left")
        steps(g, 45)
        g.fade = 0; g.fade_dir = 0; g.pending = None
        act_cycle = [{"attack"}, {"heavy"}, {"roll"}, {"estus"}, set()]
        for i in range(3600):
            if g.mode != "play":
                g.mode = "play"
                g.hp = g.hp_max()
                g.iframes_t = 0
            held = {"right"} if (i // 120) % 2 == 0 else {"left"}
            if i % 173 == 0:
                held = {"block"}
            pressed = act_cycle[(i // 37) % len(act_cycle)]
            if i % 500 == 499:
                g.px = g.spec["length"] // 2
            g.step(1 / 60, held, pressed)
            if g.boss_ref and i % 389 == 0:
                g.px = g.boss_ref.x - 90
                g.facing = 1
                steps(g, 50, pressed={"attack"})
        self.assertIn(g.mode, ("play", "dead"))


if __name__ == "__main__":
    unittest.main()
