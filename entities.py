"""Combat entities: physics AABB movement, Souls-like player, enemy/boss AI."""
import math
import random

import pygame

import sprites as spr

GRAV = 2300.0
ACCEL_GROUND = 3000.0
JUMP_VEL = 805.0


def _sign(v):
    return 1 if v >= 0 else -1


class Fighter:
    def __init__(self, kind, x, y, face=1, w=26, h=58):
        self.kind = kind
        self.spawn = pygame.Vector2(x, y)
        self.pos = pygame.Vector2(x, y)  # feet center
        self.vel = pygame.Vector2(0, 0)
        self.face = face
        self.w = w
        self.h = h
        self.on_ground = False
        self.state = "idle"
        self.state_t = 0.0
        self.anim_t = 0.0
        self.flash_t = 0.0
        self.dead = False
        self.locked = False
        self.frames = spr.sprites()[kind]
        self.cape = kind in ("player", "ashen", "omid", "navabi")
        self.anchor_off = 4  # content is left-of-center in our maps

    def body(self):
        return pygame.Rect(int(self.pos.x - self.w / 2), int(self.pos.y - self.h), self.w, self.h)

    def move_and_collide(self, dt, solids):
        self.pos.x += self.vel.x * dt
        r = self.body()
        for s in solids:
            if r.colliderect(s):
                if self.vel.x > 0:
                    self.pos.x = s.left - self.w / 2
                elif self.vel.x < 0:
                    self.pos.x = s.right + self.w / 2
                self.vel.x = 0
                r = self.body()
        self.pos.y += self.vel.y * dt
        self.on_ground = False
        r = self.body()
        for s in solids:
            if r.colliderect(s):
                if self.vel.y > 0:
                    self.pos.y = s.top
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.pos.y = s.bottom + self.h
                self.vel.y = 0
                r = self.body()

    def apply_gravity(self, dt):
        self.vel.y = min(1400.0, self.vel.y + GRAV * dt)

    def pick_frame(self):
        if self.state == "roll" and "roll" in self.frames:
            return self.frames["roll"]
        if self.state in ("attack", "windup", "strike", "cast") and "attack" in self.frames:
            return self.frames["attack"]
        if self.state == "drink" and "drink" in self.frames:
            return self.frames["drink"]
        moving = abs(self.vel.x) > 12 and self.on_ground
        if moving:
            seq = ["run1", "idle", "run2", "idle"]
            idx = int(self.anim_t * 7) % 4
            f = seq[idx]
            if f in self.frames:
                return self.frames[f]
        return self.frames.get("idle") or next(iter(self.frames.values()))

    def weapon_angle(self):
        return -35.0

    def draw(self, surf, camx, camy, time):
        frame = self.pick_frame()
        if self.flash_t > 0:
            frame = spr.flash_of(frame)
        if self.face < 0:
            frame = spr.flip(frame)
        ang = 0.0
        if self.state == "dead":
            ang = -85.0 * self.face
        elif self.state == "staggered":
            ang = -52.0 * self.face
        img = frame
        if ang != 0.0:
            img = pygame.transform.rotate(frame, ang)
        sx = int(self.pos.x - camx - img.get_width() // 2 + (self.anchor_off if self.face > 0 else -self.anchor_off))
        sy = int(self.pos.y - camy - img.get_height())
        # origins: our maps have px outline padding; keep feet planted by
        # anchoring the *unrotated* sprite, then adjust for rotation crop.
        if ang == 0.0:
            base_sx = sx
            base_sy = sy
        else:
            base_sx = int(self.pos.x - camx - frame.get_width() // 2 + (self.anchor_off if self.face > 0 else -self.anchor_off))
            # rotate around feet-ish: shift so bottom-center of original maps near feet
            base_sy = int(self.pos.y - camy - frame.get_height() + 8)
            sx = base_sx - (img.get_width() - frame.get_width()) // 2
            sy = base_sy - (img.get_height() - frame.get_height()) // 2 + 4
        # cape behind body
        if self.cape and self.state != "dead":
            sway = math.sin(time * 3.0 + self.pos.x * 0.01) * 3.0
            cx = int(self.pos.x - camx)
            top = int(self.pos.y - camy - self.h + 14)
            bot = int(self.pos.y - camy - 6)
            pts = [(cx - self.face * 6, top), (cx - self.face * 22 + sway * self.face, bot + 6),
                   (cx - self.face * 12 + sway, bot), (cx - self.face * 7, top)]
            pygame.draw.polygon(surf, (64, 26, 36), pts)
        surf.blit(img, (sx, sy))
        self._draw_weapon(surf, camx, camy, time)
        if self.kind == "jesus" and not self.dead:
            halo = spr.sprites()["halo"]
            hx = int(self.pos.x - camx - halo.get_width() // 2)
            hy = int(self.pos.y - camy - self.h - 16 + math.sin(time * 2.2) * 2)
            surf.blit(halo, (hx, hy))
        if self.locked and not self.dead:
            cx = int(self.pos.x - camx)
            cy = int(self.pos.y - camy - self.h - 26 + math.sin(time * 5.0) * 2)
            pygame.draw.polygon(surf, (250, 205, 90), [(cx, cy - 7), (cx + 6, cy), (cx, cy + 7), (cx - 6, cy)])
            pygame.draw.polygon(surf, (30, 24, 10), [(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)])

    def _draw_weapon(self, surf, camx, camy, time):
        pass


def _hand_point(f):
    return (f.pos.x + f.face * 15, f.pos.y - f.h + 26)


def draw_weapon(surf, f, weapon_surf, angle_deg, camx, camy, grip=(0, None)):
    """angle_deg: rotation of weapon (sprite points right at 0). Screen-space:
    pygame rotate() is CCW in mathematical sense with y up; on screen we pass
    -angle so positive angles swing clockwise (downward chop)."""
    hx, hy = _hand_point(f)
    img = pygame.transform.rotate(weapon_surf, angle_deg)
    # grip is at left-center of the weapon sprite
    gx, gy = 0, weapon_surf.get_height() // 2
    # rotate grip offset by the same transform (approx via angle)
    a = math.radians(angle_deg)
    # pygame rotates CCW around center; screen coords y down => offset math:
    rx = gx - weapon_surf.get_width() // 2
    ry = gy - weapon_surf.get_height() // 2
    cos_a, sin_a = math.cos(a), math.sin(a)
    ox = rx * cos_a - ry * sin_a
    oy = -(rx * sin_a + ry * cos_a)  # flip y because screen y is down
    dx = int(hx - camx - img.get_width() // 2 - ox)
    dy = int(hy - camy - img.get_height() // 2 - oy)
    surf.blit(img, (dx, dy))


# --------------------------------------------------------------------- player
class Player(Fighter):
    def __init__(self, x, y):
        super().__init__("player", x, y, face=1, w=26, h=58)
        self.level = 1
        self.souls = 0
        self.vit = 10
        self.str_stat = 10
        self.end_stat = 10
        self.estus_max = 3
        self.estus = 3
        self.lock_target = None
        self._prev_air = False
        self._coyote = 0.0
        self._jump_buf = 0.0
        self._stamina_delay = 0.0
        self._exhausted = False
        self._attack_kind = "light"
        self._attack_t = 0.0
        self._attack_dur = 0.38
        self._attack_hit_done = True
        self._combo = 0
        self._roll_t = 0.0
        self._roll_dir = 1
        self._drink_t = 0.0
        self.god = False  # smoke tests
        self.hp = 840.0
        self.stamina = 110.0
        self.recompute()
        self.hp = self.max_hp
        self.stamina = self.max_stamina

    def recompute(self):
        self.max_hp = 420.0 + self.vit * 42.0
        self.max_stamina = 80.0 + self.end_stat * 3.0
        self.hp = min(self.hp, self.max_hp)
        self.stamina = min(self.stamina, self.max_stamina)

    def light_damage(self):
        return 30.0 + self.str_stat * 3.2

    def heavy_damage(self):
        return self.light_damage() * 1.7

    def apply_level_up(self, stat):
        if stat == "vit":
            self.vit += 1
        elif stat == "str":
            self.str_stat += 1
        elif stat == "end":
            self.end_stat += 1
        old = self.max_hp
        self.recompute()
        self.hp += self.max_hp - old

    def _spend(self, amount):
        if self.stamina < amount:
            return False
        self.stamina -= amount
        self._stamina_delay = 0.45
        if self.stamina <= 0:
            self.stamina = 0
            self._exhausted = True
        return True

    def is_invincible(self):
        return self.state == "roll" and self._roll_t > 0.08

    def revive(self, pos):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0)
        self.dead = False
        self.state = "idle"
        self.recompute()
        self.hp = self.max_hp
        self.stamina = self.max_stamina
        self.estus = self.estus_max
        self._exhausted = False
        self.lock_target = None

    def take_damage(self, amount, from_x):
        if self.dead or self.god:
            return {"dealt": 0.0}
        if self.is_invincible():
            return {"dodged": True}
        facing_threat = _sign(from_x - self.pos.x) == self.face or abs(from_x - self.pos.x) < 4
        if self.state == "move" and self.blocking and facing_threat:
            cost = amount * 1.35
            if self.stamina >= cost:
                self._spend(cost)
                chip = amount * 0.12
                self.hp -= chip
                if self.hp <= 0:
                    self.hp = 0
                    self.dead = True
                    self.state = "dead"
                return {"blocked": True, "dealt": chip}
            self.stamina = 0
            self._exhausted = True
            self.state = "guardbroken"
            self.state_t = 1.0
            self.hp -= amount * 0.7
            if self.hp <= 0:
                self.hp = 0
                self.dead = True
                self.state = "dead"
            return {"guard_break": True, "dealt": amount * 0.7}
        self.hp -= amount
        hyper = self.state == "attack" and self._attack_kind == "heavy" and self._attack_t < self._attack_dur * 0.45
        if not hyper and self.state not in ("roll", "dead"):
            self.state = "hurt"
            self.state_t = 0.45
            self.vel.x = -_sign(from_x - self.pos.x) * 190
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
            self.state = "dead"
            self.state_t = 0
        return {"dealt": amount}

    # -- actions ------------------------------------------------------
    def _start_roll(self, dirx):
        if not self._spend(20.0):
            return False
        self.state = "roll"
        self._roll_t = 0.42
        self._roll_dir = dirx if dirx != 0 else self.face
        self.face = self._roll_dir
        return True

    def _start_attack(self, kind):
        cost = 14.0 if kind == "light" else 26.0
        if self._exhausted or not self._spend(cost):
            return False
        self.state = "attack"
        self._attack_kind = kind
        self._attack_hit_done = False
        if kind == "light":
            self._attack_dur = 0.38
            self._combo = (self._combo + 1) % 3
        else:
            self._attack_dur = 0.62
            self._combo = 0
        self._attack_t = self._attack_dur
        return True

    def update(self, dt, inp, solids, game):
        self.flash_t = max(0.0, self.flash_t - dt)
        self._stamina_delay -= dt
        if self._stamina_delay <= 0 and not self.dead:
            rate = 16.0 if self._exhausted else 34.0
            if self._exhausted and self.stamina >= self.max_stamina * 0.3:
                self._exhausted = False
                rate = 34.0
            self.stamina = min(self.max_stamina, self.stamina + rate * dt)
        if self.on_ground:
            self._coyote = 0.09
        else:
            self._coyote -= dt
        if inp.get("jump"):
            self._jump_buf = 0.11
        else:
            self._jump_buf -= dt
        self.blocking = bool(inp.get("block")) and self.state == "move"

        dirx = (1 if inp.get("right") else 0) - (1 if inp.get("left") else 0)
        locked_alive = self.lock_target is not None and not self.lock_target.dead and not getattr(self.lock_target, "dormant", False)

        st = self.state
        if st == "dead":
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            return
        if st == "roll":
            self._roll_t -= dt
            frac = 1.0 - max(0.0, self._roll_t) / 0.42
            speed = 500.0 * (0.55 + 0.45 * math.sin(math.pi * min(1.0, frac)))
            self.vel.x = self._roll_dir * speed
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            if self._roll_t <= 0:
                self.state = "move"
            self._animate(dt)
            return
        if st == "attack":
            self._attack_t -= dt
            elapsed = self._attack_dur - self._attack_t
            hit_at = 0.14 if self._attack_kind == "light" else 0.30
            if not self._attack_hit_done and elapsed >= hit_at:
                self._attack_hit_done = True
                game.player_attack_hit(self)
            if elapsed < 0.16:
                self.vel.x = self.face * (150.0 if self._attack_kind == "light" else 210.0)
            else:
                self.vel.x *= max(0.0, 1.0 - dt * 10)
            # roll-cancel in the back half of the swing
            if inp.get("roll") and elapsed > self._attack_dur * 0.5:
                if self._start_roll(dirx):
                    game.sfx.play("roll", 0.5)
                    self.apply_gravity(dt)
                    self.move_and_collide(dt, solids)
                    return
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            if self._attack_t <= 0:
                self.state = "move"
            self._animate(dt)
            return
        if st == "drink":
            self._drink_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 8)
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            if self._drink_t <= 0:
                self.state = "move"
                self.hp = min(self.max_hp, self.hp + self.max_hp * 0.45)
                game.sfx.play("heal", 0.6)
                game.spawn_particles(self.pos.x, self.pos.y - 30, (120, 255, 160), 14, 60)
            self._animate(dt)
            return
        if st in ("hurt", "guardbroken"):
            self.state_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 6)
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            if self.state_t <= 0:
                self.state = "move"
            self._animate(dt)
            return

        # --- free movement state
        self.state = "move"
        sprinting = bool(inp.get("sprint")) and dirx != 0 and not self.blocking
        if sprinting:
            if self._exhausted or self.stamina <= 1.0:
                sprinting = False
            else:
                self._spend(16.0 * dt)
        max_speed = 322.0 if sprinting else (118.0 if self.blocking else 218.0)
        accel = ACCEL_GROUND if self.on_ground else 1500.0
        if dirx != 0:
            self.vel.x += _sign(dirx * max_speed - self.vel.x) * min(accel * dt, abs(dirx * max_speed - self.vel.x))
        else:
            dec = (2400.0 if self.on_ground else 300.0) * dt
            self.vel.x = 0.0 if abs(self.vel.x) <= dec else self.vel.x - _sign(self.vel.x) * dec
        # facing
        if locked_alive and self.lock_target is not None:
            self.face = _sign(self.lock_target.pos.x - self.pos.x) or self.face
        elif dirx != 0:
            self.face = dirx
        # actions
        if inp.get("jump") and (self.on_ground or self._coyote > 0) and self._jump_buf > 0:
            self.vel.y = -JUMP_VEL
            self._jump_buf = 0
            self._coyote = 0
            game.sfx.play("jump", 0.35)
        if inp.get("roll") and not self.blocking:
            if self._start_roll(dirx):
                game.sfx.play("roll", 0.55)
                self.apply_gravity(dt)
                self.move_and_collide(dt, solids)
                self._animate(dt)
                return
        if inp.get("attack_light") and not self.blocking:
            if self._start_attack("light"):
                game.sfx.play("swing", 0.6)
                self.apply_gravity(dt)
                self.move_and_collide(dt, solids)
                self._animate(dt)
                return
        if inp.get("attack_heavy") and not self.blocking:
            if self._start_attack("heavy"):
                game.sfx.play("swing", 0.8)
                self.apply_gravity(dt)
                self.move_and_collide(dt, solids)
                self._animate(dt)
                return
        if inp.get("estus") and self.estus > 0 and self.hp < self.max_hp:
            self.state = "drink"
            self._drink_t = 1.1
            self.estus -= 1
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            self._animate(dt)
            return
        self.apply_gravity(dt)
        self.move_and_collide(dt, solids)
        self._animate(dt)

    def _animate(self, dt):
        if abs(self.vel.x) > 12 and self.on_ground:
            self.anim_t += dt * (abs(self.vel.x) / 200.0)
        else:
            self.anim_t += dt * 0.25

    def weapon_angle(self):
        if self.state == "attack":
            elapsed = self._attack_dur - self._attack_t
            dur = self._attack_dur
            frac = elapsed / dur
            if self._attack_kind == "light":
                if self._combo == 0:
                    return -160 + 240 * _ease_out(frac)  # chop
                if self._combo == 1:
                    return -110 + 200 * _ease_out(frac)  # sweep
                return -95  # thrust (held forward)
            if frac < 0.45:
                return -160  # heavy wind-up held
            return -160 + 250 * _ease_out((frac - 0.45) / 0.55)
        if self.state == "roll":
            return 120.0
        if self.state == "drink":
            return -140.0
        return -35.0 + math.sin(self.anim_t * 6.0) * 6.0

    def _draw_weapon(self, surf, camx, camy, time):
        if self.state == "dead":
            return
        w = spr.sprites()["weapons"]["sword"]
        draw_weapon(surf, self, w, -self.weapon_angle(), camx, camy)


def _ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


# -------------------------------------------------------------------- enemies
ENEMY_CFG = {
    "hollow": dict(hp=120, dmg=16, speed=110, poise=26, souls=35, weapon="axe",
                   aggro=300, pref=58, windup=0.55, recover=0.95, cd=1.5, w=26, h=58),
    "soldier": dict(hp=175, dmg=20, speed=124, poise=44, souls=60, weapon="sword",
                    aggro=340, pref=62, windup=0.60, recover=0.90, cd=1.3, w=26, h=58),
    "ashen": dict(hp=330, dmg=28, speed=134, poise=74, souls=120, weapon="sword",
                  aggro=360, pref=66, windup=0.75, recover=1.0, cd=1.4, w=28, h=60),
    "namjoo": dict(hp=320, dmg=20, speed=178, poise=32, souls=200, weapon="axe",
                  aggro=1400, pref=54, windup=0.45, recover=0.70, cd=0.9, w=26, h=56),
}

BOSS_CFG = {
    "jesus": dict(hp=950, dmg=24, speed=128, poise=95, souls=1200, weapon="staff",
                 pref=92, w=32, h=80, name="Jesus the Nazarene",
                 phases=[0.6],
                 attacks=[
                     {"name": "staff_swing", "kind": "melee", "windup": 0.85, "recover": 1.0, "range": 100, "dmg": 1.0, "min_phase": 0, "weight": 2},
                     {"name": "miracle_smite", "kind": "smite", "windup": 1.3, "recover": 1.1, "range": 9999, "dmg": 1.45, "min_phase": 0, "weight": 1},
                     {"name": "sermon_combo", "kind": "melee", "windup": 0.55, "recover": 0.7, "range": 105, "dmg": 0.8, "min_phase": 1, "weight": 2, "lunge": 240},
                 ],
                 ability={"type": "heal", "cooldown": 20.0, "below": 0.75, "amount": 0.25}),
    "bach": dict(hp=1400, dmg=30, speed=154, poise=115, souls=2500, weapon="sword",
                pref=88, w=32, h=66, name="Johann Sebastian Bach",
                phases=[0.5],
                attacks=[
                    {"name": "quill_slash", "kind": "melee", "windup": 0.5, "recover": 0.75, "range": 96, "dmg": 1.0, "min_phase": 0, "weight": 2, "lunge": 200},
                    {"name": "organ_burst", "kind": "projectile", "windup": 1.0, "recover": 1.1, "range": 9999, "dmg": 0.9, "min_phase": 0, "weight": 1},
                    {"name": "fugue_decimation", "kind": "melee", "windup": 0.7, "recover": 1.0, "range": 112, "dmg": 1.5, "min_phase": 1, "weight": 2, "lunge": 320},
                ],),
    "omid": dict(hp=2400, dmg=38, speed=146, poise=150, souls=6000, weapon="greatsword",
                pref=104, w=42, h=112, name="Omid Dana",
                phases=[0.66, 0.33],
                attacks=[
                    {"name": "tyrant_cleave", "kind": "melee", "windup": 0.9, "recover": 1.0, "range": 118, "dmg": 1.1, "min_phase": 0, "weight": 2, "lunge": 220},
                    {"name": "testament_dash", "kind": "dash", "windup": 0.85, "recover": 1.2, "range": 9999, "dmg": 1.0, "min_phase": 1, "weight": 2},
                    {"name": "royal_sweep", "kind": "melee", "windup": 1.0, "recover": 1.3, "range": 128, "dmg": 1.5, "min_phase": 2, "weight": 2, "lunge": 180},
                ],),
}


class Enemy(Fighter):
    def __init__(self, kind, x, y, face=1, boss=False):
        cfg = BOSS_CFG[kind] if boss else ENEMY_CFG[kind]
        self.cfg = cfg
        self.is_boss = boss
        self.boss_id = kind if boss else ""
        self.display_name = cfg.get("name", kind.title())
        self.max_hp = float(cfg["hp"])
        self.hp = float(cfg["hp"])
        self.base_damage = float(cfg["dmg"])
        self.speed = float(cfg["speed"])
        self.max_poise = float(cfg["poise"])
        self.poise = self.max_poise
        self.souls_reward = int(cfg["souls"])
        self.weapon = cfg["weapon"]
        self.pref = float(cfg["pref"])
        self.aggro = float(cfg.get("aggro", 99999))
        self.dormant = boss
        self.phase_index = 0
        self.phase_fracs = cfg.get("phases", [])
        self.attacks = cfg.get("attacks", [])
        self.ability = cfg.get("ability", {})
        self.ability_cd = float(self.ability.get("cooldown", 18.0)) * 0.4 if self.ability else 0.0
        self._cd = 0.0
        self._poise_delay = 0.0
        self._atk = None
        self._dash_hit_done = False
        self.summoned = kind == "namjoo"
        super().__init__(kind, x, y, face=face, w=int(cfg.get("w", 26)), h=int(cfg.get("h", 58)))
        if self.dormant:
            self.state = "dormant"

    def hp_frac(self):
        return max(0.0, min(1.0, self.hp / self.max_hp)) if self.max_hp > 0 else 0.0

    def activate(self):
        if not self.dormant:
            return
        self.dormant = False
        self.state = "chase"
        self._cd = 0.8

    def apply_enrage(self, mult):
        self.speed *= mult
        self.base_damage *= 1.15

    def reset_for_respawn(self):
        self.pos = pygame.Vector2(self.spawn)
        self.vel = pygame.Vector2(0, 0)
        self.hp = self.max_hp
        self.poise = self.max_poise
        self.phase_index = 0
        self.dead = False
        self.locked = False
        self.flash_t = 0.0
        self._cd = 0.0
        self._atk = None
        self.speed = float(self.cfg["speed"])
        self.base_damage = float(self.cfg["dmg"])
        self.ability_cd = float(self.ability.get("cooldown", 18.0)) * 0.4 if self.ability else 0.0
        self.state = "dormant" if self.is_boss else "idle"

    def take_damage(self, dmg, poise_dmg, heavy, from_x, game):
        if self.dead or self.dormant:
            return
        mult = 1.3 if self.state == "staggered" else 1.0
        self.hp -= dmg * mult
        self.flash_t = 0.12
        if not self.is_boss:
            push = 150.0 if heavy else 70.0
            self.vel.x += -_sign(from_x - self.pos.x) * push
        # phase progression
        new_phase = sum(1 for f in self.phase_fracs if self.hp_frac() <= f)
        if new_phase > self.phase_index:
            self.phase_index = new_phase
            game.on_boss_phase(self, new_phase)
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
            self.state = "dead"
            self.state_t = 0.0
            game.on_enemy_died(self)
            return
        self._poise_delay = 4.0
        self.poise -= poise_dmg * (0.5 if self.state == "cast" else 1.0)
        if self.poise <= 0 and self.state != "staggered":
            self.state = "staggered"
            self.state_t = 1.8 if self.is_boss else 2.2
            self.poise = self.max_poise * 0.55
            self.vel.x = 0
            game.sfx.play("hurt", 0.7)
            game.shake = max(game.shake, 3.0)
            return
        if not self.is_boss and self.state == "windup" and heavy:
            self.state = "hurt"
            self.state_t = 0.32

    def _available_attacks(self, dist):
        if self.is_boss:
            out = []
            for a in self.attacks:
                if int(a.get("min_phase", 0)) > self.phase_index:
                    continue
                kind = a["kind"]
                rng = float(a.get("range", 90))
                if kind == "melee" and dist > rng + 50:
                    continue
                if kind == "projectile" and dist < 110:
                    continue
                if kind == "smite" and dist < 170:
                    continue
                if kind == "dash" and dist < 170:
                    continue
                out.append(a)
            return out
        return [{"name": "swing", "kind": "melee",
                 "windup": float(self.cfg.get("windup", 0.6)),
                 "recover": float(self.cfg.get("recover", 0.9)),
                 "range": self.pref + 16, "dmg": 1.0, "weight": 1}]

    def _pick_attack(self, dist):
        cands = self._available_attacks(dist)
        if not cands:
            return None
        total = sum(float(a.get("weight", 1)) for a in cands)
        roll = random.random() * total
        for a in cands:
            roll -= float(a.get("weight", 1))
            if roll <= 0:
                return a
        return cands[0]

    def update(self, dt, solids, game):
        self.flash_t = max(0.0, self.flash_t - dt)
        self.anim_t += dt * (2.2 if abs(self.vel.x) > 12 else 0.8)
        if self.dead:
            return
        if self.dormant:
            return
        player = game.player
        self._cd -= dt
        self.ability_cd -= dt
        if self._poise_delay > 0:
            self._poise_delay -= dt
        elif self.state != "staggered":
            self.poise = min(self.max_poise, self.poise + self.max_poise * 0.22 * dt)
        if player.dead:
            self.vel.x *= max(0.0, 1.0 - dt * 6)
            self.apply_gravity(dt)
            self.move_and_collide(dt, solids)
            return
        dx = player.pos.x - self.pos.x
        dist = abs(dx)
        dy = abs(player.pos.y - self.pos.y)
        same_level = dy < 130

        st = self.state
        if st == "staggered":
            self.state_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 8)
            if self.state_t <= 0:
                self.state = "chase"
        elif st == "hurt":
            self.state_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 6)
            if self.state_t <= 0:
                self.state = "chase"
        elif st == "cast":
            self.state_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 8)
            self.face = _sign(dx) or self.face
            if self.state_t <= 0:
                amt = float(self.ability.get("amount", 0.25)) * self.max_hp
                self.hp = min(self.max_hp, self.hp + amt)
                self.ability_cd = float(self.ability.get("cooldown", 18.0))
                self.state = "recover"
                self.state_t = 0.9
                game.on_ability_used(self, "miracle")
        elif st == "windup":
            self.state_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 10)
            # slight tracking for melee
            if self._atk and self._atk["kind"] == "melee":
                self.face = _sign(dx) or self.face
            if self.state_t <= 0:
                self._strike(game, dist, dx)
        elif st == "dash":
            self.state_t -= dt
            if not self._dash_hit_done and self.body().colliderect(player.body()):
                game.damage_player(self.base_damage * float(self._atk.get("dmg", 1.0)), self.pos.x)
                self._dash_hit_done = True
            if self.state_t <= 0:
                self.state = "recover"
                self.state_t = float(self._atk.get("recover", 1.0))
                self._cd = float(self.cfg.get("cd", 1.2)) * random.uniform(0.85, 1.25)
        elif st == "recover":
            self.state_t -= dt
            self.vel.x *= max(0.0, 1.0 - dt * 7)
            if self.state_t <= 0:
                self.state = "chase"
        else:  # idle / chase / return
            if not same_level or dist > self.aggro + 220:
                # leash back home
                home = self.spawn.x
                if abs(self.pos.x - home) > 14:
                    self.vel.x = _sign(home - self.pos.x) * self.speed * 0.7
                    self.face = _sign(self.vel.x)
                else:
                    self.vel.x *= max(0.0, 1.0 - dt * 8)
                    if not self.is_boss:
                        self.hp = min(self.max_hp, self.hp + 40 * dt)
                        self.state = "idle"
                self.state = "return" if dist > self.aggro + 220 else st
                if self.state == "return" and abs(self.pos.x - home) <= 14:
                    self.state = "idle"
            else:
                self.state = "chase"
                self.face = _sign(dx) or self.face
                if dist > self.pref:
                    self.vel.x = _sign(dx) * self.speed
                else:
                    self.vel.x *= max(0.0, 1.0 - dt * 10)
                # ability (Jesus heal)
                if self.ability.get("type") == "heal" and self.ability_cd <= 0 and self.hp_frac() <= float(self.ability.get("below", 0.75)):
                    self.state = "cast"
                    self.state_t = 1.3
                    game.sfx.play("heal", 0.5)
                elif self._cd <= 0 and dist <= self.pref + 46:
                    atk = self._pick_attack(dist)
                    if atk is not None:
                        self._atk = atk
                        self.state = "windup"
                        self.state_t = float(atk["windup"])
                        if atk["kind"] == "dash":
                            self.face = _sign(dx) or self.face
                elif self._cd <= 0 and self.is_boss and dist > 170:
                    atk = self._pick_attack(dist)
                    if atk is not None and atk["kind"] in ("projectile", "smite", "dash"):
                        self._atk = atk
                        self.state = "windup"
                        self.state_t = float(atk["windup"])
                        self.face = _sign(dx) or self.face
        self.apply_gravity(dt)
        self.move_and_collide(dt, solids)
        # arena/source clamp handled by game for bosses

    def _strike(self, game, dist, dx):
        atk = self._atk or {"kind": "melee", "dmg": 1.0, "range": self.pref + 16, "recover": 0.9}
        kind = atk["kind"]
        dmg = self.base_damage * float(atk.get("dmg", 1.0))
        player = game.player
        if kind == "melee":
            rng = float(atk.get("range", self.pref + 16))
            lunge = float(atk.get("lunge", 120))
            if lunge:
                self.vel.x = self.face * lunge
            hitbox = pygame.Rect(
                min(self.pos.x, self.pos.x + self.face * (rng + 14)),
                self.pos.y - self.h - 12,
                rng + 14, self.h + 20)
            if hitbox.colliderect(player.body()) and not player.dead:
                game.damage_player(dmg, self.pos.x)
            game.sfx.play("swing", 0.5)
            self.state = "recover"
            self.state_t = float(atk.get("recover", 0.9))
            self._cd = float(self.cfg.get("cd", 1.2)) * random.uniform(0.85, 1.25) / (1.0 + 0.25 * self.phase_index)
        elif kind == "projectile":
            game.spawn_projectile(self, dmg)
            game.sfx.play("projectile", 0.6)
            self.state = "recover"
            self.state_t = float(atk.get("recover", 1.0))
            self._cd = float(self.cfg.get("cd", 1.2)) * random.uniform(0.85, 1.25)
        elif kind == "smite":
            game.spawn_smite(player.pos.x, player.pos.y, dmg)
            self.state = "recover"
            self.state_t = float(atk.get("recover", 1.0))
            self._cd = float(self.cfg.get("cd", 1.2)) * random.uniform(0.85, 1.25)
        elif kind == "dash":
            self.state = "dash"
            self.state_t = 0.36
            self._dash_hit_done = False
            self.vel.x = self.face * 640.0
            self.vel.y = 0
            game.sfx.play("swing", 0.7)
        else:
            self.state = "recover"
            self.state_t = 0.8

    def weapon_angle(self):
        w = self.weapon
        if self.state == "windup" and self._atk:
            wdur = float(self._atk.get("windup", 0.6))
            frac = 1.0 - max(0.0, self.state_t) / max(wdur, 0.01)
            return -150.0 * frac - 20.0
        if self.state in ("recover", "dash"):
            return 130.0 * max(0.0, self.state_t)
        if self.state == "cast":
            return -95.0 + math.sin(self.anim_t * 10.0) * 18.0
        return -35.0

    def _draw_weapon(self, surf, camx, camy, time):
        if self.state == "dead" or self.dormant:
            return
        wsurf = spr.sprites()["weapons"][self.weapon]
        if self.weapon == "staff":
            # staff held upright, swings during melee/cast
            ang = self.weapon_angle()
            draw_weapon(surf, self, wsurf, -ang - 55.0, camx, camy)
        elif self.weapon == "greatsword":
            draw_weapon(surf, self, wsurf, -self.weapon_angle(), camx, camy)
        else:
            draw_weapon(surf, self, wsurf, -self.weapon_angle(), camx, camy)


