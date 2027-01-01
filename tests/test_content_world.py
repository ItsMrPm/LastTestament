import random
import unittest

from last_testament.assets.pixel_art import boss_scene_png, country_scene_png
from last_testament.bot.keyboards import (
    characters_keyboard,
    choice_keyboard,
    combat_keyboard,
    main_menu_keyboard,
)
from last_testament.content.characters import CHARACTERS
from last_testament.content.countries import COUNTRIES
from last_testament.content.enemies import ENEMIES
from last_testament.content.quests import QUESTS, get_quest
from last_testament.database.repository import Repository
from last_testament.game.engine import GameService
from last_testament.multiplayer.group import GroupBossService
from last_testament.world.state import FACTIONS, WorldState


class TestContent(unittest.TestCase):
    def test_all_design_characters_present(self):
        expected = {
            "reza_pahlavi", "mohsen_namjoo", "armin_navabi", "omid_dana", "nima_shirpour",
            "donald_trump", "mossadegh_dracula", "ali_khamenei", "ruhollah_khomeini",
            "mojtaba_khamenei", "reza_shah", "barack_obama", "abraham_lincoln", "george_bush",
            "joe_biden", "messi", "ronaldo", "ali_daei", "khayyam", "zuckerberg",
            "fidel_castro", "che_guevara", "machiavelli", "cyrus", "alexander", "caesar",
            "genghis_khan", "kanye_west", "dio", "beethoven", "bach", "kourosh_yaghmaei",
            "ebi", "freddie_mercury", "hichkas", "sandy", "davinci", "hawking", "newton",
            "tesla", "einstein", "freud", "farshid", "hossein_shahidi", "damon_barzo",
            "jesus", "muhammad", "moses", "buddha", "zoroaster", "imam_ali", "imam_hussain",
            "mrbeast", "andrew_tate", "aria_keoxer", "charlie_kirk", "ostad_shojaei",
        }
        missing = expected - set(CHARACTERS)
        self.assertFalse(missing, f"missing characters: {missing}")
        self.assertGreaterEqual(len(CHARACTERS), 58)

    def test_countries_graph_consistent(self):
        for cid, country in COUNTRIES.items():
            for n in country.neighbors:
                self.assertIn(n, COUNTRIES, f"{cid} -> missing {n}")
            for npc in country.npc_ids:
                self.assertIn(npc, CHARACTERS, f"{cid} npc {npc} missing")
            for spawn in country.spawn_enemy_ids:
                self.assertIn(spawn, ENEMIES, f"{cid} spawn {spawn} missing")

    def test_bosses_have_patterns_and_phases(self):
        for eid in ("jesus_first", "bach", "hawking", "obama", "omid_dana", "fidel_che", "alexander", "caesar"):
            e = ENEMIES[eid]
            self.assertTrue(e.is_boss, eid)
            self.assertGreaterEqual(len(e.patterns), 2, eid)
        self.assertTrue(ENEMIES["omid_dana"].phases)
        self.assertEqual(ENEMIES["jesus_first"].ally_id, "dio")
        # Obama's fictional second phase (in-world twist)
        self.assertTrue(any("چهره واقعی" in ph.name for ph in ENEMIES["obama"].phases))

    def test_quests_well_formed(self):
        for q in QUESTS.values():
            self.assertTrue(q.steps, q.id)
            self.assertIn(q.giver_id, CHARACTERS, q.id)
            for step in q.steps:
                if step.kind == "battle":
                    self.assertIn(step.target, ENEMIES, f"{q.id}->{step.target}")
                if step.kind == "talk":
                    self.assertIn(step.target, CHARACTERS, f"{q.id}->{step.target}")
                if step.kind == "choice":
                    self.assertTrue(step.options, q.id)


class TestWorldAndMultiplayer(unittest.TestCase):
    def test_war_timeline_and_factions(self):
        ws = WorldState()
        self.assertEqual(ws.stage_name, "dormant")
        ws.advance_war(6)
        ws.apply_faction_choice("peace")
        self.assertGreaterEqual(ws.war_stage, 6)
        ws.advance_war(7)
        self.assertIn("قرارداد", ws.war_outcome() + ws.stage_text)
        for f in FACTIONS:
            w = WorldState()
            w.war_stage = 7
            w.apply_faction_choice(f)
            self.assertTrue(w.war_outcome())
        with self.assertRaises(ValueError):
            ws.apply_faction_choice("mars")

    def test_group_boss_shared_hp_and_once_rewards(self):
        repo = Repository("sqlite:///:memory:")
        game = GameService(repo, rng=random.Random(8))
        groups = GroupBossService(repo, game, rng=random.Random(8))
        game.register_player(1, "الف")
        game.register_player(2, "ب")
        boss = groups.create_group_boss(555, 1, enemy_id="ebi")
        groups.join_group_boss(555, 2)
        # Drain shared HP quickly via repeated attacks (weak boss snapshot tweak)
        from last_testament.content.enemies import get_enemy

        stored = repo.get_group_boss(boss["boss_session_id"])
        stored["hp"] = 5
        repo.save_group_boss(stored)
        summary = groups.group_attack(555, 1)
        self.assertTrue(summary["killed_now"])
        rewards_first = list(summary["rewards"])
        self.assertTrue(rewards_first)
        # second pay attempt must not double-pay player 1
        p1 = game.get_player(1)
        xp_after = (p1.level, p1.xp, p1.currency)
        again = groups._pay_group_rewards(repo.get_group_boss(boss["boss_session_id"]), get_enemy("ebi"))
        self.assertEqual(again, [])
        p1b = game.get_player(1)
        self.assertEqual((p1b.level, p1b.xp, p1b.currency), xp_after)

    def test_group_vote(self):
        repo = Repository("sqlite:///:memory:")
        game = GameService(repo, rng=random.Random(1))
        groups = GroupBossService(repo, game)
        game.register_player(10, "رأی‌دهنده")
        groups.start_vote(999, "جنگ اروپا؟", ["europe", "peace"], 10)
        groups.cast_vote(999, 10, "peace")
        result = groups.close_vote_apply_to_world(999)
        self.assertEqual(result["winner"], "peace")
        self.assertGreater(game.world_state().peace_score, 0)


class TestBotAndAssets(unittest.TestCase):
    def test_callbacks_fit_64_bytes(self):
        rows = main_menu_keyboard() + combat_keyboard("ab" * 20, 3, []) + characters_keyboard([("dio", "دیو")])
        for row in rows:
            for _text, data in row:
                self.assertLessEqual(len(data.encode("utf-8")), 64, data)

    def test_choice_keyboard(self):
        q = get_quest("side_trump_bet")
        rows = choice_keyboard(q.id, q.steps[0], 0)
        self.assertGreaterEqual(len(rows), 3)
        for row in rows:
            for _t, data in row:
                self.assertLessEqual(len(data.encode("utf-8")), 64)

    def test_pixel_art_pngs(self):
        for cid in COUNTRIES:
            png = country_scene_png(cid)
            self.assertTrue(png.startswith(b"\x89PNG"), cid)
            self.assertGreater(len(png), 500)
        # distinct countries -> distinct art
        self.assertNotEqual(country_scene_png("persia"), country_scene_png("japan"))
        boss_png = boss_scene_png("omid_dana")
        self.assertTrue(boss_png.startswith(b"\x89PNG"))
        # symbolic scene for the first boss exists and differs from a boss portrait
        self.assertNotEqual(boss_scene_png("jesus_first"), boss_png)


if __name__ == "__main__":
    unittest.main()
