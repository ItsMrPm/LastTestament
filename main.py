"""THE LAST TESTAMENT — 2D side-view Souls-like (modern vector art).

The Ashen One vs Omid Dana, thief of the Last Testament, captor of Prince
Reza. Break the Seal of the Dawn (Jesus) and the Seal of the Fugue (Bach),
face Omid on his throne, and free the Prince.

Real-time combat: stamina, dodge-roll i-frames, guard & guard-break, poise
and stagger, Estus flasks, bonfires with leveling and saving, souls dropped
on death, multi-phase fog-gate bosses. All art is smooth vector shapes with
articulated animation (art2d.py) — no pixel art.
"""
import json
import math
import os
import random

import pygame

import art2d as A
import levels
from audio import Sfx

VW, VH = 1280, 720
GROUND = A.GROUND_Y
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")

ENEMY_DEFS = {
    "skeleton": dict(hp=48, dmg=12, spd=135, rng=88, windup=0.55, strike=0.30, recover=0.70, poise=36, souls=40, aggro=560),
    "hollow": dict(hp=30, dmg=8, spd=188, rng=72, windup=0.34, strike=0.22, recover=0.50, poise=18, souls=25, aggro=520),
    "drowned": dict(hp=78, dmg=17, spd=102, rng=94, windup=0.80, strike=0.38, recover=0.90, poise=56, souls=70, aggro=560),
    "knight": dict(hp=104, dmg=19, spd=114, rng=106, windup=0.65, strike=0.34, recover=0.80, poise=92, souls=115, aggro=560, shield=True),
    "cultist": dict(hp=42, dmg=14, spd=110, rng=330, windup=0.70, strike=0.28, recover=0.90, poise=20, souls=55, aggro=640, cast=True),
    "royal": dict(hp=86, dmg=16, spd=128, rng=160, windup=0.50, strike=0.28, recover=0.80, poise=62, souls=125, aggro=600),
    "namjoo": dict(hp=175, dmg=11, spd=208, rng=80, windup=0.30, strike=0.20, recover=0.45, poise=42, souls=0, aggro=9999),
}
BOSS_DEFS = {
    "jesus": dict(hp=440, dmg=16, spd=140, rng=106, windup=0.70, strike=0.34, recover=0.85, poise=135, souls=650, aggro=9999),
    "buddha": dict(hp=400, dmg=19, spd=80, rng=98, windup=0.95, strike=0.40, recover=1.05, poise=175, souls=600, aggro=9999),
    "bach": dict(hp=560, dmg=15, spd=126, rng=102, windup=0.60, strike=0.32, recover=0.80, poise=125, souls=850, aggro=9999),
    "omid": dict(hp=790, dmg=20, spd=152, rng=112, windup=0.55, strike=0.34, recover=0.75, poise=155, souls=1600, aggro=9999),
}
SCALES = {"player": 1.22, "skeleton": 1.18, "hollow": 1.12, "drowned": 1.2, "knight": 1.24,
          "cultist": 1.18, "royal": 1.22, "namjoo": 1.15, "jesus": 1.55, "bach": 1.5,
          "buddha": 1.5, "omid": 1.6}


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def sign(v):
    return 1 if v >= 0 else -1


class Enemy:
    def __init__(self, kind, x, boss=False):
        d = (BOSS_DEFS if boss else ENEMY_DEFS)[kind]
        self.kind = kind
        self.boss_kind = kind if boss else None
        self.x = float(x)
        self.y = GROUND
        self.hp = self.maxhp = d["hp"]
        self.dmg = d["dmg"]
        self.spd = d["spd"]
        self.rng = d["rng"]
        self.windup = d["windup"]
        self.strike_dur = d["strike"]
        self.recover_dur = d["recover"]
        self.poise = self.poise_max = d["poise"]
        self.souls = d["souls"]
        self.aggro_r = d.get("aggro", 560)
        self.cast = d.get("cast", False)
        self.shield = d.get("shield", False)
        self.state = "idle"
        self.t = 0.0
        self.facing = -1
        self.aggro = False
        self.dead = False
        self.death_t = 0.0
        self.flash_t = 0.0
        self.hurt_t = 0.0
        self.anim_t = random.random() * 4
        self.strike_hit = False
        self.poise_regen = 0.0
        self.cast_cd = random.uniform(1.4, 2.6)
        self.special_cd = 3.5
        self.healed = False
        self.summoned = False
        self.phase2 = False
        self.enraged = False
        self.meditate_t = 0.0
        self.combo_left = 0


