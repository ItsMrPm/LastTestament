"""THE LAST TESTAMENT — a first-person pixel-art Souls-like corridor crawler.

You are the Ashen One. Omid Dana stole the Last Testament and caged Prince
Reza in his castle. Break the Seal of the Dawn (Jesus, west) and the Seal of
the Fugue (Bach, north-east), part the throne fog, and take back the book.

Rendered in one-point perspective (960x540) with a foreground sword arm,
like the fake-game screenshot that inspired it — but real-time Souls combat:
stamina, dodge i-frames, guard breaks, poise, estus, bonfires, dropped souls.
"""
import json
import math
import os
import random

import pygame

import art
import floors
import scene
from audio import Sfx

VW, VH = 960, 540
SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")

CARDINALS = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # E S W N
ENEMY_LETTERS = {"e": "skeleton", "h": "hollow", "d": "drowned",
                 "k": "knight", "c": "cultist", "r": "royal"}
NPC_LETTERS = {"m": "marigold", "o": "moses", "i": "dio", "a": "ali",
               "n": "navabi", "z": "reza"}
NPC_NAMES = {"marigold": "MARIGOLD", "moses": "MOSES", "dio": "DIO",
             "ali": "ALI DAEI", "navabi": "NAVABI", "reza": "PRINCE REZA"}

ENEMY_DEFS = {
    "skeleton": dict(hp=48, dmg=12, spd=1.45, rng=1.5, windup=0.55, strike=0.30, recover=0.70, poise=36, souls=40, weapon="sword"),
    "hollow": dict(hp=30, dmg=8, spd=2.05, rng=1.4, windup=0.34, strike=0.22, recover=0.50, poise=18, souls=25, weapon="rusty"),
    "drowned": dict(hp=76, dmg=17, spd=1.15, rng=1.55, windup=0.80, strike=0.38, recover=0.90, poise=56, souls=70, weapon="axe"),
    "knight": dict(hp=104, dmg=19, spd=1.35, rng=1.7, windup=0.65, strike=0.34, recover=0.80, poise=92, souls=115, weapon="greatsword", shield=True),
    "cultist": dict(hp=42, dmg=15, spd=1.30, rng=3.4, windup=0.70, strike=0.28, recover=0.90, poise=20, souls=55, weapon="orb_staff", cast=True),
    "royal": dict(hp=86, dmg=16, spd=1.50, rng=2.15, windup=0.50, strike=0.28, recover=0.80, poise=62, souls=125, weapon="sword"),
    "namjoo": dict(hp=175, dmg=11, spd=2.30, rng=1.5, windup=0.30, strike=0.20, recover=0.45, poise=42, souls=0, weapon="rusty", boss=True),
}
BOSS_DEFS = {
    "jesus": dict(hp=440, dmg=16, spd=1.50, rng=1.95, windup=0.70, strike=0.34, recover=0.85, poise=135, souls=650, weapon="cross_staff"),
    "buddha": dict(hp=400, dmg=19, spd=0.95, rng=2.05, windup=0.95, strike=0.40, recover=1.00, poise=175, souls=600, weapon=None),
    "bach": dict(hp=560, dmg=15, spd=1.35, rng=1.95, windup=0.60, strike=0.32, recover=0.80, poise=125, souls=850, weapon="cross_staff"),
    "omid": dict(hp=790, dmg=20, spd=1.60, rng=1.95, windup=0.55, strike=0.34, recover=0.75, poise=155, souls=1600, weapon="greatsword"),
}
# chest rewards keyed (area_id, x, y) -> (kind, amount) kind: souls|shard
CHEST_REWARDS = {
    ("crypt", 14, 6): ("souls", 200),
    ("flood", 12, 3): ("souls", 350),
    ("cathedral", 13, 3): ("souls", 400),
    ("castle", 12, 8): ("souls", 500),
    ("jesus", 5, 3): ("souls", 300),
    ("buddha", 4, 1): ("shard", 1),
    ("bach", 1, 3): ("souls", 300),
    ("omid", 9, 3): ("souls", 600),
}


def ang_of(dx, dy):
    return math.atan2(dy, dx)


def adiff(a, b):
    """smallest signed angle a-b in radians"""
    d = (a - b) % (2 * math.pi)
    if d > math.pi:
        d -= 2 * math.pi
    return d


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Enemy:
    def __init__(self, kind, x, y, boss=False):
        d = (BOSS_DEFS if boss else ENEMY_DEFS)[kind]
        self.kind = kind
        self.boss_kind = kind if boss else None
        self.x, self.y = x, y
        self.hp = self.maxhp = d["hp"]
        self.dmg = d["dmg"]
        self.spd = d["spd"]
        self.rng = d["rng"]
        self.windup_t = d["windup"]
        self.strike_t = d["strike"]
        self.recover_t = d["recover"]
        self.poise = self.poise_max = d["poise"]
        self.souls = d["souls"]
        self.weapon = d.get("weapon")
        self.cast = d.get("cast", False)
        self.shield = d.get("shield", False)
        self.state = "idle"
        self.t = 0.0
        self.ang = math.pi / 2
        self.aggro = False
        self.dead = False
        self.death_t = 0.0
        self.flash_t = 0.0
        self.run_t = 0.0
        self.strike_hit = False
        self.poise_regen_t = 0.0
        self.cast_cd = random.uniform(1.2, 2.4)
        self.touch_cd = 0.0
        # boss extras
        self.special_cd = 3.0
        self.healed = False
        self.summoned = False
        self.phase2 = False
        self.enraged = False
        self.intro_t = 0.0


class Projectile:
    def __init__(self, x, y, vx, vy, dmg, kind, friendly=False, target=None):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.dmg = dmg
        self.kind = kind
        self.friendly = friendly
        self.target = target
        self.life = 4.0
        self.dead = False


