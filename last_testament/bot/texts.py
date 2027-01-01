"""Persian UI strings & message formatting (kept out of handlers)."""
from __future__ import annotations

from ..combat.engine import CombatSession, describe_intent
from ..content.countries import get_country
from ..content.enemies import get_enemy
from ..content.items import get_item
from ..game import inventory as inv
from ..game.models import Player
from ..game.progression import player_max_stamina, xp_to_next


def welcome_text(p: Player, created: bool) -> str:
    country = get_country(p.location)
    head = "🌑 به Convergence خوش آمدی، وارث وصیت‌نامه." if created else "🕯️ برگشتی؛ وصیت‌نامه منتظرت بود."
    return (
        f"{head}\n\n"
        f"👤 {p.name} — سطح {p.level} | ❤️ {p.hp}/{inv.effective_max_hp(p)} | 🪙 سکه خاطره: {p.currency}\n"
        f"📍 مکان: {country.name_fa} — {country.bonfire_name}\n\n"
        "هدف از روز اول روشن است: امید دانا را پیدا کن و شکست بده. "
        "اما راه از ایران، ژاپنِ نیما شیرپور، پاریسِ لینکلن و ده‌ها آدم عجیب دیگر می‌گذرد.\n\n"
        "با دکمه‌ها بازی کن؛ دستور متنی لازم نیست."
    )


def player_card(p: Player) -> str:
    weapon = get_item(p.weapon_id).name if p.weapon_id in _item_names() else p.weapon_id
    armor = get_item(p.armor_id).name if p.armor_id in _item_names() else p.armor_id
    return (
        f"👤 {p.name}\n"
        f"🏅 سطح {p.level} | XP {p.xp}/{xp_to_next(p.level)}\n"
        f"❤️ سلامت {p.hp}/{inv.effective_max_hp(p)} | ⚡ استقامت {player_max_stamina(p)} | 🪙 {p.currency} سکه خاطره\n"
        f"💪 قدرت {p.strength} (تسلا) | 🛡️ دفاع {p.defense} (نیوتن) | 🧠 هوش {p.intellect} (انیشتین)\n"
        f"🌅 ایمان {p.faith} (زرتشت) | 🎤 کاریزما {p.charisma}\n"
        f"🗡️ سلاح: {weapon} | 🥋 زره: {armor}\n"
        f"📍 {get_country(p.location).name_fa} | 🔥 آتش‌بانی: {get_country(p.bonfire_location).name_fa}\n"
        f"✅ مأموریت کامل: {len(p.completed_quests)} | 🏆 دستاورد: {len(p.achievements)} | 👑 جناح جنگ: {p.faction or 'تصمیم نگرفته'}"
        + (f"\n💸 سکه افتاده در {get_country(p.dropped_location).name_fa if p.dropped_location else '—'}: {p.dropped_souls} (برگرد و بردار)" if p.dropped_souls else "")
    )


def _item_names() -> set[str]:
    from ..content.items import ITEMS

    return set(ITEMS.keys())


def combat_text(session: CombatSession, extra_lines: list[str] | None = None) -> str:
    enemy = get_enemy(session.enemy_id)
    intent = describe_intent(session)
    lines = extra_lines or []
    body = (
        (("\n".join(lines) + "\n\n") if lines else "")
        + f"⚔️ {session.player_name} (نوبت {session.turn + 1}) در برابر {enemy.name}\n"
        f"❤️ تو: {session.player_hp} | ⚡ استقامت: {session.stamina}/{session.max_stamina}\n"
        f"👹 دشمن: {session.enemy_hp}/{enemy.max_hp}\n\n"
        f"👀 حرکت بعدی دشمن: {intent['telegraph']}"
    )
    if intent.get("counter_hint"):
        body += f"\n🔍 الگوی واقعی: {intent['name']} — {intent['counter_hint']}"
    if session.ally_id == "dio":
        body += "\n🎸 دیو کنارت است و گاهی ضربه می‌زند."
    body += "\n\nحمله / دفاع / جاخالی / مهارت / بررسی دشمن / فرار"
    # Telegram photo caption limit is 1024 chars.
    return body[:1000]


def inventory_text(p: Player) -> str:
    if not p.inventory:
        return "🎒 کوله‌ات خالی است."
    rows = []
    for item_id, qty in sorted(p.inventory.items()):
        item = get_item(item_id)
        rows.append(f"• {item.name} ×{qty} — {item.description}")
    return "🎒 کوله‌پشتی:\n" + "\n".join(rows)


def help_text() -> str:
    return (
        "🌑 The Last Testament — راهنما\n\n"
        "• /start — شروع یا ادامه بازی (پیشرفتت دائمی است، حتی اگر از گروه بیایی بیرون)\n"
        "• /menu — منوی تصویری بازی\n"
        "• /groupboss — ساخت/نمایش باس گروهی (فقط در گروه)\n"
        "• /help — همین راهنما\n\n"
        "در مبارزه: الگوی دشمن را بشناس. ضربه سنگین = جاخالی، ضربه تند = دفاع، "
        "فریب = اول بررسی کن. باس‌ها فاز دارند.\n"
        "بمیری؟ سکه‌هایت همان‌جا می‌افتد؛ برگرد آتش‌بانی، دوباره برو همان‌جا و برشان دار.\n\n"
        "نکته گروه: برای اینکه دستورها در گروه دیده شود، در BotFather گزینه Privacy گروه را خاموش کن (Group Privacy = Off)، وگرنه فقط دکمه‌ها کار می‌کنند."
    )
