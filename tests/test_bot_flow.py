"""Bot-layer flow test with fake Telegram objects (no network, no token).
Skipped when aiogram is not installed (core game tests remain runnable
with the stdlib alone)."""
import random
import unittest

try:
    import aiogram  # noqa: F401

    HAS_AIOGRAM = True
except Exception:  # pragma: no cover
    HAS_AIOGRAM = False


@unittest.skipUnless(HAS_AIOGRAM, "aiogram not installed (pip install .[bot])")
class TestBotFlow(unittest.TestCase):
    def test_menu_explore_combat_groupboss(self):
        import asyncio

        from last_testament.bot.handlers import BotUI
        from last_testament.database.repository import Repository
        from last_testament.game.engine import GameService
        from last_testament.multiplayer.group import GroupBossService

        class User:
            id = 9001
            full_name = "تستر"
            first_name = "تستر"

        class Chat:
            id = -1001
            type = "group"

        class FakeBot:
            edits = 0

            async def edit_message_media(self, **kw):
                FakeBot.edits += 1
                assert kw["media"].media.data.startswith(b"\x89PNG")

        class Msg:
            def __init__(self):
                self.chat, self.from_user, self.message_id, self.bot = Chat(), User(), 7, FakeBot()
                self.photos = []

            async def answer_photo(self, photo, caption=None, reply_markup=None):
                self.photos.append(caption)

            async def answer(self, text, reply_markup=None, **kw):
                self.photos.append(str(text))

            async def edit_caption(self, caption=None, reply_markup=None):
                raise RuntimeError("force fallback path check not needed here")

        class CB:
            n = 0

            def __init__(self, data, msg):
                CB.n += 1
                self.id, self.data, self.message, self.from_user = f"cb{CB.n}", data, msg, msg.from_user

            async def answer(self, text=None, show_alert=False):
                pass

        async def run():
            repo = Repository("sqlite:///:memory:")
            game = GameService(repo, rng=random.Random(5))
            ui = BotUI(game, GroupBossService(repo, game, rng=random.Random(5)))
            msg = Msg()
            await ui.dispatch(CB("lt:menu:home", msg), "lt:menu:home".split(":"), "menu")
            self.assertGreaterEqual(FakeBot.edits, 1)
            await ui.dispatch(CB("lt:explore", msg), "lt:explore".split(":"), "explore")
            session = game.resume_combat(9001)
            if session:
                data = f"lt:combat:{session.session_id[:12]}:{session.turn}:attack"
                await ui.dispatch(CB(data, msg), data.split(":"), "combat")
            await ui.dispatch(CB("lt:groupboss", msg), "lt:groupboss".split(":"), "groupboss")
            boss = repo.active_group_boss(-1001)
            self.assertIsNotNone(boss)
            await ui.dispatch(CB("lt:groupattack", msg), "lt:groupattack".split(":"), "groupattack")

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