class Game:
    def __init__(self, lib=None, sfx=None):
        self.lib = lib or art.sprites()
        self.sfx = sfx
        self.time = 0.0
        self.rng = random.Random(1234)
        self.mode = "title"          # title | play | dead | win | pause
        self.sub = "explore"         # explore | dialogue | bonfire
        self.banner = None           # (text, color, t, dur)
        self.location_banner = None
        self.toasts = []             # (text, t)
        self.fade = 0.0
        self.fade_dir = 0
        self.pending = None          # callable after fade-out
        self.has_save = os.path.exists(SAVE_PATH)
        self.shake_t = 0.0
        self.shake_mag = 0.0
        self.particles = []          # screen-space sparks
        self.floaters = []           # screen-space texts
        self.smite_marks = []        # jesus telegraphs {x,y,t}
        self.projectiles = []
        self.enemies = []
        self.npcs = []               # (kind, x, y)
        self.deaths = 0
        self.playtime = 0.0
        self.bloodstain = None       # dict(souls, floor, x, y)
        self.flags = {}
        self.boss_dead = {}
        self.chests_opened = set()
        self.bonfire = ("crypt", 8, 2)
        self.vit = self.str_ = self.end = 0
        self.souls = 0
        self.estus_max = 3
        self.estus = 3
        self.area = "crypt"          # floor id or arena id
        self.in_arena = False
        self.arena_from = None       # (floor_id, tx, ty)
        self.grid = []
        self.px = self.py = 1.5
        self.ang = 0.0
        self.hp = 100
        self.stam = 100
        self.stam_delay = 0.0
        self.atk = None
        self.atk_buffer = None
        self.roll_t = 0.0
        self.roll_dx, self.roll_dy = 1.0, 0.0
        self.drink_t = 0.0
        self.drink_done = False
        self.stagger_t = 0.0
        self.hurt_t = 0.0
        self.lock_target = None
        self.lock_snd_t = 0.0
        self.dialog = None           # dict(lines, idx, npc, on_end, choice)
        self.held = set()
        self.held_block = False
        self._pressed = set()
        self._arrive_tile = None     # stairs/arena tile we must step off first
        self._arena_warmed = False
        self.boss_ref = None
        self.boss_intro_t = 0.0
        self._fonts = {}
        self._reset_stats()
        self._load_area("crypt")
        self._place_at_start()

    # ---------- helpers ----------
    def snd(self, name, vol=0.7):
        if self.sfx:
            self.sfx.play(name, vol)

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
        total = self.vit + self.str_ + self.end
        return 90 + 70 * lvl + 30 * total

    def _reset_stats(self):
        self.hp = self.hp_max()
        self.stam = self.stam_max()

    # ---------- area / grid ----------
    def tile(self, gx, gy, grid=None):
        g = grid if grid is not None else self.grid
        if gy < 0 or gy >= len(g) or gx < 0 or gx >= len(g[0]):
            return "#"
        return g[gy][gx]

    def is_solid(self, gx, gy):
        ch = self.tile(gx, gy)
        if ch == "#":
            return True
        if ch == "W" and not self.flags.get("ward_open"):
            return True
        if ch in ("F", "G"):
            return True
        if ch == ">" and self.in_arena and self.area == "omid" and not self.boss_dead.get("omid"):
            return True
        return False

    def _load_area(self, area_id):
        self.in_arena = area_id in floors.ARENAS
        spec = (floors.ARENAS if self.in_arena else floors.FLOORS)[area_id]
        self.area_spec = spec
        self.area = area_id
        raw = spec["grid"]
        self.grid = [list(r) for r in raw]
        self.enemies = []
        self.projectiles = []
        self.smite_marks = []
        self.banner = None
        self.location_banner = None
        self.toasts = []
        self.boss_ref = None
        self.lock_target = None
        self.npcs = []
        H, W = len(raw), len(raw[0])
        boss_spawn = None
        for gy in range(H):
            for gx in range(W):
                ch = raw[gy][gx]
                cx, cy = gx + 0.5, gy + 0.5
                if ch in ENEMY_LETTERS:
                    self.enemies.append(Enemy(ENEMY_LETTERS[ch], cx, cy))
                elif ch in NPC_LETTERS:
                    self.npcs.append((NPC_LETTERS[ch], cx, cy))
                elif ch == "J":
                    boss_spawn = (cx, cy)
                elif ch == "C" and (area_id, gx, gy) in self.chests_opened:
                    self.grid[gy][gx] = ","
        if self.in_arena and boss_spawn and not self.boss_dead.get(area_id):
            b = Enemy(area_id, boss_spawn[0], boss_spawn[1], boss=True)
            b.intro_t = 1.4
            self.enemies.append(b)
            self.boss_ref = b

    def _find_tile(self, ch):
        for gy, row in enumerate(self.grid):
            for gx, c in enumerate(row):
                if c == ch:
                    return gx, gy
        return None

    def _place_at_start(self):
        p = self._find_tile("P")
        if p:
            self.px, self.py = p[0] + 0.5, p[1] + 0.5
            self.ang = 0.0

    def _arrive_at(self, ch):
        """Place player at first tile `ch` (or beside it if solid like fog)."""
        t = self._find_tile(ch)
        if not t:
            return
        gx, gy = t
        order = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # prefer north neighbour
        if not self.is_solid(gx, gy):
            self.px, self.py = gx + 0.5, gy + 0.5
            self._arrive_tile = (gx, gy)
            for dx, dy in order:
                if not self.is_solid(gx + dx, gy + dy):
                    self.ang = ang_of(dx, dy)
                    return
            self.ang = 0.0
            return
        # solid target (e.g. fog tile): stand on a walkable neighbour, face it
        for dx, dy in order:
            if not self.is_solid(gx + dx, gy + dy):
                self.px, self.py = gx + dx + 0.5, gy + dy + 0.5
                self._arrive_tile = None
                self.ang = ang_of(-dx, -dy)
                return

    def area_name(self):
        return self.area_spec["name"]

    def seed(self):
        if not self.in_arena:  # boss name banner replaces it in arenas
            self.location_banner = (self.area_name(), 3.0)

    # ---------- persistence ----------
    def save(self):
        data = dict(
            vit=self.vit, str=self.str_, end=self.end, souls=self.souls,
            estus_max=self.estus_max, estus=self.estus,
            flags=self.flags, boss_dead=self.boss_dead,
            chests=[list(c) for c in self.chests_opened],
            bonfire=list(self.bonfire), bloodstain=self.bloodstain,
            deaths=self.deaths, playtime=self.playtime,
        )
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
        self.bonfire = tuple(d.get("bonfire", ["crypt", 8, 2]))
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
        self.bonfire = ("crypt", 8, 2)
        self.bloodstain = None
        self.deaths = 0
        self.playtime = 0.0
        self._reset_stats()
        self.arena_from = None
        self._clear_anim()
        self._load_area("crypt")
        self._place_at_start()
        self.dialog = None
        self.sub = "explore"
        self.mode = "play"
        self.seed()

    def continue_game(self):
        if not self.load():
            self.new_game()
            return
        self.arena_from = None
        fid, bx, by = self.bonfire
        self._load_area(fid)
        self.px, self.py = bx + 0.5, by + 0.5
        # face a walkable neighbour
        for dx, dy in CARDINALS:
            if not self.is_solid(bx + dx, by + dy):
                self.ang = ang_of(dx, dy)
                break
        self.hp = self.hp_max()
        self.estus = self.estus_max
        self.dialog = None
        self.sub = "explore"
        self.mode = "play"
        self.seed()

    # ---------- transitions ----------
    def fade_to(self, fn):
        if self.fade_dir == 0 and self.pending is None:
            self.pending = fn
            self.fade_dir = 1

    def goto_floor(self, fid, arrive_ch="<"):
        def go():
            self._load_area(fid)
            self._arrive_at(arrive_ch)
            self._arena_warmed = False
            self.seed()
        self.fade_to(go)

    def enter_arena(self, arena_id, from_floor, ftx, fty):
        self.arena_from = (from_floor, ftx, fty)
        def go():
            was_dead = self.boss_dead.get(arena_id)
            self._load_area(arena_id)
            self._place_at_start()
            self._arrive_tile = self.player_cell()
            self._arena_warmed = False
            self.ang = -math.pi / 2  # face north
            if not was_dead:
                self.boss_intro_t = 1.6
                self.banner = (floors.ARENAS[arena_id]["name"], (232, 196, 96), 2.4, 2.4)
                self.snd("roar", 0.8)
            self.seed()
        self.fade_to(go)

    def exit_arena(self):
        if not self.arena_from:
            return
        fid, tx, ty = self.arena_from
        def go():
            self._load_area(fid)
            self._arrive_tile = None
            self.px, self.py = tx + 0.5, ty - 0.5  # just north of the fog tile
            self.ang = -math.pi / 2
            self.seed()
        self.fade_to(go)

    def die(self):
        self.deaths += 1
        self.snd("death", 0.9)
        self.banner = ("YOU DIED", (168, 28, 28), 2.6, 2.6)
        # drop souls
        if self.souls > 0:
            if self.in_arena and self.arena_from:
                fid, tx, ty = self.arena_from
                self.bloodstain = dict(souls=self.souls, floor=fid, x=tx + 0.5, y=ty - 0.5)
            else:
                self.bloodstain = dict(souls=self.souls, floor=self.area, x=self.px, y=self.py)
            self.souls = 0
        self.mode = "dead"
        self.dead_t = 0.0
        self.atk = None
        self.roll_t = 0.0
        self.drink_t = 0.0

    def respawn(self):
        fid, bx, by = self.bonfire
        self.arena_from = None
        self._load_area(fid)
        self.px, self.py = bx + 0.5, by + 0.5
        for dx, dy in CARDINALS:
            if not self.is_solid(bx + dx, by + dy):
                self.ang = ang_of(dx, dy)
                break
        self.hp = self.hp_max()
        self.stam = self.stam_max()
        self.estus = self.estus_max
        self.atk = None
        self.roll_t = 0.0
        self.drink_t = 0.0
        self.stagger_t = 0.0
        self.mode = "play"
        self.sub = "explore"
        self.seed()
        self.save()

    def rest_at_bonfire(self, gx, gy):
        self._clear_anim()
        self.bonfire = (self.area, gx, gy)
        self.hp = self.hp_max()
        self.stam = self.stam_max()
        self.estus = self.estus_max
        self.snd("bonfire", 0.8)
        # respawn floor enemies (keep boss state)
        fid = self.area
        self._load_area(fid)
        # _load_area resets position-related spawns only; player stays put
        self.save()
        self.toast("BONFIRE RESTED — soul recorded. The dark recedes... for now.")
        self.sub = "bonfire"

    def toast(self, text):
        self.toasts.append((text, 5.0))
        if len(self.toasts) > 3:
            self.toasts.pop(0)

    # ---------- movement / collision ----------
    def collide_move(self, e, dx, dy, radius=0.32):
        """Axis-separated circle vs solid tiles. e has x,y."""
        nx = e.x + dx
        if not self._blocked(nx, e.y, radius):
            e.x = nx
        ny = e.y + dy
        if not self._blocked(e.x, ny, radius):
            e.y = ny

    def _blocked(self, x, y, r):
        gx0 = int(math.floor(x - r))
        gx1 = int(math.floor(x + r))
        gy0 = int(math.floor(y - r))
        gy1 = int(math.floor(y + r))
        for gy in range(gy0, gy1 + 1):
            for gx in range(gx0, gx1 + 1):
                if self.is_solid(gx, gy):
                    # circle vs tile AABB
                    cx = clamp(x, gx, gx + 1)
                    cy = clamp(y, gy, gy + 1)
                    if (x - cx) ** 2 + (y - cy) ** 2 < r * r:
                        return True
        return False

    def player_cell(self):
        return int(math.floor(self.px)), int(math.floor(self.py))

    def front_cell(self):
        ca = round(self.ang / (math.pi / 2)) % 4
        dx, dy = CARDINALS[ca]
        gx, gy = self.player_cell()
        return gx + dx, gy + dy, ca

    # ---------- interaction ----------
    def interact_target(self):
        """Return (kind, gx, gy, npc_kind) for what's in front / nearby."""
        gx, gy, _ = self.front_cell()
        ch = self.tile(gx, gy)
        cand = []
        if ch in NPC_LETTERS:
            cand = [("npc", gx, gy, NPC_LETTERS[ch])]
        elif ch == "B":
            cand = [("bonfire", gx, gy, None)]
        elif ch == "C":
            cand = [("chest", gx, gy, None)]
        elif ch in ("F", "G"):
            cand = [("fog", gx, gy, ch)]
        elif ch == "W" and not self.flags.get("ward_open"):
            cand = [("ward", gx, gy, None)]
        if cand:
            return cand[0]
        # forgiving: nearest interactable within 1.45 tiles
        best = None
        for (nk, nx, ny) in self.npcs:
            d = math.hypot(nx - self.px, ny - self.py)
            if d < 1.6 and (best is None or d < best[0]):
                best = (d, ("npc", int(nx), int(ny), nk))
        for gy2 in range(int(self.py) - 1, int(self.py) + 2):
            for gx2 in range(int(self.px) - 1, int(self.px) + 2):
                c2 = self.tile(gx2, gy2)
                d = math.hypot(gx2 + 0.5 - self.px, gy2 + 0.5 - self.py)
                if d >= 1.6:
                    continue
                if c2 == "B" and (best is None or d < best[0]):
                    best = (d, ("bonfire", gx2, gy2, None))
                elif c2 == "C" and (best is None or d < best[0]):
                    best = (d, ("chest", gx2, gy2, None))
        return best[1] if best else None

    def seals_broken(self):
        return self.boss_dead.get("jesus") and self.boss_dead.get("bach")

    def do_interact(self):
        t = self.interact_target()
        if not t:
            return
        kind, gx, gy, extra = t
        if kind == "npc":
            self.talk_to(extra)
        elif kind == "bonfire":
            self.rest_at_bonfire(gx, gy)
        elif kind == "chest":
            self.open_chest(gx, gy)
        elif kind == "fog":
            if self.area == "castle" and not self.seals_broken():
                n = (not self.boss_dead.get("jesus")) + (not self.boss_dead.get("bach"))
                self.toast(f"The throne fog is sealed by {n} Seal(s) yet. Break them west and north-east.")
                return
            arena = self.area_spec.get("fog_to")
            if arena:
                self.enter_arena(arena, self.area, gx, gy)
        elif kind == "ward":
            if not self.flags.get("moses_met"):
                self.toast("A ward of parting waters bars the way. The prophet lingers north...")
            else:
                self.toast("The ward hums, unbroken. Speak to Moses again.")

    def open_chest(self, gx, gy):
        key = (self.area, gx, gy)
        if key in self.chests_opened:
            self.toast("Empty. Ashes and old dreams.")
            return
        self.chests_opened.add(key)
        self.grid[gy][gx] = ","
        kind, amt = CHEST_REWARDS.get(key, ("souls", 250))
        if kind == "shard":
            self.estus_max += 1
            self.estus = self.estus_max
            self.toast("ESTUS SHARD FOUND — flask capacity +1. Deeper drinks await.")
            self.snd("victory", 0.7)
        else:
            self.souls += amt
            self.toast(f"Opened chest: +{amt} souls.")
            self.snd("bonfire", 0.5)
        self.save()

    # ---------- dialogue ----------
    def _clear_anim(self):
        self.atk = None
        self.atk_buffer = None
        self.roll_t = 0.0
        self.drink_t = 0.0
        self.stagger_t = 0.0

    def start_dialog(self, lines, npc, on_end=None, choice=None):
        self._clear_anim()
        self.dialog = dict(lines=lines, idx=0, npc=npc, on_end=on_end, choice=choice)
        self.sub = "dialogue"

    def talk_to(self, npc):
        f = self.flags
        if npc == "marigold":
            def end():
                f["marigold_met"] = True
            self.start_dialog(floors.DIALOGS["marigold"], npc, end)
        elif npc == "moses":
            def end():
                f["moses_met"] = True
                if not f.get("ward_open"):
                    f["ward_open"] = True
                    self.toast("The ward breaks like a sigh. The east stairs stand open.")
                    self.snd("bonfire", 0.6)
                    self.save()
            lines = floors.DIALOGS["moses"] if not f.get("ward_open") else [
                ("MOSES", "The waters are parted, Ashen One. Down you go — mind the deep ones."),
            ]
            self.start_dialog(lines, npc, end)
        elif npc == "dio":
            if f.get("dio_help"):
                self.start_dialog(floors.DIALOGS["dio_talk"], npc)
            elif f.get("dio_met"):
                self.start_dialog(floors.DIALOGS["dio_talk"], npc)
            else:
                def end(choice):
                    f["dio_met"] = True
                    if choice == 1:
                        f["dio_help"] = True
                        self.start_dialog(floors.DIALOGS["dio_accept"], npc)
                        self.save()
                        return
                    self.start_dialog(floors.DIALOGS["dio_refuse"], npc)
                self.start_dialog(floors.DIALOGS["dio_first"], npc, end,
                                   choice=["[1] Accept Dio's stones", "[2] Wave him off"])
        elif npc == "ali":
            if f.get("ali_bought"):
                self.start_dialog(floors.DIALOGS["ali_again"], npc)
            else:
                def end(choice):
                    if choice == 1:
                        if self.souls >= 500:
                            self.souls -= 500
                            self.estus_max += 1
                            self.estus = self.estus_max
                            f["ali_bought"] = True
                            self.start_dialog(floors.DIALOGS["ali_buy"], npc)
                            self.snd("bonfire", 0.6)
                            self.save()
                        else:
                            self.start_dialog(
                                [("ALI DAEI", f"Five hundred, friend — you carry {self.souls}. Return with heavier pockets.")], npc)
                    else:
                        self.start_dialog([("ALI DAEI", "Another time, then. The flood isn't going anywhere.")], npc)
                self.start_dialog(floors.DIALOGS["ali_first"], npc, end,
                                   choice=["[1] Buy Estus Shard — 500 souls", "[2] Farewell"])
        elif npc == "navabi":
            self.start_dialog(floors.DIALOGS["navabi"], npc, lambda: f.__setitem__("navabi_met", True))
        elif npc == "reza":
            def end():
                f["reza_met"] = True
                self.mode = "win"
                self.save()
            self.start_dialog(floors.DIALOGS["reza"], npc, end)

    def advance_dialog(self, choice=None):
        d = self.dialog
        if not d:
            return
        if d["idx"] < len(d["lines"]) - 1:
            d["idx"] += 1
            return
        # finishing
        self.dialog = None
        self.sub = "explore"
        cb = d.get("on_end")
        if cb:
            if d.get("choice"):
                cb(choice if choice is not None else 2)
            else:
                cb()

    # ---------- combat: player ----------
    def try_attack(self, heavy=False):
        if self.atk or self.drink_t > 0 or self.stagger_t > 0 or self.roll_t > 0:
            # buffer a combo
            if self.atk:
                self.atk_buffer = heavy
            return
        cost = 30 if heavy else 18
        if self.stam < cost:
            return
        self.stam -= cost
        self.stam_delay = 0.55
        dur = 0.72 if heavy else 0.40
        self.atk = dict(kind="heavy" if heavy else "light", t=0.0, dur=dur, hit_done=False, combo=self.rng.random() < 0.5)
        self.snd("swing", 0.6)
        # soft lock-on: face nearest enemy in front arc
        tgt = self._acquire_target(2.4, 1.25)
        if tgt:
            want = ang_of(tgt.x - self.px, tgt.y - self.py)
            if abs(adiff(want, self.ang)) > 0.02:
                self.ang = want

    def _acquire_target(self, max_dist, max_ang):
        best = None
        for e in self.enemies:
            if e.dead:
                continue
            dx, dy = e.x - self.px, e.y - self.py
            d = math.hypot(dx, dy)
            if d > max_dist:
                continue
            if abs(adiff(ang_of(dx, dy), self.ang)) > max_ang:
                continue
            if best is None or d < best[0]:
                best = (d, e)
        return best[1] if best else None

    def _player_attack_hit(self):
        heavy = self.atk["kind"] == "heavy"
        reach = 2.05 if heavy else 1.85
        dmg = self.dmg_heavy() if heavy else self.dmg_light()
        poise_dmg = 42 if heavy else 24
        hit_any = False
        for e in self.enemies:
            if e.dead:
                continue
            dx, dy = e.x - self.px, e.y - self.py
            d = math.hypot(dx, dy)
            if d > reach:
                continue
            if abs(adiff(ang_of(dx, dy), self.ang)) > 1.05:
                continue
            self.damage_enemy(e, dmg, poise_dmg, from_front=True)
            hit_any = True
        if hit_any:
            self.snd("hit", 0.8)

    def damage_enemy(self, e, dmg, poise_dmg, from_front=False):
        if e.dead:
            return
        e.aggro = True
        mult = 1.0
        if e.state == "stagger":
            mult = 1.5
        if e.shield and from_front and e.state not in ("stagger", "strike", "dead"):
            # frontal guard: chip damage, heavy poise break
            dmg = int(dmg * 0.35)
            poise_dmg = int(poise_dmg * 2.2)
            e.flash_t = 0.1
        e.hp -= int(dmg * mult)
        e.flash_t = 0.09
        e.poise -= poise_dmg
        e.poise_regen_t = 4.0
        self.spawn_sparks(e.x, e.y, 6, (240, 220, 160))
        if e.hp <= 0:
            self.kill_enemy(e)
            return
        if e.poise <= 0 and e.state != "stagger":
            e.state = "stagger"
            e.t = 0.0
            e.poise = e.poise_max
            self.toast_stagger(e)
        # boss phase triggers
        if e.boss_kind == "omid":
            frac = e.hp / e.maxhp
            if frac <= 0.66 and not e.phase2:
                e.phase2 = True
                self.summon_namjoo(e)
            if frac <= 0.33 and not e.enraged:
                e.enraged = True
                e.spd *= 1.35
                e.dmg = int(e.dmg * 1.25)
                self.toast("Omid's smile fades. The thief fights truly now.")
                self.snd("roar", 0.7)
                self.spawn_sparks(e.x, e.y, 18, (240, 70, 50))
        if e.boss_kind == "bach" and e.hp <= e.maxhp * 0.6 and not e.summoned and not e.dead:
            e.summoned = True
            for dx, dy in ((-2.2, 0.6), (2.2, 0.6)):
                c = Enemy("cultist", clamp(e.x + dx, 1.5, len(self.grid[0]) - 1.5),
                          clamp(e.y + dy, 1.5, len(self.grid) - 1.5))
                c.aggro = True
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
            self.spawn_sparks(e.x, e.y, 16, (255, 225, 130))

    def toast_stagger(self, e):
        if e.boss_kind:
            self.toast(f"{e.kind.upper()} STAGGERED — strike now!")
        elif e.shield:
            self.toast("Knight's guard broken!")

    def summon_namjoo(self, omid):
        n = Enemy("namjoo", clamp(omid.x + 2.0, 1.5, 9.5), clamp(omid.y + 1.0, 1.5, 7.5))
        n.aggro = True
        self.enemies.append(n)
        self.toast("NAMJOO THE JESTER bounds from the shadows, knives singing!")
        self.snd("roar", 0.7)

    def kill_enemy(self, e):
        e.dead = True
        e.state = "dead"
        e.death_t = 0.0
        self.spawn_sparks(e.x, e.y, 14, (200, 200, 220))
        if e.boss_kind:
            kind = e.boss_kind
            self.boss_dead[kind] = True
            self.souls += e.souls
            self.banner = ("GREAT ENEMY FELLED", (232, 196, 96), 3.0, 3.0)
            self.snd("victory", 0.9)
            self.float_souls(e)
            if kind == "jesus":
                self.toast("SEAL OF THE DAWN — BROKEN. The western fog sighs open... and shuts.")
            elif kind == "bach":
                self.toast("SEAL OF THE FUGUE — BROKEN. Somewhere, an organ stops mid-note.")
            if kind == "omid":
                self.toast("Beyond the throne, a stair spirals down into lamplight...")
            if self.seals_broken():
                self.toast("Both Seals are broken. The throne fog in the castle approach dissolves!")
            self.save()
            self.boss_ref = None
        elif e.souls:
            self.souls += e.souls
            self.float_souls(e)
        if self.lock_target is e:
            self.lock_target = None

    def float_souls(self, e):
        sx, sy, sc = self.project(e.x, e.y)
        if sx is not None:
            self.floaters.append(dict(x=sx, y=sy - 40, text=f"+{e.souls}", t=1.2, col=(232, 196, 96)))

    def damage_player(self, dmg, poise_hit=0):
        if self.mode != "play":
            return False
        if self.roll_t > 0:
            return False  # i-frames
        blocking = self.held_block and self.stam > 0 and self.atk is None and self.drink_t <= 0
        dealt = dmg
        if self.stagger_t > 0:
            dealt = int(dmg * 1.25)
            blocking = False
        if blocking:
            dealt = max(1, int(dmg * 0.22))
            self.stam -= 16 + poise_hit
            self.stam_delay = 0.7
            self.snd("hit", 0.5)
            if self.stam <= 0:
                self.stam = 0
                self.stagger_t = 0.9
                self.toast("GUARD BREAK! Staggered!")
                self.snd("hurt", 0.8)
        else:
            self.snd("hurt", 0.8)
        self.hp -= dealt
        self.hurt_t = 0.35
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

    def try_roll(self):
        if self.roll_t > 0 or self.stagger_t > 0 or self.drink_t > 0:
            return
        if self.stam < 20:
            return
        self.stam -= 20
        self.stam_delay = 0.5
        # direction from held inputs relative to facing
        f = (math.cos(self.ang), math.sin(self.ang))
        r = (-math.sin(self.ang), math.cos(self.ang))
        mx = my = 0.0
        if "fwd" in self.held:
            mx += f[0]; my += f[1]
        if "back" in self.held:
            mx -= f[0]; my -= f[1]
        if "turnl" in self.held:
            mx -= r[0]; my -= r[1]
        if "turnr" in self.held:
            mx += r[0]; my += r[1]
        if mx == 0 and my == 0:
            mx, my = f
        ln = math.hypot(mx, my)
        self.roll_dx, self.roll_dy = mx / ln, my / ln
        self.roll_t = 0.34
        self.atk = None
        self.snd("roll", 0.6)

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

    # ---------- particles / floaters (screen space via project) ----------
    def project(self, ex, ey):
        """tile-space -> (sx, ground_y, scale) or (None,None,None)."""
        dx, dy = ex - self.px, ey - self.py
        ca, sa = math.cos(self.ang), math.sin(self.ang)
        depth = dx * ca + dy * sa
        lat = -dx * sa + dy * ca
        if depth < 0.12:
            return None, None, None
        d = depth
        if self.in_arena:
            d = 0.55 + depth * 0.45
        sx = 480 + lat / (d + 0.28) * 330
        ground = 380 + 118 / (d + 0.22)
        scale = 330 / (d + 0.25)
        return sx, ground, scale

    def spawn_sparks(self, tx, ty, n, col):
        sx, gy, sc = self.project(tx, ty)
        if sx is None:
            return
        y = gy - (sc or 100) * 0.55
        for _ in range(n):
            a = self.rng.uniform(0, 6.28)
            sp = self.rng.uniform(30, 160)
            self.particles.append(dict(
                x=sx, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp - 40,
                t=self.rng.uniform(0.25, 0.6), col=col, size=self.rng.randint(2, 5)))

    # ---------- enemy AI ----------
    def update_enemy(self, e, dt):
        if e.dead:
            e.death_t += dt
            return
        if e.flash_t > 0:
            e.flash_t -= dt
        if e.poise_regen_t > 0:
            e.poise_regen_t -= dt
            if e.poise_regen_t <= 0:
                e.poise = e.poise_max
        if e.intro_t > 0:
            e.intro_t -= dt
            e.ang = ang_of(self.px - e.x, self.py - e.y)
            return
        dx, dy = self.px - e.x, self.py - e.y
        dist = math.hypot(dx, dy)
        want_ang = ang_of(dx, dy)
        if not e.aggro:
            aggro_r = 6.0 if e.cast else 4.6
            if dist < aggro_r and self.mode == "play":
                e.aggro = True
                if e.boss_kind:
                    self.snd("roar", 0.7)
            else:
                e.ang = math.pi / 2
                e.run_t += dt * 0.4
                return
        e.ang = want_ang
        spd_mul = 1.35 if (e.boss_kind == "omid" and e.enraged) else 1.0

        if e.state == "stagger":
            e.t += dt
            if e.t >= 1.6:
                e.state = "idle"
                e.t = 0
            return

        if e.state in ("idle", "chase"):
            e.run_t += dt
            move = False
            if e.cast:
                e.cast_cd -= dt
                if dist > e.rng:
                    move = True
                elif dist < 2.0:
                    # back away
                    dd = max(dist, 0.05)
                    self._enemy_move(e, -dx / dd * e.spd * 0.6 * dt * spd_mul,
                                     -dy / dd * e.spd * 0.6 * dt * spd_mul)
                if e.cast_cd <= 0 and dist < 6.5 and dist > 0.8:
                    e.state = "cast"
                    e.t = 0
                    self.snd("projectile", 0.4)
                    return
            else:
                if dist > e.rng * 0.92:
                    move = True
            if move and dist > 0.05:
                self._enemy_move(e, dx / dist * e.spd * dt * spd_mul,
                                 dy / dist * e.spd * dt * spd_mul)
                e.state = "chase"
            # boss specials
            if e.boss_kind and dist < 7.5:
                e.special_cd -= dt * (1.3 if e.boss_kind == "omid" and e.enraged else 1.0)
                if e.special_cd <= 0:
                    if self.boss_special(e, dist):
                        e.special_cd = self.rng.uniform(4.5, 7.0) if e.boss_kind != "bach" else self.rng.uniform(5.0, 7.5)
                        return
            # attack?
            if not e.cast and dist < e.rng + 0.25 and self.mode == "play":
                e.state = "windup"
                e.t = 0
                e.strike_hit = False
            elif e.boss_kind == "buddha" and dist < e.rng + 0.3 and self.mode == "play":
                e.state = "windup"
                e.t = 0
                e.strike_hit = False
            return

        if e.state == "cast":
            e.t += dt
            dur = 0.85 if e.boss_kind == "bach" else 0.7
            if e.t >= dur:
                e.state = "recover"
                e.t = 0
                e.cast_cd = self.rng.uniform(1.8, 3.0)
                self.fire_projectile(e)
            return

        if e.state == "windup":
            e.t += dt
            if e.t >= e.windup_t:
                e.state = "strike"
                e.t = 0
                e.strike_hit = False
                self.snd("swing", 0.45)
            return

        if e.state == "strike":
            e.t += dt
            # small lunge forward
            self._enemy_move(e, math.cos(e.ang) * 1.6 * dt, math.sin(e.ang) * 1.6 * dt)
            if not e.strike_hit and e.t >= e.strike_t * 0.45:
                e.strike_hit = True
                if dist < e.rng + 0.55:
                    self.damage_player(e.dmg, poise_hit=8)
            if e.t >= e.strike_t:
                e.state = "recover"
                e.t = 0
            return

        if e.state == "recover":
            e.t += dt
            if e.t >= e.recover_t:
                e.state = "idle"
                e.t = 0
            return

    def _enemy_move(self, e, dx, dy):
        # simple wall slide via collide on a proxy object
        class P:
            pass
        p = P()
        p.x, p.y = e.x, e.y
        self.collide_move(p, dx, dy, 0.30)
        e.x, e.y = p.x, p.y

    def boss_special(self, e, dist):
        """Returns True if a special action was triggered."""
        k = e.boss_kind
        if k == "jesus":
            if dist > 2.2 and self.mode == "play":
                self.smite_marks.append(dict(x=self.px, y=self.py, t=0.95))
                self.snd("lockon", 0.5)
                return True
            return False
        if k == "bach":
            if dist > 1.6:
                e.state = "cast"
                e.t = 0
                return True
            return False
        if k == "buddha":
            if dist > 2.4 and dist < 7.0:
                e.state = "cast"
                e.t = 0
                self.snd("projectile", 0.5)
                return True
            return False
        if k == "omid":
            if dist > 2.6 and dist < 7.0 and e.phase2:
                # knife throw
                self._spawn_proj(e.x, e.y, self.px, self.py, 12, "knife")
                self.snd("projectile", 0.5)
                return True
            return False
        return False

    def fire_projectile(self, e):
        k = e.boss_kind
        if k == "bach":
            base = ang_of(self.px - e.x, self.py - e.y)
            for off in (-0.28, -0.14, 0.0, 0.14, 0.28):
                a = base + off
                self.projectiles.append(Projectile(
                    e.x + math.cos(a) * 0.5, e.y + math.sin(a) * 0.5,
                    math.cos(a) * 3.4, math.sin(a) * 3.4, 13, "note"))
            self.snd("projectile", 0.6)
        elif k == "buddha":
            base = ang_of(self.px - e.x, self.py - e.y)
            for off in (-0.2, 0.0, 0.2):
                a = base + off
                self.projectiles.append(Projectile(
                    e.x + math.cos(a) * 0.6, e.y + math.sin(a) * 0.6,
                    math.cos(a) * 2.4, math.sin(a) * 2.4, 17, "wave"))
            self.snd("projectile", 0.6)
        elif e.cast or k == "namjoo":
            self._spawn_proj(e.x, e.y, self.px, self.py, e.dmg, "orb")
        else:
            self._spawn_proj(e.x, e.y, self.px, self.py, e.dmg, "orb")

    def _spawn_proj(self, x, y, tx, ty, dmg, kind):
        a = ang_of(tx - x, ty - y)
        sp = 3.6 if kind == "orb" else 4.2
        self.projectiles.append(Projectile(x + math.cos(a) * 0.4, y + math.sin(a) * 0.4,
                                           math.cos(a) * sp, math.sin(a) * sp, dmg, kind))

    # ---------- main step ----------
    def step(self, dt, held, pressed):
        self.held = held
        self.held_block = "block" in held
        self.time += dt
        # fades always tick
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
            t -= dt
            self.banner = (txt, col, t, dur) if t > 0 else None
        if self.location_banner:
            txt, t = self.location_banner
            self.location_banner = (txt, t - dt) if t - dt > 0 else None
        self.toasts = [(t, x - dt) for (t, x) in self.toasts if x - dt > 0]
        self.shake_t = max(0.0, self.shake_t - dt)

        if "mute" in pressed and self.sfx:
            self.sfx.toggle_mute()

        if self.mode == "title":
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
            if self.dead_t > 2.8 and ("confirm" in pressed or self.dead_t > 3.6):
                self.respawn()
            return
        if self.mode == "win":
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

        # --- play ---
        self.playtime += dt
        if "cancel" in pressed and self.sub == "explore":
            self.mode = "pause"
            return

        if self.sub == "dialogue" and self.dialog:
            d = self.dialog
            if d.get("choice") and d["idx"] == len(d["lines"]) - 1:
                if "num1" in pressed:
                    self.advance_dialog(1)
                elif "num2" in pressed:
                    self.advance_dialog(2)
                elif "confirm" in pressed:
                    # confirm advances lines until choice page
                    self.advance_dialog(1)
            elif "confirm" in pressed or "advance" in pressed:
                self.advance_dialog(1)
            self._tick_particles(dt)
            return

        if self.sub == "bonfire":
            if "num1" in pressed:
                self.buy_level("vit")
            elif "num2" in pressed:
                self.buy_level("str")
            elif "num3" in pressed:
                self.buy_level("end")
            elif "confirm" in pressed or "cancel" in pressed or "interact" in pressed:
                self.sub = "explore"
            self._tick_particles(dt)
            return

        # explore
        self._update_player(dt, held, pressed)
        for e in list(self.enemies):
            self.update_enemy(e, dt)
        self._enemy_separation()
        self._update_projectiles(dt)
        self._update_smites(dt)
        self._update_dio(dt)
        self._check_stairs()
        self._check_bloodstain()
        self._tick_particles(dt)
        self.enemies = [e for e in self.enemies if not (e.dead and e.death_t > 0.9)]

        # lock-on management
        if self.lock_snd_t > 0:
            self.lock_snd_t -= dt
        tgt = self._acquire_target(4.2, 1.5)
        if tgt is not self.lock_target:
            self.lock_target = tgt
            if tgt is not None and self.lock_snd_t <= 0:
                self.snd("lockon", 0.35)
                self.lock_snd_t = 0.8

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
        self.snd("bonfire", 0.6)
        new_lvl = {"vit": self.vit, "str": self.str_, "end": self.end}[stat]
        self.toast(f"{stat.upper()} raised to {new_lvl}!")
        self.save()

    def _update_player(self, dt, held, pressed):
        # stamina regen
        if self.stam_delay > 0:
            self.stam_delay -= dt
        elif self.stam < self.stam_max():
            self.stam = min(self.stam_max(), self.stam + 26 * dt)

        if self.stagger_t > 0:
            self.stagger_t -= dt

        if self.roll_t > 0:
            self.roll_t = max(0.0, self.roll_t - dt)
            sp = 5.6 * (self.roll_t / 0.34 + 0.35)
            class P:
                pass
            p = P()
            p.x, p.y = self.px, self.py
            self.collide_move(p, self.roll_dx * sp * dt, self.roll_dy * sp * dt, 0.30)
            self.px, self.py = p.x, p.y
        else:
            # turning
            turn_spd = 2.9
            if "turnl" in held:
                self.ang -= turn_spd * dt
            if "turnr" in held:
                self.ang += turn_spd * dt
            # movement
            slow = 1.0
            if self.atk:
                slow = 0.35
            if self.drink_t > 0:
                slow = 0.0
            if self.stagger_t > 0:
                slow = 0.0
            if self.held_block:
                slow *= 0.55
            spd = 2.5 * slow
            fx, fy = math.cos(self.ang), math.sin(self.ang)
            mvx = mvy = 0.0
            if "fwd" in held:
                mvx += fx; mvy += fy
            if "back" in held:
                mvx -= fx; mvy -= fy
            if mvx or mvy:
                ln = math.hypot(mvx, mvy)
                class P:
                    pass
                p = P()
                p.x, p.y = self.px, self.py
                self.collide_move(p, mvx / ln * spd * dt, mvy / ln * spd * dt, 0.32)
                self.px, self.py = p.x, p.y

        # attack progress
        if self.atk:
            a = self.atk
            a["t"] += dt
            hit_time = a["dur"] * (0.45 if a["kind"] == "light" else 0.55)
            if not a["hit_done"] and a["t"] >= hit_time:
                a["hit_done"] = True
                self._player_attack_hit()
            if a["t"] >= a["dur"]:
                self.atk = None
                if self.atk_buffer is not None:
                    heavy = self.atk_buffer
                    self.atk_buffer = None
                    self.try_attack(heavy)

        # drink progress
        if self.drink_t > 0:
            self.drink_t -= dt
            if not self.drink_done and self.drink_t <= 0.3:
                self.drink_done = True
                self.estus -= 1
                heal = int(self.hp_max() * 0.45) + 20
                self.hp = min(self.hp_max(), self.hp + heal)
                self.snd("heal", 0.7)
                sx, gy, sc = self.project(self.px + math.cos(self.ang), self.py + math.sin(self.ang))
                if sx:
                    self.floaters.append(dict(x=sx, y=gy - 80, text=f"+{heal}", t=1.1, col=(120, 230, 140)))

        # pressed actions
        if "attack" in pressed:
            self.try_attack(False)
        if "heavy" in pressed:
            self.try_attack(True)
        if "roll" in pressed:
            self.try_roll()
        if "estus" in pressed:
            self.try_estus()
        if "interact" in pressed:
            self.do_interact()

        if self.hurt_t > 0:
            self.hurt_t -= dt

    def _enemy_separation(self):
        alive = [e for e in self.enemies if not e.dead]
        for i in range(len(alive)):
            for j in range(i + 1, len(alive)):
                a, b = alive[i], alive[j]
                dx, dy = b.x - a.x, b.y - a.y
                d = math.hypot(dx, dy)
                if 0 < d < 0.62:
                    push = (0.62 - d) * 0.5
                    ux, uy = dx / d, dy / d
                    self._enemy_move(a, -ux * push, -uy * push)
                    self._enemy_move(b, ux * push, uy * push)

    def _update_projectiles(self, dt):
        for p in self.projectiles:
            if p.dead:
                continue
            p.life -= dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            gx, gy = int(math.floor(p.x)), int(math.floor(p.y))
            if self.is_solid(gx, gy) or p.life <= 0:
                p.dead = True
                self.spawn_sparks(p.x, p.y, 4, (200, 200, 220))
                continue
            if p.friendly:
                t = p.target
                if t and not t.dead and math.hypot(p.x - t.x, p.y - t.y) < 0.45:
                    p.dead = True
                    self.damage_enemy(t, p.dmg, 10, from_front=False)
                    self.snd("hit", 0.5)
                continue
            if math.hypot(p.x - self.px, p.y - self.py) < 0.42:
                p.dead = True
                self.damage_player(p.dmg, poise_hit=6)
        self.projectiles = [p for p in self.projectiles if not p.dead]

    def _update_smites(self, dt):
        for m in self.smite_marks:
            m["t"] -= dt
            if m["t"] <= 0 and not m.get("struck"):
                m["struck"] = True
                self.snd("smite", 0.8)
                self.shake_t = 0.25
                self.shake_mag = 6
                self.spawn_sparks(m["x"], m["y"], 16, (255, 220, 120))
                if math.hypot(m["x"] - self.px, m["y"] - self.py) < 0.8:
                    self.damage_player(24, poise_hit=10)
        self.smite_marks = [m for m in self.smite_marks if not m.get("struck")]

    def _update_dio(self, dt):
        if not self.flags.get("dio_help") or self.boss_dead.get("jesus"):
            return
        if not self.in_arena or self.area != "jesus":
            return
        self.dio_cd = getattr(self, "dio_cd", 3.0) - dt
        if self.dio_cd <= 0:
            self.dio_cd = self.rng.uniform(5.0, 7.0)
            boss = self.boss_ref
            if boss and not boss.dead:
                sx = self.px - math.cos(self.ang) * 1.2 - math.sin(self.ang) * 1.0
                sy = self.py - math.sin(self.ang) * 1.2 + math.cos(self.ang) * 1.0
                a = ang_of(boss.x - sx, boss.y - sy)
                self.projectiles.append(Projectile(sx, sy, math.cos(a) * 4.5, math.sin(a) * 4.5,
                                                   26, "stone", friendly=True, target=boss))
                self.snd("projectile", 0.5)
                if not self.flags.get("dio_thrown"):
                    self.flags["dio_thrown"] = True
                    self.toast("DIO hurls a stone of moral support!")

    def _check_stairs(self):
        gx, gy = self.player_cell()
        ch = self.tile(gx, gy)
        if self.fade_dir != 0:
            return
        if self._arrive_tile is not None:
            if (gx, gy) == self._arrive_tile:
                return
            self._arrive_tile = None
            if self.in_arena:
                self._arena_warmed = True
        if self.in_arena and ch == "P" and self.boss_dead.get(self.area) and self._arena_warmed:
            self.exit_arena()
            return
        if ch == ">":
            if self.in_arena:
                if self.area == "omid" and self.boss_dead.get("omid"):
                    self.goto_floor("cell", "<")
                return
            nxt = self.area_spec.get("down_to")
            if nxt:
                self.goto_floor(nxt, "<")
        elif ch == "<":
            if self.in_arena:
                return
            up = self.area_spec.get("up_to")
            if up:
                # arrive at '>' tile of the floor above (or fog front for castle)
                if up == "castle" and self.area == "cell":
                    self.goto_floor("castle", "F")
                else:
                    self.goto_floor(up, ">")

    def _check_bloodstain(self):
        bs = self.bloodstain
        if not bs or self.in_arena or bs["floor"] != self.area:
            return
        if math.hypot(bs["x"] - self.px, bs["y"] - self.py) < 0.65:
            self.souls += bs["souls"]
            self.toast(f"Souls reclaimed: +{bs['souls']}")
            self.snd("bonfire", 0.5)
            self.bloodstain = None
            self.save()

    def _tick_particles(self, dt):
        for p in self.particles:
            p["t"] -= dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 260 * dt
        self.particles = [p for p in self.particles if p["t"] > 0]
        for f in self.floaters:
            f["t"] -= dt
            f["y"] -= 34 * dt
        self.floaters = [f for f in self.floaters if f["t"] > 0]

    # ---------- view computation for painter ----------
    def corridor_view(self):
        gx, gy = self.player_cell()
        def rel(dc, dr):
            # dc: forward steps, dr: right steps (cardinal)
            ca = round(self.ang / (math.pi / 2)) % 4
            fx, fy = CARDINALS[ca]
            rx, ry = CARDINALS[(ca + 1) % 4]
            return gx + fx * dc + rx * dr, gy + fy * dc + ry * dr
        def classify(tx, ty):
            ch = self.tile(tx, ty)
            if ch == "#":
                return "wall"
            if ch == "W":
                return "wall" if not self.flags.get("ward_open") else "open"
            if ch in ("F", "G"):
                if self.area == "castle" and not self.seals_broken():
                    return "mist"
                return "fog"
            if ch in (">", "<"):
                return "stairs"
            return "open"
        fx, fy = rel(1, 0)
        f2x, f2y = rel(2, 0)
        lx, ly = rel(0, -1)
        rx_, ry_ = rel(0, 1)
        front = classify(fx, fy)
        return dict(
            front=front,
            front2=(front == "open" and classify(f2x, f2y) == "open"),
            left=(not self.is_solid(lx, ly)),
            right=(not self.is_solid(rx_, ry_)),
        )

    # ---------- rendering ----------
    def render(self, surf):
        surf.fill((10, 10, 16))
        shake_x = shake_y = 0
        if self.shake_t > 0:
            m = self.shake_mag * (self.shake_t / 0.25)
            shake_x = self.rng.uniform(-m, m)
            shake_y = self.rng.uniform(-m, m)
        world = pygame.Surface((VW, VH))
        if self.in_arena:
            scene.draw_arena(world, self.area_spec["theme"], self.area_spec["backdrop"],
                             self.time, seed=sum(ord(c) for c in self.area) % 97)
        else:
            scene.draw_corridor(world, self.area_spec["theme"], self.corridor_view(),
                                self.time, seed=sum(ord(c) for c in self.area) % 97)
        self._draw_props(world)
        self._draw_entities(world)
        self._draw_projectiles(world)
        self._draw_smite_marks(world)
        self._draw_viewmodel(world)
        self._draw_particles(world)
        surf.blit(world, (int(shake_x), int(shake_y)))
        self._draw_hurt_flash(surf)
        self._draw_hud(surf)
        if self.fade > 0:
            black = pygame.Surface((VW, VH))
            black.fill((0, 0, 0))
            black.set_alpha(int(255 * clamp(self.fade, 0, 1)))
            surf.blit(black, (0, 0))

    def _draw_props(self, world):
        # bonfires / chests / bloodstain in view (scaled by depth)
        for gy in range(len(self.grid)):
            for gx in range(len(self.grid[0])):
                ch = self.grid[gy][gx]
                if ch not in ("B", "C"):
                    continue
                sx, gyy, sc = self.project(gx + 0.5, gy + 0.5)
                if sx is None or (not self.in_arena and sc < 95) or (self.in_arena and sc < 45):
                    continue
                tmp = pygame.Surface((240, 160), pygame.SRCALPHA)
                if ch == "B":
                    scene.draw_bonfire_prop(tmp, 120, 148, self.time, seed=gx * 3 + gy)
                else:
                    scene.draw_chest(tmp, 120, 148)
                k = clamp(sc / 230, 0.35, 1.3)
                img = art.scaled(tmp, k)
                world.blit(img, (int(sx - img.get_width() / 2), int(gyy - img.get_height())))
        # bloodstain glow
        bs = self.bloodstain
        if bs and not self.in_arena and bs["floor"] == self.area:
            sx, gyy, sc = self.project(bs["x"], bs["y"])
            if sx is not None and sc > 30:
                g = scene.glow_sprite(90, (90, 230, 120))
                world.blit(g, (int(sx - 45), int(gyy - 40)))
                f = self.font(20, bold=True)
                world.blit(f.render("souls", True, (150, 255, 180)), (int(sx - 22), int(gyy - 46)))

    def _draw_entities(self, world):
        # NPCs (static)
        for (nk, nx, ny) in self.npcs:
            sx, gyy, sc = self.project(nx, ny)
            if sx is None:
                continue
            skey = "prince" if nk == "reza" else nk
            spr = self.lib[skey].get("idle") or self.lib[skey]["idle"]
            self._blit_entity(world, spr, sx, gyy, sc, bob=math.sin(self.time * 1.7 + nx) * 1.5)
        ents = [e for e in self.enemies if not e.dead]
        def depth_of(e):
            return (e.x - self.px) * math.cos(self.ang) + (e.y - self.py) * math.sin(self.ang)
        ents.sort(key=depth_of, reverse=True)
        for e in ents:
            self._draw_enemy(world, e)
        # corpses fading
        for e in self.enemies:
            if e.dead and e.death_t < 0.9:
                sx, gyy, sc = self.project(e.x, e.y)
                if sx is None:
                    continue
                spr = self.lib[e.boss_kind or e.kind]["idle"]
                img = art.scaled(spr, sc / spr.get_height() * (e.boss_kind and 1.5 or 1.0))
                img = pygame.transform.rotate(img, 65 * (e.death_t / 0.9))
                alpha = int(255 * (1 - e.death_t / 0.9))
                img.set_alpha(alpha)
                world.blit(img, (int(sx - img.get_width() // 2), int(gyy - img.get_height() // 2)))

    def _blit_entity(self, world, spr, sx, ground_y, scale, bob=0):
        img = art.scaled(spr, scale / spr.get_height())
        # shadow
        sh_w = int(img.get_width() * 0.66)
        pygame.draw.ellipse(world, (8, 8, 12), (int(sx - sh_w / 2), int(ground_y - 5), sh_w, 12))
        world.blit(img, (int(sx - img.get_width() / 2), int(ground_y - img.get_height() + bob)))

    def _draw_enemy(self, world, e):
        sx, gyy, sc = self.project(e.x, e.y)
        if sx is None:
            return
        if not self.in_arena and sc < 100:
            return
        kind = e.boss_kind or e.kind
        frames = self.lib[kind]
        if e.state == "windup":
            fr = "windup"
        elif e.state == "strike":
            fr = "attack"
        elif e.state == "cast":
            fr = "cast" if "cast" in frames else "windup"
        elif e.state == "chase":
            fr = "run1" if (e.run_t * 6) % 2 < 1 else "run2"
            if fr not in frames:
                fr = "idle"
        else:
            fr = "idle"
        spr = frames.get(fr) or frames["idle"]
        if e.flash_t > 0:
            spr = art.flash_of(spr)
        height = sc * (1.55 if e.boss_kind else 1.0)
        img = art.scaled(spr, height / spr.get_height())
        # shadow
        sh_w = int(img.get_width() * 0.62)
        pygame.draw.ellipse(world, (8, 8, 12), (int(sx - sh_w / 2), int(gyy - 5), sh_w, 12))
        bob = abs(math.sin(e.run_t * 9)) * 3 if e.state == "chase" else 0
        ex = int(sx - img.get_width() / 2)
        ey = int(gyy - img.get_height() + bob * 0)
        if e.state == "stagger":
            img2 = pygame.transform.rotate(img, 14)
            world.blit(img2, (ex, ey))
        else:
            world.blit(img, (ex, ey))
        if e.boss_kind == "buddha" and e.state == "cast":
            g = scene.glow_sprite(130, (246, 204, 120))
            world.blit(g, (int(sx - 65), int(gyy - height * 0.62)))
        # weapon
        if e.weapon and e.weapon in self.lib["weapons"]:
            self._draw_enemy_weapon(world, e, sx, gyy, height, img.get_width())
        if e.boss_kind == "jesus":
            halo = self.lib.get("halo")
            if halo:
                hk = clamp(height * 0.44 / max(1, halo.get_width()), 0.2, 3.5)
                himg = art.scaled(halo, hk)
                hy = int(gyy - height - himg.get_height() * 1.5 + math.sin(self.time * 2.2) * 3)
                world.blit(himg, (int(sx - himg.get_width() / 2), hy))
        # smite telegraph charge glow for jesus cast
        if e.boss_kind == "jesus" and e.state == "cast":
            g = scene.glow_sprite(120, (255, 215, 110))
            world.blit(g, (int(sx - 60), int(gyy - height * 0.95)))
        if e.boss_kind == "omid" and e.enraged:
            g = scene.glow_sprite(150, (255, 70, 50))
            world.blit(g, (int(sx - 75), int(gyy - height * 0.62)))
        # hp bar when aggro & damaged
        if e.aggro and e.hp < e.maxhp and not e.boss_kind:
            bw = int(clamp(img.get_width() * 0.8, 40, 150))
            frac = clamp(e.hp / e.maxhp, 0, 1)
            bx = int(sx - bw / 2)
            by = int(gyy - height - 16)
            pygame.draw.rect(world, (20, 14, 16), (bx - 1, by - 1, bw + 2, 9))
            pygame.draw.rect(world, (170, 30, 36), (bx, by, int(bw * frac), 7))
        # lock-on marker
        if self.lock_target is e and self.mode == "play":
            pulse = int(6 + 2 * math.sin(self.time * 8))
            mx, my = int(sx), int(gyy - height - 26)
            pygame.draw.polygon(world, (240, 200, 80),
                                [(mx, my - pulse), (mx + pulse, my), (mx, my + pulse), (mx - pulse, my)], 2)

    def _draw_staff(self, world, e, sx, ground_y, height, wdt):
        """Staff sprites are vertical (grip at bottom-center, orb/cross at top).
        Drawn upright at the enemy's right hand, tilting with state."""
        wpn = self.lib["weapons"][e.weapon]
        # scale by height but clamp total width so chunky pixel shafts stay slim
        k = min(height * 0.66 / max(1, wpn.get_height()),
                height * 0.20 / max(1, wpn.get_width()))
        img = art.scaled(wpn, k)
        gx = sx + wdt * 0.41
        gy = ground_y - height * 0.50
        if e.state == "windup":
            tilt = -18
        elif e.state == "strike":
            pp = clamp(e.t / max(0.01, e.strike_t), 0, 1)
            tilt = -18 + pp * 58
        elif e.state == "cast":
            tilt = -8 + math.sin(self.time * 6) * 4
        elif e.state == "chase":
            tilt = 8 + math.sin(e.run_t * 9) * 5
        else:
            tilt = 5
        a = math.radians(tilt)
        rot = pygame.transform.rotate(img, -tilt)
        ox, oy = 0, img.get_height() * 0.42  # grip offset from center (bottom-ish)
        rx = ox * math.cos(a) - oy * math.sin(a)
        ry = ox * math.sin(a) + oy * math.cos(a)
        world.blit(rot, (int(gx - rot.get_width() / 2 - rx), int(gy - rot.get_height() / 2 - ry)))
        if e.state == "cast":
            tipx = gx + math.sin(a) * img.get_height() * 0.55
            tipy = gy - math.cos(a) * img.get_height() * 0.55
            col = (170, 120, 255) if e.weapon == "orb_staff" else (255, 215, 110)
            g = scene.glow_sprite(90, col)
            world.blit(g, (int(tipx - 45), int(tipy - 45)))

    def _draw_enemy_weapon(self, world, e, sx, ground_y, height, wdt):
        if e.weapon in ("cross_staff", "orb_staff"):
            self._draw_staff(world, e, sx, ground_y, height, wdt)
            return
        wpn = self.lib["weapons"][e.weapon]
        # scale weapon by LENGTH (sprites are long & horizontal)
        frac = {"greatsword": 0.95, "axe": 0.62, "cross_staff": 0.8, "orb_staff": 0.72}.get(e.weapon, 0.66)
        target_len = height * frac
        img = art.scaled(wpn, target_len / max(1, wpn.get_width()))
        # grip at enemy right shoulder
        gx = sx + wdt * 0.30
        gy = ground_y - height * 0.62
        if e.state == "windup":
            ang = -128
        elif e.state == "strike":
            p = clamp(e.t / max(0.01, e.strike_t), 0, 1)
            ang = -128 + p * 175
        elif e.state == "cast":
            ang = -95
        elif e.state == "chase":
            ang = 55 + math.sin(e.run_t * 9) * 10
        else:
            ang = 68
        if e.cast or e.state == "cast":
            ang = -100 + math.sin(self.time * 3) * 6
        rot = pygame.transform.rotate(img, -ang)
        # weapon sprite pointing right; grip at ~30% from its left edge
        a = math.radians(ang)
        vx, vy = -img.get_width() / 2 + img.get_width() * 0.30, 0
        rx = vx * math.cos(a) - vy * math.sin(a)
        ry = vx * math.sin(a) + vy * math.cos(a)
        world.blit(rot, (int(gx - rot.get_width() / 2 - rx), int(gy - rot.get_height() / 2 - ry)))
        if e.state == "cast":
            tipx = gx + math.cos(a) * img.get_width() * 0.72
            tipy = gy + math.sin(a) * img.get_width() * 0.72
            g = scene.glow_sprite(70, (170, 120, 255) if e.kind == "cultist" else (255, 215, 110))
            world.blit(g, (int(tipx - 35), int(tipy - 35)))

    def _draw_projectiles(self, world):
        cols = {"orb": (170, 120, 255), "note": (240, 220, 150), "wave": (120, 200, 160),
                "knife": (220, 220, 230), "stone": (170, 160, 140)}
        sizes = {"orb": 46, "note": 30, "wave": 64, "knife": 24, "stone": 30}
        for p in self.projectiles:
            sx, gyy, sc = self.project(p.x, p.y)
            if sx is None:
                continue
            col = cols.get(p.kind, (255, 255, 255))
            sz = sizes.get(p.kind, 34)
            # scale glow a bit with depth
            s2 = int(sz * clamp(sc / 220, 0.5, 1.6))
            g = scene.glow_sprite(s2, col)
            cy = gyy - sc * 0.55
            world.blit(g, (int(sx - s2 / 2), int(cy - s2 / 2)))
            pygame.draw.circle(world, col, (int(sx), int(cy)), max(2, s2 // 7))

    def _draw_smite_marks(self, world):
        for m in self.smite_marks:
            sx, gyy, sc = self.project(m["x"], m["y"])
            if sx is None:
                continue
            frac = clamp(1 - m["t"] / 0.95, 0, 1)
            pygame.draw.ellipse(world, (255, 210, 90), (int(sx - 30 * (0.4 + frac)), int(gyy - 8), int(60 * (0.4 + frac)), 12), 2)
            h = int(sc * 3.2 * frac) + 60
            tmp = pygame.Surface((26, h), pygame.SRCALPHA)
            for i in range(h):
                a = int(120 * (1 - i / h) * frac)
                pygame.draw.line(tmp, (255, 224, 130, a), (13, i), (13, i))
            world.blit(tmp, (int(sx - 13), int(gyy - h)))
            f = self.font(22, bold=True)
            world.blit(f.render("!", True, (255, 80, 60)), (int(sx - 4), int(gyy - h - 24)))

    def _draw_viewmodel(self, world):
        # base pose
        grip_x, grip_y = 700, 436
        ang = -52.0
        bob = math.sin(self.time * 2.1) * 3
        grip_y += bob
        blocking = self.held_block and self.mode == "play" and self.sub == "explore"
        drinking = self.drink_t > 0
        if blocking and not self.atk:
            ang = -84
            grip_x, grip_y = 672, 428
        if drinking:
            ang = 18
            grip_x, grip_y = 768, 478 + bob
        if self.roll_t > 0:
            grip_y += 26 * (self.roll_t / 0.34)
            ang += 24
        if self.atk:
            a = self.atk
            p = a["t"] / a["dur"]
            if a["kind"] == "light":
                if p < 0.35:
                    q = p / 0.35
                    ang = -52 - 58 * q
                    grip_x += -14 * q
                    grip_y -= 16 * q
                else:
                    q = (p - 0.35) / 0.65
                    ang = -110 + q * 150
                    grip_x += -14 + q * 10
                    grip_y += -16 + q * 30
            else:
                if p < 0.45:
                    q = p / 0.45
                    ang = -52 - 105 * q
                    grip_x += 26 * q
                    grip_y -= 26 * q
                else:
                    q = (p - 0.45) / 0.55
                    ang = -157 + q * 215
                    grip_x += 26 - q * 34
                    grip_y += -26 + q * 62
        blade = self.lib["blade"]
        bs = art.scaled(blade, 1.35)
        a_rad = math.radians(ang)
        rot = pygame.transform.rotate(bs, -ang)
        vx, vy = -bs.get_width() / 2, 0
        rx = vx * math.cos(a_rad) - vy * math.sin(a_rad)
        ry = vx * math.sin(a_rad) + vy * math.cos(a_rad)
        world.blit(rot, (int(grip_x - rot.get_width() / 2 - rx), int(grip_y - rot.get_height() / 2 - ry)))
        # drink flask overlay
        if drinking:
            fl = self.lib["flask_big"]
            lift = int(120 * clamp(1 - self.drink_t / 1.05, 0, 1)) if self.drink_t > 0.55 else int(120 * clamp(self.drink_t / 0.5, 0, 1))
            ang2 = 90 + (lift - 60) * 0.5
            rot2 = pygame.transform.rotate(fl, -(-20))
            world.blit(rot2, (392, 470 - lift))
        # gauntlet over hilt
        g = self.lib["gauntlet"]
        ggx, ggy = self.lib["gauntlet_grip"]
        world.blit(g, (int(grip_x - ggx), int(grip_y - ggy)))
        # shield when blocking
        if blocking and not drinking:
            sh = self.lib["shield"]
            world.blit(sh, (30, 300))
            bf = self.font(22, bold=True)
            world.blit(bf.render("GUARD", True, (220, 200, 150)), (52, 282))

    def _draw_particles(self, world):
        for p in self.particles:
            pygame.draw.circle(world, p["col"], (int(p["x"]), int(p["y"])), max(1, p["size"]))
        for f in self.floaters:
            font = self.font(26, bold=True)
            img = font.render(f["text"], True, f["col"])
            world.blit(img, (int(f["x"] - img.get_width() / 2), int(f["y"])))

    def _draw_hurt_flash(self, surf):
        if self.hurt_t > 0:
            a = int(120 * clamp(self.hurt_t / 0.35, 0, 1))
            knock = pygame.Surface((VW, VH), pygame.SRCALPHA)
            w = 60
            for i in range(w):
                alpha = int(a * (1 - i / w))
                c = (180, 20, 20, alpha)
                pygame.draw.line(knock, c, (i, 0), (i, VH))
                pygame.draw.line(knock, c, (VW - 1 - i, 0), (VW - 1 - i, VH))
                pygame.draw.line(knock, c, (0, i), (VW, i))
                pygame.draw.line(knock, c, (0, VH - 1 - i), (VW, VH - 1 - i))
            surf.blit(knock, (0, 0))

    def _bar(self, surf, x, y, w, h, frac, col, ghost=0.0):
        pygame.draw.rect(surf, (12, 10, 14), (x - 2, y - 2, w + 4, h + 4))
        pygame.draw.rect(surf, (40, 34, 38), (x, y, w, h))
        if ghost > frac:
            pygame.draw.rect(surf, (230, 210, 180), (x, y, int(w * clamp(ghost, 0, 1)), h))
        pygame.draw.rect(surf, col, (x, y, int(w * clamp(frac, 0, 1)), h))

    def _text(self, surf, txt, x, y, size, col, bold=False, center=False, shadow=True):
        f = self.font(size, bold)
        img = f.render(txt, True, col)
        if center:
            x -= img.get_width() // 2
        if shadow:
            sh = f.render(txt, True, (0, 0, 0))
            surf.blit(sh, (x + 2, y + 2))
        surf.blit(img, (x, y))
        return img.get_height()

    def _draw_hud(self, surf):
        if self.mode == "title":
            self._draw_title(surf)
            return
        if self.mode == "win":
            self._draw_win(surf)
            return
        # HP / stamina
        hp_frac = self.hp / self.hp_max()
        self._bar(surf, 26, 22, 350, 17, hp_frac, (178, 34, 40))
        st_frac = self.stam / self.stam_max()
        st_col = (90, 176, 84) if self.stam > 22 else (220, 160, 60)
        self._bar(surf, 26, 45, 300, 10, st_frac, st_col)
        hp_font = self.font(17, bold=True)
        surf.blit(hp_font.render(f"{int(self.hp)}", True, (255, 230, 210)), (384, 22))
        # objective
        dawn = "BROKEN" if self.boss_dead.get("jesus") else "INTACT"
        fugue = "BROKEN" if self.boss_dead.get("bach") else "INTACT"
        of = self.font(17, bold=True)
        for i, line in enumerate((f"SEAL OF DAWN — {dawn}", f"SEAL OF THE FUGUE — {fugue}")):
            w = of.size(line)[0]
            surf.blit(of.render(line, True, (220, 200, 150)), (VW - 26 - w, 18 + i * 24))
        # estus flask bottom-left
        fl = self.lib["flask"]
        surf.blit(fl, (30, VH - 92))
        for i in range(self.estus_max):
            col = (244, 150, 40) if i < self.estus else (70, 60, 52)
            pygame.draw.circle(surf, col, (44 + i * 20, VH - 34), 6)
            pygame.draw.circle(surf, (240, 220, 180), (42 + i * 20, VH - 36), 2)
        # souls bottom-right
        sf = self.font(30, bold=True)
        s_txt = f"{self.souls}"
        surf.blit(sf.render(s_txt, True, (232, 196, 96)), (VW - 40 - sf.size(s_txt)[0], VH - 64))
        # command hints (bottom strip, like the reference image)
        hints = [("ATTACK", "attack" in self.pressed_now()),
                 ("DEFENSE", "block" in self.held),
                 ("ROLL", "roll" in self.pressed_now()),
                 ("ESTUS", "estus" in self.pressed_now())]
        bx = VW - 430
        for label, active in hints:
            col_bg = (116, 96, 52) if active else (44, 40, 48)
            pygame.draw.rect(surf, col_bg, (bx, VH - 30, 100, 22), border_radius=4)
            self._text(surf, label, bx + 50, VH - 27, 15, (240, 230, 200), bold=True, center=True, shadow=False)
            bx += 108
        # boss bar
        if self.boss_ref and not self.boss_ref.dead and self.boss_ref.aggro:
            b = self.boss_ref
            name = floors.ARENAS[b.boss_kind]["name"]
            self._text(surf, name, VW // 2, VH - 108, 24, (240, 220, 170), bold=True, center=True)
            self._bar(surf, VW // 2 - 320, VH - 76, 640, 14, b.hp / b.maxhp, (178, 34, 40))
        # interact prompt
        if self.sub == "explore" and self.mode == "play":
            t = self.interact_target()
            if t:
                labels = {"npc": f"[E]  Talk — {NPC_NAMES.get(t[3], '')}",
                          "bonfire": "[E]  Rest at bonfire",
                          "chest": "[E]  Open chest",
                          "fog": "[E]  Traverse the fog gate",
                          "ward": "[E]  Read the ward"}
                lab = labels.get(t[0], "")
                if lab:
                    fnt = self.font(22, bold=True)
                    img = fnt.render(lab, True, (245, 230, 190))
                    x = VW // 2 - img.get_width() // 2
                    pygame.draw.rect(surf, (16, 14, 20, 190), (x - 14, VH - 168, img.get_width() + 28, 34), border_radius=6)
                    surf.blit(img, (x, VH - 162))
            # controls hint bottom-left small
            self._text(surf, "WASD move · LMB/J attack · RMB/K heavy · SHIFT guard · SPACE roll · R estus · E interact",
                       24, VH - 22, 14, (150, 146, 150))
        # dialogue
        if self.sub == "dialogue" and self.dialog:
            self._draw_dialog(surf)
        if self.sub == "bonfire":
            self._draw_bonfire_menu(surf)
        # toasts
        ty = 84
        for txt, tt in self.toasts:
            self._text(surf, txt, VW // 2, ty, 20, (235, 220, 180), center=True)
            ty += 26
        # location banner
        if self.location_banner:
            txt, t = self.location_banner
            a = clamp(min(t / 0.8, (3.0 - t) / 0.8 + 0.6), 0, 1)
            col = tuple(int(c * a) for c in (238, 222, 170))
            self._text(surf, txt, VW // 2, 120, 44, col, bold=True, center=True)
        # big banner
        if self.banner:
            txt, col, t, dur = self.banner
            a = clamp(min(1.0, t / 0.7, (dur - t) / 0.5 + 0.3), 0, 1) if dur > t else 1
            c2 = tuple(int(c * a) for c in col)
            self._text(surf, txt, VW // 2, 132, 52, c2, bold=True, center=True)
        if self.mode == "dead":
            self._text(surf, "YOU DIED", VW // 2, VH // 2 - 50, 92, (150, 22, 22), bold=True, center=True)
            self._text(surf, "the dark swallows you... press ENTER to rise at the bonfire", VW // 2, VH // 2 + 40, 20, (200, 180, 160), center=True)
        if self.mode == "pause":
            dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
            dim.fill((4, 4, 8, 170))
            surf.blit(dim, (0, 0))
            self._text(surf, "THE PILGRIMAGE PAUSES", VW // 2, 180, 40, (238, 222, 170), bold=True, center=True)
            self._text(surf, "ESC / ENTER — resume", VW // 2, 250, 24, (220, 210, 190), center=True)
            self._text(surf, "Q — abandon to title (progress is kept at bonfires)", VW // 2, 285, 20, (180, 180, 190), center=True)

    def pressed_now(self):
        return getattr(self, "_pressed", set())

    def _draw_dialog(self, surf):
        d = self.dialog
        box = pygame.Rect(40, VH - 150, VW - 80, 118)
        pygame.draw.rect(surf, (14, 12, 20), box, border_radius=8)
        pygame.draw.rect(surf, (120, 100, 58), box, 2, border_radius=8)
        speaker, line = d["lines"][d["idx"]]
        self._text(surf, speaker, box.x + 18, box.y + 12, 20, (232, 196, 96), bold=True)
        # wrap
        f = self.font(22)
        words = line.split()
        rows, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if f.size(test)[0] > box.width - 40 and cur:
                rows.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            rows.append(cur)
        yy = box.y + 42
        for r in rows[:3]:
            surf.blit(f.render(r, True, (238, 230, 214)), (box.x + 18, yy))
            yy += 28
        if d.get("choice") and d["idx"] == len(d["lines"]) - 1:
            cx = box.x + 18
            cy = box.y + 88
            for opt in d["choice"]:
                self._text(surf, opt, cx, cy, 19, (245, 230, 180), bold=True)
                cx += 340
        elif int(self.time * 2) % 2 == 0:
            self._text(surf, "E >", box.x + box.width - 60, box.y + box.height - 26, 18, (200, 190, 160))

    def _draw_bonfire_menu(self, surf):
        dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
        dim.fill((6, 4, 10, 150))
        surf.blit(dim, (0, 0))
        cx, cy = VW // 2, 96
        self._text(surf, "BONFIRE", cx, cy, 46, (255, 180, 80), bold=True, center=True)
        self._text(surf, "memories deepen. the flame remembers you.", cx, cy + 56, 20, (210, 190, 160), center=True)
        rows = [
            ("1", "VITALITY — life", self.vit, self.level_cost("vit"), f"+24 HP  ->  {self.hp_max()}"),
            ("2", "STRENGTH — damage", self.str_, self.level_cost("str"), f"light {self.dmg_light()} · heavy {self.dmg_heavy()}"),
            ("3", "ENDURANCE — stamina", self.end, self.level_cost("end"), f"stamina  ->  {self.stam_max()}"),
        ]
        yy = cy + 120
        for key, label, lvl, cost, note in rows:
            afford = self.souls >= cost
            col = (240, 225, 190) if afford else (150, 140, 130)
            self._text(surf, f"[{key}] {label}", cx - 300, yy, 26, col, bold=True)
            self._text(surf, f"lv {lvl}", cx + 60, yy, 22, (200, 190, 160))
            self._text(surf, f"{cost} souls" + ("" if afford else "  (not enough)"), cx + 160, yy, 24, (232, 196, 96) if afford else (150, 140, 130))
            self._text(surf, note, cx - 300, yy + 30, 17, (170, 165, 170))
            yy += 70
        self._text(surf, f"souls carried: {self.souls}", cx, yy + 6, 24, (232, 196, 96), bold=True, center=True)
        self._text(surf, "E / ESC — rise from the flame", cx, yy + 44, 20, (200, 190, 170), center=True)

    def _draw_title(self, surf):
        # backdrop corridor
        tmp = pygame.Surface((VW, VH))
        scene.draw_corridor(tmp, "crypt", {"front": "fog"}, self.time, seed=7)
        surf.blit(tmp, (0, 0))
        dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
        dim.fill((4, 4, 10, 110))
        surf.blit(dim, (0, 0))
        self._text(surf, "THE LAST", VW // 2, 96, 84, (238, 222, 170), bold=True, center=True)
        self._text(surf, "TESTAMENT", VW // 2, 182, 84, (238, 222, 170), bold=True, center=True)
        self._text(surf, "Omid Dana stole the book that binds heaven. Go take it back.",
                   VW // 2, 286, 22, (205, 195, 180), center=True)
        if self.has_save:
            self._text(surf, "ENTER — continue the pilgrimage", VW // 2, 340, 28, (255, 205, 110), bold=True, center=True)
            self._text(surf, "BACKSPACE — begin anew (old soul erased)", VW // 2, 378, 20, (190, 180, 170), center=True)
        else:
            self._text(surf, "ENTER — begin the pilgrimage", VW // 2, 348, 30, (255, 205, 110), bold=True, center=True)
        ctrl = [
            "W A S D — move & turn      MOUSE / J K — strike / heavy strike",
            "SHIFT — guard   SPACE — roll   R — drink estus   E — interact",
            "1·2·3 at bonfires — grow stronger      M — mute",
        ]
        yy = 430
        for line in ctrl:
            self._text(surf, line, VW // 2, yy, 19, (180, 180, 185), center=True)
            yy += 26
        self._text(surf, "death is only a delay. your souls lie where you fell.",
                   VW // 2, VH - 34, 18, (150, 140, 130), center=True)

    def _draw_win(self, surf):
        dim = pygame.Surface((VW, VH))
        scene.draw_arena(dim, "castle", "omid", self.time, seed=3)
        surf.blit(dim, (0, 0))
        ov = pygame.Surface((VW, VH), pygame.SRCALPHA)
        ov.fill((6, 6, 12, 150))
        surf.blit(ov, (0, 0))
        self._text(surf, "THE LAST TESTAMENT", VW // 2, 140, 54, (255, 220, 120), bold=True, center=True)
        self._text(surf, "RESTORED", VW // 2, 205, 54, (255, 220, 120), bold=True, center=True)
        self._text(surf, "Prince Reza walks free into a dawn that remembers his name.",
                   VW // 2, 290, 24, (230, 220, 200), center=True)
        self._text(surf, "Omid Dana's jester still tells jokes to the fog. Some say the fog laughs.",
                   VW // 2, 322, 20, (190, 185, 180), center=True)
        stats = f"deaths {self.deaths} · souls carried {self.souls} · time {int(self.playtime // 60)}:{int(self.playtime % 60):02d}"
        self._text(surf, stats, VW // 2, 380, 22, (220, 205, 170), center=True)
        self._text(surf, "ENTER — title", VW // 2, 440, 24, (255, 205, 110), bold=True, center=True)


def main():
    pygame.init()
    size = (1280, 720)
    screen = pygame.display.set_mode(size)
    pygame.display.set_caption("The Last Testament")
    canvas = pygame.Surface((VW, VH))
    game = Game()
    try:
        game.sfx = Sfx()
    except Exception:
        game.sfx = None
    clock = pygame.time.Clock()
    running = True
    prev_mouse = (False, False)
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        held, pressed = set(), set()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_w or ev.key == pygame.K_UP:
                    pressed.add("fwd_tap")
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    pressed.add("confirm")
                if ev.key == pygame.K_ESCAPE:
                    pressed.add("cancel")
                if ev.key == pygame.K_e:
                    pressed.add("interact")
                    pressed.add("advance")
                if ev.key == pygame.K_r:
                    pressed.add("estus")
                if ev.key == pygame.K_SPACE:
                    pressed.add("roll")
                if ev.key == pygame.K_j:
                    pressed.add("attack")
                if ev.key == pygame.K_k:
                    pressed.add("heavy")
                if ev.key == pygame.K_m:
                    pressed.add("mute")
                if ev.key == pygame.K_q:
                    pressed.add("quit")
                if ev.key == pygame.K_BACKSPACE:
                    pressed.add("newgame")
                if ev.key == pygame.K_1:
                    pressed.add("num1")
                if ev.key == pygame.K_2:
                    pressed.add("num2")
                if ev.key == pygame.K_3:
                    pressed.add("num3")
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    pressed.add("attack")
                elif ev.button == 3:
                    pressed.add("heavy")
        keys = pygame.key.get_pressed()
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            held.add("fwd")
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            held.add("back")
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            held.add("turnl")
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            held.add("turnr")
        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            held.add("block")
        mouse = pygame.mouse.get_pressed()
        if mouse[0]:
            held.add("attack_hold")
        game._pressed = pressed
        game.step(dt, held, pressed)
        game.render(canvas)
        scaled = pygame.transform.scale(canvas, size)
        screen.blit(scaled, (0, 0))
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