# ------------------------------------------------------------------------ NPC
class NPC:
    def __init__(self, npc_id, x, y, face):
        self.npc_id = npc_id
        self.pos = pygame.Vector2(x, y)
        self.face = face
        self.frames = spr.sprites()[npc_id]
        self.anim_t = random.random() * 10
        self.wave_t = 0.0
        self.visible = True

    def greet(self):
        self.wave_t = 1.3

    def update(self, dt, player):
        self.anim_t += dt
        self.wave_t = max(0.0, self.wave_t - dt)

    def draw(self, surf, camx, camy, time):
        if not self.visible:
            return
        frame = self.frames.get("idle") or next(iter(self.frames.values()))
        if self.wave_t > 0 and "attack" in self.frames:
            frame = self.frames["attack"]
        if self.face < 0:
            frame = spr.flip(frame)
        sx = int(self.pos.x - camx - frame.get_width() // 2)
        sy = int(self.pos.y - camy - frame.get_height() + math.sin(self.anim_t * 1.7) * 1.5)
        surf.blit(frame, (sx, sy))


# ----------------------------------------------------------------- projectile
class Projectile:
    def __init__(self, x, y, vx, dmg, friendly=False):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(vx, 0)
        self.dmg = dmg
        self.life = 2.6
        self.dead = False

    def rect(self):
        return pygame.Rect(int(self.pos.x - 14), int(self.pos.y - 14), 28, 28)

    def update(self, dt, solids, game):
        self.life -= dt
        self.pos += self.vel * dt
        if self.life <= 0 or self.dead:
            self.dead = True
            return
        r = self.rect()
        for s in solids:
            if r.colliderect(s):
                self.dead = True
                game.spawn_particles(self.pos.x, self.pos.y, (140, 220, 255), 8, 90)
                return
        p = game.player
        if not p.dead and r.colliderect(p.body()):
            game.damage_player(self.dmg, self.pos.x - _sign(self.vel.x) * 30)
            self.dead = True

    def draw(self, surf, camx, camy, time):
        x = int(self.pos.x - camx)
        y = int(self.pos.y - camy)
        pulse = 1.0 + math.sin(time * 18.0) * 0.15
        for i, rad in enumerate((16, 11, 6)):
            col = [(90, 180, 230), (160, 220, 250), (240, 250, 255)][i]
            pygame.draw.circle(surf, col, (x, y), int(rad * pulse), 2)
        pygame.draw.circle(surf, (255, 255, 255), (x, y), 3)
