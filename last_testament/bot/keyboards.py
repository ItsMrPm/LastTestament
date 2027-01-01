"""Inline keyboards as plain data (testable without aiogram).

Callback format: ``lt:<action>[:<arg>[:<arg2>]]`` — always ≤ 64 bytes,
which is Telegram's callback_data limit. Combat callbacks embed the
session id prefix and the turn number as an anti-replay token.
"""
from __future__ import annotations

from ..content.quests import StepDef

Row = list[tuple[str, str]]  # [(button text, callback_data)]


def _cb(*parts) -> str:
    data = ":".join(["lt", *[str(p) for p in parts if p != ""]])
    assert len(data.encode("utf-8")) <= 64, f"callback too long: {data!r}"
    return data


cb = _cb  # public alias used by handlers


def main_menu_keyboard() -> list[Row]:
    return [
        [("⚔️ ادامه ماجرا", _cb("menu", "home")), ("🗺️ نقشه و سفر", _cb("menu", "map"))],
        [("🧭 اکتشاف", _cb("explore")), ("🔥 آتش‌بانی", _cb("bonfire"))],
        [("📜 مأموریت‌ها", _cb("menu", "quests")), ("👤 شخصیت", _cb("menu", "char"))],
        [("🎒 کوله‌پشتی", _cb("menu", "inv")), ("🛒 بازار", _cb("menu", "shop"))],
        [("🏋️ آموزش مهارت", _cb("menu", "train")), ("👥 باس گروهی", _cb("groupboss"))],
    ]


def combat_keyboard(session_id: str, turn: int, skills: list[str]) -> list[Row]:
    sid = session_id[:12]
    rows: list[Row] = [
        [("🗡️ حمله", _cb("combat", sid, turn, "attack")), ("🛡️ دفاع", _cb("combat", sid, turn, "defend"))],
        [("💨 جاخالی", _cb("combat", sid, turn, "dodge")), ("✨ مهارت", _cb("combat", sid, turn, "skillmenu"))],
        [("🔍 بررسی دشمن", _cb("combat", sid, turn, "inspect")), ("🏃 فرار", _cb("combat", sid, turn, "flee"))],
    ]
    return rows


def skill_keyboard(session_id: str, turn: int, skill_ids: list[str], skill_names: dict[str, str]) -> list[Row]:
    sid = session_id[:12]
    rows: list[Row] = [[(skill_names.get(sid_, sid_), _cb("combat", sid, turn, f"skill:{sid_}"))] for sid_ in skill_ids]
    rows.append([("↩️ بازگشت", _cb("combat", sid, turn, "back"))])
    return rows


def countries_keyboard(options: list[tuple[str, str, bool]]) -> list[Row]:
    """options: [(country_id, label, unlocked)]"""
    rows: list[Row] = []
    for cid, label, unlocked in options:
        rows.append([(f"{'🗺️' if unlocked else '🔒'} {label}", _cb("travel", cid))])
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def characters_keyboard(characters: list[tuple[str, str]]) -> list[Row]:
    rows: list[Row] = [[(f"💬 {name}", _cb("talk", cid))] for cid, name in characters]
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def quests_keyboard(quest_ids_titles: list[tuple[str, str]]) -> list[Row]:
    rows: list[Row] = [[(f"📜 {title}", _cb("questtalk", qid))] for qid, title in quest_ids_titles]
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def choice_keyboard(quest_id: str, step: StepDef, stage: int) -> list[Row]:
    rows: list[Row] = []
    for option_id, label, _score in step.options:
        rows.append([(label, _cb("choice", quest_id, stage, option_id))])
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def inventory_keyboard(items: list[tuple[str, str, str]]) -> list[Row]:
    """items: [(item_id, label, action equip|use)]"""
    rows: list[Row] = []
    for item_id, label, action in items:
        rows.append([(label, _cb(action, item_id))])
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def shop_keyboard(items: list[tuple[str, str]]) -> list[Row]:
    rows: list[Row] = [[(label, _cb("buy", iid))] for iid, label in items]
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def train_keyboard(stats: list[tuple[str, str, int]]) -> list[Row]:
    rows: list[Row] = [[(f"🏋️ {label} — {cost} سکه", _cb("train", stat))] for stat, label, cost in stats]
    rows.append([("↩️ بازگشت", _cb("menu", "home"))])
    return rows


def group_boss_keyboard() -> list[Row]:
    return [
        [("👥 پیوستن به باس گروهی", _cb("groupjoin")), ("⚔️ حمله گروهی", _cb("groupattack"))],
        [("↩️ بازگشت", _cb("menu", "home"))],
    ]


def to_aiogram_keyboard(rows: list[Row]):
    """Convert plain-data rows to an aiogram InlineKeyboardMarkup."""
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data=data) for text, data in row]
            for row in rows
        ]
    )
