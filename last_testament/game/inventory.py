"""Inventory / equipment helpers operating on a Player."""
from __future__ import annotations

from ..content.items import get_item
from .models import Player
from .progression import player_max_hp


class InventoryError(ValueError):
    pass


def add_item(p: Player, item_id: str, qty: int = 1) -> None:
    get_item(item_id)  # validate
    if qty <= 0:
        raise InventoryError("quantity must be positive")
    p.inventory[item_id] = p.inventory.get(item_id, 0) + qty


def remove_item(p: Player, item_id: str, qty: int = 1) -> None:
    have = p.inventory.get(item_id, 0)
    if have < qty:
        raise InventoryError(f"not enough {item_id!r}: have {have}, need {qty}")
    if have == qty:
        p.inventory.pop(item_id, None)
    else:
        p.inventory[item_id] = have - qty


def count_item(p: Player, item_id: str) -> int:
    return p.inventory.get(item_id, 0)


def equip(p: Player, item_id: str) -> str:
    item = get_item(item_id)
    if item.kind not in ("weapon", "armor"):
        raise InventoryError(f"{item_id!r} is not equippable")
    if count_item(p, item_id) < 1:
        raise InventoryError(f"you do not own {item_id!r}")
    slot = "weapon_id" if item.kind == "weapon" else "armor_id"
    setattr(p, slot, item_id)
    return slot


def equipped_bonuses(p: Player) -> dict[str, int]:
    total = {"attack": 0, "defense": 0, "max_hp_bonus": 0}
    for slot in (p.weapon_id, p.armor_id):
        try:
            it = get_item(slot)
        except KeyError:
            continue
        total["attack"] += it.attack
        total["defense"] += it.defense
        total["max_hp_bonus"] += it.max_hp_bonus
    return total


def effective_max_hp(p: Player) -> int:
    return player_max_hp(p) + equipped_bonuses(p)["max_hp_bonus"]


def use_consumable(p: Player, item_id: str) -> int:
    """Use a healing consumable outside combat. Returns HP restored."""
    item = get_item(item_id)
    if item.kind != "consumable":
        raise InventoryError(f"{item_id!r} cannot be used like that")
    remove_item(p, item_id, 1)
    before = p.hp
    p.hp = min(effective_max_hp(p), p.hp + item.heal)
    return p.hp - before


def buy(p: Player, item_id: str) -> None:
    item = get_item(item_id)
    if item.price <= 0:
        raise InventoryError(f"{item_id!r} is not for sale")
    if p.currency < item.price:
        raise InventoryError("not enough سکه خاطره")
    p.currency -= item.price
    add_item(p, item_id, 1)


def sell(p: Player, item_id: str) -> int:
    item = get_item(item_id)
    price = max(1, item.price // 2) if item.price else 10
    remove_item(p, item_id, 1)
    p.currency += price
    return price
