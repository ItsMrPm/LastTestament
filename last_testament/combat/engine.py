"""Turn-based souls-like combat.

Fairness model: the enemy's *telegraphed intent* for the coming turn is
stored on the session and shown to the player before they choose an
action. Patterns cycle deterministically (learnable), guard/dodge have
different stamina costs, heavy hits favour dodging, fast flurries favour
guarding, and late-phase feints may lie about the telegraph — the
``inspect`` action reveals the true pattern.

A session carries a snapshot of the player's stats at creation, so a
fight survives bot restarts and cannot be cheated by editing anything
client-side. Rewards are rolled once, at the moment of victory, and are
granted by the game service exactly once (see database reward ledger).
"""
from __future__ import annotations

import random
import uuid
from dataclasses import asdict, dataclass, field

from ..content.enemies import EnemyDef, PatternDef, PhaseDef, get_enemy
from ..game.progression import SKILLS

ACTIONS = ("attack", "defend", "dodge", "skill", "inspect", "flee", "item")


class CombatError(ValueError):
    pass


class StaleTurnError(CombatError):
    """Raised when a callback repeats/out-of-order (double-tap protection)."""


def _now_status() -> dict:
    return {}


@dataclass
class CombatSession:
    session_id: str
    player_id: int
    enemy_id: str
    player_name: str
    snapshot: dict                # level/stats/weapon&armor bonuses at fight start
    player_hp: int
    enemy_hp: int
    stamina: int
    max_stamina: int
    turn: int = 0
    pattern_cursor: int = 0
    phase_index: int = 0
    status: str = "active"        # active | won | lost | fled
    shown_pattern_id: str | None = None   # telegraphed intent (what UI shows)
    actual_pattern_id: str | None = None  # true pattern (inspect reveals this)
    inspected: bool = False
    player_status: dict = field(default_factory=_now_status)  # id -> {dps, turns}
    enemy_status: dict = field(default_factory=_now_status)
    ally_id: str | None = None
    guard_broken: bool = False
    log: list[str] = field(default_factory=list)
    reward: dict | None = None    # rolled once on victory
    created_at: str = ""
    country_id: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CombatSession":
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class TurnResult:
    session: CombatSession
    lines: list[str]
    player_damage: int = 0
    enemy_damage: int = 0
    dodged: bool = False
    guarded: bool = False
    outcome: str = "active"       # active | won | lost | fled
    next_intent: PatternDef | None = None
    next_intent_is_feint: bool = False


def _patterns_for(enemy: EnemyDef, phase_index: int) -> tuple[PatternDef, ...]:
    """phase_index 0 = base patterns; N>=1 = enemy.phases[N-1] (later phases)."""
    if phase_index >= 1 and enemy.phases and phase_index - 1 < len(enemy.phases):
        override = enemy.phases[phase_index - 1].patterns
        if override:
            return override
    return enemy.patterns


def _phase_for(enemy: EnemyDef, hp_fraction: float) -> tuple[int, PhaseDef | None]:
    """Returns (session_phase_index, phase). Base fight is phase 0; crossing
    the first threshold activates phases[0] as session phase 1, etc."""
    if not enemy.phases:
        return 0, None
    for i, ph in enumerate(enemy.phases):
        if hp_fraction <= ph.hp_threshold:
            return i + 1, ph
    return 0, None


def _pick_next_intent(session: CombatSession, enemy: EnemyDef, rng: random.Random) -> tuple[PatternDef, PatternDef]:
    """Returns (shown, actual). Patterns cycle by cursor (learnable)."""
    patterns = _patterns_for(enemy, session.phase_index)
    if not patterns:
        raise CombatError(f"enemy {enemy.id!r} has no patterns")
    actual = patterns[session.pattern_cursor % len(patterns)]
    session.pattern_cursor += 1
    shown = actual
    _, phase = _phase_for(enemy, session.enemy_hp / max(1, enemy.max_hp))
    feint_chance = phase.feint_chance if phase else 0.0
    if actual.kind != "feint" and feint_chance and rng.random() < feint_chance and len(patterns) > 1:
        others = [p for p in patterns if p.id != actual.id]
        shown = others[rng.randrange(len(others))]
    return shown, actual


def player_attack_damage(snapshot: dict, rng: random.Random, mult: float = 1.0) -> int:
    base = snapshot["level"] * 3 + snapshot["strength"] * 2 + snapshot.get("attack_bonus", 0)
    crit_chance = 0.08 + snapshot.get("intellect", 5) * 0.004
    dmg = base * mult * rng.uniform(0.85, 1.15)
    if rng.random() < crit_chance:
        dmg *= 1.6
    return max(1, int(dmg))


