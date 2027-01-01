"""THE LAST TESTAMENT 2D — a modern pixel-art Souls-like for Windows.

Side-view action RPG on pygame-ce: stamina combat, roll i-frames, blocking,
Estus, poise/stagger, three multi-phase bosses (Jesus, Bach, Omid Dana),
NPC quest chain, bonfires with save/level-up, and the souls-drop death loop.
"""
import json
import math
import os
import random
import sys

import pygame

import hud
import sprites as spr
import world
from audio import Sfx
from entities import Enemy, NPC, Player, Projectile

VW, VH = 960, 540
CASTLE_SEAL_X = world.CASTLE_SEAL_RECT

DIO_LINES = [
    "Dio hurls a stone! \"Nice sermon, Nazarene!\"",
    "Dio: \"I taught him that trick. Terrible student.\" *bonk*",
    "Dio pelts the Son with gravel. He turns the other cheek. RUDE.",
    "Dio whispers across the fog: \"This is the part where you lose.\" *thunk*",
]
AMBIENT_LINES = [
    "Somewhere far away, a bell tolls for no one you know.",
    "A cold wind carries the smell of ash and old iron.",
    "Distantly, something laughs. Probably the wind. Probably.",
]


class Particle:
    def __init__(self, x, y, vx, vy, life, color, size=3, grav=0.0):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(vx, vy)
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.grav = grav

    def update(self, dt):
        self.life -= dt
        self.vel.y += self.grav * dt
        self.pos += self.vel * dt

    def draw(self, surf, camx, camy):
        a = max(0.0, min(1.0, self.life / self.max_life))
        c = tuple(int(v * a) for v in self.color)
        pygame.draw.rect(surf, c, (int(self.pos.x - camx), int(self.pos.y - camy), self.size, self.size))


def _save_path():
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    try:
        return os.path.join(base, "save.json")
    except Exception:
        return os.path.join(os.path.expanduser("~"), ".last_testament2d_save.json")


