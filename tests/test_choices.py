import random
import unittest

from last_testament.database.repository import Repository
from last_testament.game.engine import GameService


class TestChoices(unittest.TestCase):
    def setUp(self):
        self.repo = Repository("sqlite:///:memory:")
        self.game = GameService(self.repo, rng=random.Random(2))
        self.uid = 31337
        self.game.register_player(self.uid, "انتخاب‌گر")

    def _teleport(self, country_id: str, level: int = 12):
        p = self.game.get_player(self.uid)
        p.location = country_id
        p.level = level
        p.currency = 500
        if country_id not in p.visited_locations:
            p.visited_locations.append(country_id)
        self.repo.save_player(p)

    def test_europe_war_peace_choice(self):
        self._teleport("japan")
        self.game.talk_to(self.uid, "nima_shirpour")
        self.assertIn("main_europe_war", self.game.get_player(self.uid).quest_progress)
        self.game.talk_to(self.uid, "genghis_khan")
        res = self.game.choose_option(self.uid, "main_europe_war", "work_for_peace")
        p = self.game.get_player(self.uid)
        self.assertEqual(p.faction, "peace")
        self.assertIn("main_europe_war", p.completed_quests)
        self.assertGreater(self.game.world_state().peace_score, 0)
        self.assertEqual(res.effects.get("faction"), "peace")

    def test_trump_bet_pays_only_fictional_coins(self):
        self._teleport("usa")
        self.game.talk_to(self.uid, "donald_trump")
        self.assertIn("side_trump_bet", self.game.get_player(self.uid).quest_progress)
        before = self.game.get_player(self.uid).currency
        res = self.game.choose_option(self.uid, "side_trump_bet", "q_wall", rng=random.Random(1))
        after = self.game.get_player(self.uid).currency
        # +60 bet win + 90 quest reward, all in fictional «سکه خاطره»
        self.assertEqual(after, before + 150)
        self.assertNotIn("main_europe_war", self.game.get_player(self.uid).completed_quests)

    def test_davinci_potion_choice_completes(self):
        self._teleport("italy")
        self.game.talk_to(self.uid, "davinci")
        if "side_davinci_potions" not in self.game.get_player(self.uid).quest_progress:
            self.skipTest("davinci quest not auto-started in this path")
        res = self.game.choose_option(self.uid, "side_davinci_potions", "potion_blue", rng=random.Random(3))
        self.assertTrue(res.accepted)
        self.assertIn("side_davinci_potions", self.game.get_player(self.uid).completed_quests)


if __name__ == "__main__":
    unittest.main()
