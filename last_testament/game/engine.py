"""GameService — all rules that mutate persistent state.

The Telegram layer (bot/) is a thin adapter over this service; the CLI
and the tests use the same service, so game rules are testable with no
Telegram token and no network.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from ..combat.engine import (
    CombatSession,
    TurnResult,
    create_combat,
    resolve_action,
)
from ..content.characters import CHARACTERS, get_character
from ..content.countries import COUNTRIES, get_country, neighbors_of
from ..content.enemies import get_enemy, spawns_for
from ..content.items import get_item
from ..content.quests import QUESTS, dialogue_for, get_quest
from ..database.repository import Repository
from ..world.state import WorldState
from . import inventory as inv
from .models import Player
from .progression import (
    DEFAULT_SKILLS,
    STAT_TEACHER,
    apply_xp,
    train_cost,
    unlock_skill,
)


class GameError(ValueError):
    pass


@dataclass
class ExploreResult:
    kind: str  # encounter | find | rest_site
    text: str
    session: CombatSession | None = None
    enemy_id: str | None = None


@dataclass
class TalkResult:
    lines: list[tuple[str, str]]
    started_quests: list[str] = field(default_factory=list)
    completed_quests: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ChoiceResult:
    accepted: bool
    text: str
    score: int = 0
    completed_quests: list[str] = field(default_factory=list)
    effects: dict = field(default_factory=dict)


@dataclass
class CombatOutcome:
    session: CombatSession
    result: TurnResult | None
    lines: list[str]
    status: str
    xp_gained: int = 0
    currency_gained: int = 0
    items_gained: list[str] = field(default_factory=list)
    levels_gained: int = 0


class GameService:
    def __init__(self, repo: Repository, rng: random.Random | None = None):
        self.repo = repo
        self.rng = rng or random.Random()

    # ---------------- players ----------------
    def register_player(self, telegram_id: int, name: str) -> tuple[Player, bool]:
        """Idempotent registration: re-/start never resets progress."""
        existing = self.repo.get_player(int(telegram_id))
        if existing is not None:
            return existing, False
        p = Player(telegram_id=int(telegram_id), name=(name or "وارث وصیت‌نامه").strip() or "وارث وصیت‌نامه")
        p.hp = inv.effective_max_hp(p)
        for skill in DEFAULT_SKILLS:
            unlock_skill(p, skill)
        inv.add_item(p, "novice_blade", 1)
        inv.add_item(p, "traveler_cloak", 1)
        inv.add_item(p, "bread_meal", 2)
        p.currency = 50
        self._start_quest(p, "main_prologue")
        self.repo.save_player(p)
        return p, True

    def get_player(self, telegram_id: int) -> Player:
        p = self.repo.get_player(int(telegram_id))
        if p is None:
            raise GameError("player not registered; use /start first")
        return p

    def _save(self, p: Player) -> Player:
        self.repo.save_player(p)
        return p

    # ---------------- world helpers ----------------
    def world_state(self) -> WorldState:
        return WorldState.from_dict(self.repo.get_state("global", {}))

    def _save_world(self, ws: WorldState) -> None:
        self.repo.save_state("global", ws.to_dict())

    def group_state(self, chat_id: int) -> dict:
        return self.repo.get_state(f"group:{chat_id}", {})

    def _save_group(self, chat_id: int, data: dict) -> None:
        self.repo.save_state(f"group:{chat_id}", data)

    # ---------------- bonfire / travel ----------------
    def rest_at_bonfire(self, telegram_id: int, chat_id: int | None = None) -> Player:
        p = self.get_player(telegram_id)
        p.bonfire_location = p.location
        if p.location not in p.visited_locations:
            p.visited_locations.append(p.location)
        p.hp = inv.effective_max_hp(p)
        ws = self.world_state()
        advanced = ws.ambient_tick()
        self._save_world(ws)
        self._progress_quests(p, "rest")
        self._save(p)
        if chat_id is not None:
            self.repo.touch_group_member(chat_id, p.telegram_id)
        return p

    def travel(self, telegram_id: int, country_id: str) -> tuple[Player, list[str]]:
        p = self.get_player(telegram_id)
        country = get_country(country_id)
        if country_id == p.location:
            raise GameError("already there")
        neighbor_ids = [c.id for c in neighbors_of(p.location)]
        is_visited_bonfire = country_id in p.visited_locations and country_id in (
            p.bonfire_location,
        ) or country_id in p.visited_locations
        if country_id not in neighbor_ids and not is_visited_bonfire:
            raise GameError("no road there from here; travel through neighbouring countries or to a visited bonfire")
        if not country.is_unlocked_for(p):
            raise GameError(f"{country.name_fa} is locked for now ({self._lock_reason(country, p)})")
        p.location = country_id
        if country_id not in p.visited_locations:
            p.visited_locations.append(country_id)
        notes = self._progress_quests(p, "travel", country_id=country_id)
        self._save(p)
        return p, notes

    def _lock_reason(self, country, p: Player) -> str:
        u = country.unlock
        bits = []
        if "level" in u:
            bits.append(f"نیازمند سطح {u['level']} (تو سطح {p.level} هستی)")
        if "boss" in u and u["boss"] not in p.defeated_bosses:
            bits.append("ابتدا باس مربوطه را شکست بده")
        if "quest" in u:
            bits.append("مأموریت مربوطه را جلو ببر")
        return "؛ ".join(bits) or "قفل است"

    def travel_options(self, telegram_id: int) -> list[dict]:
        p = self.get_player(telegram_id)
        here = {c.id for c in neighbors_of(p.location)}
        options = []
        for cid, country in COUNTRIES.items():
            if cid == p.location:
                continue
            reachable_by_road = cid in here
            reachable_by_bonfire = cid in p.visited_locations
            if not (reachable_by_road or reachable_by_bonfire):
                continue
            options.append({
                "country": country,
                "unlocked": country.is_unlocked_for(p),
                "via": "bonfire" if reachable_by_bonfire and not reachable_by_road else "road",
                "reason": "" if country.is_unlocked_for(p) else self._lock_reason(country, p),
            })
        return options

    # ---------------- exploration & combat ----------------
    def _snapshot(self, p: Player) -> dict:
        bonuses = inv.equipped_bonuses(p)
        from .progression import player_max_stamina

        return {
            "level": p.level,
            "strength": p.strength,
            "defense": p.defense,
            "intellect": p.intellect,
            "faith": p.faith,
            "charisma": p.charisma,
            "hp": p.hp,
            "max_hp": inv.effective_max_hp(p),
            "max_stamina": player_max_stamina(p),
            "attack_bonus": bonuses["attack"],
            "defense_bonus": bonuses["defense"],
            "skills": list(p.skills),
        }

    def explore(self, telegram_id: int, rng: random.Random | None = None) -> ExploreResult:
        rng = rng or self.rng
        p = self.get_player(telegram_id)
        if rng.random() < 0.12:
            found = rng.choice([20, 35, 50])
            p.currency += found
            self._save(p)
            return ExploreResult("find", f"در خرابه‌ها {found} سکه خاطره پیدا کردی.")
        spawns = spawns_for(p.location)
        if not spawns:
            return ExploreResult("rest_site", "اینجا امن است؛ فقط باد و خاطره. (آتش‌بانی کن یا به کشور همسایه برو.)")
        enemy = rng.choice(spawns)
        session = create_combat(
            player_id=p.telegram_id, player_name=p.name, snapshot=self._snapshot(p),
            enemy_id=enemy.id, rng=rng,
        )
        self.repo.save_combat_session(session.to_dict())
        return ExploreResult("encounter", f"{enemy.name} سد راهت شد!", session=session, enemy_id=enemy.id)

    def start_boss(self, telegram_id: int, enemy_id: str) -> CombatSession:
        p = self.get_player(telegram_id)
        enemy = get_enemy(enemy_id)
        if enemy_id == "genghis_sleeping":
            raise GameError("چنگیز خواب است؛ با او مثل باس نجنگ. انتخاب بیدارکردنش در مأموریت جنگ اروپاست.")
        if enemy.country_id != p.location:
            raise GameError(f"{enemy.name} این‌جا نیست؛ در {get_country(enemy.country_id).name_fa} است.")
        session = create_combat(
            player_id=p.telegram_id, player_name=p.name, snapshot=self._snapshot(p),
            enemy_id=enemy_id, rng=self.rng,
        )
        self.repo.save_combat_session(session.to_dict())
        return session

    def resume_combat(self, telegram_id: int) -> CombatSession | None:
        data = self.repo.active_session_for_player(int(telegram_id))
        return CombatSession.from_dict(data) if data else None

    def combat_action(
        self,
        telegram_id: int,
        session_id: str,
        expected_turn: int,
        action: str,
        *,
        skill_id: str | None = None,
        item_id: str | None = None,
        rng: random.Random | None = None,
    ) -> CombatOutcome:
        """Apply one combat turn. ``expected_turn`` + reward ledger make
        duplicate Telegram callbacks harmless (applied at most once)."""
        rng = rng or self.rng
        p = self.get_player(telegram_id)
        raw = self.repo.get_combat_session(session_id)
        if raw is None:
            raise GameError("combat session not found (it may have expired)")
        session = CombatSession.from_dict(raw)
        if session.player_id != p.telegram_id:
            raise GameError("this fight belongs to another player")

        item_heal = 0
        if action == "item":
            if not item_id:
                raise GameError("item_id required for item action")
            item = get_item(item_id)
            if item.kind != "consumable":
                raise GameError("that item cannot be used in combat")
            # only consume after we know the turn is valid: peek consumption
            # is done after resolve succeeds below via flag
            item_heal = item.heal

        # resolve_action validates expected_turn (StaleTurnError if replayed)
        result = resolve_action(
            session, action, rng,
            skill_id=skill_id, item_heal=item_heal, expected_turn=expected_turn,
        )
        if action == "item":
            inv.remove_item(p, item_id, 1)  # type: ignore[arg-type]
        self.repo.save_combat_session(session.to_dict())

        outcome = CombatOutcome(session=session, result=result, lines=list(result.lines), status=session.status)
        if session.status == "active":
            p.hp = max(1, session.player_hp)
            self._save(p)
            return outcome

        # finished — apply consequences exactly once
        p.hp = session.player_hp
        if session.status == "won" and session.reward:
            claimed = self.repo.grant_reward_once(session.session_id, p.telegram_id, "combat_reward", session.reward)
            if claimed:
                outcome.xp_gained = int(session.reward.get("xp", 0))
                outcome.currency_gained = int(session.reward.get("currency", 0))
                outcome.items_gained = list(session.reward.get("items", []))
                outcome.levels_gained = apply_xp(p, outcome.xp_gained)
                p.currency += outcome.currency_gained
                for iid in outcome.items_gained:
                    inv.add_item(p, iid, 1)
                enemy = get_enemy(session.enemy_id)
                if enemy.is_boss and enemy.id not in p.defeated_bosses:
                    p.defeated_bosses.append(enemy.id)
                if enemy.id == "obama":
                    # fiction twist recorded as a defeated boss once
                    pass
                notes = self._progress_quests(p, "battle_win", enemy_id=enemy.id)
                outcome.lines.extend(notes)
                self._check_achievements(p)
        elif session.status == "lost":
            claimed = self.repo.grant_reward_once(session.session_id, p.telegram_id, "death_penalty", {})
            if claimed:
                p.dropped_souls = p.currency
                p.dropped_location = p.location
                p.currency = 0
                p.location = p.bonfire_location
                p.hp = inv.effective_max_hp(p)
                outcome.lines.append(
                    f"💀 در آتش‌بانیِ {get_country(p.bonfire_location).name_fa} بیدار شدی. "
                    f"{p.dropped_souls} سکه خاطره در {get_country(session.country_id or p.location).name_fa} افتاده؛ برگرد و برش دار."
                )
        elif session.status == "fled":
            p.hp = max(1, session.player_hp)
        self._save(p)
        return outcome

    def recover_dropped_souls(self, telegram_id: int) -> int:
        p = self.get_player(telegram_id)
        if p.dropped_souls <= 0:
            return 0
        if p.location != p.dropped_location:
            raise GameError(f"سکه‌های افتاده در {get_country(p.dropped_location or p.location).name_fa} است.")
        amount = p.dropped_souls
        p.currency += amount
        p.dropped_souls = 0
        p.dropped_location = None
        self._save(p)
        return amount

    # ---------------- inventory / shop / training ----------------
    def buy_item(self, telegram_id: int, item_id: str) -> Player:
        p = self.get_player(telegram_id)
        inv.buy(p, item_id)
        return self._save(p)

    def sell_item(self, telegram_id: int, item_id: str) -> Player:
        p = self.get_player(telegram_id)
        inv.sell(p, item_id)
        return self._save(p)

    def equip_item(self, telegram_id: int, item_id: str) -> Player:
        p = self.get_player(telegram_id)
        inv.equip(p, item_id)
        p.hp = min(p.hp, inv.effective_max_hp(p))
        return self._save(p)

    def use_item(self, telegram_id: int, item_id: str) -> tuple[Player, int]:
        p = self.get_player(telegram_id)
        healed = inv.use_consumable(p, item_id)
        return self._save(p), healed

    def train_stat(self, telegram_id: int, stat: str) -> tuple[Player, list[str]]:
        p = self.get_player(telegram_id)
        if stat not in STAT_TEACHER:
            raise GameError(f"unknown stat {stat!r}")
        teacher_id = STAT_TEACHER[stat]
        teacher = get_character(teacher_id)
        if p.location != teacher.country_id:
            raise GameError(f"برای آموزش {stat} پیش {teacher.name_fa} در {get_country(teacher.country_id).name_fa} برو.")
        current = getattr(p, stat)
        cost = train_cost(current)
        if p.currency < cost:
            raise GameError(f"هزینه آموزش {cost} سکه خاطره است.")
        p.currency -= cost
        setattr(p, stat, current + 1)
        notes: list[str] = []
        # Advanced skills taught by masters at stat milestones
        milestones = {
            ("strength", 8): "tesla_overcharge",
            ("defense", 12): "shield_wall",
            ("intellect", 12): "mind_bolt",
            ("faith", 12): "prayer_of_dawn",
        }
        skill = milestones.get((stat, getattr(p, stat)))
        if skill and unlock_skill(p, skill):
            notes.append(f"✨ مهارت جدید آموختی: {skill}")
        notes.extend(self._progress_quests(p, "train", stat=stat))
        return self._save(p), notes

    # ---------------- quests / dialogue ----------------
    def _start_quest(self, p: Player, quest_id: str) -> bool:
        if quest_id in p.completed_quests or quest_id in p.quest_progress:
            return False
        p.quest_progress[quest_id] = {"stage": 0, "choices": {}, "started_at": p.location}
        return True

    def _complete_quest(self, p: Player, quest_id: str, notes: list[str]) -> None:
        q = get_quest(quest_id)
        if quest_id in p.completed_quests:
            return
        p.completed_quests.append(quest_id)
        p.quest_progress.pop(quest_id, None)
        if q.reward_xp:
            apply_xp(p, q.reward_xp)
        p.currency += q.reward_currency
        for iid in q.reward_items:
            inv.add_item(p, iid, 1)
        if q.achievement:
            self._grant_achievement(p, q.achievement)
        notes.append(
            f"✅ مأموریت کامل شد: {q.title}"
            + (f" (+{q.reward_xp} XP)" if q.reward_xp else "")
            + (f" (+{q.reward_currency} سکه)" if q.reward_currency else "")
        )

    def _grant_achievement(self, p: Player, achievement: str) -> bool:
        if achievement in p.achievements:
            return False
        p.achievements.append(achievement)
        return True

    def _check_achievements(self, p: Player) -> None:
        if "jesus_first" in p.defeated_bosses:
            self._grant_achievement(p, "first_boss")
        if p.level >= 10:
            self._grant_achievement(p, "level_10")
        bad = sum(1 for d in p.decisions if d.get("quality") == "bad")
        if bad >= 3:
            self._grant_achievement(p, "cyrus_disappointed")
            self._adjust_relationship(p, "cyrus", -10)

    def _adjust_relationship(self, p: Player, character_id: str, delta: int) -> None:
        p.relationships[character_id] = max(-100, min(100, p.relationships.get(character_id, 0) + delta))

    def _current_step(self, p: Player, quest_id: str):
        prog = p.quest_progress.get(quest_id)
        if not prog:
            return None, None
        q = get_quest(quest_id)
        stage = int(prog.get("stage", 0))
        if stage >= len(q.steps):
            return q, None
        return q, q.steps[stage]

    def _advance(self, p: Player, quest_id: str, notes: list[str]) -> None:
        prog = p.quest_progress.get(quest_id)
        if not prog:
            return
        prog["stage"] = int(prog.get("stage", 0)) + 1
        q = get_quest(quest_id)
        if prog["stage"] >= len(q.steps):
            self._complete_quest(p, quest_id, notes)
        else:
            notes.append(f"▶️ {q.title}: {q.steps[prog['stage']].text}")

    def _progress_quests(self, p: Player, event: str, **kw) -> list[str]:
        notes: list[str] = []
        for quest_id in list(p.quest_progress.keys()):
            q, step = self._current_step(p, quest_id)
            if step is None:
                continue
            matched = False
            if event == "talk" and step.kind == "talk" and step.target == kw.get("character_id"):
                matched = True
            elif event == "travel" and step.kind == "travel" and step.target == kw.get("country_id"):
                matched = True
            elif event == "battle_win" and step.kind == "battle" and step.target == kw.get("enemy_id"):
                matched = True
            elif event == "train" and step.kind == "train" and step.target == kw.get("stat"):
                matched = True
            elif event == "rest" and step.kind == "rest":
                matched = True
            elif event == "collect" and step.kind == "collect":
                need = step.qty
                if inv.count_item(p, step.target) >= need:
                    matched = True
            if matched:
                self._advance(p, quest_id, notes)
        return notes

    def talk_to(self, telegram_id: int, character_id: str, chat_id: int | None = None) -> TalkResult:
        p = self.get_player(telegram_id)
        character = get_character(character_id)
        if character.country_id != p.location:
            raise GameError(f"{character.name_fa} در {get_country(character.country_id).name_fa} است، نه این‌جا.")
        started: list[str] = []
        # Auto-offer quests: any quest given here, or whose first step is
        # talking to this character (e.g. Sandy starts at Lincoln's bakery).
        for q in QUESTS.values():
            if q.id in p.quest_progress or q.id in p.completed_quests:
                continue
            first = q.steps[0] if q.steps else None
            if q.giver_id == character_id or (first and first.kind == "talk" and first.target == character_id):
                if self._start_quest(p, q.id):
                    started.append(q.id)
        # Special recurring gag: Mojtaba is never here.
        notes: list[str] = []
        if character_id == "mojtaba_khamenei":
            seen = p.counters.get("mojtaba_sites", 0)
            sites = p.counters.setdefault("mojtaba_seen_in", {})
            if isinstance(sites, dict) and p.location not in sites:
                if isinstance(sites, dict):
                    sites[p.location] = True
                p.counters["mojtaba_sites"] = seen + 1
                notes.append(f"صندلی خالیِ شماره {seen + 1}... باز هم مجتبی نیست.")
            else:
                notes.append("باز هم صندلی خالی. مجتبی هیچ‌وقت این‌جا نیست.")
        # Resolve the active quest this talk belongs to (for dialogue choice).
        active_q = None
        for qid in list(p.quest_progress.keys()):
            _, step = self._current_step(p, qid)
            if step and step.kind == "talk" and step.target == character_id:
                active_q = qid
                break
        lines = dialogue_for(character_id, active_q)
        if not lines:
            lines = [(character.name_fa, character.description or f"{character.name_fa}: «{character.role}»")]
        completed_before = set(p.completed_quests)
        progress_notes = self._progress_quests(p, "talk", character_id=character_id)
        # collect-steps may complete on talk (you brought the item while chatting)
        extra = self._progress_quests(p, "collect")
        notes.extend(progress_notes)
        notes.extend(extra)
        completed = [q for q in p.completed_quests if q not in completed_before]
        self._adjust_relationship(p, character_id, 1)
        if chat_id is not None:
            self.repo.touch_group_member(chat_id, p.telegram_id)
        self._save(p)
        return TalkResult(lines=lines, started_quests=started, completed_quests=completed, notes=notes)

    def choose_option(self, telegram_id: int, quest_id: str, option_id: str, rng: random.Random | None = None) -> ChoiceResult:
        rng = rng or self.rng
        p = self.get_player(telegram_id)
        q, step = self._current_step(p, quest_id)
        if q is None or step is None or step.kind != "choice":
            raise GameError("این مأموریت در مرحله انتخاب نیست.")
        options = {o[0]: o for o in step.options}
        if option_id not in options:
            raise GameError(f"unknown option {option_id!r} for quest {quest_id}")
        _, label, score = options[option_id]
        prog = p.quest_progress[quest_id]
        prog.setdefault("choices", {})[str(prog.get("stage", 0))] = option_id
        effects: dict = {}

        # Quest-specific fictional consequences (no real money anywhere):
        if quest_id == "main_europe_war":
            ws = self.world_state()
            mapping = {
                "support_europe": "europe",
                "support_japan": "japan",
                "work_for_peace": "peace",
                "stay_neutral": "neutral",
            }
            faction = mapping[option_id]
            p.faction = faction
            ws.apply_faction_choice(faction)
            if faction == "japan" and ws.war_stage < 2:
                ws.advance_war(2)
            self._save_world(ws)
            self.repo.log_decision(p.telegram_id, None, "europe_war_stance", faction, {"quest": quest_id})
            effects["faction"] = faction
            effects["war_stage"] = ws.war_stage
        elif quest_id == "side_trump_bet":
            # Fictional prediction mini-game with in-game coins only.
            if score >= 1:
                p.currency += 60
                effects["bet"] = "+60 سکه خاطره (شرط‌بندی خیالی، بدون پول واقعی)"
            else:
                p.currency = max(0, p.currency - 20)
                effects["bet"] = "−20 سکه خاطره (شرط‌بندی خیالی)"
        elif quest_id == "side_davinci_potions":
            roll = rng.random()
            if roll < 0.5:
                healed = min(inv.effective_max_hp(p) - p.hp, 50)
                p.hp += max(0, healed)
                effects["potion"] = f"معجون اثر کرد: +{max(0, healed)} سلامت"
            elif roll < 0.8:
                p.currency += 40
                effects["potion"] = "معجون به سکه تبدیل شد: +40"
            else:
                effects["potion"] = "معجون فقط بوی توت‌فرنگی می‌داد. داوینچی خندید."
            effects["chosen"] = option_id
        elif quest_id == "side_make_him_laugh":
            if score >= 1:
                self._grant_achievement(p, "almost_laughed")
                self._adjust_relationship(p, "ruhollah_khomeini", 5)
                effects["laugh"] = "گوشه لبش لرزید. نزدیک بود!"
            else:
                effects["laugh"] = "هنوز اخموست."
        elif quest_id == "side_praise_contest":
            total = score + p.charisma // 3
            self._adjust_relationship(p, "imam_ali", min(10, score * 3))
            effects["praise_score"] = total
            effects["verdict"] = "امام علی سر تکان داد: «ادب، برنده اصلی است.»" if score >= 2 else "تلاشت زیبا بود؛ مدح را بیشتر تمرین کن."

        notes: list[str] = []
        completed_before = set(p.completed_quests)
        self._advance(p, quest_id, notes)
        completed = [x for x in p.completed_quests if x not in completed_before]
        # a choice can also unlock collect completion etc.
        self._save(p)
        text = f"انتخاب کردی: {label}" + (f" — {notes[-1]}" if notes else "")
        return ChoiceResult(accepted=True, text=text, score=score, completed_quests=completed, effects=effects)

    def record_decision(self, telegram_id: int, key: str, choice: str, quality: str = "normal", chat_id: int | None = None) -> Player:
        p = self.get_player(telegram_id)
        entry = {"key": key, "choice": choice, "quality": quality}
        p.decisions.append(entry)
        self.repo.log_decision(p.telegram_id, chat_id, key, choice, {"quality": quality})
        self._check_achievements(p)
        # Cyrus appears after repeated bad decisions (design doc).
        if sum(1 for d in p.decisions if d.get("quality") == "bad") >= 3:
            self._adjust_relationship(p, "cyrus", -5)
        return self._save(p)

    def wake_genghis(self, telegram_id: int) -> tuple[Player, str]:
        """Story choice: waking Genghis ends his arc in the fiction."""
        p = self.get_player(telegram_id)
        if p.location != "japan":
            raise GameError("چنگیز در ژاپن خوابیده است.")
        ws = self.world_state()
        if ws.war_stage < 1:
            ws.advance_war(1)
        self._save_world(ws)
        self.repo.log_decision(p.telegram_id, None, "wake_genghis", "woke", {})
        return p, "چنگیز بیدار شد، گیج به تخت خالی‌اش نگاه کرد و در داستانِ Convergence شکست‌خورده از خواب درآمد. نیما از قبل برکنارش کرده بود؛ تاریخ، مسیر دیگری رفت."

    def list_quests(self, telegram_id: int) -> dict:
        p = self.get_player(telegram_id)
        active = []
        for qid, prog in p.quest_progress.items():
            q, step = self._current_step(p, qid)
            active.append({
                "quest": q, "stage": prog.get("stage", 0),
                "current_step": step.text if step else "—",
                "step": step,
            })
        available = [
            q for q in QUESTS.values()
            if q.id not in p.quest_progress and q.id not in p.completed_quests
        ]
        return {"active": active, "available": available, "completed": list(p.completed_quests)}

    def characters_here(self, telegram_id: int) -> list:
        p = self.get_player(telegram_id)
        country = get_country(p.location)
        out = []
        for cid in country.npc_ids:
            if cid in CHARACTERS:
                out.append(CHARACTERS[cid])
        return out

    def advance_war_global(self) -> WorldState:
        ws = self.world_state()
        ws.advance_war()
        self._save_world(ws)
        return ws