class Game:
    def __init__(self):
        if not pygame.display.get_init():
            pygame.display.init()
        if not pygame.font.get_init():
            pygame.font.init()
        self.lib = spr.sprites()
        self.sfx = Sfx()
        self.time = 0.0
        self.mode = "title"
        self.help_open = False
        self.flags = self._default_flags()
        self.bonfire_zone = "village"
        self.dropped = {"amount": 0, "pos": (0, 420)}
        self.particles = []
        self.projectiles = []
        self.smites = []
        self.enemies = []
        self.bosses = {}
        self.npcs = []
        self.player = None
        self.current_boss = None
        self.active_gate = None
        self.camx = 0.0
        self.camy = 0.0
        self.cam_snapped = False
        self.shake = 0.0
        self.hitstop_t = 0.0
        self.ghost_frac = 1.0
        self.ghost_delay = 0.0
        self.vignette = 0.0
        self.prompt = ""
        self.near = None  # (kind, obj)
        self.toast_text = ""
        self.toast_t = 0.0
        self.banner = None
        self.death_t = -1.0
        self.death_alpha = 0.0
        self.arena_exit_t = -1.0
        self.dio_t = 6.0
        self.dio_line = 0
        self.ambient_t = 55.0
        self.last_safe = pygame.Vector2(world.PLAYER_START)
        self.last_objective = ""
        self.dlg = None
        self.current_bonfire = None
        self.mouse_buf = (0, 0)
        self.title_t = 0.0
        self._jester_summoned = False
        self._sky = None
        self._mountains = None
        self._hills = None
        self._trees = []
        self._spawn_world_entities()
        self.player = Player(world.PLAYER_START[0], world.PLAYER_START[1])
        self.player.face = 1
        self._trees = [(x, world.ground_y_at(x), v) for x, v in world.dead_trees()]
        self._build_backdrop()
        self._update_objective(False)
        self._snap_camera()

    # ------------------------------------------------------------------ setup
    def _default_flags(self):
        return {"intro_done": False, "ward_open": False, "dio_help": False,
                "estus_shard_bought": False, "jesus_dead": False, "bach_dead": False,
                "omid_dead": False, "prince_freed": False, "game_won": False}

    @property
    def castle_open(self):
        return bool(self.flags.get("jesus_dead")) and bool(self.flags.get("bach_dead"))

    def _spawn_world_entities(self):
        self.enemies = []
        self.bosses = {}
        self.npcs = []
        for kind, x, y in world.ENEMIES:
            e = Enemy(kind, x, y, face=-1)
            self.enemies.append(e)
        for bid, (x, y) in world.BOSS_SPAWNS.items():
            b = Enemy(bid, x, y, face=-1, boss=True)
            self.bosses[bid] = b
            self.enemies.append(b)
        for npc_id, x, y, face in world.NPCS:
            n = NPC(npc_id, x, y, face)
            if npc_id == "prince":
                n.visible = False
            self.npcs.append(n)
        self.current_boss = None
        self.active_gate = None
        self._jester_summoned = False

    def _build_backdrop(self):
        # sky gradient
        sky = pygame.Surface((VW, VH))
        stops = [(0.0, (24, 20, 46)), (0.45, (66, 48, 82)), (0.68, (138, 82, 76)), (0.85, (96, 62, 66)), (1.0, (44, 34, 44))]
        for y in range(VH):
            f = y / VH
            for i in range(len(stops) - 1):
                a, b = stops[i], stops[i + 1]
                if a[0] <= f <= b[0]:
                    t = (f - a[0]) / max(1e-6, b[0] - a[0])
                    col = tuple(int(a[1][k] + (b[1][k] - a[1][k]) * t) for k in range(3))
                    pygame.draw.line(sky, col, (0, y), (VW, y))
                    break
        self._sky = sky
        # mountain strip (tileable-ish)
        rng = random.Random(42)
        strip = pygame.Surface((1600, 240), pygame.SRCALPHA)
        pts = [(-20, 240)]
        x = -20
        while x < 1620:
            x += rng.randint(60, 150)
            pts.append((x, rng.randint(40, 150)))
            x += rng.randint(40, 90)
            pts.append((x, rng.randint(130, 200)))
        pts.append((1620, 240))
        pygame.draw.polygon(strip, (76, 68, 100), pts)
        for px, py in pts[1:-1:2]:
            pygame.draw.polygon(strip, (190, 188, 200), [(px - 14, py + 16), (px, py), (px + 14, py + 16)])
        self._mountains = strip
        # hills strip
        hills = pygame.Surface((1600, 150), pygame.SRCALPHA)
        pts = [(-20, 150)]
        x = -20
        while x < 1620:
            x += rng.randint(120, 260)
            pts.append((x, rng.randint(30, 80)))
        pts.append((1620, 150))
        pygame.draw.polygon(hills, (54, 48, 70), pts)
        self._hills = hills

    def _snap_camera(self):
        self.camx = self._target_camx()
        self.camy = self._target_camy()
        self.cam_snapped = True

    def _target_camx(self):
        tx = self.player.pos.x - VW / 2
        return max(world.WORLD_MIN_X - 60, min(world.WORLD_MAX_X - VW + 60, tx))

    def _target_camy(self):
        ty = self.player.pos.y - 330
        return max(-70, min(150, ty))

    # ------------------------------------------------------------------ input
    def solids_now(self):
        out = [r for r, _k in world.SOLIDS]
        if not self.flags.get("ward_open"):
            out.append(world.WARD_RECT)
        if not self.castle_open:
            out.append(world.CASTLE_SEAL_RECT)
        for g in world.FOG_GATES:
            if self._fog_dead(g):
                continue
            if self.current_boss is not None and self.current_boss.boss_id == g["boss"]:
                continue
            out.append(g["rect"])
        return out

    def step(self, dt, inp):
        self.time += dt
        # hitstop
        eff = dt
        if self.hitstop_t > 0:
            self.hitstop_t -= dt
            eff = dt * 0.07
        self.shake = max(0.0, self.shake - dt * 14)
        self.vignette = max(0.0, self.vignette - dt * 1.4)
        self._update_timers(dt)
        self._update_particles(eff)
        if inp.get("mute"):
            muted = self.sfx.toggle_mute()
            if self.mode == "playing":
                self.toast("Sound %s" % ("OFF" if muted else "ON"), 1.2)
        if inp.get("help") and self.mode not in ("dialogue", "bonfire"):
            self.help_open = not self.help_open
        if inp.get("pause"):
            self._on_escape()
            return
        if self.mode == "title":
            self.title_t += dt
            for n in self.npcs:
                n.update(dt, self.player)
            return
        if self.mode == "dead":
            self.death_t -= dt
            self.death_alpha = min(1.0, self.death_alpha + dt * 0.7)
            if self.death_t <= 0:
                self._do_respawn()
            return
        if self.mode in ("dialogue", "bonfire", "pause"):
            for n in self.npcs:
                n.update(dt, self.player)
            return
        # playing
        solids = self.solids_now()
        self.player.update(eff, inp, solids, self)
        for e in list(self.enemies):
            e.update(eff, solids, self)
        self._separate_enemies()
        self._update_projectiles(eff)
        self._update_smites(eff)
        for n in self.npcs:
            n.update(eff, self.player)
        self._after_player_move()
        self._scan_interactions()
        # ghost bar
        frac = self.player.hp / max(1.0, self.player.max_hp)
        if frac < self.ghost_frac - 0.001:
            self.ghost_delay = 0.55
        if self.ghost_delay > 0:
            self.ghost_delay -= dt
        elif self.ghost_frac > frac:
            self.ghost_frac = max(frac, self.ghost_frac - dt * 0.25)
        elif self.ghost_frac < frac:
            self.ghost_frac = frac
        # camera
        tx, ty = self._target_camx(), self._target_camy()
        k = 1.0 - math.exp(-10.0 * dt)
        self.camx += (tx - self.camx) * k
        self.camy += (ty - self.camy) * k
        # lock validity
        lt = self.player.lock_target
        if lt is not None and (not hasattr(lt, "pos") or lt.dead or getattr(lt, "dormant", False)):
            self._clear_lock()
        # souls orb pickup
        if self.dropped["amount"] > 0:
            ox, oy = self.dropped["pos"]
            if abs(self.player.pos.x - ox) < 34 and abs(self.player.pos.y - oy) < 60:
                amt = self.dropped["amount"]
                self.player.souls += amt
                self.dropped["amount"] = 0
                self.sfx.play("bonfire", 0.4)
                self.toast("Recovered %d souls." % amt, 2.5)
                self.save_game()
        # lock-on toggle
        if inp.get("lock"):
            self._toggle_lock()
        if self.player.lock_target is not None and self.player.lock_target.dead:
            self._clear_lock()

    def _on_escape(self):
        if self.help_open:
            self.help_open = False
            return
        if self.mode == "playing":
            self.mode = "pause"
            self.sfx.play("lockon", 0.3)
        elif self.mode == "pause":
            self.mode = "playing"
        elif self.mode == "bonfire":
            self._leave_bonfire()
        elif self.mode == "dialogue":
            self._finish_dialogue()

    def _update_timers(self, dt):
        if self.toast_t > 0:
            self.toast_t -= dt
        if self.banner:
            self.banner["t"] += dt
            if self.banner["t"] > self.banner["dur"]:
                self.banner = None
        if self.mode == "playing":
            # Dio stones
            if (self.current_boss is not None and self.current_boss.boss_id == "jesus"
                    and not self.current_boss.dead and self.flags.get("dio_help")):
                self.dio_t -= dt
                if self.dio_t <= 0:
                    self.dio_t = 11.0
                    self.toast(DIO_LINES[self.dio_line % len(DIO_LINES)], 3.2)
                    self.dio_line += 1
                    b = self.current_boss
                    self.spawn_particles(b.pos.x, b.pos.y - 50, (200, 190, 170), 8, 120)
                    b.take_damage(0.0, 45.0, False, self.player.pos.x, self)
                    self.sfx.play("hit", 0.35)
                    self.shake = max(self.shake, 1.5)
            # ambient flavor
            self.ambient_t -= dt
            if self.ambient_t <= 0:
                self.ambient_t = random.uniform(70, 115)
                if random.random() < 0.6:
                    self.toast(random.choice(AMBIENT_LINES), 4.0)
            # arena exit after boss kill
            if self.arena_exit_t > 0:
                self.arena_exit_t -= dt
                if self.arena_exit_t <= 0 and self.active_gate:
                    g = self.active_gate
                    ax1, ax2 = g["arena"]
                    if ax1 - 30 <= self.player.pos.x <= ax2 + 30:
                        ox, oy = g["spawn_out"]
                        self.player.pos = pygame.Vector2(ox, oy)
                        self.player.vel = pygame.Vector2(0, 0)
                        self.toast("The fog lifts behind you. The road goes on.", 3.0)
                    self.active_gate = None
        # bonfire embers
        for bf in world.BONFIRES:
            if random.random() < dt * 14:
                self.particles.append(Particle(
                    bf["x"] + random.uniform(-8, 8), bf["y"] - 16,
                    random.uniform(-12, 12), random.uniform(-70, -30),
                    random.uniform(0.7, 1.6), (255, 150, 60), size=3, grav=-40))

    def _update_particles(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def _update_projectiles(self, dt):
        solids = self.solids_now()
        for pr in self.projectiles:
            pr.update(dt, solids, self)
        self.projectiles = [p for p in self.projectiles if not p.dead]

    def _update_smites(self, dt):
        for s in self.smites:
            s["t"] -= dt
            if s["phase"] == "tele" and s["t"] <= 0:
                s["phase"] = "strike"
                s["t"] = 0.15
                self.sfx.play("smite", 0.8)
                self.shake = max(self.shake, 4.0)
                self.spawn_particles(s["x"], s["y"] - 8, (255, 240, 170), 16, 200)
                p = self.player
                if not p.dead and abs(p.pos.x - s["x"]) < 44 and abs(p.pos.y - s["y"]) < 110:
                    self.damage_player(s["dmg"], s["x"])
        self.smites = [s for s in self.smites if not (s["phase"] == "strike" and s["t"] <= 0)]

    def _after_player_move(self):
        p = self.player
        solids = self.solids_now()
        # clamp into boss arena while a boss lives
        if self.current_boss is not None and self.active_gate:
            ax1, ax2 = self.active_gate["arena"]
            p.pos.x = max(ax1 + 18, min(ax2 - 18, p.pos.x))
            b = self.current_boss
            b.pos.x = max(ax1 + 18, min(ax2 - 18, b.pos.x))
        # river death
        rx1, rx2 = world.RIVER_ZONE
        if rx1 < p.pos.x < rx2 and p.pos.y > world.WATER_Y and not p.dead:
            self.toast("The river claims you.", 2.0)
            p.hp = 0
            p.dead = True
            p.state = "dead"
            self._on_player_died()
            return
        if p.on_ground and not (rx1 < p.pos.x < rx2):
            self.last_safe = pygame.Vector2(p.pos)

    def _separate_enemies(self):
        foes = [e for e in self.enemies if not e.dead and not e.dormant]
        for i in range(len(foes)):
            for j in range(i + 1, len(foes)):
                a, b = foes[i], foes[j]
                if abs(a.pos.y - b.pos.y) > 60:
                    continue
                d = b.pos.x - a.pos.x
                if abs(d) < 34 and d != 0:
                    push = (34 - abs(d)) / 2 * (1 if d > 0 else -1)
                    a.pos.x -= push
                    b.pos.x += push

    # ------------------------------------------------------------------ combat
    def player_attack_hit(self, player):
        heavy = player._attack_kind == "heavy"
        dmg = player.heavy_damage() if heavy else player.light_damage()
        poise = 34.0 if heavy else 18.0
        reach = 74.0 if heavy else 64.0
        hitbox = pygame.Rect(
            min(player.pos.x, player.pos.x + player.face * reach),
            player.pos.y - 78, reach, 84)
        hit_any = False
        # locked target gets hit even slightly out of the box
        targets = list(self.enemies)
        if player.lock_target is not None and player.lock_target not in targets:
            targets.append(player.lock_target)
        for e in targets:
            if e.dead or getattr(e, "dormant", False):
                continue
            locked = player.lock_target is e
            if hitbox.colliderect(e.body()) or (locked and abs(e.pos.x - player.pos.x) < reach + 16 and abs(e.pos.y - player.pos.y) < 90):
                e.take_damage(dmg, poise, heavy, player.pos.x, self)
                self.spawn_particles(e.pos.x, e.pos.y - e.h * 0.6, (255, 220, 150), 7, 150)
                hit_any = True
        if hit_any:
            self.sfx.play("hit", 0.85 if heavy else 0.65)
            self.hitstop_t = 0.05 if heavy else 0.035
            self.shake = max(self.shake, 2.6 if heavy else 1.4)

    def damage_player(self, amount, from_x):
        if self.mode != "playing":
            return
        res = self.player.take_damage(amount, from_x)
        p = self.player
        if res.get("dodged"):
            self.sfx.play("swing", 0.25)
            return
        if res.get("blocked"):
            self.sfx.play("hit", 0.4)
            self.spawn_particles(p.pos.x + p.face * 16, p.pos.y - 34, (160, 200, 255), 6, 110)
            self.shake = max(self.shake, 1.6)
            self.vignette = max(self.vignette, 0.18)
        elif res.get("guard_break"):
            self.sfx.play("hurt", 0.9)
            self.toast("Guard broken!", 1.8)
            self.shake = max(self.shake, 4.0)
            self.vignette = 0.4
        elif res.get("dealt"):
            self.sfx.play("hurt", 0.8)
            p.flash_t = 0.15
            self.vignette = 0.45
            self.shake = max(self.shake, 3.5)
            self.spawn_particles(p.pos.x, p.pos.y - 32, (200, 60, 60), 8, 130)
        if p.dead:
            self._on_player_died()

    def spawn_projectile(self, boss, dmg):
        n = 2 if (boss.boss_id == "bach" and boss.phase_index >= 1) else 1
        for i in range(n):
            off = (i - (n - 1) / 2) * 26
            pr = Projectile(boss.pos.x + boss.face * 34, boss.pos.y - 44 + off, boss.face * 400.0, dmg)
            self.projectiles.append(pr)

    def spawn_smite(self, x, ground_y, dmg):
        self.smites.append({"x": x, "y": ground_y, "t": 1.05, "dmg": dmg, "phase": "tele"})

    def spawn_particles(self, x, y, color, n, speed, grav=300.0):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(speed * 0.3, speed)
            self.particles.append(Particle(x, y, math.cos(a) * v, math.sin(a) * v - 40,
                                           random.uniform(0.25, 0.6), color, size=3, grav=grav))

    # ------------------------------------------------------------------- death
    def _on_player_died(self):
        if self.mode == "dead":
            return
        self.mode = "dead"
        self.death_t = 2.6
        self.death_alpha = 0.0
        amt = int(self.player.souls)
        self.dropped = {"amount": amt, "pos": (self.last_safe.x, self.last_safe.y)}
        self.player.souls = 0
        if self.current_boss is not None:
            self.current_boss.reset_for_respawn()
            self.current_boss = None
            self.active_gate = None
            self.arena_exit_t = -1.0
        self._clear_lock()
        self.sfx.play("death", 0.8)
        self.shake = 6.0
        self.save_game()

    def _do_respawn(self):
        bf = self._bonfire_by_zone(self.bonfire_zone)
        self.player.revive((bf["x"] + 46, bf["y"]))
        self.player.face = 1
        self._respawn_regulars()
        self.last_safe = pygame.Vector2(self.player.pos)
        self.ghost_frac = 1.0
        self.death_alpha = 0.0
        self.death_t = -1.0
        self.mode = "playing"
        self._snap_camera()
        self._update_objective(False)

    def _respawn_regulars(self):
        keep = []
        for e in self.enemies:
            if getattr(e, "summoned", False):
                continue
            if not e.is_boss:
                e.reset_for_respawn()
            keep.append(e)
        self.enemies = keep
        self._jester_summoned = False

    # ------------------------------------------------------------------ bosses
    def on_enemy_died(self, e):
        e.locked = False
        if self.player.lock_target is e:
            self.player.lock_target = None
        self.spawn_particles(e.pos.x, e.pos.y - e.h * 0.5, (235, 220, 170), 22, 170)
        if e.is_boss:
            self._on_boss_died(e)
        else:
            self.player.souls += e.souls_reward
            self.toast("+%d souls" % e.souls_reward, 1.3)

    def _on_boss_died(self, boss):
        bid = boss.boss_id
        self.flags[bid + "_dead"] = True
        self.player.souls += boss.souls_reward
        self.current_boss = None
        self.show_banner("GREAT ENEMY FELLED", "", 3.0)
        self.sfx.play("victory", 0.8)
        self.shake = max(self.shake, 5.0)
        self.arena_exit_t = 3.2
        match = {
            "jesus": "The First Seal breaks with a polite little ding. (+%d souls)" % boss.souls_reward,
            "bach": "The Second Seal shatters — somewhere, a fugue resolves. (+%d souls)" % boss.souls_reward,
            "omid": "Omid Dana has fallen. (+%d souls) *somewhere in the castle, a cage rattles...*" % boss.souls_reward,
        }
        self.toast(match.get(bid, "Enemy felled."), 5.0)
        if bid == "omid":
            for n in self.npcs:
                if n.npc_id == "prince":
                    n.visible = True
        if self.castle_open and bid in ("jesus", "bach"):
            self.toast("The Testament Seal breaks — the castle seal is lifted!", 5.0)
            self.sfx.play("bonfire", 0.6)
        self._update_objective(True)
        self.save_game()

    def on_boss_phase(self, boss, idx):
        bid = boss.boss_id
        if bid == "omid" and idx == 1:
            if not self._jester_summoned:
                self._jester_summoned = True
                jx = boss.pos.x + (120 if self.player.pos.x > boss.pos.x else -120)
                j = Enemy("namjoo", jx, boss.pos.y, face=-1 if self.player.pos.x < jx else 1)
                j.state = "chase"
                self.enemies.append(j)
            self.toast("Omid claps twice — NAMJOO THE JESTER obliges!", 4.0)
            self.sfx.play("roar", 0.7)
        elif bid == "omid" and idx == 2:
            boss.apply_enrage(1.28)
            self.toast("Omid's smile cracks. The Testament burns hotter!", 4.0)
            self.sfx.play("roar", 0.8)
            self.shake = max(self.shake, 5.0)
        elif bid == "bach" and idx == 1:
            self.toast("The fugue quickens — Bach's fingers blur across the keys of war!", 4.0)
            self.sfx.play("roar", 0.6)
            self.shake = max(self.shake, 3.0)
        elif bid == "jesus" and idx == 1:
            self.toast("Jesus clears his throat and begins a sermon. It gets faster. Worse.", 4.0)
            self.sfx.play("heal", 0.6)

    def on_ability_used(self, boss, name):
        if name == "miracle":
            self.toast("Jesus turns water into wine, drinks it, and heals! Show-off.", 3.5)
            self.spawn_particles(boss.pos.x, boss.pos.y - boss.h * 0.5, (255, 230, 140), 20, 120, grav=-60)

    def _enter_gate(self, gate):
        boss = self.bosses[gate["boss"]]
        sx, sy = gate["spawn_in"]
        self.player.pos = pygame.Vector2(sx, sy)
        self.player.vel = pygame.Vector2(0, 0)
        self.player.face = 1 if boss.pos.x >= sx else -1
        self.active_gate = gate
        boss.activate()
        self.current_boss = boss
        subs = {"jesus": "Son of God · Turned the other cheek (twice)",
                "bach": "Cantor of the Fugue · He plays. You bleed.",
                "omid": "Keeper of the Last Testament · The Prince's jailer"}
        self.show_banner(boss.display_name.upper(), subs.get(boss.boss_id, ""), 2.8)
        self.sfx.play("roar", 0.85)
        self.shake = max(self.shake, 3.0)
        self._set_lock(boss)
        self._snap_camera()

    def _fog_dead(self, gate):
        return bool(self.flags.get(gate["boss"] + "_dead"))

    # ---------------------------------------------------------------- lock-on
    def _set_lock(self, e):
        self._clear_lock()
        self.player.lock_target = e
        e.locked = True
        self.sfx.play("lockon", 0.5)

    def _clear_lock(self):
        lt = self.player.lock_target
        if lt is not None and hasattr(lt, "locked"):
            lt.locked = False
        if self.player is not None:
            self.player.lock_target = None

    def _toggle_lock(self):
        if self.player.lock_target is not None and not self.player.lock_target.dead:
            self._clear_lock()
            return
        p = self.player
        best, best_d = None, 430.0
        for e in self.enemies:
            if e.dead or e.dormant:
                continue
            d = abs(e.pos.x - p.pos.x)
            if d < best_d and abs(e.pos.y - p.pos.y) < 170:
                best_d = d
                best = e
        if best is not None:
            self._set_lock(best)

    # -------------------------------------------------------------- interaction
    def _scan_interactions(self):
        self.prompt = ""
        self.near = None
        if self.mode != "playing" or self.player.dead:
            return
        p = self.player.pos
        # castle seal (approach side, before both seals broken)
        if (not self.castle_open and -2080 < p.x < -1900 and abs(p.y - 240) < 95
                and self.current_boss is None):
            self.prompt = "[E] Sealed — break the two Seals first"
            self.near = ("sealed", None)
            return
        # fog gates
        if self.current_boss is None:
            for g in world.FOG_GATES:
                if self._fog_dead(g):
                    continue
                r = g["rect"]
                if r.left - 52 <= p.x <= r.right + 52 and abs(p.y - r.bottom) < 95:
                    if g["id"] == "castle" and not self.castle_open:
                        continue
                    self.prompt = "[E] Traverse the fog gate"
                    self.near = ("fog", g)
                    return
        # ward flavor
        if not self.flags.get("ward_open") and 1950 < p.x < 2080 and abs(p.y - 445) < 95:
            self.prompt = "Moses' mist-door — sealed fast"
            self.near = ("ward", None)
            return
        # bonfires
        for bf in world.BONFIRES:
            if abs(p.x - bf["x"]) < 68 and abs(p.y - bf["y"]) < 80:
                self.prompt = "[E] Rest at bonfire"
                self.near = ("bonfire", bf)
                return
        # npcs
        best, best_n = 78.0, None
        for n in self.npcs:
            if not n.visible:
                continue
            d = abs(p.x - n.pos.x)
            if d < best and abs(p.y - n.pos.y) < 80:
                best, best_n = d, n
        if best_n is not None:
            names = {n.npc_id: n for n in self.npcs}
            label = best_n.npc_id
            disp = {"marigold": "Elder Marigold", "ali": "Ali Daei", "moses": "Moses",
                    "dio": "Dio", "navabi": "Navabi", "prince": "Prince Reza"}.get(label, label)
            self.prompt = "[E] Talk to %s" % disp
            self.near = ("npc", best_n)

    def try_interact(self):
        if self.mode != "playing" or self.near is None:
            return
        kind, obj = self.near
        if kind == "fog":
            self._enter_gate(obj)
        elif kind == "bonfire":
            self._open_bonfire(obj)
        elif kind == "npc":
            self._start_dialogue(obj)
        elif kind == "sealed":
            self.toast("A godless lock hums. Two Seals required — Jesus, and Bach.", 3.5)
            self.sfx.play("lockon", 0.4)
        elif kind == "ward":
            self.toast("The mist chars your eyebrows. Moses grumbles on the west bank.", 3.0)

    # ------------------------------------------------------------------- ui
    def ui_action(self, action):
        """Single dispatch for mouse clicks and smoke tests."""
        if action == "title_new":
            self.start_new_game()
        elif action == "title_continue":
            self.continue_game()
        elif action == "title_help":
            self.help_open = True
        elif action == "help_close":
            self.help_open = False
        elif action == "pause_resume":
            self.mode = "playing"
            self.help_open = False
        elif action == "pause_help":
            self.help_open = True
        elif action == "pause_quit":
            self.save_game()
            self._go_title()
        elif action == "bonfire_rest":
            self._bonfire_rest()
        elif action in ("bonfire_vit", "bonfire_str", "bonfire_end"):
            self._level_up(action.split("_")[1])
        elif action == "bonfire_leave":
            self._leave_bonfire()
        elif action.startswith("choice_"):
            self._dialogue_choice(int(action.split("_")[1]))

    def toast(self, text, dur=4.0):
        self.toast_text = text
        self.toast_t = dur

    def show_banner(self, text_, sub, dur):
        self.banner = {"text": text_, "sub": sub, "t": 0.0, "dur": dur}

    # ------------------------------------------------------------------- flow
    def start_new_game(self):
        self.flags = self._default_flags()
        self.bonfire_zone = "village"
        self.dropped = {"amount": 0, "pos": (0, 420)}
        self._spawn_world_entities()
        self.player = Player(world.PLAYER_START[0], world.PLAYER_START[1])
        self.player.face = 1
        self.last_safe = pygame.Vector2(world.PLAYER_START)
        self.mode = "playing"
        self.help_open = False
        self.show_banner("EMBER VILLAGE", "Thou art Ashen", 2.8)
        self.sfx.play("bonfire", 0.5)
        self._snap_camera()
        self._update_objective(True)
        self.save_game()

    def continue_game(self):
        if not self._load_into_player():
            self.start_new_game()
            return
        self._spawn_world_entities()
        self._apply_loaded_visuals()
        bf = self._bonfire_by_zone(self.bonfire_zone)
        self.player.pos = pygame.Vector2(bf["x"] + 46, bf["y"])
        self.player.vel = pygame.Vector2(0, 0)
        self.last_safe = pygame.Vector2(self.player.pos)
        self.mode = "playing"
        self.help_open = False
        self._snap_camera()
        # a resumed session keeps its dropped souls where they fell
        self.toast("Welcome back, Ashen One.", 3.0)
        self.sfx.play("bonfire", 0.5)
        self._update_objective(False)

    def _go_title(self):
        self.mode = "title"
        self.help_open = False
        self.current_boss = None
        self.active_gate = None
        self.banner = None
        self.death_alpha = 0.0
        self._spawn_world_entities()
        sx, sy = world.PLAYER_START
        self.player.revive((sx, sy))
        self.player.face = 1
        self._snap_camera()

    def _apply_loaded_visuals(self):
        for bid in ("jesus", "bach", "omid"):
            if self.flags.get(bid + "_dead"):
                b = self.bosses[bid]
                b.dead = True
                b.hp = 0
                b.state = "dead"
                b.dormant = False
        if self.flags.get("omid_dead"):
            for n in self.npcs:
                if n.npc_id == "prince":
                    n.visible = True

    def _bonfire_by_zone(self, zone):
        for bf in world.BONFIRES:
            if bf["zone"] == zone:
                return bf
        return world.BONFIRES[0]

    def _level_cost(self):
        return int(60.0 * (1.30 ** (self.player.level - 1))) + 30

    def _bonfire_info(self, bf):
        p = self.player
        return {"title": bf["name"],
                "note": "Rest, and be restored. The dead shall stir anew...",
                "level": p.level, "souls": p.souls, "vit": p.vit, "str": p.str_stat,
                "end": p.end_stat, "estus": p.estus, "estus_max": p.estus_max,
                "cost": self._level_cost()}

    def _open_bonfire(self, bf):
        self.current_bonfire = bf
        self.bonfire_zone = bf["zone"]
        self.mode = "bonfire"
        self.prompt = ""
        self.sfx.play("bonfire", 0.35)

    def _bonfire_rest(self):
        if self.mode != "bonfire":
            return
        bf = self.current_bonfire
        self.player.revive((bf["x"] + 46, bf["y"]))
        self.player.face = 1
        self.last_safe = pygame.Vector2(self.player.pos)
        self.ghost_frac = 1.0
        self._respawn_regulars()
        self.sfx.play("bonfire", 0.7)
        self.toast("Rested. The living world stirs anew... (enemies return)", 3.0)
        self.save_game()

    def _level_up(self, stat):
        if self.mode != "bonfire":
            return
        cost = self._level_cost()
        if self.player.souls < cost:
            self.toast("Not enough souls. Death is profitable; go earn some.", 2.5)
            return
        self.player.souls -= cost
        self.player.apply_level_up(stat)
        self.player.level += 1
        self.sfx.play("victory", 0.5)
        self.spawn_particles(self.player.pos.x, self.player.pos.y - 30, (255, 215, 120), 18, 90, grav=-120)
        self.toast("Level up! Soul level %d." % self.player.level, 2.5)
        self.save_game()

    def _leave_bonfire(self):
        if self.mode != "bonfire":
            return
        self.mode = "playing"

    # ----------------------------------------------------------------- dialog
    def _dialogue_data(self, npc_id):
        f = self.flags
        if npc_id == "marigold":
            if not f.get("intro_done"):
                return ("Elder Marigold", [
                    "Ah — an Ashen one wakes in Ember Village. Welcome home, whoever you are.",
                    "Omid Dana stole the Last Testament and caged Prince Reza in his castle, north-west across the broken hills.",
                    "Two Seals guard his gate: Jesus keeps the Church of Dawn in the WEST… and Bach rattles the Cathedral of the Fugue in the EAST. Break both, and the seal lifts.",
                    "Moses waits by the western bank of the river. His mist-door seals the east road — speak with him first.",
                    "Rest at bonfires to spend souls and grow stronger. Roll through danger, mind thy stamina. Death is merely tuition.",
                ], "intro", [], "")
            return ("Elder Marigold", [
                "The Seals, Ashen one. West for Jesus, east for Bach — once Moses parts his mist.",
                "And if a jester named Dio by the church road offers to throw stones… let him. It helps morale. Mostly his.",
            ], "", [], "")
        if npc_id == "moses":
            if not f.get("ward_open"):
                return ("Moses", [
                    "Hold, traveler. I am Moses. Yes, THE Moses. The sea-splitting years have mellowed me.",
                    "This mist-door? A ward of my own grumbling. The eastward road is closed to the unready — it keeps out tourists and reviewers alike.",
                    "You seek Prince Reza? Then you seek the Cathedral of the Fugue, north-east, where Bach guards the second Seal. Very well — I shall part this mist as I once parted a sea.",
                    "Go east. Mind the bridge gaps. And if anyone asks: I was never here. (I was here.)",
                ], "moses", [], "")
            return ("Moses", [
                "The mist is parted. East is yours, Ashen one. Mind the river; it has opinions.",
            ], "", [], "")
        if npc_id == "ali":
            if f.get("estus_shard_bought"):
                return ("Ali Daei", [
                    "The shard hums nicely in your flask, yes? One Estus, extra haunted. Come back when you have more souls — I accept them all, no questions asked.",
                ], "", [], "")
            return ("Ali Daei, Merchant", [
                "Ali Daei! Finest merchant this side of the rift. Balls, carpets, miracle tonics — and one (1) Estus Shard, slightly haunted.",
                "Five hundred souls, friend. The ghosts are included at no extra charge.",
            ], "", ["Buy Estus Shard — 500 souls", "Maybe later"], "merchant")
        if npc_id == "dio":
            if not f.get("dio_help"):
                return ("Dio", [
                    "Yo. Dio. No, I will NOT explain the memes. Listen — Jesus? First boss. Literally the FIRST. Comic timing.",
                    "He heals, he sermons, he turns cheeks. Terrible boss design, honestly. BUT — when you step into that fog, I'll pelt him with stones from the cheap seats.",
                    "A stone-taking is a proud Dio tradition. You in?",
                ], "dio", [], "")
            return ("Dio", [
                "Stone fund is open, delivery pending. Aim for the halo — it adds +1 comedy.",
            ], "", [], "")
        if npc_id == "navabi":
            if f.get("omid_dead"):
                return ("Navabi", [
                    "You did it. The cage is open and the usurper is… down. Go on — the Prince is waiting inside the castle.",
                    "And hey: try not to die on the stairs. I laughed at Omid for years; laughing at you would ruin my streak.",
                ], "", [], "")
            return ("Navabi", [
                "Navabi. If you're here for the castle, you're late to my rescue party — Omid keeps the Prince caged beyond that fog.",
                "Break the Seals west and east, slip past the seal, and do what I couldn't: end Omid. I'll be laughing at his jester from the sidelines either way.",
            ], "", [], "")
        if npc_id == "prince":
            return ("Prince Reza", [
                "You… you actually did it? Ashen One, I— thank you. A thousand shabby years in that cage, and you simply walked in.",
                "The Last Testament is yours now, by right of conquest and good manners. The world can mend itself — slowly, crookedly, but mend.",
                "Now go. Live loudly. And if Omid's jester Namjoo bothers you in the afterlife… tell him I said the joke was terrible.",
            ], "prince", [], "")
        return ("???", ["..."], "", [], "")

    def _start_dialogue(self, npc):
        speaker, pages, end, choices, choice_action = self._dialogue_data(npc.npc_id)
        self.dlg = {"npc": npc, "speaker": speaker, "pages": pages, "idx": 0,
                    "end": end, "choices": choices, "choice_action": choice_action}
        self.mode = "dialogue"
        self.prompt = ""
        npc.greet()

    def _dlg_choices_now(self):
        if not self.dlg:
            return []
        if self.dlg["idx"] == len(self.dlg["pages"]) - 1:
            return self.dlg["choices"]
        return []

    def advance_dialogue(self):
        if self.mode != "dialogue" or not self.dlg:
            return
        if self._dlg_choices_now():
            return
        self.dlg["idx"] += 1
        if self.dlg["idx"] >= len(self.dlg["pages"]):
            self._finish_dialogue()

    def _dialogue_choice(self, idx):
        if self.mode != "dialogue" or not self.dlg:
            return
        if self.dlg["choice_action"] == "merchant":
            if idx == 0:
                if self.flags.get("estus_shard_bought"):
                    self.toast("You already carry the shard, friend.", 2.5)
                elif self.player.souls >= 500:
                    self.player.souls -= 500
                    self.player.estus_max += 1
                    self.player.estus += 1
                    self.flags["estus_shard_bought"] = True
                    self.sfx.play("victory", 0.5)
                    self.toast("Estus Shard acquired! Estus ×%d. The ghosts wave hello." % self.player.estus_max, 4.0)
                    self.save_game()
                else:
                    self.toast("Not enough souls, friend. Ali accepts no IOUs.", 2.5)
            self._finish_dialogue()
            return
        self._finish_dialogue()

    def _finish_dialogue(self):
        if self.mode != "dialogue":
            return
        action = self.dlg["end"] if self.dlg else ""
        self.dlg = None
        self.mode = "playing"
        if action == "intro":
            self.flags["intro_done"] = True
            self.toast("New objective: hear Moses at the western bank.", 4.0)
            self._update_objective(True)
            self.save_game()
        elif action == "moses":
            self.flags["ward_open"] = True
            self.spawn_particles(2096, 340, (150, 220, 255), 30, 160, grav=60)
            self.sfx.play("bonfire", 0.6)
            self.toast("Moses parts the mist! The east road — and the Cathedral — are open.", 5.0)
            self._update_objective(True)
            self.save_game()
        elif action == "dio":
            self.flags["dio_help"] = True
            self.toast("Dio will lend moral support (stones) from the cheap seats outside the fog!", 4.5)
            self._update_objective(True)
            self.save_game()
        elif action == "prince":
            self.flags["prince_freed"] = True
            self.flags["game_won"] = True
            self.show_banner("TESTAMENT RECLAIMED", "Prince Reza is free · The world can mend", 5.0)
            self.sfx.play("victory", 0.9)
            self._update_objective(True)
            self.save_game()

    # -------------------------------------------------------------- objectives
    def _current_objective(self):
        f = self.flags
        if not f.get("intro_done"):
            return "Speak with Elder Marigold in Ember Village"
        if not f.get("ward_open"):
            return "Hear Moses at the western bank of the river"
        if not f.get("jesus_dead") and not f.get("bach_dead"):
            return "Break a Seal — Church of Dawn (west) or Cathedral (north-east)"
        if not f.get("jesus_dead") or not f.get("bach_dead"):
            return "One Seal broken — break the other"
        if not f.get("omid_dead"):
            return "The castle seal is lifted — face Omid Dana"
        if not f.get("prince_freed"):
            return "Free Prince Reza inside the castle"
        return "The Testament is reclaimed · The world is yours"

    def _update_objective(self, announce):
        t = self._current_objective()
        if announce and self.last_objective and t != self.last_objective:
            self.toast("New objective: " + t, 4.0)
        self.last_objective = t

    # -------------------------------------------------------------------- save
    def has_save(self):
        return os.path.exists(_save_path())

    def save_game(self):
        p = self.player
        data = {
            "player": {"level": p.level, "souls": p.souls, "vit": p.vit,
                       "str": p.str_stat, "end": p.end_stat, "estus_max": p.estus_max,
                       "bonfire_zone": self.bonfire_zone},
            "flags": {k: bool(v) for k, v in self.flags.items()},
            "dropped": {"amount": int(self.dropped["amount"]), "pos": list(self.dropped["pos"])},
        }
        try:
            with open(_save_path(), "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        except Exception:
            pass

    def _load_into_player(self):
        try:
            with open(_save_path(), "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            return False
        self.flags = self._default_flags()
        for k, v in (data.get("flags") or {}).items():
            if k in self.flags:
                self.flags[k] = bool(v)
        pd = data.get("player") or {}
        p = self.player
        p.level = int(pd.get("level", 1))
        p.souls = int(pd.get("souls", 0))
        p.vit = int(pd.get("vit", 10))
        p.str_stat = int(pd.get("str", 10))
        p.end_stat = int(pd.get("end", 10))
        p.estus_max = int(pd.get("estus_max", 3))
        p.estus = p.estus_max
        p.recompute()
        p.hp = p.max_hp
        p.stamina = p.max_stamina
        self.bonfire_zone = str(pd.get("bonfire_zone", "village"))
        dr = data.get("dropped") or {}
        self.dropped = {"amount": int(dr.get("amount", 0)),
                        "pos": tuple(dr.get("pos", (0, 420)))}
        self.ghost_frac = 1.0
        return True

    # ------------------------------------------------------------------ render
    def render(self, surf, mouse_buf=(0, 0)):
        hud.RECTS.clear()
        self.mouse_buf = mouse_buf
        camx = self.camx + random.uniform(-self.shake, self.shake) if self.shake > 0.1 else self.camx
        camy = self.camy + random.uniform(-self.shake, self.shake) * 0.6 if self.shake > 0.1 else self.camy
        if self.mode == "title":
            # slow pan across the village behind the title
            tx = -260 + math.sin(self.title_t * 0.05) * 220
            camx = tx
            camy = 90
        surf.blit(self._sky, (0, 0))
        self._draw_moon(surf, camx)
        self._draw_strip(surf, self._mountains, camx * 0.3, VH - 250)
        self._draw_strip(surf, self._hills, camx * 0.55, VH - 190)
        self._draw_buildings(surf, camx, camy)
        self._draw_trees(surf, camx, camy)
        self._draw_tiles(surf, camx, camy)
        self._draw_river(surf, camx, camy)
        if not self.flags.get("ward_open"):
            self._draw_ward(surf, camx, camy)
        if not self.castle_open:
            self._draw_seal(surf, camx, camy)
        self._draw_fog_gates(surf, camx, camy)
        for bf in world.BONFIRES:
            self._draw_bonfire(surf, bf["x"], bf["y"], camx, camy)
        self._draw_orb(surf, camx, camy)
        for n in self.npcs:
            n.draw(surf, camx, camy, self.time)
        for e in self.enemies:
            if not (e.is_boss and e.dead and self.flags.get(e.boss_id + "_dead") and self.mode == "title"):
                e.draw(surf, camx, camy, self.time)
        if self.mode != "title":
            self.player.draw(surf, camx, camy, self.time)
        else:
            self.player.draw(surf, camx, camy, self.time)
        for e in self.enemies:
            self._draw_enemy_bar(surf, e, camx, camy)
        for pr in self.projectiles:
            pr.draw(surf, camx, camy, self.time)
        self._draw_smites(surf, camx, camy)
        for pt in self.particles:
            pt.draw(surf, camx, camy)
        self._draw_name_labels(surf, camx, camy)
        self._draw_hud(surf, mouse_buf)

    def _draw_moon(self, surf, camx):
        mx = int(790 - (camx * 0.04) % 60)
        my = 66
        pygame.draw.circle(surf, (46, 44, 68), (mx, my), 38)
        pygame.draw.circle(surf, (228, 222, 196), (mx, my), 30)
        pygame.draw.circle(surf, (205, 198, 172), (mx - 8, my - 5), 7)
        pygame.draw.circle(surf, (212, 204, 180), (mx + 10, my + 8), 5)

    def _draw_strip(self, surf, strip, offset, base_y):
        w = strip.get_width()
        x0 = int(-(offset % w))
        surf.blit(strip, (x0, base_y))
        surf.blit(strip, (x0 + w, base_y))

    def _draw_buildings(self, surf, camx, camy):
        for x1, x2, base_y, kind in world.BUILDINGS:
            sx1, sx2 = int(x1 - camx), int(x2 - camx)
            if sx2 < 0 or sx1 > VW:
                continue
            by = int(base_y - camy)
            midx = (sx1 + sx2) // 2
            if kind == "house":
                h = 78
                pygame.draw.rect(surf, (74, 58, 44), (sx1, by - h, sx2 - sx1, h))
                pygame.draw.polygon(surf, (96, 52, 40), [(sx1 - 8, by - h), (midx, by - h - 34), (sx2 + 8, by - h)])
                for wx in range(sx1 + 22, sx2 - 20, 72):
                    pygame.draw.rect(surf, (255, 190, 90), (wx, by - h + 24, 15, 20))
                    pygame.draw.rect(surf, (40, 30, 22), (wx + 7, by - h + 24, 2, 20))
                pygame.draw.rect(surf, (34, 26, 18), (midx - 11, by - 34, 22, 34))
            elif kind == "church":
                h = 150
                pygame.draw.rect(surf, (88, 84, 96), (sx1, by - h, sx2 - sx1, h))
                pygame.draw.polygon(surf, (52, 48, 62), [(sx1 - 10, by - h), (midx, by - h - 58), (sx2 + 10, by - h)])
                # tower left
                tx = sx1 + 26
                pygame.draw.rect(surf, (76, 72, 88), (tx, by - h - 92, 52, h + 92))
                pygame.draw.polygon(surf, (44, 40, 56), [(tx - 8, by - h - 92), (tx + 26, by - h - 150), (tx + 60, by - h - 92)])
                # stained glass glow
                pygame.draw.rect(surf, (255, 196, 84), (midx - 16, by - h + 34, 32, 56))
                pygame.draw.rect(surf, (255, 226, 150), (midx - 9, by - h + 42, 18, 40))
                pygame.draw.rect(surf, (60, 56, 68), (midx - 2, by - h + 34, 4, 56))
            elif kind == "cathedral":
                h = 190
                pygame.draw.rect(surf, (96, 92, 108), (sx1, by - h, sx2 - sx1, h))
                pygame.draw.polygon(surf, (56, 52, 70), [(sx1 - 12, by - h), (midx, by - h - 66), (sx2 + 12, by - h)])
                for tx in (sx1 + 16, sx2 - 68):
                    pygame.draw.rect(surf, (84, 78, 98), (tx, by - h - 110, 52, h + 110))
                    pygame.draw.polygon(surf, (48, 44, 64), [(tx - 8, by - h - 110), (tx + 26, by - h - 176), (tx + 60, by - h - 110)])
                pygame.draw.circle(surf, (170, 110, 230), (midx, by - h + 52), 26)
                pygame.draw.circle(surf, (214, 170, 250), (midx, by - h + 52), 17)
                pygame.draw.circle(surf, (240, 220, 255), (midx, by - h + 52), 8)
                for wx in range(sx1 + 30, sx2 - 30, 90):
                    pygame.draw.rect(surf, (255, 190, 100), (wx, by - 74, 20, 52))
            elif kind == "castle":
                h = 170
                pygame.draw.rect(surf, (66, 62, 80), (sx1, by - h, sx2 - sx1, h))
                for tx in (sx1 + 6, midx - 46, sx2 - 58):
                    th = h + 90 if tx != midx - 46 else h + 140
                    pygame.draw.rect(surf, (58, 54, 74), (tx, by - th, 52, th))
                    pygame.draw.polygon(surf, (120, 40, 52), [(tx - 8, by - th), (tx + 26, by - th - 52), (tx + 60, by - th)])
                # banners
                for bx in (sx1 + 90, sx2 - 120):
                    sway = int(math.sin(self.time * 2.0 + bx) * 4)
                    pygame.draw.rect(surf, (150, 38, 48), (bx, by - h + 24, 22, 58 + sway))
                # windows
                for wx in range(sx1 + 40, sx2 - 30, 110):
                    pygame.draw.rect(surf, (255, 180, 84), (wx, by - h + 40, 13, 22))

    def _draw_trees(self, surf, camx, camy):
        for x, gy, variant in self._trees:
            if gy is None:
                continue
            sx = int(x - camx)
            sy = int(gy - camy)
            if sx < -80 or sx > VW + 80:
                continue
            col = (30, 26, 34)
            pygame.draw.line(surf, col, (sx, sy), (sx + 4, sy - 78), 7)
            pygame.draw.line(surf, col, (sx + 3, sy - 58), (sx - 26, sy - 92), 5)
            pygame.draw.line(surf, col, (sx + 4, sy - 70), (sx + 34, sy - 104), 5)
            if variant >= 1:
                pygame.draw.line(surf, col, (sx - 18, sy - 84), (sx - 40, sy - 104), 4)
                pygame.draw.line(surf, col, (sx + 26, sy - 96), (sx + 44, sy - 122), 4)
            if variant >= 2:
                pygame.draw.line(surf, col, (sx + 4, sy - 78), (sx - 6, sy - 122), 4)
                pygame.draw.line(surf, col, (sx - 4, sy - 108), (sx - 24, sy - 128), 3)

    def _hash2(self, a, b):
        v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
        return v - math.floor(v)

    def _draw_tiles(self, surf, camx, camy):
        palette = {
            "grass": ((58, 50, 44), (86, 116, 62), (46, 40, 36)),
            "stone": ((72, 70, 84), (104, 100, 118), (52, 50, 64)),
            "wood": ((96, 70, 44), (122, 90, 56), (70, 50, 32)),
            "sand": ((150, 132, 96), (176, 158, 116), (122, 106, 76)),
        }
        for rect, kind in world.SOLIDS:
            sx = int(rect.x - camx)
            sy = int(rect.y - camy)
            if sx + rect.w < -40 or sx > VW + 40 or sy > VH + 200:
                continue
            base, top, dark = palette[kind]
            clip = pygame.Rect(sx, sy, rect.w, rect.h)
            # fill (clipped to screen by pygame naturally for big rects we cap height)
            draw_h = min(rect.h, VH - sy + 80)
            if draw_h <= 0:
                continue
            pygame.draw.rect(surf, base, (sx, sy, rect.w, draw_h))
            pygame.draw.rect(surf, top, (sx, sy, rect.w, 12))
            gx0 = int(math.floor((rect.x) / 32))
            gx1 = int(math.ceil((rect.x + rect.w) / 32))
            for gx in range(gx0, gx1):
                px = int(gx * 32 - camx)
                if px < -40 or px > VW + 40:
                    continue
                h1 = self._hash2(gx, rect.y // 32)
                if h1 < 0.5:
                    pygame.draw.rect(surf, dark, (px + int(h1 * 40) % 24, sy + 16 + int(h1 * 60) % 26, 7, 4))
                if kind == "grass" and h1 > 0.62:
                    tx = px + 6 + int(h1 * 20) % 18
                    pygame.draw.line(surf, (104, 140, 78), (tx, sy), (tx - 3, sy - 7), 2)
                    pygame.draw.line(surf, (104, 140, 78), (tx + 3, sy), (tx + 5, sy - 8), 2)
                if kind == "stone":
                    pygame.draw.line(surf, dark, (px, sy + 20), (px, min(sy + draw_h, sy + 54)), 1)
            if kind == "stone":
                for ly in range(sy + 22, sy + min(draw_h, 120), 22):
                    pygame.draw.line(surf, dark, (sx, ly), (sx + rect.w, ly), 1)
            # rock strata bands so deep ground is not one flat fill
            for byy in range(sy + 54, sy + min(draw_h, 420), 54):
                pygame.draw.rect(surf, dark, (sx, byy, rect.w, 3))
            for gx in range(gx0, gx1):
                px = int(gx * 32 - camx)
                if px < -40 or px > VW + 40:
                    continue
                h2 = self._hash2(gx * 3 + 7, rect.y // 32)
                if h2 < 0.45:
                    pygame.draw.rect(surf, dark, (px + int(h2 * 90) % 22, sy + 30 + int(h2 * 220) % 150, 6, 3))
            if kind == "wood":
                for lx in range(sx + 16, sx + rect.w, 32):
                    pygame.draw.line(surf, dark, (lx, sy), (lx, sy + draw_h), 2)

    def _draw_river(self, surf, camx, camy):
        x1, x2 = world.RIVER_ZONE
        sx = int(x1 - camx)
        sy = int(world.WATER_Y - camy)
        w = x2 - x1
        col = pygame.Surface((w, 60), pygame.SRCALPHA)
        col.fill((36, 80, 118, 170))
        surf.blit(col, (sx, sy))
        for i in range(0, w, 46):
            off = int(math.sin(self.time * 2.0 + i * 0.35) * 3)
            pygame.draw.line(surf, (140, 200, 235), (sx + i + off, sy + 10), (sx + i + 26 + off, sy + 10), 2)
            pygame.draw.line(surf, (110, 170, 210), (sx + i + 14 - off, sy + 26), (sx + i + 38 - off, sy + 26), 2)

    def _draw_ward(self, surf, camx, camy):
        r = world.WARD_RECT
        sx = int(r.x - camx)
        sy = int(r.y - camy)
        s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        s.fill((90, 180, 235, 110))
        surf.blit(s, (sx, sy))
        for i in range(6):
            yy = sy + int((self.time * 40 + i * 34) % r.h)
            pygame.draw.rect(surf, (190, 235, 255), (sx + 4 + (i * 7) % (r.w - 10), yy, 5, 3))

    def _draw_seal(self, surf, camx, camy):
        r = world.CASTLE_SEAL_RECT
        sx = int(r.x - camx)
        sy = int(r.y - camy)
        pygame.draw.rect(surf, (16, 12, 18), (sx, sy, r.w, r.h))
        for bx in range(sx + 4, sx + r.w - 2, 9):
            pygame.draw.rect(surf, (120, 116, 110), (bx, sy, 3, r.h))
        pygame.draw.rect(surf, (200, 60, 60), (sx + r.w // 2 - 5, sy + 70, 10, 12))
        pulse = int(120 + math.sin(self.time * 3) * 60)
        pygame.draw.rect(surf, (pulse, 30, 30), (sx + r.w // 2 - 2, sy + 74, 4, 4))

    def _draw_fog_gates(self, surf, camx, camy):
        for g in world.FOG_GATES:
            r = g["rect"]
            sx = int(r.x - camx)
            by = int(r.bottom - camy)
            if sx < -120 or sx > VW + 120:
                continue
            dead = self._fog_dead(g)
            # pillars + lintel
            pygame.draw.rect(surf, (96, 92, 108), (sx - 12, by - r.h - 14, 14, r.h + 14))
            pygame.draw.rect(surf, (96, 92, 108), (sx + r.w - 2, by - r.h - 14, 14, r.h + 14))
            pygame.draw.rect(surf, (110, 104, 124), (sx - 16, by - r.h - 24, r.w + 32, 12))
            pygame.draw.rect(surf, (70, 66, 82), (sx - 16, by - 10, r.w + 32, 10))
            if not dead:
                a = int(120 + math.sin(self.time * 2.4 + r.x) * 45)
                s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
                s.fill((225, 225, 235, a))
                surf.blit(s, (sx, by - r.h))
                for i in range(4):
                    wy = by - r.h + int((self.time * 22 + i * 37) % r.h)
                    pygame.draw.ellipse(surf, (245, 245, 250), (sx + 4, wy, r.w - 8, 8))

    def _draw_bonfire(self, surf, x, y, camx, camy):
        sx = int(x - camx)
        sy = int(y - camy)
        if sx < -100 or sx > VW + 100:
            return
        # glow
        glow = pygame.Surface((150, 110), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 140, 40, 42), (75, 55), 54)
        pygame.draw.circle(glow, (255, 170, 60, 60), (75, 55), 34)
        surf.blit(glow, (sx - 75, sy - 78))
        # stones
        for i in range(8):
            a = i / 8 * math.tau
            pygame.draw.circle(surf, (110, 104, 100), (sx + int(math.cos(a) * 22), sy - 4 + int(math.sin(a) * 5)), 6)
        # logs
        pygame.draw.line(surf, (92, 62, 38), (sx - 16, sy - 2), (sx + 14, sy - 12), 6)
        pygame.draw.line(surf, (76, 50, 30), (sx + 16, sy - 2), (sx - 14, sy - 12), 6)
        # coiled sword
        pygame.draw.line(surf, (190, 196, 210), (sx + 3, sy - 26), (sx + 7, sy - 6), 3)
        pygame.draw.line(surf, (214, 174, 84), (sx - 2, sy - 27), (sx + 8, sy - 27), 3)
        # flame (jagged flicker)
        fl = math.sin(self.time * 11 + x) * 4
        pts = [(sx - 12, sy - 6), (sx - 6, sy - 30 + fl), (sx, sy - 18), (sx + 4, sy - 44 + fl), (sx + 8, sy - 24), (sx + 13, sy - 8)]
        pygame.draw.polygon(surf, (242, 116, 30), pts)
        pts2 = [(sx - 7, sy - 8), (sx - 2, sy - 24 + fl), (sx + 3, sy - 34 + fl), (sx + 8, sy - 10)]
        pygame.draw.polygon(surf, (252, 192, 64), pts2)
        pygame.draw.circle(surf, (255, 240, 180), (sx + 2, sy - 14), 4)

    def _draw_orb(self, surf, camx, camy):
        if self.dropped["amount"] <= 0:
            return
        ox, oy = self.dropped["pos"]
        sx = int(ox - camx)
        sy = int(oy - camy - 26 + math.sin(self.time * 3) * 4)
        if sx < -60 or sx > VW + 60:
            return
        glow = pygame.Surface((90, 90), pygame.SRCALPHA)
        pygame.draw.circle(glow, (90, 200, 240, 70), (45, 45), 30)
        pygame.draw.circle(glow, (150, 230, 255, 90), (45, 45), 18)
        surf.blit(glow, (sx - 45, sy - 45))
        pygame.draw.circle(surf, (180, 240, 255), (sx, sy), 9)
        pygame.draw.circle(surf, (255, 255, 255), (sx, sy), 4)

    def _draw_smites(self, surf, camx, camy):
        for s in self.smites:
            x = int(s["x"] - camx)
            gy = int(s["y"] - camy)
            if s["phase"] == "tele":
                a = int(120 + math.sin(self.time * 30) * 80)
                col = pygame.Surface((26, 300), pygame.SRCALPHA)
                col.fill((255, 240, 170, max(0, min(200, a))))
                surf.blit(col, (x - 13, gy - 300))
                pygame.draw.ellipse(surf, (255, 220, 120), (x - 20, gy - 6, 40, 10))
            else:
                # jagged bolt
                pts = [(x, gy - 300)]
                yy = gy - 300
                xx = x
                while yy < gy - 20:
                    yy += 28
                    xx += random.randint(-14, 14)
                    pts.append((xx, yy))
                pts.append((x, gy))
                pygame.draw.polygon(surf, (255, 246, 190), [(p[0] - 5, p[1]) for p in pts] + [(p[0] + 5, p[1]) for p in reversed(pts)])

    def _draw_enemy_bar(self, surf, e, camx, camy):
        if e.dead or e.dormant or e.is_boss:
            return
        if e.hp >= e.max_hp:
            return
        w = 40
        x = int(e.pos.x - camx - w / 2)
        y = int(e.pos.y - camy - e.h - 12)
        pygame.draw.rect(surf, (10, 10, 12), (x - 1, y - 1, w + 2, 7))
        pygame.draw.rect(surf, (170, 40, 44), (x, y, int(w * e.hp_frac()), 5))

    def _draw_name_labels(self, surf, camx, camy):
        names = {"marigold": "Elder Marigold", "ali": "Ali Daei", "moses": "Moses",
                 "dio": "Dio", "navabi": "Navabi", "prince": "Prince Reza"}
        for n in self.npcs:
            if not n.visible:
                continue
            if abs(n.pos.x - self.player.pos.x) > 130:
                continue
            sx = int(n.pos.x - camx)
            sy = int(n.pos.y - camy - 78)
            hud.text(surf, names.get(n.npc_id, n.npc_id), sx, sy, 15, hud.GOLD_LIGHT, align="center")

    def _draw_hud(self, surf, mouse):
        if self.mode == "title":
            hud.draw_title(surf, self.has_save(), mouse)
            if self.help_open:
                hud.draw_help(surf, mouse)
            return
        p = self.player
        hud.draw_bars(surf, p.hp / max(1.0, p.max_hp), p.stamina / max(1.0, p.max_stamina),
                      self.ghost_frac, p.estus, p.estus_max)
        hud.draw_souls(surf, p.souls)
        hud.draw_objective(surf, self.last_objective)
        if self.current_boss is not None and not self.current_boss.dead:
            hud.draw_boss_bar(surf, self.current_boss.display_name, self.current_boss.hp_frac())
        if self.mode == "playing":
            hud.draw_prompt(surf, self.prompt)
        if self.toast_t > 0:
            alpha = min(1.0, self.toast_t / 0.6)
            hud.draw_toast(surf, self.toast_text, alpha)
        # damage vignette / low hp
        va = self.vignette
        if p.hp / max(1.0, p.max_hp) < 0.25 and not p.dead:
            va = max(va, 0.12 + 0.06 * math.sin(self.time * 4))
        if va > 0.01:
            s = pygame.Surface((VW, VH), pygame.SRCALPHA)
            s.fill((150, 16, 10, int(255 * min(0.55, va))))
            # punch a hole-ish center by drawing transparent soft disc (approx: skip)
            surf.blit(s, (0, 0))
        if self.banner:
            b = self.banner
            t = b["t"]
            alpha = min(1.0, t / 0.35) * min(1.0, max(0.0, (b["dur"] - t) / 0.8))
            hud.draw_banner(surf, b["text"], b["sub"], alpha)
        if self.mode == "dead":
            hud.draw_you_died(surf, self.death_alpha)
        if self.mode == "dialogue" and self.dlg:
            idx = min(self.dlg["idx"], len(self.dlg["pages"]) - 1)
            hud.draw_dialogue(surf, self.dlg["speaker"], self.dlg["pages"][idx],
                              self._dlg_choices_now(), mouse)
        if self.mode == "bonfire" and self.current_bonfire:
            hud.draw_bonfire(surf, self._bonfire_info(self.current_bonfire), mouse)
        if self.mode == "pause":
            hud.draw_pause(surf, mouse)
        if self.help_open:
            hud.draw_help(surf, mouse)


# ---------------------------------------------------------------------- loop
def read_input(edge_keys, edge_mouse, mouse_pos):
    held = pygame.key.get_pressed()
    mheld = pygame.mouse.get_pressed(3)
    inp = {
        "left": bool(held[pygame.K_a] or held[pygame.K_LEFT]),
        "right": bool(held[pygame.K_d] or held[pygame.K_RIGHT]),
        "sprint": bool(held[pygame.K_LSHIFT] or held[pygame.K_RSHIFT]),
        "block": bool(held[pygame.K_l]) or (len(mheld) > 2 and mheld[2]),
        "jump": pygame.K_SPACE in edge_keys,
        "roll": (pygame.K_LSHIFT in edge_keys) or (pygame.K_RSHIFT in edge_keys),
        "attack_light": (pygame.K_j in edge_keys) or (1 in edge_mouse),
        "attack_heavy": (pygame.K_k in edge_keys) or (3 in edge_mouse),
        "estus": pygame.K_r in edge_keys,
        "interact": pygame.K_e in edge_keys,
        "lock": (pygame.K_TAB in edge_keys) or (pygame.K_q in edge_keys),
        "pause": pygame.K_ESCAPE in edge_keys,
        "help": pygame.K_h in edge_keys,
        "mute": pygame.K_m in edge_keys,
        "num1": pygame.K_1 in edge_keys,
        "num2": pygame.K_2 in edge_keys,
    }
    return inp


def main():
    pygame.init()
    info = pygame.display.Info()
    disp_w, disp_h = info.current_w or 1280, info.current_h or 720
    scale = max(1, min(disp_w // VW, disp_h // VH))
    scale = min(scale, 2)
    screen = pygame.display.set_mode((VW * scale, VH * scale))
    pygame.display.set_caption("The Last Testament 2D")
    game = Game()
    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(0.033, clock.tick(60) / 1000.0)
        edge_keys = set()
        edge_mouse = set()
        clicked = False
        mpos_screen = pygame.mouse.get_pos()
        mouse_buf = (mpos_screen[0] // scale, mpos_screen[1] // scale)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                edge_keys.add(ev.key)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                edge_mouse.add(ev.button)
                if ev.button == 1:
                    clicked = True
        if not running:
            break
        inp = read_input(edge_keys, edge_mouse, mouse_buf)
        # contextual pre-handling
        if game.mode == "playing" and inp.get("interact"):
            game.try_interact()
        if game.mode == "dialogue":
            if inp.get("interact"):
                game.advance_dialogue()
            if inp.get("num1"):
                game._dialogue_choice(0)
            if inp.get("num2"):
                game._dialogue_choice(1)
        if clicked:
            _handle_click(game, mouse_buf)
        game.step(dt, inp)
        buf = pygame.Surface((VW, VH))
        game.render(buf, mouse_buf)
        if scale == 1:
            screen.blit(buf, (0, 0))
        else:
            screen.blit(pygame.transform.scale(buf, (VW * scale, VH * scale)), (0, 0))
        pygame.display.flip()
    pygame.quit()


def _handle_click(game, mouse_buf):
    # refresh rects from last render
    x, y = mouse_buf
    # help overlay captures first
    if game.help_open:
        r = hud.RECTS.get("help_close")
        if r and r[0].collidepoint(x, y):
            game.ui_action("help_close")
        return
    for rid, (rect, enabled) in list(hud.RECTS.items()):
        if rect.collidepoint(x, y) and enabled:
            if game.mode == "dialogue" and rid.startswith("choice_"):
                game.ui_action(rid)
                return
            if game.mode in ("title", "bonfire", "pause"):
                game.ui_action(rid)
                return
    if game.mode == "dialogue" and not game._dlg_choices_now():
        game.advance_dialogue()


if __name__ == "__main__":
    main()
