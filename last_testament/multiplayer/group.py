"""Level-2 multiplayer: shared group state.

- Group bosses: one shared HP pool per Telegram group; every member
  fights with their own persistent character. Rewards are paid exactly
  once per participant (reward ledger) and scaled by contribution.
- Collective decisions: a simple persisted poll per group whose result
  can be applied to the global world state (e.g. war stance votes).
- Damoun Barzo (French geometry scientist) is the lore anchor for the
  group-link system; the implementation is in this module.
"""
from __future__ import annotations

import random
import uuid

from ..combat.engine import player_attack_damage
from ..content.enemies import get_enemy
from ..database.repository import Repository
from ..game import inventory as inv
from ..game.engine import GameError, GameService
from ..game.progression import apply_xp


class GroupBossService:
    def __init__(self, repo: Repository, game: GameService, rng: random.Random | None = None):
        self.repo = repo
        self.game = game
        self.rng = rng or random.Random()

    # ---------------- group boss lifecycle ----------------
    def create_group_boss(self, chat_id: int, telegram_id: int, enemy_id: str | None = None) -> dict:
        p = self.game.get_player(telegram_id)
        self.repo.touch_group_member(chat_id, p.telegram_id)
        active = self.repo.active_group_boss(chat_id)
        if active:
            return active
        if enemy_id is None:
            from ..content.countries import get_country

            bosses = get_country(p.location).boss_ids
            if not bosses:
                raise GameError("در این کشور باس گروهی نیست؛ باس را از نقشه انتخاب کن.")
            enemy_id = bosses[0]
        enemy = get_enemy(enemy_id)
        if not enemy.is_boss:
            raise GameError("باس گروهی باید یک باس باشد.")
        boss = {
            "boss_session_id": uuid.uuid4().hex,
            "chat_id": int(chat_id),
            "enemy_id": enemy_id,
            "enemy_name": enemy.name,
            "hp": enemy.max_hp,
            "max_hp": enemy.max_hp,
            "status": "active",
            "created_by": p.telegram_id,
            "participants": {},  # str(telegram_id) -> {name, damage, attacks}
        }
        self.repo.save_group_boss(boss)
        return boss

    def join_group_boss(self, chat_id: int, telegram_id: int) -> dict:
        p = self.game.get_player(telegram_id)
        boss = self.repo.active_group_boss(chat_id)
        if not boss:
            raise GameError("باس گروهی فعالی نیست؛ /groupboss بزن.")
        boss["participants"].setdefault(str(p.telegram_id), {
            "name": p.name, "damage": 0, "attacks": 0,
        })
        self.repo.save_group_boss(boss)
        self.repo.touch_group_member(chat_id, p.telegram_id)
        return boss

    @staticmethod
    def _snapshot_for(game: GameService, p) -> dict:
        return game._snapshot(p)  # same snapshot rules as solo combat

    def group_attack(self, chat_id: int, telegram_id: int) -> dict:
        """One shared-HP strike. Returns a summary dict for the bot UI."""
        p = self.game.get_player(telegram_id)
        boss = self.repo.active_group_boss(chat_id)
        if not boss:
            raise GameError("باس گروهی فعالی نیست.")
        enemy = get_enemy(boss["enemy_id"])
        entry = boss["participants"].setdefault(str(p.telegram_id), {
            "name": p.name, "damage": 0, "attacks": 0,
        })
        snapshot = self._snapshot_for(self.game, p)
        dealt = max(1, player_attack_damage(snapshot, self.rng) - enemy.defense // 2)
        dealt = min(dealt, int(boss["hp"]))
        boss["hp"] = max(0, int(boss["hp"]) - dealt)
        entry["damage"] += dealt
        entry["attacks"] += 1

        summary = {
            "boss": boss,
            "dealt": dealt,
            "player_name": p.name,
            "killed_now": boss["hp"] == 0,
            "rewards": [],
        }
        if boss["hp"] == 0:
            boss["status"] = "defeated"
            summary["rewards"] = self._pay_group_rewards(boss, enemy)
        self.repo.save_group_boss(boss)
        return summary

    def _pay_group_rewards(self, boss: dict, enemy) -> list[dict]:
        total_damage = sum(int(v.get("damage", 0)) for v in boss["participants"].values()) or 1
        paid = []
        for tid_str, entry in boss["participants"].items():
            tid = int(tid_str)
            share = max(0.15, int(entry.get("damage", 0)) / total_damage)
            payload = {
                "xp": int(enemy.xp * share),
                "currency": int(enemy.currency * share),
                "enemy_id": enemy.id,
            }
            if not self.repo.grant_reward_once(boss["boss_session_id"], tid, "group_boss_reward", payload):
                continue
            player = self.repo.get_player(tid)
            if player is None:
                continue
            apply_xp(player, payload["xp"])
            player.currency += payload["currency"]
            if enemy.id not in player.defeated_bosses:
                player.defeated_bosses.append(enemy.id)
            if enemy.drops:
                player.inventory[enemy.drops[0][0]] = player.inventory.get(enemy.drops[0][0], 0) + 1
            self.repo.save_player(player)
            paid.append({"telegram_id": tid, "name": entry.get("name"), **payload})
        return paid

    # ---------------- collective decisions ----------------
    def start_vote(self, chat_id: int, question: str, options: list[str], creator_id: int) -> dict:
        state = self.game.group_state(chat_id)
        state["vote"] = {
            "id": uuid.uuid4().hex,
            "question": question,
            "options": list(options),
            "votes": {},  # str(user) -> option
            "created_by": creator_id,
            "open": True,
        }
        self.game._save_group(chat_id, state)
        return state["vote"]

    def cast_vote(self, chat_id: int, telegram_id: int, option: str) -> dict:
        state = self.game.group_state(chat_id)
        vote = state.get("vote")
        if not vote or not vote.get("open"):
            raise GameError("رأی‌گیری بازی نیست.")
        if option not in vote["options"]:
            raise GameError("گزینه نامعتبر است.")
        vote["votes"][str(telegram_id)] = option
        self.game._save_group(chat_id, state)
        return self.tally(chat_id)

    def tally(self, chat_id: int) -> dict:
        state = self.game.group_state(chat_id)
        vote = state.get("vote") or {}
        counts = {o: 0 for o in vote.get("options", [])}
        for opt in vote.get("votes", {}).values():
            if opt in counts:
                counts[opt] += 1
        winner = max(counts, key=counts.get) if counts and any(counts.values()) else None
        return {"counts": counts, "winner": winner, "total": sum(counts.values()), "vote": vote}

    def close_vote_apply_to_world(self, chat_id: int) -> dict:
        """Apply a closed vote to the global war scores when applicable."""
        result = self.tally(chat_id)
        state = self.game.group_state(chat_id)
        if state.get("vote"):
            state["vote"]["open"] = False
            self.game._save_group(chat_id, state)
        winner = result["winner"]
        if winner in ("europe", "japan", "peace", "neutral"):
            ws = self.game.world_state()
            ws.apply_faction_choice(winner)
            self.game._save_world(ws)
            self.repo.log_decision(None, chat_id, "group_vote", winner, {"counts": result["counts"]})
            result["world"] = ws.to_dict()
        return result