class Projectile:
    def __init__(self, x, y, vx, vy, dmg, kind, friendly=False, target=None, grav=0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.dmg = dmg
        self.kind = kind
        self.friendly = friendly
        self.target = target
        self.grav = grav
        self.life = 5.0
        self.dead = False


class Game:
    def __init__(self, sfx=None):
        self.sfx = sfx
        self.rng = random.Random(2027)
        self.time = 0.0
        self.mode = "title"       # title | play | dead | win | pause
        self.sub = "explore"      # explore | dialogue | bonfire
        self._fonts = {}
        self._vignette = None
        self.has_save = os.path.exists(SAVE_PATH)
        self.banner = None
        self.location_banner = None
        self.toasts = []
        self.fade = 0.0
        self.fade_dir = 0
        self.pending = None
        self.shake_t = 0.0
        self.shake_mag = 0.0
        self.hitstop = 0.0
        self.time_scale = 1.0
        self.slowmo_t = 0.0
        self.particles = []
        self.floaters = []
        self.projectiles = []
        self.smite_marks = []
        self.enemies = []
        self.npcs = []
        self.deaths = 0
        self.playtime = 0.0
        self.bloodstain = None
        self.flags = {}
        self.boss_dead = {}
        self.chests_opened = set()
        self.bonfire_level = "crypt"
        self.bonfire_x = 720
        self.vit = self.str_ = self.end = 0
        self.souls = 0
        self.estus_max = 3
        self.estus = 3
        self.level_id = "crypt"
        self.in_arena = False
        self.arena_from = None     # (level_id, fog_x)
        self.cam_x = 0.0
        self.held = set()
        self._pressed = set()
        # player
        self.px = self.py = 0.0
        self.pvx = self.pvy = 0.0
        self.facing = 1
        self.on_ground = True
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.hp = 100
        self.stam = 100
        self.stam_delay = 0.0
        self.atk = None
        self.atk_buffer = None
        self.roll_t = 0.0
        self.roll_dir = 1
        self.drink_t = 0.0
        self.drink_done = False
        self.stagger_t = 0.0
        self.hurt_t = 0.0
        self.iframes_t = 0.0
        self.run_phase = 0.0
        self.last_dir_tap = {}
        self.dialog = None
        self.boss_ref = None
        self.dio_cd = 4.0
        self._reset_stats()
        self.load_level("crypt", "from_left")

    # ---------- basics ----------
    def snd(self, name, vol=0.7):
        if self.sfx:
            try:
                self.sfx.play(name, vol)
            except Exception:
                pass

    def font(self, size, bold=False):
        k = (size, bold)
        if k not in self._fonts:
            try:
                self._fonts[k] = pygame.font.SysFont("georgia,serif", size, bold=bold)
            except Exception:
                self._fonts[k] = pygame.font.Font(None, size)
        return self._fonts[k]

    def hp_max(self):
        return 110 + 24 * self.vit

    def stam_max(self):
        return 100 + 9 * self.end

    def dmg_light(self):
        return 15 + 3 * self.str_

    def dmg_heavy(self):
        return 30 + 6 * self.str_

    def level_cost(self, stat):
        lvl = {"vit": self.vit, "str": self.str_, "end": self.end}[stat]
        return 90 + 70 * lvl + 30 * (self.vit + self.str_ + self.end)

    def _reset_stats(self):
        self.hp = self.hp_max()
        self.stam = self.stam_max()

    def _clear_anim(self):
        self.atk = None
        self.atk_buffer = None
        self.roll_t = 0.0
        self.drink_t = 0.0
        self.stagger_t = 0.0
        self.pvx = 0.0

    def toast(self, text):
        self.toasts.append((text, 5.0))
        if len(self.toasts) > 3:
            self.toasts.pop(0)

    def screen_x(self, wx):
        return wx - self.cam_x

    def ground_at(self, x, py):
        """Highest platform top at x that is <= py (one-way), else GROUND."""
        best = GROUND
        for (x0, x1, top) in self.spec.get("platforms", []):
            if x0 <= x <= x1 and top <= py + 1 and top > best - 500:
                if top < best:
                    best = top
        return best

    # ---------- level management ----------
    @property
    def spec(self):
        if self.in_arena:
            return levels.ARENAS[self.level_id]
        return levels.LEVELS[self.level_id]

    def load_level(self, level_id, arrive="from_left"):
        self.in_arena = level_id in levels.ARENAS
        self.level_id = level_id
        spec = self.spec
        self.enemies = []
        self.projectiles = []
        self.smite_marks = []
        self.boss_ref = None
        self.npcs = []
        self.banner = None
        self.toasts = []
        self.dio_cd = 4.0
        if self.in_arena:
            if not self.boss_dead.get(level_id):
                b = Enemy(level_id, spec["boss_x"], boss=True)
                b.state = "intro"
                b.t = 0.0
                self.enemies.append(b)
                self.boss_ref = b
            self.px = spec["entry_x"]
            self.facing = 1
        else:
            for kind, x in spec.get("enemies", []):
                self.enemies.append(Enemy(kind, x))
            self.npcs = [(kind, float(x)) for (kind, x) in spec.get("npcs", [])]
            if arrive == "from_fog":
                ax, af = levels.ARRIVE[level_id]["from_fog"]
            elif arrive == "bonfire":
                ax, af = self.bonfire_x + 50, (1 if self.bonfire_x < spec["length"] / 2 else -1)
                if level_id != self.bonfire_level:
                    ax, af = levels.ARRIVE[level_id]["from_left"]
            else:
                ax, af = levels.ARRIVE[level_id].get(arrive, levels.ARRIVE[level_id]["from_left"])
            self.px = float(ax)
            self.facing = af
        self.py = GROUND
        self.pvx = self.pvy = 0.0
        self._clear_anim()
        self.cam_x = clamp(self.px - VW // 2, 0, max(0, spec["length"] - VW))
        if spec["length"] <= VW:
            self.cam_x = (spec["length"] - VW) / 2
        if not self.in_arena:
            self.location_banner = (spec["name"], 3.0)
        else:
            self.location_banner = None

    def fade_to(self, fn):
        if self.fade_dir == 0 and self.pending is None:
            self.pending = fn
            self.fade_dir = 1

    def travel(self, level_id, arrive="from_left"):
        def go():
            self.load_level(level_id, arrive)
        self.fade_to(go)

    def enter_arena(self, arena_id, from_level, fog_x):
        self.arena_from = (from_level, fog_x)

        def go():
            was_dead = self.boss_dead.get(arena_id)
            self.load_level(arena_id)
            if not was_dead:
                self.banner = (levels.ARENAS[arena_id]["name"], (232, 196, 96), 2.6, 2.6)
                self.snd("roar", 0.8)
                self.shake_t = 0.3
                self.shake_mag = 6
        self.fade_to(go)

    def exit_arena(self):
        if not self.arena_from:
            return
        fid, fog_x = self.arena_from

        def go():
            self.load_level(fid, "from_fog")
            self.px = fog_x + 130
            self.facing = 1
        self.fade_to(go)

    def seals_broken(self):
        return bool(self.boss_dead.get("jesus") and self.boss_dead.get("bach"))

    # ---------- persistence ----------
    def save(self):
        data = dict(vit=self.vit, str=self.str_, end=self.end, souls=self.souls,
                    estus_max=self.estus_max, estus=self.estus, flags=self.flags,
                    boss_dead=self.boss_dead,
                    chests=[list(c) for c in self.chests_opened],
                    bonfire=[self.bonfire_level, self.bonfire_x],
                    bloodstain=self.bloodstain, deaths=self.deaths,
                    playtime=self.playtime)
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f)
            self.has_save = True
        except Exception:
            pass

    def load(self):
        try:
            with open(SAVE_PATH, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            return False
        self.vit, self.str_, self.end = d.get("vit", 0), d.get("str", 0), d.get("end", 0)
        self.souls = d.get("souls", 0)
        self.estus_max = d.get("estus_max", 3)
        self.estus = d.get("estus", 3)
        self.flags = d.get("flags", {})
        self.boss_dead = d.get("boss_dead", {})
        self.chests_opened = {tuple(c) for c in d.get("chests", [])}
        bf = d.get("bonfire", ["crypt", 720])
        self.bonfire_level, self.bonfire_x = bf[0], bf[1]
        self.bloodstain = d.get("bloodstain")
        self.deaths = d.get("deaths", 0)
        self.playtime = d.get("playtime", 0)
        self._reset_stats()
        return True

    def new_game(self):
        self.vit = self.str_ = self.end = 0
        self.souls = 0
        self.estus_max = 3
        self.estus = 3
        self.flags = {}
        self.boss_dead = {}
        self.chests_opened = set()
        self.bonfire_level = "crypt"
        self.bonfire_x = 720
        self.bloodstain = None
        self.deaths = 0
        self.playtime = 0.0
        self.arena_from = None
        self._reset_stats()
        self.dialog = None
        self.sub = "explore"
        self.mode = "play"
        self.load_level("crypt", "from_left")

    def continue_game(self):
        if not self.load():
            self.new_game()
            return
        self.arena_from = None
        self.dialog = None
        self.sub = "explore"
        self.mode = "play"
        self.hp = self.hp_max()
        self.estus = self.estus_max
        self.load_level(self.bonfire_level, "bonfire")

    # ---------- death / bonfire ----------
    def die(self):
        self.deaths += 1
        self.snd("death", 0.9)
        self.shake_t = 0.4
        self.shake_mag = 10
        if self.souls > 0:
            if self.in_arena and self.arena_from:
                fid, fog_x = self.arena_from
                self.bloodstain = dict(souls=self.souls, level=fid, x=fog_x + 120)
            else:
                self.bloodstain = dict(souls=self.souls, level=self.level_id, x=self.px)
            self.souls = 0
        self.mode = "dead"
        self.dead_t = 0.0
        self._clear_anim()
        self.save()

    def respawn(self):
        self.arena_from = None
        self.hp = self.hp_max()
        self.stam = self.stam_max()
        self.estus = self.estus_max
        self.mode = "play"
        self.sub = "explore"
        self.load_level(self.bonfire_level, "bonfire")

    def rest_at_bonfire(self, x):
        self._clear_anim()
        self.bonfire_level = self.level_id
        self.bonfire_x = x
        self.hp = self.hp_max()
        self.stam = self.stam_max()
        self.estus = self.estus_max
        self.snd("bonfire", 0.8)
        lvl = self.level_id
        self.load_level(lvl, "bonfire")
        self.location_banner = None
        self.px = x + 30
        self.py = GROUND
        self.facing = 1
        self.save()
        self.toast("BONFIRE RESTED — soul recorded. The dark recedes... for now.")
        self.sub = "bonfire"

    # ---------- interaction ----------
    def interactives(self):
        """List of (dist, kind, data) sorted by distance; data varies by kind."""
        out = []
        spec = self.spec
        if not self.in_arena:
            if spec.get("bonfire_x"):
                out.append((abs(self.px - spec["bonfire_x"]), "bonfire", spec["bonfire_x"]))
            for (nk, nx) in self.npcs:
                out.append((abs(self.px - nx), "npc", nk))
            for (cx, kind, amt) in spec.get("chests", []):
                out.append((abs(self.px - cx), "chest", (cx, kind, amt)))
            for fg in spec.get("fogs", []):
                out.append((abs(self.px - fg["x"]), "fog", fg))
            for dr in spec.get("doors", []):
                out.append((abs(self.px - dr["x"]), "door", dr))
        else:
            # arena exit fog (left) + chest + omid door (right)
            out.append((abs(self.px - (spec["entry_x"] - 110)), "exit", None))
            cx, kind, amt = spec["chest"]
            out.append((abs(self.px - cx), "chest", (cx, kind, amt)))
            if self.level_id == "omid":
                out.append((abs(self.px - (spec["length"] - 170)), "omid_door", None))
        return sorted(out, key=lambda t: t[0])

    def interact_target(self):
        cands = self.interactives()
        if cands and cands[0][0] < 95:
            return cands[0]
        return None

    def do_interact(self):
        t = self.interact_target()
        if not t:
            return
        _, kind, data = t
        if kind == "npc":
            self.talk_to(data)
        elif kind == "bonfire":
            self.rest_at_bonfire(data)
        elif kind == "chest":
            self.open_chest(data)
        elif kind == "fog":
            if data.get("sealed") and not self.seals_broken():
                n = (not self.boss_dead.get("jesus")) + (not self.boss_dead.get("bach"))
                self.toast(f"The throne fog is sealed by {n} Seal(s) yet. Break them west and north-east.")
                return
            self.enter_arena(data["arena"], self.level_id, data["x"])
        elif kind == "door":
            if data.get("ward") and not self.flags.get("ward_open"):
                self.toast("A ward of parting waters bars the way. The prophet lingers west...")
                return
            self.travel(data["to"], data["arrive"])
        elif kind == "exit":
            self.exit_arena()
        elif kind == "omid_door":
            if self.boss_dead.get("omid"):
                self.travel("cell", "from_left")
            else:
                self.toast("The throne blocks the way. Omid first, Ashen One.")

    def open_chest(self, data):
        cx, kind, amt = data
        key = (self.level_id, cx)
        if key in self.chests_opened:
            self.toast("Empty. Ashes and old dreams.")
            return
        self.chests_opened.add(key)
        if kind == "shard":
            self.estus_max += 1
            self.estus = self.estus_max
            self.toast("ESTUS SHARD FOUND — flask capacity +1. Deeper drinks await.")
            self.snd("victory", 0.7)
        else:
            self.souls += amt
            self.toast(f"Opened chest: +{amt} souls.")
            self.snd("bonfire", 0.5)
        self.burst(cx, GROUND - 30, 10, (255, 200, 110))
        self.save()

    # ---------- dialogue ----------
    def start_dialog(self, lines, npc, on_end=None, choice=None):
        self._clear_anim()
        self.dialog = dict(lines=lines, idx=0, npc=npc, on_end=on_end, choice=choice)
        self.sub = "dialogue"

    def talk_to(self, npc):
        f = self.flags
        D = levels.DIALOGS
        if npc == "marigold":
            self.start_dialog(D["marigold"], npc, lambda: f.__setitem__("marigold_met", True))
        elif npc == "moses":
            def end():
                f["moses_met"] = True
                if not f.get("ward_open"):
                    f["ward_open"] = True
                    self.toast("The ward breaks like a sigh. The east stairs stand open.")
                    self.snd("bonfire", 0.6)
                    self.save()
            lines = D["moses"] if not f.get("ward_open") else [
                ("MOSES", "The waters are parted, Ashen One. Down you go — mind the deep ones.")]
            self.start_dialog(lines, npc, end)
        elif npc == "dio":
            if f.get("dio_help") or f.get("dio_met"):
                self.start_dialog(D["dio_talk"], npc)
            else:
                def end(choice):
                    f["dio_met"] = True
                    if choice == 1:
                        f["dio_help"] = True
                        self.start_dialog(D["dio_accept"], npc)
                        self.save()
                        return
                    self.start_dialog(D["dio_refuse"], npc)
                self.start_dialog(D["dio_first"], npc, end,
                                   choice=["[1] Accept Dio's stones", "[2] Wave him off"])
        elif npc == "ali":
            if f.get("ali_bought"):
                self.start_dialog(D["ali_again"], npc)
            else:
                def end(choice):
                    if choice == 1:
                        if self.souls >= 500:
                            self.souls -= 500
                            self.estus_max += 1
                            self.estus = self.estus_max
                            f["ali_bought"] = True
                            self.start_dialog(D["ali_buy"], npc)
                            self.snd("bonfire", 0.6)
                            self.save()
                        else:
                            self.start_dialog(
                                [("ALI DAEI", f"Five hundred, friend — you carry {self.souls}. Return with heavier pockets.")], npc)
                    else:
                        self.start_dialog([("ALI DAEI", "Another time, then. The flood isn't going anywhere.")], npc)
                self.start_dialog(D["ali_first"], npc, end,
                                   choice=["[1] Buy Estus Shard — 500 souls", "[2] Farewell"])
        elif npc == "navabi":
            self.start_dialog(D["navabi"], npc, lambda: f.__setitem__("navabi_met", True))
        elif npc == "reza":
            def end():
                f["reza_met"] = True
                self.mode = "win"
                self.save()
            self.start_dialog(D["reza"], npc, end)

    def advance_dialog(self, choice=None):
        d = self.dialog
        if not d:
            return
        if d["idx"] < len(d["lines"]) - 1:
            d["idx"] += 1
            return
        self.dialog = None
        self.sub = "explore"
        cb = d.get("on_end")
        if cb:
            if d.get("choice"):
                cb(choice if choice is not None else 2)
            else:
                cb()

    # ---------- combat ----------
    def try_attack(self, heavy=False):
        if self.mode != "play" or self.sub != "explore":
            return
        if self.drink_t > 0 or self.stagger_t > 0 or self.roll_t > 0:
            return
        if self.atk:
            self.atk_buffer = heavy
            return
        cost = 30 if heavy else 18
        if self.stam < cost:
            self.snd("swing", 0.25)
            return
        self.stam -= cost
        self.stam_delay = 0.55
        dur = 0.74 if heavy else 0.42
        self.atk = dict(kind="heavy" if heavy else "light", t=0.0, dur=dur, hit_done=False)
        self.snd("swing", 0.6 if not heavy else 0.8)

    def _attack_hit(self, heavy):
        reach = 118 if heavy else 104
        dmg = self.dmg_heavy() if heavy else self.dmg_light()
        poise_d = 46 if heavy else 25
        hit_any = False
        for e in self.enemies:
            if e.dead:
                continue
            dx = e.x - self.px
            if abs(dx) > reach:
                continue
            if abs(dx) > 30 and sign(dx) != self.facing:
                continue
            if abs(e.y - self.py) > 130:
                continue
            self.damage_enemy(e, dmg, poise_d, heavy)
            hit_any = True
        if hit_any:
            self.hitstop = 0.045
            self.snd("hit", 0.85)

    def damage_enemy(self, e, dmg, poise_d, heavy=False):
        if e.dead:
            return
        e.aggro = True
        mult = 1.5 if e.state == "stagger" else 1.0
        # knight frontal guard
        if e.shield and e.state in ("idle", "chase") and sign(self.px - e.x) == e.facing:
            dmg = max(1, int(dmg * 0.35))
            poise_d = int(poise_d * 2.3)
            self.burst(e.x + e.facing * 20, e.y - 80, 5, (220, 220, 235))
            self.snd("hit", 0.4)
        e.hp -= int(dmg * mult)
        e.flash_t = 0.10
        e.hurt_t = 0.18
        e.poise -= poise_d
        e.poise_regen = 4.0
        self.burst(e.x, e.y - 85, 7, (244, 224, 170))
        self.floater(e.x, e.y - 150, str(int(dmg * mult)), (255, 240, 200) if not heavy else (255, 200, 110), 24 if heavy else 20)
        if e.hp <= 0:
            self.kill_enemy(e)
            return
        if e.poise <= 0 and e.state not in ("stagger", "dead"):
            e.state = "stagger"
            e.t = 0.0
            e.poise = e.poise_max
            self.floater(e.x, e.y - 170, "STAGGERED!", (255, 210, 110), 24)
            self.snd("smite", 0.4)
            return
        # interrupt windup on heavy hits sometimes
        if heavy and e.state == "windup" and e.boss_kind is None and self.rng.random() < 0.6:
            e.state = "recover"
            e.t = 0.0
        self._boss_phase_checks(e)

    def _boss_phase_checks(self, e):
        if e.boss_kind == "omid" and not e.dead:
            frac = e.hp / e.maxhp
            if frac <= 0.66 and not e.phase2:
                e.phase2 = True
                n = Enemy("namjoo", clamp(e.x - 300, 120, self.spec["length"] - 120))
                n.aggro = True
                n.state = "chase"
                self.enemies.append(n)
                self.toast("NAMJOO THE JESTER bounds from the shadows, knives singing!")
                self.snd("roar", 0.7)
                self.burst(n.x, n.y - 70, 14, (196, 130, 220))
            if frac <= 0.33 and not e.enraged:
                e.enraged = True
                e.spd = int(e.spd * 1.35)
                e.dmg = int(e.dmg * 1.25)
                self.toast("Omid's smile fades. The thief fights truly now.")
                self.snd("roar", 0.8)
                self.burst(e.x, e.y - 90, 20, (255, 90, 60))
        if e.boss_kind == "bach" and e.hp <= e.maxhp * 0.6 and not e.summoned and not e.dead:
            e.summoned = True
            for dx in (-240, 240):
                c = Enemy("cultist", clamp(e.x + dx, 120, self.spec["length"] - 120))
                c.aggro = True
                c.state = "chase"
                self.enemies.append(c)
            self.toast("Bach calls his choir — cultists take their places!")
            self.snd("roar", 0.6)
        if e.boss_kind == "jesus" and e.hp <= e.maxhp * 0.5 and not e.healed and not e.dead:
            e.healed = True
            e.hp = min(e.maxhp, e.hp + 130)
            e.state = "cast"
            e.t = 0.0
            self.toast("JESUS mends Himself mid-battle. Rude. Holy, but rude.")
            self.snd("heal", 0.7)
            self.burst(e.x, e.y - 100, 16, (255, 225, 130))

    def kill_enemy(self, e):
        e.dead = True
        e.state = "dead"
        e.death_t = 0.0
        self.burst(e.x, e.y - 80, 16, (210, 210, 230))
        # soul wisps fly to the player
        for _ in range(9):
            self.particles.append(dict(x=e.x + self.rng.uniform(-16, 16),
                                       y=e.y - 70 + self.rng.uniform(-24, 24),
                                       vx=self.rng.uniform(-40, 40), vy=self.rng.uniform(-60, -10),
                                       t=self.rng.uniform(0.7, 1.1), col=(232, 196, 96),
                                       size=4, grav=0, homing=True))
        if e.boss_kind:
            kind = e.boss_kind
            self.boss_dead[kind] = True
            self.souls += e.souls
            self.banner = ("GREAT ENEMY FELLED", (232, 196, 96), 3.0, 3.0)
            self.snd("victory", 0.9)
            self.slowmo_t = 0.9
            self.floater(e.x, e.y - 200, f"+{e.souls}", (232, 196, 96), 34)
            if kind == "jesus":
                self.toast("SEAL OF THE DAWN — BROKEN. A hymn ends; somewhere, a stone stops rolling.")
            elif kind == "bach":
                self.toast("SEAL OF THE FUGUE — BROKEN. The organ falls silent mid-note.")
            elif kind == "omid":
                self.toast("Beyond the throne, a stair spirals down into lamplight...")
            if self.seals_broken():
                self.toast("Both Seals are broken. The throne fog in the castle approach dissolves!")
            self.boss_ref = None
            self.save()
        elif e.souls:
            self.souls += e.souls
            self.floater(e.x, e.y - 150, f"+{e.souls}", (232, 196, 96), 22)
            self.snd("heal", 0.25)

    def damage_player(self, dmg, poise_hit=0, from_dir=0):
        if self.mode != "play":
            return False
        if self.roll_t > 0 or self.iframes_t > 0:
            return False
        blocking = self._blocking()
        frontal = from_dir == 0 or sign(from_dir) == self.facing
        dealt = dmg
        if self.stagger_t > 0:
            dealt = int(dmg * 1.25)
            blocking = False
        if blocking and frontal:
            dealt = max(1, int(dmg * 0.22))
            self.stam -= 16 + poise_hit
            self.stam_delay = 0.7
            self.snd("hit", 0.45)
            if self.stam <= 0:
                self.stam = 0
                self.stagger_t = 0.9
                self.toast("GUARD BREAK! Staggered!")
                self.snd("hurt", 0.8)
        else:
            self.snd("hurt", 0.8)
        self.hp -= dealt
        self.hurt_t = 0.35
        self.iframes_t = 0.55
        self.shake_t = 0.22
        self.shake_mag = 5
        if self.drink_t > 0:
            self.drink_t = 0
            self.toast("Estus interrupted!")
        if self.atk:
            self.atk = None
            self.atk_buffer = None
        if self.hp <= 0:
            self.hp = 0
            self.die()
        return True

    def _blocking(self):
        return ("block" in self.held and self.atk is None and self.drink_t <= 0
                and self.roll_t <= 0 and self.stagger_t <= 0 and self.stam > 0)

    def try_roll(self, dir_hint=0):
        if self.roll_t > 0 or self.stagger_t > 0 or self.drink_t > 0:
            return
        if self.stam < 20:
            return
        self.stam -= 20
        self.stam_delay = 0.5
        d = dir_hint or self.facing
        self.roll_dir = d
        self.roll_t = 0.38
        self.atk = None
        self.snd("roll", 0.6)
        self.dust(self.px, GROUND, 6)

    def try_estus(self):
        if self.estus <= 0:
            self.toast("No Estus left. Seek a bonfire.")
            self.snd("hurt", 0.4)
            return
        if self.drink_t > 0 or self.roll_t > 0 or self.stagger_t > 0 or self.atk:
            return
        if self.hp >= self.hp_max():
            return
        self.drink_t = 1.05
        self.drink_done = False
        self.snd("heal", 0.5)

    # ---------- fx helpers ----------
    def burst(self, x, y, n, col, speed=180):
        for _ in range(n):
            a = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(speed * 0.3, speed)
            self.particles.append(dict(x=x, y=y, vx=math.cos(a) * sp,
                                       vy=math.sin(a) * sp - 40,
                                       t=self.rng.uniform(0.25, 0.6), col=col,
                                       size=self.rng.randint(2, 5), grav=520, homing=False))

    def dust(self, x, y, n):
        for _ in range(n):
            self.particles.append(dict(x=x + self.rng.uniform(-14, 14), y=y - 3,
                                       vx=self.rng.uniform(-50, 50), vy=self.rng.uniform(-46, -8),
                                       t=self.rng.uniform(0.3, 0.7), col=(168, 158, 140),
                                       size=self.rng.randint(3, 6), grav=-60, homing=False))

    def floater(self, x, y, text, col, size=20):
        self.floaters.append(dict(x=x, y=y, text=text, t=1.1, col=col, size=size))

    # ---------- enemy AI ----------
    def update_enemy(self, e, dt):
        if e.dead:
            e.death_t += dt
            return
        if e.flash_t > 0:
            e.flash_t -= dt
        if e.hurt_t > 0:
            e.hurt_t -= dt
        if e.poise_regen > 0:
            e.poise_regen -= dt
            if e.poise_regen <= 0:
                e.poise = e.poise_max
        dx = self.px - e.x
        dist = abs(dx)
        if e.state == "intro":
            e.t += dt
            e.facing = sign(dx) or 1
            if e.t > 1.3:
                e.state = "chase"
                e.aggro = True
            return
        if not e.aggro:
            if dist < e.aggro_r and abs(self.py - GROUND) < 200 and self.mode == "play":
                e.aggro = True
                e.facing = sign(dx) or 1
                if e.boss_kind:
                    self.snd("roar", 0.6)
            else:
                e.anim_t += dt * 0.6
                return
        e.facing = sign(dx) or e.facing
        spd_mul = 1.35 if (e.boss_kind == "omid" and e.enraged) else 1.0

        if e.state == "stagger":
            e.t += dt
            if e.t >= 1.6:
                e.state = "chase"
                e.t = 0
            return

        if e.state in ("idle", "chase"):
            e.state = "chase"
            # boss specials first
            if e.boss_kind and self._boss_special(e, dist, dt):
                return
            if e.cast:
                e.cast_cd -= dt
                if dist > e.rng:
                    self._move_enemy(e, sign(dx) * e.spd * spd_mul * dt)
                elif dist < 200:
                    self._move_enemy(e, -sign(dx) * e.spd * 0.55 * spd_mul * dt)
                if e.cast_cd <= 0 and dist < 620 and dist > 70:
                    e.state = "cast"
                    e.t = 0
                    self.snd("projectile", 0.4)
                return
            if dist > e.rng * 0.94:
                self._move_enemy(e, sign(dx) * e.spd * spd_mul * dt)
            elif self.mode == "play" and abs(self.py - e.y) < 130:
                e.state = "windup"
                e.t = 0
                e.strike_hit = False
                e.combo_left = 1 if (e.boss_kind == "omid" and self.rng.random() < 0.45) else 0
            return

        if e.state == "cast":
            e.t += dt
            dur = 0.9 if e.boss_kind == "bach" else 0.75
            if e.boss_kind == "buddha":
                dur = 1.1
            if e.t >= dur:
                e.state = "recover"
                e.t = 0
                e.cast_cd = self.rng.uniform(2.2, 3.4)
                self._fire_boss_cast(e)
            return

        if e.state == "windup":
            e.t += dt
            if e.t >= e.windup:
                e.state = "strike"
                e.t = 0
                e.strike_hit = False
                self.snd("swing", 0.4)
            return

        if e.state == "strike":
            e.t += dt
            self._move_enemy(e, e.facing * 130 * dt * spd_mul)
            if not e.strike_hit and e.t >= e.strike_dur * 0.45:
                e.strike_hit = True
                reach = e.rng + 34
                if abs(self.px - e.x) < reach and sign(self.px - e.x) == e.facing \
                        and abs(self.py - e.y) < 140:
                    self.damage_player(e.dmg, poise_hit=8, from_dir=self.px - e.x)
            if e.t >= e.strike_dur:
                if e.combo_left > 0:
                    e.combo_left -= 1
                    e.state = "windup"
                    e.t = 0
                    e.strike_hit = False
                else:
                    e.state = "recover"
                    e.t = 0
            return

        if e.state == "recover":
            e.t += dt
            if e.t >= e.recover_dur:
                e.state = "chase"
                e.t = 0
            return

    def _move_enemy(self, e, dx):
        nx = clamp(e.x + dx, 50, self.spec["length"] - 50)
        e.x = nx
        e.anim_t += abs(dx) / 9.0

    def _boss_special(self, e, dist, dt):
        """Returns True if a special action was taken this frame."""
        k = e.boss_kind
        if k == "buddha":
            # meditation heal when player keeps distance
            if dist > 430:
                e.meditate_t += dt
                if e.meditate_t > 1.2 and e.hp < e.maxhp:
                    e.hp = min(e.maxhp, e.hp + 6 * dt)
                    if self.rng.random() < 0.3:
                        self.particles.append(dict(x=e.x + self.rng.uniform(-30, 30),
                                                   y=e.y - self.rng.uniform(0, 130),
                                                   vx=0, vy=-30, t=0.5, col=(246, 204, 120),
                                                   size=3, grav=0, homing=False))
                    return True   # stays meditating (no move this frame)
            else:
                e.meditate_t = 0
            if dist > 250 and dist < 700:
                e.state = "cast"
                e.t = 0
                self.snd("projectile", 0.5)
                return True
            return False
        e.special_cd -= dt * (1.3 if (k == "omid" and e.enraged) else 1.0)
        if e.special_cd > 0:
            return False
        if k == "jesus":
            if dist > 240 and self.mode == "play":
                self.smite_marks.append(dict(x=self.px, y=GROUND, t=0.95, struck=False))
                self.snd("lockon", 0.5)
                e.special_cd = self.rng.uniform(5.5, 7.5)
                return True
        elif k == "bach":
            if dist > 210:
                e.state = "cast"
                e.t = 0
                e.special_cd = self.rng.uniform(4.5, 6.5)
                return True
        elif k == "omid":
            if e.phase2 and 280 < dist < 720:
                self._spawn_proj(e.x + e.facing * 30, e.y - 100, self.dmg_knife(e), "knife")
                e.special_cd = self.rng.uniform(4.0, 6.0)
                return True
        return False

    def dmg_knife(self, e):
        return 12

    def _fire_boss_cast(self, e):
        if e.boss_kind == "bach":
            # five-note fan aimed at the player's chest height
            for off in (-0.28, -0.14, 0.0, 0.14, 0.28):
                vx = e.facing * 330 * math.cos(off)
                vy = (self.py - 90 - (e.y - 122)) * 0.35 + off * -160
                self.projectiles.append(Projectile(e.x + e.facing * 44, e.y - 122, vx, vy, 13, "note"))
            self.snd("projectile", 0.6)
        elif e.boss_kind == "buddha":
            for off in (-0.22, 0.0, 0.22):
                vx = e.facing * 235
                vy = off * -170
                self.projectiles.append(Projectile(e.x + e.facing * 54, e.y - 110, vx, vy, 17, "wave"))
            self.snd("projectile", 0.6)
        elif e.boss_kind == "jesus":
            self._spawn_proj(e.x + e.facing * 40, e.y - 120, e.dmg, "orb")
        elif e.cast or e.kind == "cultist":
            self._spawn_proj(e.x + e.facing * 36, e.y - 118, e.dmg, "orb")
        # cultist motes
        self.burst(e.x + e.facing * 40, e.y - 118, 5, (196, 150, 255), 90)

    def _spawn_proj(self, x, y, dmg, kind):
        sp = 350 if kind == "orb" else 430
        vx = self.facing * sp
        vy = clamp((self.py - 80 - y) * 0.5, -160, 160)
        self.projectiles.append(Projectile(x, y, vx, vy, dmg, kind))

    def _enemy_separation(self):
        alive = [e for e in self.enemies if not e.dead]
        for i in range(len(alive)):
            for j in range(i + 1, len(alive)):
                a, b = alive[i], alive[j]
                d = b.x - a.x
                if abs(d) < 46:
                    push = (46 - abs(d)) * 0.5
                    a.x -= sign(d or 1) * push
                    b.x += sign(d or 1) * push

    # ---------- player update ----------
    def update_player(self, dt, held, pressed):
        # stamina
        if self.stam_delay > 0:
            self.stam_delay -= dt
        elif self.stam < self.stam_max():
            self.stam = min(self.stam_max(), self.stam + 27 * dt)
        if self.iframes_t > 0:
            self.iframes_t -= dt
        if self.hurt_t > 0:
            self.hurt_t -= dt
        if self.stagger_t > 0:
            self.stagger_t -= dt
        if self.coyote > 0:
            self.coyote -= dt
        if self.jump_buf > 0:
            self.jump_buf -= dt

        # --- roll ---
        if self.roll_t > 0:
            self.roll_t -= dt
            sp = 540 * (0.45 + 0.55 * (self.roll_t / 0.38))
            self.px += self.roll_dir * sp * dt
            if self.on_ground and self.rng.random() < 0.5:
                self.dust(self.px, self.py, 1)
            self._clamp_player()
            self._platform_physics(dt, air_roll=True)
            return

        # --- turning / facing ---
        move_dir = 0
        if "left" in held:
            move_dir = -1
        if "right" in held:
            move_dir = 1
        if move_dir:
            self.facing = move_dir

        # double-tap dash-roll
        for dname, dval in (("left", -1), ("right", 1)):
            if dname + "_tap" in pressed:
                last = self.last_dir_tap.get(dname, -9)
                if self.time - last < 0.28 and self.atk is None:
                    self.try_roll(dval)
                self.last_dir_tap[dname] = self.time

        locked = self.atk is not None or self.drink_t > 0 or self.stagger_t > 0
        spd = 268
        if self._blocking():
            spd *= 0.45
        if self.atk:
            spd *= 0.38
        if self.drink_t > 0 or self.stagger_t > 0:
            spd = 0
        self.pvx = move_dir * spd
        # attack forward step
        if self.atk and self.on_ground:
            a = self.atk
            if a["t"] < a["dur"] * 0.45:
                step_sp = 190 if a["kind"] == "heavy" else 130
                self.px += self.facing * step_sp * dt
        self.px += self.pvx * dt
        if move_dir and self.on_ground and not self.atk:
            self.run_phase += dt * (7.5 if not self._blocking() else 4.0)
            if self.rng.random() < dt * 6:
                self.dust(self.px - self.facing * 10, self.py, 1)
        self._clamp_player()

        # --- jump ---
        if "jump" in pressed:
            self.jump_buf = 0.12
        if self.jump_buf > 0 and (self.on_ground or self.coyote > 0) and not locked:
            self.pvy = -830
            self.on_ground = False
            self.coyote = 0
            self.jump_buf = 0
            self.snd("jump", 0.35)
            self.dust(self.px, self.py, 4)
        self._platform_physics(dt)

        # --- attack progress ---
        if self.atk:
            a = self.atk
            a["t"] += dt
            heavy = a["kind"] == "heavy"
            hit_at = a["dur"] * (0.42 if not heavy else 0.5)
            if not a["hit_done"] and a["t"] >= hit_at:
                a["hit_done"] = True
                self._attack_hit(heavy)
            if a["t"] >= a["dur"]:
                self.atk = None
                if self.atk_buffer is not None:
                    buf = self.atk_buffer
                    self.atk_buffer = None
                    self.try_attack(buf)

        # --- drink ---
        if self.drink_t > 0:
            self.drink_t -= dt
            if not self.drink_done and self.drink_t <= 0.35:
                self.drink_done = True
                self.estus -= 1
                heal = int(self.hp_max() * 0.45) + 20
                self.hp = min(self.hp_max(), self.hp + heal)
                self.snd("heal", 0.7)
                self.floater(self.px, self.py - 170, f"+{heal}", (120, 230, 140), 26)
                self.burst(self.px, self.py - 90, 8, (140, 240, 150), 90)

        # --- pressed actions ---
        if "attack" in pressed:
            self.try_attack(False)
        if "heavy" in pressed:
            self.try_attack(True)
        if "roll" in pressed:
            self.try_roll(move_dir or self.facing)
        if "estus" in pressed:
            self.try_estus()
        if "interact" in pressed:
            self.do_interact()

    def _clamp_player(self):
        spec = self.spec
        lo, hi = 46, spec["length"] - 46
        # Moses ward barrier (crypt east door)
        if self.level_id == "crypt" and not self.flags.get("ward_open"):
            ward_x = 3060
            if self.px > ward_x and getattr(self, "_ward_side", 0) >= 0:
                self.px = ward_x
                self.pvx = min(self.pvx, 0)
            elif self.px < ward_x:
                self._ward_side = -1
            else:
                self._ward_side = 1
        self.px = clamp(self.px, lo, hi)

    def _platform_physics(self, dt, air_roll=False):
        if not self.on_ground:
            self.pvy += 2200 * dt
            self.pvy = min(self.pvy, 1400)
        prev_bottom = self.py
        self.py += self.pvy * dt
        ground = GROUND
        # one-way platforms: land when falling onto top
        landed = False
        if self.pvy >= 0:
            cand = GROUND
            for (x0, x1, top) in self.spec.get("platforms", []):
                if x0 - 6 <= self.px <= x1 + 6 and prev_bottom <= top + 2 and self.py >= top:
                    cand = min(cand, top)
            if self.py >= cand:
                self.py = cand
                landed = True
        if self.py >= GROUND:
            self.py = GROUND
            landed = True
        if landed:
            if not self.on_ground and self.pvy > 500:
                self.dust(self.px, GROUND, 5)
            self.pvy = 0
            self.on_ground = True
            self.coyote = 0.1
        elif self.on_ground and self.pvy > 0:
            self.on_ground = False

    # ---------- projectiles / smites / dio ----------
    def update_projectiles(self, dt):
        for p in self.projectiles:
            if p.dead:
                continue
            p.life -= dt
            p.vy += p.grav * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.life <= 0 or p.y >= GROUND - 2 or p.x < 10 or p.x > self.spec["length"] - 10:
                p.dead = True
                self.dust(p.x, min(p.y, GROUND), 3)
                continue
            if self.rng.random() < 0.6:
                self.particles.append(dict(x=p.x, y=p.y, vx=self.rng.uniform(-15, 15),
                                           vy=self.rng.uniform(-20, 10), t=0.3,
                                           col=(210, 200, 180), size=3, grav=0, homing=False))
            if p.friendly:
                t = p.target
                if t and not t.dead and math.hypot(p.x - t.x, p.y - (t.y - 90)) < 46:
                    p.dead = True
                    self.damage_enemy(t, p.dmg, 12, False)
                    self.snd("hit", 0.5)
                continue
            if math.hypot(p.x - self.px, p.y - (self.py - 78)) < 34:
                p.dead = True
                self.damage_player(p.dmg, poise_hit=6, from_dir=p.x - self.px)
                self.burst(p.x, p.y, 6, (220, 200, 180), 130)
        self.projectiles = [p for p in self.projectiles if not p.dead]

    def update_smites(self, dt):
        for m in self.smite_marks:
            m["t"] -= dt
            if m["t"] <= 0 and not m["struck"]:
                m["struck"] = True
                self.snd("smite", 0.85)
                self.shake_t = max(self.shake_t, 0.18)
                self.shake_mag = 6
                for i in range(14):
                    self.particles.append(dict(x=m["x"] + self.rng.uniform(-16, 16),
                                               y=GROUND - self.rng.uniform(0, 210),
                                               vx=self.rng.uniform(-30, 30), vy=self.rng.uniform(-160, -40),
                                               t=self.rng.uniform(0.3, 0.6), col=(255, 224, 130),
                                               size=4, grav=0, homing=False))
                if abs(self.px - m["x"]) < 58 and abs(self.py - GROUND) < 40:
                    self.damage_player(24, poise_hit=10, from_dir=1)
        self.smite_marks = [m for m in self.smite_marks if not m.get("struck")]

    def update_dio(self, dt):
        if not self.flags.get("dio_help") or not self.in_arena or self.level_id != "jesus":
            return
        if self.boss_dead.get("jesus") or not self.boss_ref or self.boss_ref.dead:
            return
        self.dio_cd -= dt
        if self.dio_cd <= 0:
            self.dio_cd = self.rng.uniform(5.0, 7.0)
            boss = self.boss_ref
            sx = self.px - self.facing * 160
            sy = self.py - 190
            vx = (boss.x - sx) * 1.1
            vy = -260
            self.projectiles.append(Projectile(sx, sy, vx, vy, 26, "stone",
                                               friendly=True, target=boss, grav=520))
            self.snd("projectile", 0.5)
            if not self.flags.get("dio_thrown"):
                self.flags["dio_thrown"] = True
                self.toast("DIO hurls a stone of moral support!")

    # ---------- fx update ----------
    def tick_fx(self, dt):
        pcx, pcy = self.px, self.py - 80
        for p in self.particles:
            p["t"] -= dt
            if p.get("homing"):
                dx, dy = pcx - p["x"], pcy - p["y"]
                d = math.hypot(dx, dy) or 1
                p["vx"] += dx / d * 1400 * dt
                p["vy"] += dy / d * 1400 * dt
                p["vx"] *= 0.96
                p["vy"] *= 0.96
                if d < 26:
                    p["t"] = 0
            else:
                p["vy"] += p.get("grav", 0) * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        self.particles = [p for p in self.particles if p["t"] > 0]
        for f in self.floaters:
            f["t"] -= dt
            f["y"] -= 40 * dt
        self.floaters = [f for f in self.floaters if f["t"] > 0]
        # bonfire embers
        spec = self.spec
        if not self.in_arena and spec.get("bonfire_x"):
            if self.rng.random() < dt * 14:
                bx = spec["bonfire_x"]
                self.particles.append(dict(x=bx + self.rng.uniform(-16, 16), y=GROUND - 30,
                                           vx=self.rng.uniform(-14, 14), vy=self.rng.uniform(-90, -40),
                                           t=self.rng.uniform(0.6, 1.3), col=(255, 170, 80),
                                           size=3, grav=-120, homing=False))

    # ---------- main step ----------
    def step(self, dt, held, pressed):
        self.held = held
        self._pressed = pressed
        # fades tick in real time
        if self.fade_dir == 1:
            self.fade += dt / 0.35
            if self.fade >= 1:
                self.fade = 1
                if self.pending:
                    fn, self.pending = self.pending, None
                    fn()
                self.fade_dir = -1
        elif self.fade_dir == -1:
            self.fade -= dt / 0.35
            if self.fade <= 0:
                self.fade = 0
                self.fade_dir = 0
        if self.banner:
            txt, col, t, dur = self.banner
            self.banner = (txt, col, t - dt, dur) if t - dt > 0 else None
        if self.location_banner:
            txt, t = self.location_banner
            self.location_banner = (txt, t - dt) if t - dt > 0 else None
        self.toasts = [(t, x - dt) for (t, x) in self.toasts if x - dt > 0]
        self.shake_t = max(0.0, self.shake_t - dt)
        if "mute" in pressed and self.sfx:
            try:
                self.sfx.toggle_mute()
            except Exception:
                pass

        if self.mode == "title":
            self.time += dt
            if "confirm" in pressed:
                if self.has_save:
                    self.continue_game()
                else:
                    self.new_game()
            elif "newgame" in pressed:
                self.new_game()
            return
        if self.mode == "dead":
            self.dead_t += dt
            self.tick_fx(dt * 0.3)
            if self.dead_t > 2.4 and ("confirm" in pressed or self.dead_t > 3.4):
                self.respawn()
            return
        if self.mode == "win":
            self.time += dt
            if "confirm" in pressed:
                self.mode = "title"
                self.has_save = os.path.exists(SAVE_PATH)
            return
        if self.mode == "pause":
            if "cancel" in pressed or "confirm" in pressed:
                self.mode = "play"
            elif "quit" in pressed:
                self.mode = "title"
                self.has_save = os.path.exists(SAVE_PATH)
            return

        # play
        if self.hitstop > 0:
            self.hitstop -= dt
            return
        if self.slowmo_t > 0:
            self.slowmo_t -= dt
            self.time_scale = 0.25
        else:
            self.time_scale = min(1.0, self.time_scale + dt * 2.5)
        dt *= self.time_scale
        self.time += dt
        self.playtime += dt

        if "cancel" in pressed and self.sub == "explore":
            self.mode = "pause"
            return

        if self.sub == "dialogue" and self.dialog:
            d = self.dialog
            on_choice = d.get("choice") and d["idx"] == len(d["lines"]) - 1
            if on_choice:
                if "num1" in pressed:
                    self.advance_dialog(1)
                elif "num2" in pressed:
                    self.advance_dialog(2)
            elif "interact" in pressed or "confirm" in pressed:
                self.advance_dialog(1)
            self.tick_fx(dt)
            return

        if self.sub == "bonfire":
            if "num1" in pressed:
                self.buy_level("vit")
            elif "num2" in pressed:
                self.buy_level("str")
            elif "num3" in pressed:
                self.buy_level("end")
            elif "interact" in pressed or "cancel" in pressed or "confirm" in pressed:
                self.sub = "explore"
            self.tick_fx(dt)
            return

        # explore
        # double-tap detection (pressed edges from main loop events)
        for dname in ("left", "right"):
            if dname + "_tap" in pressed:
                pass  # handled inside update_player via pressed set
        self.update_player(dt, held, pressed)
        for e in list(self.enemies):
            self.update_enemy(e, dt)
        self._enemy_separation()
        self.update_projectiles(dt)
        self.update_smites(dt)
        self.update_dio(dt)
        self.tick_fx(dt)
        self.enemies = [e for e in self.enemies if not (e.dead and e.death_t > 1.1)]
        # bloodstain reclaim
        bs = self.bloodstain
        if bs and not self.in_arena and bs["level"] == self.level_id:
            if abs(bs["x"] - self.px) < 46 and abs(self.py - GROUND) < 60:
                self.souls += bs["souls"]
                self.toast(f"Souls reclaimed: +{bs['souls']}")
                self.snd("bonfire", 0.5)
                self.burst(self.px, self.py - 90, 12, (120, 230, 140), 120)
                self.bloodstain = None
                self.save()
        # camera follow (smooth)
        spec = self.spec
        target = clamp(self.px + self.facing * 110 - VW // 2, 0, max(0, spec["length"] - VW))
        if spec["length"] <= VW:
            target = (spec["length"] - VW) / 2
        self.cam_x += (target - self.cam_x) * min(1.0, dt * 6)

    def buy_level(self, stat):
        cost = self.level_cost(stat)
        if self.souls < cost:
            self.toast(f"Not enough souls for {stat.upper()} (need {cost}).")
            self.snd("hurt", 0.4)
            return
        self.souls -= cost
        if stat == "vit":
            self.vit += 1
            self.hp = self.hp_max()
        elif stat == "str":
            self.str_ += 1
        else:
            self.end += 1
            self.stam = self.stam_max()
        new_lvl = {"vit": self.vit, "str": self.str_, "end": self.end}[stat]
        self.toast(f"{stat.upper()} raised to {new_lvl}!")
        self.snd("bonfire", 0.6)
        self.save()

    # ---------- drawing ----------
    def vignette(self):
        if self._vignette is None:
            small = pygame.Surface((320, 180), pygame.SRCALPHA)
            for i in range(320):
                for j in range(0, 180, 2):
                    dx = (i - 160) / 160
                    dy = (j - 90) / 90
                    d = math.sqrt(dx * dx + dy * dy)
                    a = int(150 * clamp((d - 0.55) / 0.8, 0, 1) ** 1.5)
                    if a > 2:
                        small.set_at((i, j), (2, 2, 6, a))
                        if j + 1 < 180:
                            small.set_at((i, j + 1), (2, 2, 6, a))
            self._vignette = pygame.transform.smoothscale(small, (VW, VH))
        return self._vignette

    def render(self, surf):
        shake_x = shake_y = 0
        if self.shake_t > 0:
            m = self.shake_mag * (self.shake_t / 0.25)
            shake_x = self.rng.uniform(-m, m)
            shake_y = self.rng.uniform(-m, m)
        world = pygame.Surface((VW, VH))
        if self.mode == "title":
            self._render_title(world)
        else:
            self._render_world(world)
        surf.blit(world, (int(shake_x), int(shake_y)))
        if self.mode == "win":
            self._draw_win(surf)
            return
        if self.mode != "title":
            self._draw_hurt(surf)
            self._draw_hud(surf)
        if self.fade > 0:
            black = pygame.Surface((VW, VH))
            black.fill((0, 0, 0))
            black.set_alpha(int(255 * clamp(self.fade, 0, 1)))
            surf.blit(black, (0, 0))

    def _render_title(self, world):
        cam = (self.time * 26) % 1200
        A.draw_backdrop(world, "crypt", cam, self.time, seed=5)
        # hero silhouette foreground
        A.draw_floor(world, "crypt", cam, self.time, seed=5)
        A.draw_character(world, "player", 1020, GROUND, 1, "idle", self.time, 0.5, scale=1.55)
        dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
        dim.fill((4, 4, 10, 96))
        world.blit(dim, (0, 0))
        self._text(world, "THE LAST", VW // 2 - 120, 92, 86, (238, 222, 170), bold=True, center=True)
        self._text(world, "TESTAMENT", VW // 2 - 120, 178, 86, (238, 222, 170), bold=True, center=True)
        self._text(world, "Omid Dana stole the book that binds heaven. Go take it back.",
                   VW // 2 - 120, 282, 23, (205, 195, 180), center=True)
        if self.has_save:
            self._text(world, "ENTER — continue the pilgrimage", VW // 2 - 120, 336, 29, (255, 205, 110), bold=True, center=True)
            self._text(world, "BACKSPACE — begin anew (old soul erased)", VW // 2 - 120, 374, 20, (190, 180, 170), center=True)
        else:
            self._text(world, "ENTER — begin the pilgrimage", VW // 2 - 120, 344, 31, (255, 205, 110), bold=True, center=True)
        ctrl = [
            "A D — move      W / SPACE — jump      J / CLICK — strike",
            "K / RIGHT-CLICK — heavy      hold L — guard      SHIFT — roll",
            "R — estus      E — interact      1·2·3 at bonfires — grow stronger",
        ]
        yy = 438
        for line in ctrl:
            self._text(world, line, VW // 2 - 120, yy, 20, (185, 185, 192), center=True)
            yy += 28
        self._text(world, "death is only a delay. your souls lie where you fell.",
                   VW // 2 - 120, VH - 36, 19, (150, 140, 130), center=True)

    def _render_world(self, world):
        spec = self.spec
        cam = self.cam_x
        A.draw_backdrop(world, spec["theme"], cam, self.time, seed=spec.get("seed", 0))
        if self.in_arena:
            cx = spec["boss_x"] - cam
            if -300 < cx < VW + 300:
                A.draw_centerpiece(world, spec["centerpiece"], cx, GROUND, self.time, seed=spec.get("seed", 0))
        A.draw_floor(world, spec["theme"], cam, self.time, seed=spec.get("seed", 0),
                     level_w=spec["length"])
        self._draw_props(world)
        # entities: npcs, enemies, then player
        for (nk, nx) in self.npcs:
            sx = nx - cam
            if -160 < sx < VW + 160:
                A.draw_character(world, nk, sx, GROUND, 1, "idle", self.time + nx * 0.01, 0.5,
                                 scale=1.15)
        for e in self.enemies:
            self._draw_enemy(world, e)
        self._draw_player(world)
        self._draw_projectiles(world)
        self._draw_smites(world)
        self._draw_fx(world)

    def _draw_props(self, world):
        spec = self.spec
        cam = self.cam_x

        def vis(x):
            sx = x - cam
            return sx if -260 < sx < VW + 260 else None

        if not self.in_arena:
            if spec.get("bonfire_x"):
                sx = vis(spec["bonfire_x"])
                if sx is not None:
                    A.draw_bonfire_prop(world, sx, GROUND, self.time, seed=spec["bonfire_x"])
            for dg in spec.get("doors", []):
                sx = vis(dg["x"])
                if sx is not None:
                    # ward shimmer if locked ward door
                    A.draw_doorway(world, sx, GROUND)
                    if dg.get("ward") and not self.flags.get("ward_open"):
                        tmp = pygame.Surface((90, 240), pygame.SRCALPHA)
                        for i in range(240):
                            a = int(90 * math.sin(math.pi * i / 240) + 24 * math.sin(self.time * 3 + i * 0.3))
                            pygame.draw.line(tmp, (110, 190, 225, max(20, a)), (i % 90, i), (45, i))
                        world.blit(tmp, (int(sx - 45), int(GROUND - 240)))
                        A.draw_glow(world, sx, GROUND - 120, 200, (110, 190, 225), alpha=110)
            for fg in spec.get("fogs", []):
                sx = vis(fg["x"])
                if sx is not None:
                    locked = fg.get("sealed") and not self.seals_broken()
                    A.draw_fog_gate(world, sx, GROUND, self.time, seed=fg["x"], locked=locked)
            for (cx, kind, amt) in spec.get("chests", []):
                sx = vis(cx)
                if sx is not None:
                    opened = (self.level_id, cx) in self.chests_opened
                    A.draw_chest(world, sx, GROUND, opened=opened)
        else:
            # exit fog + chest + omid door
            sx = vis(spec["entry_x"] - 110)
            if sx is not None:
                A.draw_fog_gate(world, sx, GROUND, self.time, seed=3, locked=False)
            cx, kind, amt = spec["chest"]
            sx = vis(cx)
            if sx is not None:
                A.draw_chest(world, sx, GROUND, opened=(self.level_id, cx) in self.chests_opened)
            if self.level_id == "omid":
                sx = vis(spec["length"] - 170)
                if sx is not None:
                    A.draw_doorway(world, sx, GROUND)
                    if not self.boss_dead.get("omid"):
                        A.draw_glow(world, sx, GROUND - 100, 150, (255, 110, 80), alpha=70)
        # bloodstain
        bs = self.bloodstain
        if bs and not self.in_arena and bs["level"] == self.level_id:
            sx = vis(bs["x"])
            if sx is not None:
                A.draw_glow(world, sx, GROUND - 14, 150, (90, 230, 120), alpha=170)
                A.draw_glow(world, sx, GROUND - 34 + math.sin(self.time * 3) * 6, 70, (150, 255, 180), alpha=170)

    def _draw_enemy(self, world, e):
        sx = e.x - self.cam_x
        if sx < -320 or sx > VW + 320:
            return
        st = e.state
        if e.hurt_t > 0 and st not in ("dead",):
            dst, dt_, dur = "hurt", 0.22 - e.hurt_t, 0.22
        elif st == "chase":
            dst, dt_, dur = "walk", e.anim_t, 0.5
        elif st == "intro":
            dst, dt_, dur = "idle", self.time, 0.5
        elif st == "windup":
            dst, dt_, dur = "windup", e.t, e.windup
        elif st == "strike":
            dst, dt_, dur = "strike", e.t, e.strike_dur
        elif st == "cast":
            dst, dt_, dur = "cast", e.t, 0.8
        elif st == "recover":
            dst, dt_, dur = "recover", e.t, e.recover_dur
        elif st == "stagger":
            dst, dt_, dur = "stagger", e.t, 1.6
        elif st == "dead":
            dst, dt_, dur = "dead", e.death_t, 0.55
        else:
            dst, dt_, dur = "idle", self.time + e.anim_t, 0.5
        # knight guard pose when player closes in front
        if e.shield and st in ("idle", "chase") and self.mode == "play":
            if abs(self.px - e.x) < 230 and sign(self.px - e.x) == e.facing:
                dst, dt_, dur = "block", self.time, 0.5
        scale = SCALES.get(e.kind, 1.18)
        alpha = 255
        if e.dead:
            alpha = int(255 * clamp(1 - max(0.0, e.death_t - 0.45) / 0.65, 0, 1))
        cast_glow = st == "cast" or e.boss_kind in ("jesus", "buddha", "bach")
        A.draw_character(world, e.kind, sx, e.y, e.facing, dst, dt_, dur,
                         scale=scale, flash=e.flash_t > 0, alpha=alpha,
                         cast_glow=cast_glow)
        # enrage aura
        if e.boss_kind == "omid" and e.enraged and not e.dead:
            A.draw_glow(world, sx, e.y - 90, 300, (255, 70, 50), alpha=100)
        # hp bar
        if e.aggro and not e.dead and e.hp < e.maxhp and not e.boss_kind:
            bw = 74
            frac = clamp(e.hp / e.maxhp, 0, 1)
            bx, by = int(sx - bw / 2), int(e.y - A.KINDS[e.kind]["h"] * scale - 18)
            pygame.draw.rect(world, (14, 12, 16), (bx - 1, by - 1, bw + 2, 9))
            pygame.draw.rect(world, (186, 40, 44), (bx, by, int(bw * frac), 7))

    def _player_draw_state(self):
        if self.roll_t > 0:
            return "roll", 0.38 - self.roll_t, 0.38
        if self.stagger_t > 0:
            return "stagger", 0.9 - self.stagger_t, 1.6
        if self.drink_t > 0:
            return "drink", 1.05 - self.drink_t, 1.05
        if self.atk:
            a = self.atk
            heavy = a["kind"] == "heavy"
            wind = a["dur"] * (0.42 if heavy else 0.35)
            strike_end = wind + a["dur"] * 0.28
            if a["t"] < wind:
                return "windup", a["t"], wind
            if a["t"] < strike_end:
                return "strike", a["t"] - wind, a["dur"] * 0.28
            return "recover", a["t"] - strike_end, a["dur"] * 0.3
        if self._blocking():
            return "block", self.time, 0.5
        if not self.on_ground:
            return "jump", self.time, 0.5
        if abs(self.pvx) > 12:
            return "run", self.run_phase, 0.5
        return "idle", self.time, 0.5

    def _draw_player(self, world):
        if self.mode == "dead":
            return
        sx = self.px - self.cam_x
        st, t, dur = self._player_draw_state()
        A.draw_character(world, "player", sx, self.py, self.facing, st, t, dur,
                         scale=SCALES["player"], flash=self.hurt_t > 0.12)

    def _draw_projectiles(self, world):
        cols = {"orb": (180, 120, 255), "note": (240, 222, 150), "wave": (126, 204, 166),
                "knife": (225, 225, 235), "stone": (176, 164, 140)}
        for p in self.projectiles:
            sx = p.x - self.cam_x
            if sx < -80 or sx > VW + 80:
                continue
            col = cols.get(p.kind, (255, 255, 255))
            if p.kind == "stone":
                A.circle(world, sx, p.y, 9, col)
                A.circle(world, sx - 3, p.y - 3, 4, (210, 200, 180))
            elif p.kind == "knife":
                ang = math.atan2(p.vy, p.vx)
                tip = (sx + math.cos(ang) * 16, p.y + math.sin(ang) * 16)
                tail = (sx - math.cos(ang) * 12, p.y - math.sin(ang) * 12)
                A.seg_line(world, tail, tip, 4, col)
            else:
                A.draw_glow(world, sx, p.y, 74, col, alpha=170)
                A.circle(world, sx, p.y, 9, col)
                A.circle(world, sx - 3, p.y - 3, 4, (255, 255, 255))

    def _draw_smites(self, world):
        for m in self.smite_marks:
            sx = m["x"] - self.cam_x
            if sx < -120 or sx > VW + 120:
                continue
            frac = clamp(1 - m["t"] / 0.95, 0, 1)
            # converging ring
            r = 66 * (1 - frac) + 14
            pygame.draw.ellipse(world, (255, 210, 90), (int(sx - r), int(GROUND - 12), int(r * 2), 16), 3)
            # light column growing
            hgt = int(120 + 340 * frac)
            tmp = pygame.Surface((56, hgt), pygame.SRCALPHA)
            for i in range(hgt):
                a = int(165 * (1 - i / hgt) * frac)
                pygame.draw.line(tmp, (255, 224, 130, a), (28, i), (28, i))
                pygame.draw.line(tmp, (255, 224, 130, int(a * 0.6)), (17, i), (17, i))
                pygame.draw.line(tmp, (255, 224, 130, int(a * 0.6)), (39, i), (39, i))
            world.blit(tmp, (int(sx - 28), int(GROUND - hgt)))
            f = self.font(26, bold=True)
            img = f.render("!", True, (255, 90, 60))
            world.blit(img, (int(sx - img.get_width() / 2), int(GROUND - hgt - 34)))

    def _draw_fx(self, world):
        for p in self.particles:
            sx = p["x"] - self.cam_x
            if sx < -30 or sx > VW + 30:
                continue
            a = clamp(p["t"] / 0.4, 0, 1)
            col = p["col"]
            if a < 1:
                col = tuple(int(c * a) for c in col[:3])
            A.circle(world, sx, p["y"], max(1, p["size"]), col)
        for f in self.floaters:
            sx = f["x"] - self.cam_x
            if sx < -120 or sx > VW + 120:
                continue
            font = self.font(f["size"], bold=True)
            img = font.render(f["text"], True, f["col"])
            sh = font.render(f["text"], True, (10, 8, 10))
            world.blit(sh, (int(sx - img.get_width() / 2 + 2), int(f["y"] + 2)))
            world.blit(img, (int(sx - img.get_width() / 2), int(f["y"])))

    def _draw_hurt(self, surf):
        if self.hurt_t > 0:
            a = int(110 * clamp(self.hurt_t / 0.35, 0, 1))
            tmp = pygame.Surface((320, 180), pygame.SRCALPHA)
            w = 26
            for i in range(w):
                alpha = int(a * (1 - i / w))
                c = (185, 22, 22, alpha)
                pygame.draw.line(tmp, c, (i, 0), (i, 180))
                pygame.draw.line(tmp, c, (319 - i, 0), (319 - i, 180))
                pygame.draw.line(tmp, c, (0, i), (320, i))
                pygame.draw.line(tmp, c, (0, 179 - i), (320, 179 - i))
            surf.blit(pygame.transform.smoothscale(tmp, (VW, VH)), (0, 0))
        surf.blit(self.vignette(), (0, 0))

    # ---------- HUD ----------
    def _text(self, surf, txt, x, y, size, col, bold=False, center=False, shadow=True):
        f = self.font(size, bold)
        img = f.render(txt, True, col)
        if center:
            x -= img.get_width() // 2
        if shadow:
            surf.blit(f.render(txt, True, (0, 0, 0)), (x + 2, y + 2))
        surf.blit(img, (x, y))
        return img.get_height()

    def _bar(self, surf, x, y, w, h, frac, col, ghost=0.0):
        pygame.draw.rect(surf, (12, 10, 14), (x - 2, y - 2, w + 4, h + 4), border_radius=3)
        pygame.draw.rect(surf, (42, 36, 40), (x, y, w, h), border_radius=3)
        if ghost > frac:
            pygame.draw.rect(surf, (232, 214, 182), (x, y, int(w * clamp(ghost, 0, 1)), h), border_radius=3)
        pygame.draw.rect(surf, col, (x, y, int(w * clamp(frac, 0, 1)), h), border_radius=3)

    def _draw_hud(self, surf):
        # HP + stamina
        hp_frac = self.hp / self.hp_max()
        ghost = getattr(self, "_hp_ghost", hp_frac)
        if ghost > hp_frac:
            ghost = max(hp_frac, ghost - 0.004)
        else:
            ghost = hp_frac
        self._hp_ghost = ghost
        self._bar(surf, 26, 24, 360, 18, hp_frac, (184, 36, 42), ghost=ghost)
        st_frac = self.stam / self.stam_max()
        st_col = (92, 178, 86) if self.stam > 22 else (226, 164, 62)
        self._bar(surf, 26, 48, 310, 11, st_frac, st_col)
        self._text(surf, f"{int(self.hp)}", 396, 24, 19, (255, 232, 210), bold=True)
        # objective
        dawn = "BROKEN" if self.boss_dead.get("jesus") else "INTACT"
        fugue = "BROKEN" if self.boss_dead.get("bach") else "INTACT"
        of = self.font(17, bold=True)
        for i, line in enumerate((f"SEAL OF DAWN — {dawn}", f"SEAL OF THE FUGUE — {fugue}")):
            w = of.size(line)[0]
            surf.blit(of.render(line, True, (224, 204, 154)), (VW - 26 - w, 18 + i * 24))
        # estus
        A.flask(surf, 58, VH - 84, 44)
        for i in range(self.estus_max):
            col = (246, 152, 42) if i < self.estus else (74, 64, 56)
            A.circle(surf, 44 + i * 21, VH - 36, 6, col)
            A.circle(surf, 42 + i * 21, VH - 38, 2, (250, 226, 182))
        # souls
        sf = self.font(30, bold=True)
        s_txt = f"{self.souls}"
        w = sf.size(s_txt)[0]
        # diamond icon
        cx, cy = VW - 60 - w, VH - 54
        pygame.draw.polygon(surf, (232, 196, 96), [(cx, cy - 9), (cx + 8, cy), (cx, cy + 9), (cx - 8, cy)])
        surf.blit(sf.render(s_txt, True, (232, 196, 96)), (VW - 42 - w, VH - 70))
        # command hints (bottom strip, as in the reference)
        hints = [("ATTACK", "attack" in self._pressed or self.atk is not None),
                 ("DEFENSE", self._blocking()),
                 ("ROLL", self.roll_t > 0),
                 ("ESTUS", self.drink_t > 0)]
        bx = VW - 448
        for label, active in hints:
            col_bg = (122, 98, 54) if active else (46, 42, 50)
            pygame.draw.rect(surf, col_bg, (bx, VH - 34, 104, 24), border_radius=5)
            self._text(surf, label, bx + 52, VH - 31, 16, (242, 232, 204), bold=True, center=True, shadow=False)
            bx += 112
        # boss bar
        if self.boss_ref and not self.boss_ref.dead and self.boss_ref.aggro:
            b = self.boss_ref
            name = levels.ARENAS[b.boss_kind]["name"]
            self._text(surf, name, VW // 2, VH - 112, 25, (242, 222, 172), bold=True, center=True)
            self._bar(surf, VW // 2 - 330, VH - 80, 660, 15, b.hp / b.maxhp, (184, 36, 42))
        # interact prompt
        if self.sub == "explore" and self.mode == "play":
            t = self.interact_target()
            if t:
                _, kind, data = t
                if kind == "npc":
                    lab = "[E]  Prince Reza" if data == "reza" else f"[E]  Talk — {data.upper()}"
                elif kind == "bonfire":
                    lab = "[E]  Rest at bonfire"
                elif kind == "chest":
                    lab = "[E]  Open chest"
                elif kind == "fog":
                    lab = "[E]  Traverse the fog gate"
                elif kind == "door":
                    lab = f"[E]  {data['label']}"
                elif kind == "exit":
                    lab = "[E]  Leave the fog"
                elif kind == "omid_door":
                    lab = "[E]  Descend beyond the throne"
                else:
                    lab = ""
                if lab:
                    fnt = self.font(22, bold=True)
                    img = fnt.render(lab, True, (247, 232, 192))
                    x = VW // 2 - img.get_width() // 2
                    pygame.draw.rect(surf, (16, 14, 20), (x - 14, VH - 176, img.get_width() + 28, 36), border_radius=7)
                    pygame.draw.rect(surf, (120, 100, 58), (x - 14, VH - 176, img.get_width() + 28, 36), 1, border_radius=7)
                    surf.blit(img, (x, VH - 169))
            self._text(surf, "A D move · W/SPACE jump · J/click strike · K/right-click heavy · hold L guard · SHIFT roll · R estus · E interact",
                       24, VH - 26, 15, (152, 148, 152))
        if self.sub == "dialogue" and self.dialog:
            self._draw_dialog(surf)
        if self.sub == "bonfire":
            self._draw_bonfire_menu(surf)
        # toasts
        ty = 88
        for txt, tt in self.toasts:
            self._text(surf, txt, VW // 2, ty, 20, (237, 222, 182), center=True)
            ty += 27
        # location banner
        if self.location_banner:
            txt, t = self.location_banner
            a = clamp(min(t / 0.8, (3.0 - t) / 0.8 + 0.6), 0, 1)
            col = tuple(int(c * a) for c in (240, 224, 172))
            self._text(surf, txt, VW // 2, 116, 46, col, bold=True, center=True)
        # big banner
        if self.banner:
            txt, col, t, dur = self.banner
            a = clamp(min(1.0, t / 0.7, (dur - t) / 0.5 + 0.3), 0, 1) if dur > t else 1
            c2 = tuple(int(c * a) for c in col)
            self._text(surf, txt, VW // 2, 128, 54, c2, bold=True, center=True)
        if self.mode == "dead":
            self._text(surf, "YOU DIED", VW // 2, VH // 2 - 56, 96, (152, 24, 24), bold=True, center=True)
            self._text(surf, "the dark swallows you... press ENTER to rise at the bonfire",
                       VW // 2, VH // 2 + 44, 21, (202, 182, 162), center=True)
        if self.mode == "pause":
            dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
            dim.fill((4, 4, 8, 175))
            surf.blit(dim, (0, 0))
            self._text(surf, "THE PILGRIMAGE PAUSES", VW // 2, 196, 42, (240, 224, 172), bold=True, center=True)
            self._text(surf, "ESC / ENTER — resume", VW // 2, 268, 25, (222, 212, 192), center=True)
            self._text(surf, "Q — abandon to title (progress is kept at bonfires)", VW // 2, 304, 21, (182, 182, 192), center=True)

    def _draw_dialog(self, surf):
        d = self.dialog
        box = pygame.Rect(48, VH - 158, VW - 96, 122)
        pygame.draw.rect(surf, (15, 13, 21), box, border_radius=9)
        pygame.draw.rect(surf, (122, 102, 60), box, 2, border_radius=9)
        speaker, line = d["lines"][d["idx"]]
        self._text(surf, speaker, box.x + 20, box.y + 13, 21, (234, 198, 98), bold=True)
        f = self.font(23)
        words = line.split()
        rows, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if f.size(test)[0] > box.width - 44 and cur:
                rows.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            rows.append(cur)
        yy = box.y + 44
        for r in rows[:3]:
            surf.blit(f.render(r, True, (240, 232, 216)), (box.x + 20, yy))
            yy += 29
        if d.get("choice") and d["idx"] == len(d["lines"]) - 1:
            cx = box.x + 20
            cy = box.y + 92
            for opt in d["choice"]:
                self._text(surf, opt, cx, cy, 20, (247, 232, 182), bold=True)
                cx += 360
        elif int(self.time * 2) % 2 == 0:
            self._text(surf, "E >", box.x + box.width - 64, box.y + box.height - 28, 19, (202, 192, 162))

    def _draw_bonfire_menu(self, surf):
        dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
        dim.fill((6, 4, 10, 155))
        surf.blit(dim, (0, 0))
        cx, cy = VW // 2, 96
        self._text(surf, "BONFIRE", cx, cy, 48, (255, 182, 82), bold=True, center=True)
        self._text(surf, "memories deepen. the flame remembers you.", cx, cy + 58, 21, (212, 192, 162), center=True)
        rows = [
            ("1", "VITALITY — life", self.vit, self.level_cost("vit"), f"+24 HP  ->  {self.hp_max() + 24}"),
            ("2", "STRENGTH — damage", self.str_, self.level_cost("str"), f"light {self.dmg_light() + 3} · heavy {self.dmg_heavy() + 6}"),
            ("3", "ENDURANCE — stamina", self.end, self.level_cost("end"), f"stamina  ->  {self.stam_max() + 9}"),
        ]
        yy = cy + 118
        for key, label, lvl, cost, note in rows:
            afford = self.souls >= cost
            col = (242, 227, 192) if afford else (152, 142, 132)
            self._text(surf, f"[{key}] {label}", cx - 310, yy, 27, col, bold=True)
            self._text(surf, f"lv {lvl}", cx + 70, yy, 23, (202, 192, 162))
            self._text(surf, f"{cost} souls" + ("" if afford else "  (not enough)"), cx + 170, yy, 25,
                       (234, 198, 98) if afford else (152, 142, 132))
            self._text(surf, note, cx - 310, yy + 31, 18, (172, 167, 172))
            yy += 72
        self._text(surf, f"souls carried: {self.souls}", cx, yy + 8, 25, (234, 198, 98), bold=True, center=True)
        self._text(surf, "E / ESC — rise from the flame", cx, yy + 46, 21, (202, 192, 172), center=True)

    def _draw_win(self, surf):
        tmp = pygame.Surface((VW, VH))
        A.draw_backdrop(tmp, "castle", 400, self.time, seed=9)
        A.draw_floor(tmp, "castle", 400, self.time, seed=9)
        A.draw_character(tmp, "player", 860, GROUND, 1, "idle", self.time, 0.5, scale=1.5)
        A.draw_character(tmp, "reza", 760, GROUND, 1, "idle", self.time + 1, 0.5, scale=1.4)
        surf.blit(tmp, (0, 0))
        ov = pygame.Surface((VW, VH), pygame.SRCALPHA)
        ov.fill((6, 6, 12, 140))
        surf.blit(ov, (0, 0))
        self._text(surf, "THE LAST TESTAMENT", VW // 2, 132, 56, (255, 222, 122), bold=True, center=True)
        self._text(surf, "RESTORED", VW // 2, 200, 56, (255, 222, 122), bold=True, center=True)
        self._text(surf, "Prince Reza walks free into a dawn that remembers his name.",
                   VW // 2, 288, 25, (232, 222, 202), center=True)
        self._text(surf, "Omid Dana's jester still tells jokes to the fog. Some say the fog laughs.",
                   VW // 2, 322, 21, (192, 187, 182), center=True)
        stats = f"deaths {self.deaths} · souls carried {self.souls} · time {int(self.playtime // 60)}:{int(self.playtime % 60):02d}"
        self._text(surf, stats, VW // 2, 382, 23, (222, 207, 172), center=True)
        self._text(surf, "ENTER — title", VW // 2, 442, 25, (255, 207, 112), bold=True, center=True)


def main():
    pygame.init()
    screen = pygame.display.set_mode((VW, VH))
    pygame.display.set_caption("The Last Testament")
    canvas = pygame.Surface((VW, VH))
    game = Game()
    try:
        game.sfx = Sfx()
    except Exception:
        game.sfx = None
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        held, pressed = set(), set()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                k = ev.key
                if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    pressed.add("confirm")
                if k == pygame.K_ESCAPE:
                    pressed.add("cancel")
                if k in (pygame.K_e, pygame.K_f):
                    pressed.add("interact")
                if k == pygame.K_r:
                    pressed.add("estus")
                if k in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    pressed.add("jump")
                if k in (pygame.K_j, pygame.K_z):
                    pressed.add("attack")
                if k in (pygame.K_k, pygame.K_x):
                    pressed.add("heavy")
                if k == pygame.K_LSHIFT or k == pygame.K_RSHIFT:
                    pressed.add("roll")
                if k == pygame.K_m:
                    pressed.add("mute")
                if k == pygame.K_q:
                    pressed.add("quit")
                if k == pygame.K_BACKSPACE:
                    pressed.add("newgame")
                if k == pygame.K_1:
                    pressed.add("num1")
                if k == pygame.K_2:
                    pressed.add("num2")
                if k == pygame.K_3:
                    pressed.add("num3")
                if k in (pygame.K_a, pygame.K_LEFT):
                    pressed.add("left_tap")
                if k in (pygame.K_d, pygame.K_RIGHT):
                    pressed.add("right_tap")
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    pressed.add("attack")
                elif ev.button == 3:
                    pressed.add("heavy")
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            held.add("left")
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            held.add("right")
        if keys[pygame.K_l] or keys[pygame.K_c] or keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]:
            held.add("block")
        game.step(dt, held, pressed)
        game.render(canvas)
        screen.blit(canvas, (0, 0))
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