def player_defense_value(snapshot: dict) -> int:
    return snapshot.get("defense_bonus", 0) + snapshot.get("defense", 5)


def create_combat(
    *,
    player_id: int,
    player_name: str,
    snapshot: dict,
    enemy_id: str,
    rng: random.Random | None = None,
    ally_id: str | None = None,
) -> CombatSession:
    rng = rng or random.Random()
    enemy = get_enemy(enemy_id)
    session = CombatSession(
        session_id=uuid.uuid4().hex,
        player_id=player_id,
        enemy_id=enemy_id,
        player_name=player_name,
        snapshot=dict(snapshot),
        player_hp=snapshot["hp"],
        enemy_hp=enemy.max_hp,
        stamina=snapshot["max_stamina"],
        max_stamina=snapshot["max_stamina"],
        ally_id=ally_id or enemy.ally_id,
        country_id=enemy.country_id,
    )
    shown, actual = _pick_next_intent(session, enemy, rng)
    session.shown_pattern_id, session.actual_pattern_id = shown.id, actual.id
    session.log.append(f"⚔️ مبارزه آغاز شد: {player_name} در برابر {enemy.name}!")
    if session.ally_id == "dio":
        session.log.append("🎸 رانی جیمز دیو از آسمان هورن زد: «آفرین، حالا بجنگ!»")
    return session


def intent_of(session: CombatSession) -> PatternDef:
    enemy = get_enemy(session.enemy_id)
    pid = session.actual_pattern_id if session.inspected else session.shown_pattern_id
    for p in _patterns_for(enemy, session.phase_index):
        if p.id == pid:
            return p
    # fall back to any pattern with that id (phase switches)
    for ph in enemy.phases:
        for p in ph.patterns:
            if p.id == pid:
                return p
    for p in enemy.patterns:
        if p.id == pid:
            return p
    return enemy.patterns[0]


def _apply_status_tick(status: dict, target: str, lines: list[str], name: str) -> int:
    total = 0
    for sid in list(status.keys()):
        entry = status[sid]
        dmg = int(entry.get("dps", 0))
        total += dmg
        entry["turns"] -= 1
        if entry["turns"] <= 0:
            del status[sid]
    if total:
        lines.append(f"🧪 {name} از اثرات مداوم آسیب دید (−{total}).")
    return total


def _roll_reward(enemy: EnemyDef, rng: random.Random) -> dict:
    drops = []
    for item_id, chance in enemy.drops:
        if rng.random() < chance:
            drops.append(item_id)
    return {"xp": enemy.xp, "currency": enemy.currency, "items": drops, "enemy_id": enemy.id}


