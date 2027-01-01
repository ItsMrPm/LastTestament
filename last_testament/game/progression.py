"""Levelling, derived stats and the skill registry.

Teacher mapping required by the design doc:
تسلا → قدرت تهاجمی | نیوتن → دفاع | انیشتین → هوش | زرتشت → ایمان
"""
from __future__ import annotations

from dataclasses import dataclass

from .models import Player

# stat -> teacher character id (see content/characters.py)
STAT_TEACHER = {
    "strength": "tesla",
    "defense": "newton",
    "intellect": "einstein",
    "faith": "zoroaster",
    # Charisma is practised in the praise contest with Imam Ali (see quests).
    "charisma": "imam_ali",
}


def xp_to_next(level: int) -> int:
    return int(80 * (level ** 1.35)) + 40


def max_hp(level: int, strength: int) -> int:
    return 60 + level * 12 + strength * 2


def max_stamina(level: int, defense: int) -> int:
    return 50 + level * 6 + defense * 2


def player_max_hp(p: Player) -> int:
    return max_hp(p.level, p.strength)


def player_max_stamina(p: Player) -> int:
    return max_stamina(p.level, p.defense)


def apply_xp(p: Player, gained: int) -> int:
    """Grant XP; returns levels gained. Level-up restores 50% HP."""
    if gained < 0:
        raise ValueError("xp gain cannot be negative")
    p.xp += gained
    levels = 0
    while p.xp >= xp_to_next(p.level):
        p.xp -= xp_to_next(p.level)
        p.level += 1
        levels += 1
    if levels:
        p.hp = min(player_max_hp(p), p.hp + player_max_hp(p) // 2)
    if p.hp <= 0 and levels:
        p.hp = 1
    return levels


def train_cost(current_stat: int) -> int:
    return 40 + current_stat * 25


@dataclass(frozen=True)
class SkillDef:
    id: str
    name: str
    description: str
    stamina_cost: int
    required_level: int = 1

    def __post_init__(self):
        assert 0 <= self.stamina_cost <= 100


SKILLS: dict[str, SkillDef] = {
    s.id: s
    for s in [
        SkillDef("power_strike", "ضربه قدرتمند", "حمله‌ای سنگین؛ ۱۶۰٪ آسیب عادی اما استقامت‌بر.", 25),
        SkillDef("shield_wall", "دیوار سپر", "دفاع کامل این نوبت + کمی ترمیم (آموزش نیوتن).", 20, 2),
        SkillDef("mind_bolt", "پرتوی ذهن", "آسیب هوش‌محور که از دفاع دشمن عبور می‌کند (آموزش انیشتین).", 25, 3),
        SkillDef("prayer_of_dawn", "دعای سحر", "ترمیم سلامت بر پایه ایمان (آموزش زرتشت).", 30, 2),
        SkillDef("rally", "انگیزش", "اگر متحد همراهت باشد، آسیب او بیشتر می‌شود؛ وگرنه روحیه دشمن را می‌شکند.", 20),
        SkillDef("tesla_overcharge", "شارژ تسلا", "ضربه تهاجمی پیشرفته با شوک زنجیره‌ای (آموزش تسلا).", 35, 4),
    ]
}

DEFAULT_SKILLS = ["power_strike", "rally"]


def unlock_skill(p: Player, skill_id: str) -> bool:
    if skill_id not in SKILLS:
        raise KeyError(f"unknown skill {skill_id!r}")
    if skill_id in p.skills:
        return False
    p.skills.append(skill_id)
    return True
