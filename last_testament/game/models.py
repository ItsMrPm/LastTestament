"""Persistent player model. Serialised wholesale to ``players.data_json``
so a bot restart (or a group change) never loses progress."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Player:
    telegram_id: int
    name: str
    level: int = 1
    xp: int = 0
    currency: int = 0  # «سکهٔ خاطره» — fictional in-game currency only
    hp: int = 70
    strength: int = 5   # تهاجمی (آموزش تسلا)
    defense: int = 5    # دفاعی (آموزش نیوتن)
    intellect: int = 5  # هوش (آموزش انیشتین)
    faith: int = 5      # ایمان (آموزش زرتشت)
    charisma: int = 5   # کاریزما (مسابقه تعریف از محمد با امام علی، دیپلماسی)
    location: str = "persia"
    bonfire_location: str = "persia"
    weapon_id: str = "novice_blade"
    armor_id: str = "traveler_cloak"
    inventory: dict[str, int] = field(default_factory=dict)
    skills: list[str] = field(default_factory=list)
    visited_locations: list[str] = field(default_factory=lambda: ["persia"])
    quest_progress: dict[str, dict] = field(default_factory=dict)
    completed_quests: list[str] = field(default_factory=list)
    defeated_bosses: list[str] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)
    relationships: dict[str, int] = field(default_factory=dict)
    achievements: list[str] = field(default_factory=list)
    dropped_souls: int = 0
    dropped_location: str | None = None
    faction: str | None = None  # europe | japan | peace | neutral
    counters: dict[str, int] = field(default_factory=dict)
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    @property
    def stats(self) -> dict[str, int]:
        return {
            "strength": self.strength,
            "defense": self.defense,
            "intellect": self.intellect,
            "faith": self.faith,
            "charisma": self.charisma,
        }

    def to_dict(self) -> dict:
        data = asdict(self)
        data["updated_at"] = _now()
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Player":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        clean = {k: v for k, v in data.items() if k in known}
        return cls(**clean)

    def touch(self) -> None:
        self.updated_at = _now()
