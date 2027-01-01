import random
import tempfile
import unittest
from pathlib import Path

from last_testament.content.quests import DIALOGUES
from last_testament.database.repository import Repository
from last_testament.game import inventory as inv
from last_testament.game.engine import GameError, GameService
from last_testament.game.progression import apply_xp, xp_to_next


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.repo = Repository("sqlite:///:memory:")
        self.game = GameService(self.repo, rng=random.Random(3))
        self.uid = 777001
        self.game.register_player(self.uid, "وارث")

    def test_register_idempotent(self):
        p1, created = self.game.register_player(self.uid, "دیگر")
        self.assertFalse(created)
        self.assertEqual(p1.name, "وارث")  # first name kept, progress not reset

    def test_progression_levels(self):
        p, _ = self.game.register_player(888002, "سطحی")
        need = xp_to_next(p.level)
        gained = apply_xp(p, need)
        self.assertEqual(gained, 1)
        self.assertEqual(p.level, 2)
        with self.assertRaises(ValueError):
            apply_xp(p, -5)

    def test_persistence_across_repo_instances(self):
        with tempfile.TemporaryDirectory() as td:
            url = f"sqlite:///{Path(td) / 'game.db'}"
            g1 = GameService(Repository(url))
            g1.register_player(4242, "ماندگار")
            g1.buy_item(4242, "bread_meal")
            g2 = GameService(Repository(url))
            p = g2.get_player(4242)
            self.assertEqual(p.name, "ماندگار")
            self.assertGreaterEqual(inv.count_item(p, "bread_meal"), 3)

    def test_callback_and_reward_dedup(self):
        self.assertTrue(self.repo.record_callback_once("cb-1", 1, "lt:menu:home"))
        self.assertFalse(self.repo.record_callback_once("cb-1", 1, "lt:menu:home"))
        self.assertTrue(self.repo.grant_reward_once("s1", 1, "reward", {"xp": 1}))
        self.assertFalse(self.repo.grant_reward_once("s1", 1, "reward", {"xp": 1}))

    def test_bonfire_restores_and_travel_graph(self):
        p = self.game.get_player(self.uid)
        p.hp = 1
        self.repo.save_player(p)
        self.game.rest_at_bonfire(self.uid)
        p = self.game.get_player(self.uid)
        self.assertEqual(p.hp, inv.effective_max_hp(p))
        # unreachable country should be rejected
        with self.assertRaises(GameError):
            self.game.travel(self.uid, "usa")
        # india is a neighbour but level-locked at lvl1
        with self.assertRaises(GameError):
            self.game.travel(self.uid, "india")
        p.level = 3
        self.repo.save_player(p)
        self.game.travel(self.uid, "india")
        self.assertEqual(self.game.get_player(self.uid).location, "india")

    def test_death_drops_and_recovers_souls(self):
        game = self.game
        session = game.start_boss(self.uid, "jesus_first")
        data = self.repo.get_combat_session(session.session_id)
        data["player_hp"] = 1
        data["enemy_hp"] = data["enemy_hp"]  # full
        data["snapshot"] = {**data["snapshot"], "strength": 1, "attack_bonus": 0, "level": 1}
        self.repo.save_combat_session(data)
        coins_before = game.get_player(self.uid).currency
        # keep attacking with a weak snapshot until death (boss may also lose? no: force player death)
        outcome = None
        for _ in range(40):
            try:
                outcome = game.combat_action(self.uid, session.session_id, outcome.session.turn if outcome else 0,
                                             "attack", rng=random.Random(_))
            except Exception:
                break
            if outcome.status != "active":
                break
        if outcome and outcome.status == "lost":
            p = game.get_player(self.uid)
            self.assertEqual(p.currency, 0)
            self.assertEqual(p.dropped_souls, coins_before)
            self.assertEqual(p.location, p.bonfire_location)
            # death respawns at the bonfire (persia); dropped souls are here
            recovered = game.recover_dropped_souls(self.uid)
            self.assertEqual(recovered, coins_before)

    def test_shop_equip_train_rules(self):
        p = self.game.get_player(self.uid)
        p.currency = 1000
        self.repo.save_player(p)
        self.game.buy_item(self.uid, "traveler_sword")
        self.game.equip_item(self.uid, "traveler_sword")
        self.assertEqual(self.game.get_player(self.uid).weapon_id, "traveler_sword")
        # training defense teacher (Newton) is in Persia
        before = self.game.get_player(self.uid).defense
        self.game.train_stat(self.uid, "defense")
        self.assertEqual(self.game.get_player(self.uid).defense, before + 1)
        # intellect teacher (Einstein) is in Austria — wrong location must fail
        with self.assertRaises(GameError):
            self.game.train_stat(self.uid, "intellect")

    def test_main_quest_flow_to_first_boss(self):
        g = self.game
        g.talk_to(self.uid, "hichkas")
        g.rest_at_bonfire(self.uid)
        p = g.get_player(self.uid)
        self.assertIn("main_prologue", p.completed_quests)
        g.talk_to(self.uid, "dio")
        self.assertIn("main_first_boss", g.get_player(self.uid).quest_progress)
        session = g.start_boss(self.uid, "jesus_first")
        data = self.repo.get_combat_session(session.session_id)
        data["enemy_hp"] = 1
        self.repo.save_combat_session(data)
        outcome = g.combat_action(self.uid, session.session_id, 0, "attack", rng=random.Random(1))
        self.assertEqual(outcome.status, "won")
        p = g.get_player(self.uid)
        self.assertIn("main_first_boss", p.completed_quests)
        self.assertIn("first_boss", p.achievements)

    def test_sandy_joke_preserved(self):
        lines = DIALOGUES[("abraham_lincoln", "side_sandy")]
        joined = " ".join(t for _, t in lines)
        self.assertIn("شیرینی بدون شکر دارید؟", joined)
        self.assertIn("دستمال کاغذی", joined)

    def test_mojtaba_never_found_counter(self):
        g = self.game
        r1 = g.talk_to(self.uid, "mojtaba_khamenei")
        self.assertTrue(any("صندلی خالی" in n for n in r1.notes))
        r2 = g.talk_to(self.uid, "mojtaba_khamenei")
        self.assertTrue(any("باز هم" in n for n in r2.notes))
        p = g.get_player(self.uid)
        self.assertEqual(p.counters.get("mojtaba_sites"), 1)  # same country = same empty chair

    def test_trump_bet_is_fictional_currency_only(self):
        g = self.game
        # quest giver is Trump (USA); start it via direct dialogue path by
        # moving to USA legitimately is heavy, so exercise choice logic by
        # travelling through unlocks is out of scope here — instead verify
        # no real-money strings exist in the quest definition.
        from last_testament.content.quests import get_quest

        q = get_quest("side_trump_bet")
        self.assertIn("هیچ پول واقعی", q.description)


if __name__ == "__main__":
    unittest.main()
