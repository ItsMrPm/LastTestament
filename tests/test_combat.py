import random
import unittest

from last_testament.combat.engine import (
    StaleTurnError,
    create_combat,
    describe_intent,
    resolve_action,
)
from last_testament.database.repository import Repository
from last_testament.game.engine import GameService


def snap(**over):
    base = {
        "level": 3, "strength": 8, "defense": 8, "intellect": 8, "faith": 5,
        "charisma": 5, "hp": 120, "max_hp": 120, "max_stamina": 80,
        "attack_bonus": 3, "defense_bonus": 2, "skills": ["power_strike", "rally"],
    }
    base.update(over)
    return base


def fight(enemy_id="road_bandit", seed=1):
    rng = random.Random(seed)
    session = create_combat(player_id=1, player_name="تستر", snapshot=snap(), enemy_id=enemy_id, rng=rng)
    return session, rng


class TestCombat(unittest.TestCase):
    def test_attack_damages_enemy(self):
        session, rng = fight(seed=3)
        hp_before = session.enemy_hp
        res = resolve_action(session, "attack", rng, expected_turn=0)
        self.assertLess(session.enemy_hp, hp_before)
        self.assertGreater(res.player_damage, 0)
        self.assertEqual(session.turn, 1)

    def test_defend_reduces_damage_vs_attack(self):
        # same seed path: defended run should take no more damage than undefended
        def run(action):
            s, rng = fight(seed=11)
            # skip first telegraphed normal hit by defending/attacking once
            resolve_action(s, action, rng, expected_turn=s.turn)
            return s.player_hp

        self.assertGreaterEqual(run("defend"), run("attack"))

    def test_inspect_reveals_actual_pattern(self):
        session, rng = fight(enemy_id="bach", seed=5)
        res = resolve_action(session, "inspect", rng, expected_turn=0)
        self.assertTrue(any("بررسی کردی" in line for line in res.lines))
        intent = describe_intent(session)
        # after the inspect turn a fresh intent is telegraphed (not leaked)
        self.assertFalse(intent["inspected"])
        self.assertFalse(intent["counter_hint"])

    def test_stale_turn_rejected(self):
        session, rng = fight()
        resolve_action(session, "attack", rng, expected_turn=0)
        with self.assertRaises(StaleTurnError):
            resolve_action(session, "attack", rng, expected_turn=0)

    def test_flee_regular_enemy_eventually(self):
        session, rng = fight(seed=9)
        outcomes = []
        for _ in range(12):
            if session.status != "active":
                break
            resolve_action(session, "flee", rng, expected_turn=session.turn)
            outcomes.append(session.status)
        self.assertIn(session.status, ("fled", "active", "won", "lost"))
        self.assertNotEqual(session.status, "active", "repeated flee attempts should resolve or end fight")

    def test_boss_phase_transition(self):
        session, rng = fight(enemy_id="bach", seed=2)
        session.enemy_hp = 130  # just above 50% of 260, one hit crosses it
        seen_phase_line = False
        for _ in range(10):
            if session.status != "active":
                break
            res = resolve_action(session, "attack", rng, expected_turn=session.turn)
            if any("فاز جدید" in l for l in res.lines):
                seen_phase_line = True
                break
        self.assertTrue(seen_phase_line, "boss should announce a new phase below 50% HP")
        self.assertGreaterEqual(session.phase_index, 1)

    def test_first_boss_patterns_start_in_base_phase(self):
        session, rng = fight(enemy_id="jesus_first", seed=4)
        self.assertEqual(session.phase_index, 0)
        self.assertIn(session.shown_pattern_id, {"water_walk", "bread_rain", "calm_wave"})

    def test_skill_costs_stamina_and_damages(self):
        session, rng = fight(seed=6)
        before = session.stamina
        hp_before = session.enemy_hp
        resolve_action(session, "skill", rng, skill_id="power_strike", expected_turn=0)
        self.assertLess(session.enemy_hp, hp_before)
        self.assertLessEqual(session.stamina, before)

    def test_unknown_skill_rejected(self):
        session, rng = fight()
        with self.assertRaises(Exception):
            resolve_action(session, "skill", rng, skill_id="mind_bolt", expected_turn=0)  # not learned / level

    def test_victory_rolls_reward_once_in_service(self):
        repo = Repository("sqlite:///:memory:")
        game = GameService(repo, rng=random.Random(4))
        game.register_player(501, "قهرمان")
        session = game.start_boss(501, "jesus_first")
        # Drag the boss to near-death through the persisted session to
        # keep the test fast, without bypassing reward rules.
        data = repo.get_combat_session(session.session_id)
        data["enemy_hp"] = 1
        repo.save_combat_session(data)
        rng = random.Random(4)
        outcome = game.combat_action(501, session.session_id, 0, "attack", rng=rng)
        self.assertEqual(outcome.status, "won")
        self.assertGreater(outcome.xp_gained, 0)
        # a replayed finishing callback must not pay twice
        with self.assertRaises(Exception):
            game.combat_action(501, session.session_id, 0, "attack", rng=rng)
        p = game.get_player(501)
        self.assertIn("jesus_first", p.defeated_bosses)


if __name__ == "__main__":
    unittest.main()