def resolve_action(
    session: CombatSession,
    action: str,
    rng: random.Random | None = None,
    *,
    skill_id: str | None = None,
    item_heal: int = 0,
    expected_turn: int | None = None,
) -> TurnResult:
    """Resolve one full round: player action, then enemy pattern.

    ``expected_turn`` is the anti-replay token embedded in the inline
    keyboard callback: a stale/duplicate callback (turn mismatch) is
    rejected instead of being applied twice.
    """
    rng = rng or random.Random()
    if session.status != "active":
        raise CombatError(f"combat already finished ({session.status})")
    if expected_turn is not None and expected_turn != session.turn:
        raise StaleTurnError(
            f"stale turn: callback expected turn {expected_turn}, session is at {session.turn}"
        )
    if action not in ACTIONS:
        raise CombatError(f"unknown combat action {action!r}")

    enemy = get_enemy(session.enemy_id)
    snap = session.snapshot
    lines: list[str] = []
    result = TurnResult(session=session, lines=lines)
    actual = intent_of(session)
    session.inspected = False
    session.guard_broken = False

    # --- damage over time at round start (enemy first, then player) ---
    enemy_dot = _apply_status_tick(session.enemy_status, "enemy", lines, enemy.name)
    if enemy_dot:
        session.enemy_hp = max(0, session.enemy_hp - enemy_dot)
    player_dot = _apply_status_tick(session.player_status, "player", lines, session.player_name)
    if player_dot:
        session.player_hp = max(0, session.player_hp - player_dot)
        if session.player_hp <= 0:
            session.status = "lost"
            lines.append(f"💀 {session.player_name} شکست خورد...")
            _finish(session, result, lines)
            return result

    player_damage = 0
    dodged = False
    guarded = False
    enemy_turn_skipped = False

    # --- player action ---
    if action == "attack":
        player_damage = max(1, player_attack_damage(snap, rng) - enemy.defense // 2)
        session.enemy_hp = max(0, session.enemy_hp - player_damage)
        lines.append(f"🗡️ حمله کردی (−{player_damage} به {enemy.name}).")
    elif action == "inspect":
        session.inspected = True  # intent_of() will now return the ACTUAL pattern
        true_pattern = intent_of(session)
        lines.append(f"🔍 بررسی کردی — الگوی واقعی: «{true_pattern.name}». {true_pattern.counter_hint}")
        enemy_turn_skipped = True
    elif action == "defend":
        guarded = True
        cost = actual.guard_stamina_cost
        if session.stamina < cost:
            session.guard_broken = True
            lines.append("🛡️ سپرت شکست! استقامت کافی برای دفاع نداری.")
        else:
            session.stamina -= cost
            lines.append("🛡️ دفاع کردی؛ آسیب بعدی بسیار کمتر می‌شود.")
    elif action == "dodge":
        dodged = _roll_dodge(snap, actual, rng)
        session.stamina = max(0, session.stamina - 15)
        if dodged:
            lines.append("💨 جاخالی دادی — ضربه دشمن به خالی خورد!")
        else:
            lines.append("💨 جاخالی دادی اما دیر بود...")
    elif action == "skill":
        player_damage = _resolve_skill(session, skill_id, rng, lines)
        session.enemy_hp = max(0, session.enemy_hp - player_damage)
    elif action == "item":
        if item_heal <= 0:
            raise CombatError("item action needs item_heal > 0")
        healed = min(session.snapshot["max_hp"] - session.player_hp, item_heal)
        if healed <= 0:
            lines.append("🧃 سلامتی‌ات کامل است؛ آیتم هدر رفت.")
        else:
            session.player_hp += healed
            lines.append(f"🧃 آیتم مصرف کردی (+{healed} سلامت).")
    elif action == "flee":
        chance = enemy.flee_chance + (0.1 if actual.kind == "fast" else 0.0)
        if rng.random() < chance:
            session.status = "fled"
            lines.append("🏃 فرار کردی! گاهی عقب‌نشینی، پیروزی است.")
            result.player_damage = player_damage
            _finish(session, result, lines)
            return result
        lines.append("🏃 تلاش برای فرار شکست خورد!")

    result.player_damage = player_damage
    result.dodged = dodged
    result.guarded = guarded

    # Dio ally assists during the first boss (and any fight he joins).
    if session.ally_id == "dio" and session.enemy_hp > 0 and rng.random() < 0.45:
        ally_dmg = max(1, int(player_attack_damage(snap, rng, 0.6)))
        session.enemy_hp = max(0, session.enemy_hp - ally_dmg)
        result.player_damage += ally_dmg
        lines.append(f"🎸 دیو با هورن‌هایش ضربه زد (−{ally_dmg}).")

    # --- victory check before enemy acts ---
    if session.enemy_hp <= 0:
        session.status = "won"
        session.reward = _roll_reward(enemy, rng)
        lines.append(f"🏆 {enemy.name} شکست خورد!")
        _finish(session, result, lines)
        return result

    # --- phase transition ---
    frac = session.enemy_hp / max(1, enemy.max_hp)
    new_phase, phase_def = _phase_for(enemy, frac)
    if phase_def and new_phase != session.phase_index:
        session.phase_index = new_phase
        session.pattern_cursor = 0
        lines.append(f"🌑 فاز جدید: {phase_def.name}")
        if phase_def.dialogue:
            lines.append(f"💬 {phase_def.dialogue}")
        # re-telegraph with the new phase's patterns for the incoming hit
        shown, act = _pick_next_intent(session, enemy, rng)
        session.shown_pattern_id, session.actual_pattern_id = shown.id, act.id
        actual = intent_of(session)

    # --- enemy action ---
    if not enemy_turn_skipped:
        enemy_damage = _resolve_enemy_hit(session, enemy, actual, dodged, guarded, rng)
        result.enemy_damage = enemy_damage
        if enemy_damage > 0:
            session.player_hp = max(0, session.player_hp - enemy_damage)
            lines.append(f"💥 {enemy.name}: {actual.name} (−{enemy_damage} به تو).")
        if actual.status:
            sid, dps, turns = actual.status
            session.player_status[sid] = {"dps": dps, "turns": turns}
            lines.append(f"🧪 دچار «{sid}» شدی ({turns} نوبت).")
    else:
        lines.append(f"⏳ {enemy.name} کمی مکث کرد تا الگویش را ببینی.")

    # stamina regen & bookkeeping
    session.stamina = min(session.max_stamina, session.stamina + 25)
    session.turn += 1
    session.log.extend(lines)

    if session.player_hp <= 0:
        session.status = "lost"
        lines.append(f"💀 {session.player_name} شکست خورد...")
        _finish(session, result, lines)
        return result

    shown, act = _pick_next_intent(session, enemy, rng)
    session.shown_pattern_id, session.actual_pattern_id = shown.id, act.id
    session.inspected = False  # inspection applies to ONE turn only
    result.next_intent = intent_of(session)
    result.next_intent_is_feint = shown.id != act.id
    return result


def _roll_dodge(snapshot: dict, pattern: PatternDef, rng: random.Random) -> bool:
    chance = 0.52 + snapshot.get("intellect", 5) * 0.008
    if pattern.kind == "heavy":
        chance += 0.28
    elif pattern.kind == "fast":
        chance -= 0.18
    elif pattern.kind == "feint":
        chance -= 0.05
    return rng.random() < min(0.95, max(0.05, chance))


def _resolve_skill(session: CombatSession, skill_id: str | None, rng: random.Random, lines: list[str]) -> int:
    snap = session.snapshot
    if not skill_id or skill_id not in SKILLS:
        raise CombatError(f"unknown or missing skill {skill_id!r}")
    if skill_id not in snap.get("skills", []):
        raise CombatError(f"skill {skill_id!r} not learned")
    definition = SKILLS[skill_id]
    if snap["level"] < definition.required_level:
        raise CombatError(f"skill {skill_id!r} requires level {definition.required_level}")
    if session.stamina < definition.stamina_cost:
        raise CombatError("not enough stamina for skill")
    session.stamina -= definition.stamina_cost
    enemy = get_enemy(session.enemy_id)

    if skill_id == "power_strike":
        dmg = max(1, player_attack_damage(snap, rng, 1.6) - enemy.defense // 2)
        lines.append(f"⚡ ضربه قدرتمند (−{dmg}).")
        return dmg
    if skill_id == "tesla_overcharge":
        dmg = max(1, player_attack_damage(snap, rng, 1.45) - enemy.defense // 3)
        session.enemy_status["shock"] = {"dps": 3 + snap["strength"] // 3, "turns": 2}
        lines.append(f"🔌 شارژ تسلا (−{dmg} + شوک).")
        return dmg
    if skill_id == "mind_bolt":
        dmg = max(1, int(snap.get("intellect", 5) * 2.2 + snap["level"] * 2) * rng.uniform(0.9, 1.1))
        lines.append(f"🧠 پرتوی ذهن (−{dmg}) — از دفاع دشمن گذشت.")
        return dmg
    if skill_id == "prayer_of_dawn":
        healed = min(snap["max_hp"] - session.player_hp, 15 + snap.get("faith", 5) * 4)
        session.player_hp += max(0, healed)
        lines.append(f"🌅 دعای سحر (+{max(0, healed)} سلامت).")
        return 0
    if skill_id == "shield_wall":
        healed = min(snap["max_hp"] - session.player_hp, 10 + snap.get("defense", 5) * 2)
        session.player_hp += max(0, healed)
        session.player_status["walled"] = {"dps": 0, "turns": 1}
        lines.append(f"🛡️ دیوار سپر (+{max(0, healed)} سلامت و دفاع این نوبت).")
        return 0
    if skill_id == "rally":
        dmg = max(1, player_attack_damage(snap, rng, 0.8) - enemy.defense // 2)
        session.enemy_status["shaken"] = {"dps": 2, "turns": 2}
        lines.append(f"📣 انگیزش (−{dmg}).")
        return dmg
    raise CombatError(f"skill {skill_id!r} not implemented")


def _resolve_enemy_hit(session, enemy: EnemyDef, pattern: PatternDef, dodged: bool, guarded: bool, rng: random.Random) -> int:
    if dodged:
        return 0
    base = enemy.attack * pattern.damage_mult * rng.uniform(0.85, 1.15)
    armor = player_defense_value(session.snapshot)
    dmg = base - armor * 0.6
    if guarded and not session.guard_broken:
        if "walled" in session.player_status:
            dmg *= 0.1
        else:
            dmg *= 0.25
    elif guarded and session.guard_broken:
        dmg *= 0.7
    return max(0, int(dmg))


def _finish(session: CombatSession, result: TurnResult, lines: list[str]) -> None:
    session.log.extend(lines)
    result.outcome = session.status
    result.session = session


def describe_intent(session: CombatSession) -> dict:
    """What the UI shows before the player acts this turn."""
    pattern = intent_of(session)
    return {
        "pattern_id": pattern.id,
        "name": pattern.name,
        "telegraph": pattern.telegraph,
        "kind": pattern.kind,
        "inspected": session.inspected,
        "is_feint_maybe": False,  # never reveal feints for free; inspect does
        "counter_hint": pattern.counter_hint if session.inspected else None,
    }
