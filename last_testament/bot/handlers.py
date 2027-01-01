"""aiogram router — thin Telegram adapter over GameService.

Design notes for Telegram limits:
- One persistent photo message per screen: combat/menu updates use
  edit_message_media so the chat is not flooded with new photos.
- callback_data ≤ 64 bytes (keyboards assert this).
- Every callback_query is answered quickly; duplicate callback ids are
  dropped via the DB ledger; combat turns carry a turn token so a
  double-tapped button cannot apply twice.
- TelegramRetryAfter (flood control) is retried once after sleeping.
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramRetryAfter
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, CallbackQuery, InputMediaPhoto, Message

from ..assets.pixel_art import boss_scene_png, country_scene_png
from ..combat.engine import CombatError
from ..content.countries import get_country
from ..content.enemies import get_enemy
from ..content.items import ITEMS, get_item
from ..content.quests import get_quest
from ..game import inventory as inv
from ..game.engine import GameError, GameService
from ..game.progression import SKILLS, train_cost
from ..multiplayer.group import GroupBossService
from . import keyboards as kb
from .texts import combat_text, help_text, inventory_text, player_card, welcome_text

log = logging.getLogger(__name__)


async def _call_with_retry(coro_factory):
    try:
        return await coro_factory()
    except TelegramRetryAfter as exc:
        await asyncio.sleep(min(int(getattr(exc, "retry_after", 1)) + 1, 10))
        return await coro_factory()


class BotUI:
    def __init__(self, game: GameService, groups: GroupBossService):
        self.game = game
        self.groups = groups

    # ---------- rendering helpers ----------
    async def send_photo(self, message: Message, photo: bytes, caption: str, rows) -> None:
        await _call_with_retry(lambda: message.answer_photo(
            BufferedInputFile(photo, filename="scene.png"),
            caption=caption[:1024],
            reply_markup=kb.to_aiogram_keyboard(rows),
        ))

    async def render_callback(self, callback: CallbackQuery, photo: bytes, caption: str, rows) -> None:
        msg = callback.message
        markup = kb.to_aiogram_keyboard(rows)
        try:
            await _call_with_retry(lambda: msg.bot.edit_message_media(
                media=InputMediaPhoto(media=BufferedInputFile(photo, filename="scene.png"), caption=caption[:1024]),
                chat_id=msg.chat.id, message_id=msg.message_id, reply_markup=markup,
            ))
        except Exception:
            try:
                await _call_with_retry(lambda: msg.edit_caption(caption=caption[:1024], reply_markup=markup))
            except Exception:
                await _call_with_retry(lambda: msg.answer(caption[:1024], reply_markup=markup))
        await callback.answer()

    async def answer_error(self, callback: CallbackQuery, text: str) -> None:
        try:
            await callback.answer(text[:190], show_alert=True)
        except Exception:
            log.debug("callback answer failed", exc_info=True)

    # ---------- screens ----------
    async def show_home(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        await self.render_callback(callback, country_scene_png(p.location), welcome_text(p, created=False), kb.main_menu_keyboard())

    async def show_map(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        options = self.game.travel_options(p.telegram_id)
        rows = kb.countries_keyboard([(o["country"].id, o["country"].name_fa, o["unlocked"]) for o in options])
        text = "🗺️ نقشه قاره Convergence\nهمسایه‌ها و آتش‌بانی‌های دیده‌شده:\n" + "\n".join(
            f"{'🗺️' if o['unlocked'] else '🔒'} {o['country'].name_fa} — {o['country'].description}" + (f" ({o['reason']})" if o["reason"] else "")
            for o in options
        )
        await self.render_callback(callback, country_scene_png(p.location), text[:1000], rows)

    async def show_characters(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        chars = self.game.characters_here(p.telegram_id)
        rows = kb.characters_keyboard([(c.id, c.name_fa) for c in chars]) if chars else [[("↩️ بازگشت", "lt:menu:home")]]
        text = f"💬 در {get_country(p.location).name_fa} با چه کسی حرف می‌زنی؟"
        await self.render_callback(callback, country_scene_png(p.location), text, rows)

    async def show_quests(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        listing = self.game.list_quests(p.telegram_id)
        rows_data = []
        text_lines = ["📜 مأموریت‌های فعال:"]
        for item in listing["active"]:
            q = item["quest"]
            text_lines.append(f"• {q.title} — {item['current_step']}")
            rows_data.append((q.id, q.title))
        if not listing["active"]:
            text_lines.append("فعلاً مأموریتی فعال نیست؛ با آدم‌های این سرزمین حرف بزن.")
        rows = kb.quests_keyboard(rows_data)
        await self.render_callback(callback, country_scene_png(p.location), "\n".join(text_lines)[:1000], rows)

    async def show_quest_detail(self, callback: CallbackQuery, quest_id: str) -> None:
        p = self.game.get_player(callback.from_user.id)
        q = get_quest(quest_id)
        listing = self.game.list_quests(p.telegram_id)
        active = next((a for a in listing["active"] if a["quest"].id == quest_id), None)
        if active is None:
            await self.answer_error(callback, "این مأموریت فعال نیست.")
            return
        step = active["step"]
        text = f"📜 {q.title}\n{q.description}\n\n▶️ قدم فعلی: {active['current_step']}"
        if step is not None and step.kind == "choice":
            stage = p.quest_progress[quest_id].get("stage", 0)
            rows = kb.choice_keyboard(quest_id, step, int(stage))
        elif step is not None and step.kind == "talk":
            rows = [[(f"💬 صحبت با {step.target}", kb.cb("talk", step.target))], [("↩️ بازگشت", "lt:menu:quests")]]
        elif step is not None and step.kind == "battle":
            rows = [[("⚔️ شروع مبارزه", kb.cb("boss", step.target))], [("↩️ بازگشت", "lt:menu:quests")]]
        elif step is not None and step.kind == "train":
            rows = [[("🏋️ رفتن به آموزش", "lt:menu:train")], [("↩️ بازگشت", "lt:menu:quests")]]
        elif step is not None and step.kind == "rest":
            rows = [[("🔥 استراحت در آتش‌بانی", "lt:bonfire")], [("↩️ بازگشت", "lt:menu:quests")]]
        elif step is not None and step.kind == "collect":
            rows = [[("🎒 دیدن کوله‌پشتی", "lt:menu:inv")], [("↩️ بازگشت", "lt:menu:quests")]]
        else:
            rows = [[("↩️ بازگشت", "lt:menu:quests")]]
        await self.render_callback(callback, country_scene_png(p.location), text[:1000], rows)

    async def show_inventory(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        actions = []
        for item_id, qty in p.inventory.items():
            item = ITEMS[item_id]
            if item.kind in ("weapon", "armor"):
                actions.append((item_id, f"🗡️ پوشیدن {item.name} ×{qty}", "equip"))
            elif item.kind == "consumable":
                actions.append((item_id, f"🧃 استفاده {item.name} ×{qty}", "useitem"))
        rows = kb.inventory_keyboard(actions)
        extra = ""
        if p.dropped_souls and p.dropped_location == p.location:
            extra = f"\n\n💸 سکه‌های افتاده‌ات این‌جاست ({p.dropped_souls}) — دکمه زیر را بزن:"
            rows.insert(0, [("💸 برداشتن سکه‌های افتاده", "lt:recoversouls")])
        await self.render_callback(callback, country_scene_png(p.location), inventory_text(p) + extra, rows)

    async def show_shop(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        items = [(i.id, f"🛒 {i.name} — {i.price} سکه") for i in ITEMS.values() if i.price > 0]
        text = f"🛒 بازار (سکه خاطره: {p.currency}) — همه قیمت‌ها خیالی‌اند."
        await self.render_callback(callback, country_scene_png("persia"), text, kb.shop_keyboard(items))

    async def show_train(self, callback: CallbackQuery) -> None:
        p = self.game.get_player(callback.from_user.id)
        from ..game.progression import STAT_TEACHER

        stats = []
        labels = {"strength": "قدرت (تسلا)", "defense": "دفاع (نیوتن)", "intellect": "هوش (انیشتین)", "faith": "ایمان (زرتشت)", "charisma": "کاریزما"}
        for stat, label in labels.items():
            stats.append((stat, label, train_cost(getattr(p, stat))))
        await self.render_callback(callback, country_scene_png(p.location), "🏋️ آموزش: استاد هر مهارت در کشور خودش است (تسلا/نیوتن/زرتشت: ایران، انیشتین: اتریش).", kb.train_keyboard(stats))

    async def show_combat(self, callback: CallbackQuery, session, extra_lines=None) -> None:
        p = self.game.get_player(callback.from_user.id)
        rows = kb.combat_keyboard(session.session_id, session.turn, list(p.skills))
        await self.render_callback(callback, boss_scene_png(session.enemy_id), combat_text(session, extra_lines), rows)

    # ---------- router factory ----------
    def router(self) -> Router:
        ui = self
        r = Router(name="last_testament")

        @r.message(CommandStart())
        async def on_start(message: Message):
            user = message.from_user
            p, created = ui.game.register_player(user.id, user.full_name or user.first_name)
            if message.chat and message.chat.id:
                ui.game.repo.touch_group_member(message.chat.id, user.id)
            # dropped-souls recovery prompt stays visible via inventory
            await ui.send_photo(message, country_scene_png(p.location), welcome_text(p, created), kb.main_menu_keyboard())

        @r.message(Command("help"))
        async def on_help(message: Message):
            await message.answer(help_text())

        @r.message(Command("menu"))
        async def on_menu(message: Message):
            p, _ = ui.game.register_player(message.from_user.id, message.from_user.full_name)
            await ui.send_photo(message, country_scene_png(p.location), welcome_text(p, False), kb.main_menu_keyboard())

        @r.message(Command("groupboss"))
        async def on_groupboss(message: Message):
            if message.chat.type == "private":
                await message.answer("باس گروهی در گروه تلگرام معنا دارد؛ این دستور را داخل گروه بزن. 👥")
                return
            try:
                boss = ui.groups.create_group_boss(message.chat.id, message.from_user.id)
                ui.groups.join_group_boss(message.chat.id, message.from_user.id)
            except GameError as exc:
                await message.answer(str(exc))
                return
            text = (f"👥 باس گروهی: {boss['enemy_name']}\n❤️ {boss['hp']}/{boss['max_hp']}\n"
                    "با دکمه‌ها بپیوندید و حمله کنید؛ جایزه بر اساس مشارکت تقسیم می‌شود.")
            await ui.send_photo(message, boss_scene_png(boss["enemy_id"]), text, kb.group_boss_keyboard())

        @r.callback_query(F.data.startswith("lt:"))
        async def on_callback(callback: CallbackQuery):
            data = callback.data or ""
            # duplicate Telegram callback ids are applied at most once
            if not ui.game.repo.record_callback_once(callback.id, callback.from_user.id, data):
                await callback.answer("این دکمه قبلاً ثبت شده است.")
                return
            parts = data.split(":")
            action = parts[1] if len(parts) > 1 else ""
            try:
                await ui.dispatch(callback, parts, action)
            except (GameError, CombatError, inv.InventoryError, KeyError, ValueError) as exc:
                log.info("game error: %s", exc)
                await ui.answer_error(callback, str(exc)[:190])

        return r

    async def dispatch(self, callback: CallbackQuery, parts: list[str], action: str) -> None:
        uid = callback.from_user.id
        chat_id = callback.message.chat.id if callback.message else None
        self.game.register_player(uid, callback.from_user.full_name or callback.from_user.first_name)

        if action == "menu":
            screen = parts[2] if len(parts) > 2 else "home"
            if screen == "map":
                await self.show_map(callback)
            elif screen == "char":
                await self.show_characters(callback)
            elif screen == "quests":
                await self.show_quests(callback)
            elif screen == "inv":
                await self.show_inventory(callback)
            elif screen == "shop":
                await self.show_shop(callback)
            elif screen == "train":
                await self.show_train(callback)
            else:
                await self.show_home(callback)
            return

        if action == "travel":
            country_id = parts[2]
            p, notes = self.game.travel(uid, country_id)
            country = get_country(country_id)
            text = f"🗺️ رسیدی به {country.name_fa}.\n{country.description}\n🎵 حال‌وهوای موسیقی: {country.music_mood}\n🔥 {country.bonfire_name}"
            if notes:
                text += "\n" + "\n".join(notes)
            await self.render_callback(callback, country_scene_png(country_id), text[:1000], kb.main_menu_keyboard())
            return

        if action == "bonfire":
            p = self.game.rest_at_bonfire(uid, chat_id)
            text = f"🔥 در {get_country(p.location).name_fa} استراحت کردی.\nسلامت کامل شد. جهان، بی‌صدا جلو رفت..."
            ws = self.game.world_state()
            text += f"\n🌍 وضعیت جنگ اروپا/ژاپن ({ws.war_stage}): {ws.stage_text}"
            await self.render_callback(callback, country_scene_png(p.location), text, kb.main_menu_keyboard())
            return

        if action == "explore":
            result = self.game.explore(uid)
            p = self.game.get_player(uid)
            if result.session is not None:
                await self.show_combat(callback, result.session, extra_lines=[result.text])
            else:
                await self.render_callback(callback, country_scene_png(p.location), f"🧭 {result.text}", kb.main_menu_keyboard())
            return

        if action == "boss":
            enemy_id = parts[2]
            session = self.game.start_boss(uid, enemy_id)
            enemy = get_enemy(enemy_id)
            await self.show_combat(callback, session, extra_lines=[f"👹 {enemy.description}"])
            return

        if action == "talk":
            character_id = parts[2]
            result = self.game.talk_to(uid, character_id, chat_id=chat_id)
            text = "\n".join(f"💬 {speaker}:\n{speech}" for speaker, speech in result.lines)
            if result.notes:
                text += "\n\n" + "\n".join(result.notes)
            if result.started_quests:
                text += "\n\n📜 مأموریت جدید: " + "، ".join(get_quest(q).title for q in result.started_quests)
            p = self.game.get_player(uid)
            await self.render_callback(callback, country_scene_png(p.location), text[:1000], kb.main_menu_keyboard())
            return

        if action == "questtalk":
            await self.show_quest_detail(callback, parts[2])
            return

        if action == "choice":
            # lt:choice:<quest>:<stage>:<option>
            quest_id, option_id = parts[2], parts[4]
            res = self.game.choose_option(uid, quest_id, option_id)
            text = res.text
            if res.effects:
                text += "\n" + "\n".join(f"✨ {k}: {v}" for k, v in res.effects.items())
            p = self.game.get_player(uid)
            await self.render_callback(callback, country_scene_png(p.location), text[:1000], kb.main_menu_keyboard())
            return

        if action == "combat":
            await self.dispatch_combat(callback, parts)
            return

        if action == "buy":
            p = self.game.buy_item(uid, parts[2])
            await self.render_callback(callback, country_scene_png(p.location), f"🛒 خریدی: {get_item(parts[2]).name}. سکه مانده: {p.currency}", kb.main_menu_keyboard())
            return

        if action == "equip":
            p = self.game.equip_item(uid, parts[2])
            await self.render_callback(callback, country_scene_png(p.location), f"🗡️ پوشیدی: {get_item(parts[2]).name}", kb.main_menu_keyboard())
            return

        if action == "useitem":
            p, healed = self.game.use_item(uid, parts[2])
            await self.render_callback(callback, country_scene_png(p.location), f"🧃 {get_item(parts[2]).name} مصرف شد (+{healed} سلامت).", kb.main_menu_keyboard())
            return

        if action == "train":
            stat = parts[2]
            p, notes = self.game.train_stat(uid, stat)
            text = "🏋️ آموزش کامل شد." + ("\n" + "\n".join(notes) if notes else "")
            await self.render_callback(callback, country_scene_png(p.location), text, kb.main_menu_keyboard())
            return

        if action == "recoversouls":
            amount = self.game.recover_dropped_souls(uid)
            p = self.game.get_player(uid)
            await self.render_callback(callback, country_scene_png(p.location), f"💸 {amount} سکه خاطره را پس گرفتی!", kb.main_menu_keyboard())
            return

        if action == "groupboss":
            if callback.message.chat.type == "private":
                await self.answer_error(callback, "باس گروهی فقط در گروه کار می‌کند. داخل گروه /groupboss بزن.")
                return
            boss = self.groups.create_group_boss(chat_id, uid)
            self.groups.join_group_boss(chat_id, uid)
            text = f"👥 باس گروهی: {boss['enemy_name']}\n❤️ {boss['hp']}/{boss['max_hp']}"
            await self.render_callback(callback, boss_scene_png(boss["enemy_id"]), text, kb.group_boss_keyboard())
            return

        if action == "groupjoin":
            boss = self.groups.join_group_boss(chat_id, uid)
            text = f"👥 پیوستی! باس: {boss['enemy_name']} — ❤️ {boss['hp']}/{boss['max_hp']}\nشرکت‌کنندگان: {len(boss['participants'])}"
            await self.render_callback(callback, boss_scene_png(boss["enemy_id"]), text, kb.group_boss_keyboard())
            return

        if action == "groupattack":
            summary = self.groups.group_attack(chat_id, uid)
            boss = summary["boss"]
            text = f"⚔️ {summary['player_name']} زد: −{summary['dealt']}\n❤️ باس: {boss['hp']}/{boss['max_hp']}"
            if summary["killed_now"]:
                text += "\n🏆 باس گروهی شکست خورد!"
                for r in summary["rewards"]:
                    text += f"\n🎁 {r['name']}: +{r['xp']} XP، +{r['currency']} سکه"
            await self.render_callback(callback, boss_scene_png(boss["enemy_id"]), text[:1000], kb.group_boss_keyboard())
            return

        await self.answer_error(callback, "این دکمه را نمی‌شناسم.")

    async def dispatch_combat(self, callback: CallbackQuery, parts: list[str]) -> None:
        uid = callback.from_user.id
        sid_prefix = parts[2]
        turn = int(parts[3])
        combat_action = parts[4] if len(parts) > 4 else "attack"
        session = self.game.resume_combat(uid)
        if session is None or not session.session_id.startswith(sid_prefix):
            await self.answer_error(callback, "این مبارزه تمام شده یا معتبر نیست؛ اکتشاف کن.")
            return
        p = self.game.get_player(uid)

        if combat_action == "back":
            await self.show_combat(callback, session)
            return
        if combat_action == "skillmenu":
            names = {s: SKILLS[s].name for s in p.skills}
            rows = kb.skill_keyboard(session.session_id, session.turn, list(p.skills), names)
            # consumables usable mid-fight
            for item_id in list(p.inventory.keys()):
                item = ITEMS[item_id]
                if item.kind == "consumable":
                    rows.insert(-1, [(f"🧃 {item.name}", kb.cb("combat", session.session_id[:12], session.turn, f"item:{item_id}"))])
            await self.render_callback(callback, boss_scene_png(session.enemy_id), combat_text(session, ["✨ یک مهارت انتخاب کن:"]), rows)
            return

        skill_id = None
        item_id = None
        act = combat_action
        if combat_action.startswith("skill:"):
            act, skill_id = "skill", combat_action.split(":", 1)[1]
        elif combat_action.startswith("item:"):
            act, item_id = "item", combat_action.split(":", 1)[1]

        outcome = self.game.combat_action(uid, session.session_id, turn, act, skill_id=skill_id, item_id=item_id)
        lines = list(outcome.lines)
        if outcome.status == "won":
            lines.append(f"🎁 +{outcome.xp_gained} XP، +{outcome.currency_gained} سکه خاطره"
                         + (f"، آیتم: {', '.join(outcome.items_gained)}" if outcome.items_gained else "")
                         + (f"\n⬆️ سطح بالا رفتی! (×{outcome.levels_gained})" if outcome.levels_gained else ""))
            p2 = self.game.get_player(uid)
            await self.render_callback(callback, country_scene_png(p2.location), combat_text(outcome.session, lines), kb.main_menu_keyboard())
            return
        if outcome.status in ("lost", "fled"):
            p2 = self.game.get_player(uid)
            await self.render_callback(callback, country_scene_png(p2.location), combat_text(outcome.session, lines), kb.main_menu_keyboard())
            return
        await self.show_combat(callback, outcome.session, extra_lines=lines)


def build_router(game: GameService, groups: GroupBossService) -> Router:
    return BotUI(game, groups).router()
