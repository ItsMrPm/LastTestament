"""Data registries: characters, countries, enemies, items, quests."""
from .characters import CHARACTERS, CharacterDef, characters_in, get_character
from .countries import COUNTRIES, CountryDef, get_country, neighbors_of
from .enemies import ENEMIES, EnemyDef, get_enemy, spawns_for
from .items import ITEMS, ItemDef, get_item
from .quests import DIALOGUES, QUESTS, QuestDef, dialogue_for, get_quest

__all__ = [
    "CHARACTERS", "CharacterDef", "characters_in", "get_character",
    "COUNTRIES", "CountryDef", "get_country", "neighbors_of",
    "ENEMIES", "EnemyDef", "get_enemy", "spawns_for",
    "ITEMS", "ItemDef", "get_item",
    "DIALOGUES", "QUESTS", "QuestDef", "dialogue_for", "get_quest",
]
