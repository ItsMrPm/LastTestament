"""Local playable CLI — same GameService as the Telegram bot.

    python -m last_testament.cli --demo          # scripted end-to-end demo
    python -m last_testament.cli --assets        # also render sample PNG scenes
    python -m last_testament.cli                 # interactive text loop
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from .combat.engine import describe_intent
from .content.countries import COUNTRIES, get_country
from .content.enemies import get_enemy
from .content.items import ITEMS
from .database.repository import Repository
from .game import inventory as inv
from .game.engine import GameService
from .multiplayer.group import GroupBossService


def _print_player(game: GameService, uid: int) -> None:
    p = game.get_player(uid)
    print(f"👤 {p.name} | سطح {p.level} | ❤️ {p.hp}/{inv.effective_max_hp(p)} | 🪙 {p.currency} | 📍 {get_country(p.location).name_fa}")
    print(f"   قدرت {p.strength} دفاع {p.defense} هوش {p.intellect} ایمان {p.faith} | سلاح {ITEMS[p.weapon_id].name} | زره {ITEMS[p.armor_id].name}")
    print(f"   کوله: {p.inventory or 'خالی'} | ماموریت فعال: {list(p.quest_progress.keys())} | کامل: {p.completed_quests}")


def _fight(game: GameService, uid: int, session, rng: random.Random, max_turns: int = 60) -> str:
    """Auto-strategy: inspect once, then attack; heal/dodge sensibly."""
    from .combat.engine import CombatSession as CS  # local alias for typing clarity

    for _ in range(max_turns):
        if session.status != "active":
            break
        intent = describe_intent(session)
        enemy = get_enemy(session.enemy_id)
        # choose a consumable if hurt
        p = game.get_player(uid)
        heal_item = next((i for i in p.inventory if ITEMS[i].kind == "consumable" and ITEMS[i].heal >= 35), None)
        if session.player_hp <= 25 and heal_item:
            action, skill, item = "item", None, heal_item
        elif session.turn == 0 and not ("first_boss_done" in p.achievements):
            action, skill, item = "inspect", None, None
        elif intent["kind"] == "heavy" and session.turn % 3 == 2:
            action, skill, item = "dodge", None, None
        elif "power_strike" in p.skills and session.stamina >= 25 and session.enemy_hp > 30:
            action, skill, item = "skill", "power_strike", None
        else:
            action, skill, item = "attack", None, None
        outcome = game.combat_action(uid, session.session_id, session.turn, action,
                                     skill_id=skill, item_id=item, rng=rng)
        for line in outcome.lines:
            print("  ", line)
        session = outcome.session
        if outcome.status != "active":
            print(f"⚔️ نتیجه مبارزه با {enemy.name}: {outcome.status}")
            return outcome.status
    print("⚔️ مبارزه طول کشید؛ توقف خودکار.")
    return session.status


def run_demo(db_url: str = "sqlite:///:memory:", seed: int = 7, assets_dir: str | None = None) -> dict:
    rng = random.Random(seed)
    repo = Repository(db_url)
    game = GameService(repo, rng=rng)
    groups = GroupBossService(repo, game, rng=rng)
    uid = 1001

    p, created = game.register_player(uid, "وارث وصیت‌نامه")
    print("🆕 ثبت‌نام:", created, p.name)
    _print_player(game, uid)

    print("\n💬 صحبت با هیچکس...")
    r = game.talk_to(uid, "hichkas")
    for s, t in r.lines:
        print(f"  {s}: {t}")
    print("  یادداشت:", r.notes)

    print("\n🔥 استراحت در آتش‌بانی...")
    game.rest_at_bonfire(uid)

    print("\n💬 صحبت با دیو (ماموریت باس اول)...")
    r = game.talk_to(uid, "dio")
    for s, t in r.lines:
        print(f"  {s}: {t}")

    print("\n👹 مبارزه با اولین باس (عیسی) با کمک دیو...")
    session = game.start_boss(uid, "jesus_first")
    status = _fight(game, uid, session, rng)
    _print_player(game, uid)

    print("\n🧭 اکتشاف در ایران...")
    for _ in range(3):
        res = game.explore(uid, rng=rng)
        print(" ", res.text)
        if res.session:
            _fight(game, uid, res.session, rng)
        _print_player(game, uid)

    print("\n🏋️ آموزش دفاع از نیوتن...")
    try:
        p2, notes = game.train_stat(uid, "defense")
        print("  آموزش انجام شد:", notes)
    except Exception as exc:
        print("  آموزش رد شد (سکه کافی نیست؟):", exc)

    print("\n💬 خنداندن روح‌الله خمینی (انتخاب شوخی)...")
    game.talk_to(uid, "ruhollah_khomeini")
    try:
        choice = game.choose_option(uid, "side_make_him_laugh", "joke_cat", rng=rng)
        print(" ", choice.text, choice.effects)
    except Exception as exc:
        print("  انتخاب رد شد:", exc)

    print("\n👥 باس گروهی (دو بازیکن فرضی)...")
    game.register_player(2002, "هم‌گروهی")
    boss = groups.create_group_boss(777, uid, enemy_id="ebi")
    groups.join_group_boss(777, 2002)
    print(f"  باس گروهی: {boss['enemy_name']} ❤️ {boss['hp']}/{boss['max_hp']}")
    for attacker in (uid, 2002, uid):
        summary = groups.group_attack(777, attacker)
        print(f"  حمله {summary['player_name']}: −{summary['dealt']} (باقی‌مانده {summary['boss']['hp']})")

    print("\n🌍 وضعیت جهان:", game.world_state().to_dict())

    if assets_dir:
        from .assets.pixel_art import boss_scene_png, country_scene_png

        out = Path(assets_dir)
        out.mkdir(parents=True, exist_ok=True)
        for cid in ("persia", "japan", "france", "egypt"):
            (out / f"{cid}.png").write_bytes(country_scene_png(cid))
        for eid in ("jesus_first", "omid_dana", "bach"):
            (out / f"boss_{eid}.png").write_bytes(boss_scene_png(eid))
        print(f"\n🖼️ صحنه‌های پیکسل‌آرت در {out} نوشته شد.")

    p = game.get_player(uid)
    return {
        "player": p.name, "level": p.level, "currency": p.currency,
        "completed_quests": list(p.completed_quests),
        "defeated_bosses": list(p.defeated_bosses),
        "boss_fight_status": status,
    }


def interactive(db_url: str) -> None:
    rng = random.Random()
    repo = Repository(db_url)
    game = GameService(repo, rng=rng)
    uid = 42
    game.register_player(uid, "بازیکن CLI")
    print("دستورها: status | talk <char_id> | explore | fight | travel <country> | rest | quests | quit")
    print("شخصیت‌ها در هر کشور: از talk بدون آرگومان فهرست می‌آید.")
    while True:
        try:
            cmd = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not cmd:
            continue
        parts = cmd.split()
        op = parts[0].lower()
        try:
            if op == "quit":
                break
            if op == "status":
                _print_player(game, uid)
            elif op == "talk":
                if len(parts) < 2:
                    print([c.id for c in game.characters_here(uid)])
                    continue
                r = game.talk_to(uid, parts[1])
                for s, t in r.lines:
                    print(f"{s}: {t}")
                print(r.notes)
            elif op == "explore":
                res = game.explore(uid, rng=rng)
                print(res.text)
                if res.session:
                    _fight(game, uid, res.session, rng)
            elif op == "fight":
                if len(parts) < 2:
                    print("کشور فعلی باس‌ها:", get_country(game.get_player(uid).location).boss_ids)
                    continue
                session = game.start_boss(uid, parts[1])
                _fight(game, uid, session, rng)
            elif op == "travel":
                if len(parts) < 2:
                    print(list(COUNTRIES.keys()))
                    continue
                game.travel(uid, parts[1])
                print("رسیدی به", get_country(parts[1]).name_fa)
            elif op == "rest":
                game.rest_at_bonfire(uid)
                print("استراحت کردی؛ سلامت کامل شد.")
            elif op == "quests":
                listing = game.list_quests(uid)
                for a in listing["active"]:
                    print("•", a["quest"].title, "—", a["current_step"])
                if not listing["active"]:
                    print("مأموریتی فعال نیست.")
            else:
                print("دستور ناشناخته؛ status / talk / explore / travel / rest / quests / quit")
        except Exception as exc:  # noqa: BLE001 - CLI friendliness
            print("خطا:", exc)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="last-testament-cli")
    parser.add_argument("--demo", action="store_true", help="run the scripted end-to-end demo")
    parser.add_argument("--db", default="sqlite:///data/last_testament.db", help="database URL")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--assets", action="store_true", help="write sample pixel-art PNGs to assets/generated/")
    args = parser.parse_args(argv)
    if args.demo:
        summary = run_demo(db_url="sqlite:///:memory:" if args.db.endswith(":memory:") else args.db,
                           seed=args.seed,
                           assets_dir="assets/generated" if args.assets else None)
        print("\nخلاصه demo:", summary)
        return 0
    interactive(args.db)
    return 0


if __name__ == "__main__":
    sys.exit(main())
