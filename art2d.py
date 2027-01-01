"""Modern vector-art renderer for The Last Testament (2D side view).

Everything is drawn with smooth anti-aliased shapes (pygame.gfxdraw):
articulated characters with real walk/attack/cast animation, layered
parallax backdrops per theme, soft glows, fog and atmospheric depth.
No pixel grids anywhere.
"""
import math
import random

import pygame
import pygame.gfxdraw as gd

W, H = 1280, 720
GROUND_Y = 606

# --------------------------------------------------------------------------
# small drawing helpers
# --------------------------------------------------------------------------

def shade(col, f):
    return (max(0, min(255, int(col[0] * f))),
            max(0, min(255, int(col[1] * f))),
            max(0, min(255, int(col[2] * f))))


def mix(c1, c2, t):
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def poly(surf, pts, col):
    if len(pts) < 3:
        return
    ipts = [(int(x), int(y)) for x, y in pts]
    gd.filled_polygon(surf, ipts, col)
    gd.aapolygon(surf, ipts, col)


def circle(surf, cx, cy, r, col):
    if r <= 0:
        return
    gd.filled_circle(surf, int(cx), int(cy), int(r), col)
    gd.aacircle(surf, int(cx), int(cy), int(r), col)


def ell(surf, rect, col):
    """Ellipse by bounding rect (x, y, w, h) top-left."""
    x, y, w, h = [int(v) for v in rect]
    if w <= 0 or h <= 0:
        return
    gd.filled_ellipse(surf, x + w // 2, y + h // 2, w // 2, h // 2, col)
    gd.aaellipse(surf, x + w // 2, y + h // 2, w // 2, h // 2, col)


def arch_poly(x, base_y, w, h, seg=12):
    """Rounded-top doorway polygon."""
    cx = x + w / 2
    cy = base_y - h + w / 2
    pts = [(x, base_y), (x, cy)]
    for i in range(seg + 1):
        a = math.pi - (i / seg) * math.pi
        pts.append((cx + math.cos(a) * w / 2, cy - math.sin(a) * w / 2))
    pts.append((x + w, base_y))
    return pts


def _dir(ang_deg, facing):
    """0 = straight down, 90 = toward facing, 180 = up (screen coords)."""
    a = math.radians(ang_deg)
    return (math.sin(a) * facing, math.cos(a))


def capsule(surf, p1, p2, w1, w2, col):
    """Tapered limb segment with round joints."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    pts = [(p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
           (p2[0] + nx * w2 / 2, p2[1] + ny * w2 / 2),
           (p2[0] - nx * w2 / 2, p2[1] - ny * w2 / 2),
           (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2)]
    poly(surf, pts, col)
    circle(surf, p1[0], p1[1], w1 / 2, col)
    circle(surf, p2[0], p2[1], w2 / 2, col)


def seg_line(surf, p1, p2, w, col):
    capsule(surf, p1, p2, w, w, col)


_glow_cache = {}


def glow_sprite(size, color):
    k = (size, color)
    if k not in _glow_cache:
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        steps = 24
        for i in range(steps, 0, -1):
            r = size // 2 * i / steps
            a = int(90 * (1 - i / steps) ** 1.4)
            gd.filled_circle(s, size // 2, size // 2, int(r), color + (a,))
        _glow_cache[k] = s
    return _glow_cache[k]


def draw_glow(surf, x, y, size, color, alpha=255):
    g = glow_sprite(int(size), color)
    if alpha < 255:
        g = g.copy()
        g.set_alpha(alpha)
    surf.blit(g, (int(x - size / 2), int(y - size / 2)))


def vgrad(surf, rect, top, bottom, bands=28):
    x, y, w, h = rect
    for i in range(bands):
        t0, t1 = i / bands, (i + 1) / bands
        yy = y + h * t0
        hh = h / bands + 1
        pygame.draw.rect(surf, mix(top, bottom, (t0 + t1) / 2), (int(x), int(yy), int(w), int(hh)))


_shadow_cache = {}


def draw_shadow(surf, x, y, w, alpha=120):
    k = (int(w), alpha)
    if k not in _shadow_cache:
        s = pygame.Surface((int(w), max(6, int(w * 0.22))), pygame.SRCALPHA)
        steps = 14
        for i in range(steps, 0, -1):
            f = i / steps
            ww = s.get_width() * f
            hh = s.get_height() * f
            gd.filled_ellipse(s, s.get_width() // 2, s.get_height() // 2,
                              int(ww / 2), int(hh / 2), (4, 4, 8, int(alpha * (1 - f * 0.55))))
        _shadow_cache[k] = s
    s = _shadow_cache[k]
    surf.blit(s, (int(x - s.get_width() / 2), int(y - s.get_height() / 2)))


# --------------------------------------------------------------------------
# character specs
# --------------------------------------------------------------------------

def _spec(**kw):
    base = dict(h=112, bulk=1.0, robe=False, seated=False, posture=0,
                skin=(214, 178, 140), cloth=(86, 84, 96), cloth2=(54, 54, 66),
                armor=None, accent=(200, 170, 90), hair=(60, 48, 36),
                weapon="sword", shield=False, cloak=None, headgear=None,
                eye=(20, 16, 14), weapon_col=(198, 206, 220))
    base.update(kw)
    return base


KINDS = {
    "player": _spec(h=116, skin=(196, 162, 128), cloth=(66, 70, 88), cloth2=(40, 44, 58),
                    armor=(138, 146, 164), accent=(178, 150, 92), hair=(52, 44, 34),
                    weapon="sword", shield=True, cloak=(116, 34, 44), headgear="hood"),
    "skeleton": _spec(h=114, skin=(232, 228, 216), cloth=(206, 202, 188), cloth2=(168, 164, 150),
                     hair=(232, 228, 216), weapon="sword", eye=(255, 60, 50), headgear="skull", bulk=0.9),
    "hollow": _spec(h=108, skin=(168, 156, 132), cloth=(104, 94, 78), cloth2=(72, 64, 52),
                    hair=(40, 34, 28), weapon="dagger", eye=(240, 230, 190), bulk=0.85, posture=9),
    "drowned": _spec(h=118, skin=(128, 172, 156), cloth=(58, 82, 76), cloth2=(36, 56, 52),
                     hair=(30, 60, 52), weapon="axe", eye=(190, 240, 220), bulk=1.12),
    "knight": _spec(h=122, skin=(188, 152, 120), cloth=(70, 76, 92), cloth2=(44, 48, 60),
                    armor=(172, 180, 198), accent=(176, 58, 58), hair=(120, 40, 40),
                    weapon="greatsword", shield=True, headgear="helm", bulk=1.15),
    "cultist": _spec(h=114, skin=(200, 176, 150), cloth=(92, 58, 124), cloth2=(58, 36, 84),
                    hair=(36, 28, 52), weapon="orb_staff", robe=True, headgear="hood", eye=(200, 140, 255)),
    "royal": _spec(h=120, skin=(206, 170, 132), cloth=(196, 178, 140), cloth2=(120, 104, 78),
                  armor=(200, 188, 158), accent=(178, 48, 52), hair=(70, 50, 36),
                  weapon="spear", cloak=(150, 40, 48), headgear="helm", bulk=1.05),
    "namjoo": _spec(h=104, skin=(224, 196, 168), cloth=(112, 58, 124), cloth2=(70, 130, 84),
                    hair=(240, 110, 90), weapon="dagger", headgear="jester", bulk=0.92, eye=(30, 22, 26)),
    "jesus": _spec(h=132, skin=(228, 198, 168), cloth=(242, 236, 224), cloth2=(214, 202, 178),
                   accent=(217, 168, 78), hair=(150, 140, 128), weapon="cross_staff",
                   robe=True, headgear="halo", bulk=1.05, eye=(90, 70, 50)),
    "bach": _spec(h=124, skin=(232, 206, 180), cloth=(52, 54, 76), cloth2=(34, 36, 52),
                  accent=(220, 216, 204), hair=(232, 230, 224), weapon="cross_staff",
                  headgear="wig", bulk=1.1, eye=(40, 36, 40)),
    "buddha": _spec(h=126, skin=(236, 184, 84), cloth=(198, 92, 44), cloth2=(156, 62, 30),
                    accent=(246, 204, 120), hair=(236, 184, 84), weapon="none",
                    robe=True, seated=True, bulk=1.35, eye=(120, 80, 30)),
    "omid": _spec(h=134, skin=(206, 188, 170), cloth=(126, 32, 44), cloth2=(82, 20, 30),
                  accent=(232, 192, 92), hair=(40, 34, 30), weapon="greatsword",
                  headgear="crown", bulk=1.12, eye=(200, 40, 44)),
    "marigold": _spec(h=110, skin=(224, 196, 168), cloth=(46, 128, 118), cloth2=(30, 92, 84),
                      hair=(240, 170, 90), weapon="none", robe=True, headgear="hood", eye=(30, 40, 40)),
    "moses": _spec(h=116, skin=(204, 166, 128), cloth=(140, 118, 88), cloth2=(104, 88, 64),
                   hair=(228, 224, 214), weapon="staff_orb", robe=True, headgear="beard", eye=(40, 34, 28)),
    "dio": _spec(h=112, skin=(236, 208, 176), cloth=(126, 48, 96), cloth2=(92, 34, 72),
                 hair=(240, 210, 110), weapon="none", robe=True, eye=(50, 36, 30)),
    "ali": _spec(h=112, skin=(212, 168, 124), cloth=(218, 124, 46), cloth2=(176, 96, 36),
                 hair=(240, 232, 214), weapon="none", robe=True, headgear="turban", eye=(40, 30, 24)),
    "navabi": _spec(h=120, skin=(214, 182, 146), cloth=(142, 36, 48), cloth2=(96, 24, 34),
                    armor=(150, 48, 56), accent=(222, 180, 96), hair=(50, 40, 36),
                    weapon="sword", shield=True, headgear="helm", bulk=1.08),
    "reza": _spec(h=112, skin=(228, 200, 172), cloth=(52, 78, 150), cloth2=(36, 56, 114),
                  accent=(232, 192, 92), hair=(90, 64, 40), weapon="none", robe=True,
                  headgear="crown", eye=(36, 32, 30)),
}

# durations (seconds) for anim states — the game uses these too
STATE_DUR = {
    "windup": 0.55, "strike": 0.30, "cast": 0.80, "recover": 0.65,
    "hurt": 0.22, "stagger": 1.6, "drink": 1.05,
}


def _pose(kind, state, t, dur, spec):
    """Joint angles (deg; 0=down, 90=forward) + body offsets for a state."""
    p = dict(bob=0.0, lean=0.0, hip_drop=0.0, head=0.0,
             armF=28.0, elbF=18.0, armB=12.0, elbB=10.0, wpn=30.0,
             legF1=4.0, legF2=6.0, legB1=-4.0, legB2=6.0, robe_sway=0.0)
    ph = t  # seconds into state (walk uses its own cycle t)
    if state == "idle":
        s = math.sin(ph * 1.9)
        p["bob"] = s * 1.6
        p["armF"] = 26 + s * 4
        p["wpn"] = 32 + s * 5
        p["armB"] = 14 - s * 3
        p["head"] = s * 2
    elif state == "walk":
        w = math.sin(ph * 9.0)
        w2 = math.sin(ph * 9.0 + math.pi)
        p["legF1"] = w * 34
        p["legF2"] = max(0.0, -w2) * 42 + 6
        p["legB1"] = w2 * 34
        p["legB2"] = max(0.0, -w) * 42 + 6
        p["armF"] = 30 + w2 * 14
        p["elbF"] = 24
        p["armB"] = 12 + w * 16
        p["wpn"] = 38 + w2 * 12
        p["bob"] = abs(math.sin(ph * 9.0)) * -2.2
        p["lean"] = 5
        p["robe_sway"] = w * 4
    elif state == "run":
        w = math.sin(ph * 13.0)
        w2 = -w
        p["legF1"] = w * 46
        p["legF2"] = max(0.0, -w2) * 60 + 8
        p["legB1"] = w2 * 46
        p["legB2"] = max(0.0, -w) * 60 + 8
        p["armF"] = 42 + w2 * 22
        p["elbF"] = 40
        p["wpn"] = 55 + w2 * 18
        p["armB"] = 20 + w * 24
        p["bob"] = abs(math.sin(ph * 13.0)) * -3.2
        p["lean"] = 10
        p["robe_sway"] = w * 6
    elif state == "windup":
        q = min(1.0, ph / max(0.01, dur))
        e = q * q * (3 - 2 * q)
        p["armF"] = 28 + e * 128      # raise arm overhead-back
        p["elbF"] = 18 + e * 42
        p["wpn"] = 30 + e * 142
        p["lean"] = -7 * e
        p["hip_drop"] = 5 * e
        p["head"] = -4 * e
        p["legF1"] = 6 + e * 6
        p["legB1"] = -6 - e * 8
    elif state == "strike":
        q = min(1.0, ph / max(0.01, dur))
        e = 1 - (1 - q) ** 2  # ease-out
        p["armF"] = 156 - e * 186
        p["elbF"] = 60 - e * 48
        p["wpn"] = 172 - e * 205
        p["lean"] = -7 + e * 17
        p["legF1"] = 12 + e * 10
        p["legB1"] = -14 + e * 6
        p["robe_sway"] = e * 5
    elif state == "recover":
        q = min(1.0, ph / max(0.01, dur))
        e = q * q * (3 - 2 * q)
        p["armF"] = -30 + e * 62
        p["wpn"] = -33 + e * 70
        p["lean"] = 10 - e * 6
    elif state == "cast":
        q = min(1.0, ph / max(0.01, dur))
        up = min(1.0, q * 3)
        p["armF"] = 28 + up * 138
        p["elbF"] = 18 - up * 14
        p["wpn"] = 30 + up * 140
        p["armB"] = 14 - up * 30
        p["bob"] = -2 * up + math.sin(ph * 7) * 1.2 * up
        p["head"] = -6 * up
    elif state == "block":
        p["armF"] = 78
        p["elbF"] = 26
        p["wpn"] = 84
        p["armB"] = 62   # shield arm forward
        p["elbB"] = 30
        p["lean"] = -3
        p["hip_drop"] = 3
    elif state == "hurt":
        q = min(1.0, ph / 0.22)
        p["lean"] = -12 * (1 - q)
        p["head"] = -10 * (1 - q)
        p["armF"] = 10
        p["armB"] = -24 * (1 - q)
    elif state == "stagger":
        wob = math.sin(ph * 9) * 2.5
        p["hip_drop"] = 24
        p["lean"] = 8 + wob
        p["head"] = 22
        p["armF"] = 44
        p["armB"] = 8
        p["wpn"] = 40
        p["legF1"] = 16
        p["legF2"] = 52
        p["legB1"] = -10
        p["legB2"] = 48
    elif state == "drink":
        q = min(1.0, ph / max(0.01, dur))
        up = 1.0 if q < 0.75 else max(0.0, 1 - (q - 0.75) / 0.25)
        p["armF"] = 28 + up * 96
        p["elbF"] = 18 + up * 74
        p["wpn"] = 30 - up * 40
        p["head"] = -12 * up
        p["armB"] = 16
    elif state == "jump":
        p["legF1"] = 38
        p["legF2"] = 64
        p["legB1"] = -30
        p["legB2"] = 26
        p["armF"] = 52
        p["armB"] = -18
        p["wpn"] = 58
        p["lean"] = 6
    elif state == "roll":
        p["hip_drop"] = 26
        p["lean"] = 26
        p["head"] = 30
        p["armF"] = 84
        p["elbF"] = 110
        p["armB"] = 60
        p["elbB"] = 100
        p["legF1"] = 64
        p["legF2"] = 96
        p["legB1"] = 40
        p["legB2"] = 90
        p["wpn"] = 120
    return p


# --------------------------------------------------------------------------
# weapons (drawn from hand along wpn angle; 0=down, 90=forward, 180=up)
# --------------------------------------------------------------------------

def _weapon_len(spec):
    return {"sword": 0.60, "greatsword": 0.92, "axe": 0.66, "spear": 1.25,
            "dagger": 0.34, "cross_staff": 0.98, "staff_orb": 0.92}.get(spec["weapon"], 0.5) * spec["h"]


def draw_weapon(surf, hand, ang, facing, spec, t=0.0, glow_tip=False):
    w = spec["weapon"]
    if w == "none":
        return
    d = _dir(ang, facing)
    px_, py_ = -d[1], d[0]
    L = _weapon_len(spec)
    h_unit = spec["h"] / 112.0
    base = hand
    tip = (hand[0] + d[0] * L, hand[1] + d[1] * L)
    grip_c = (166, 128, 92)
    steel = spec["weapon_col"]
    if w in ("sword", "greatsword", "dagger"):
        gw = (7 if w == "sword" else 10 if w == "greatsword" else 5) * h_unit
        gl = L * 0.16
        bl = L - gl
        guard_p = (hand[0] + d[0] * gl, hand[1] + d[1] * gl)
        blade_end = (hand[0] + d[0] * (gl + bl * 0.86), hand[1] + d[1] * (gl + bl * 0.86))
        # grip
        seg_line(surf, (hand[0] - d[0] * 4, hand[1] - d[1] * 4), guard_p, gw * 0.9, shade(grip_c, 0.85))
        # blade body with gradient
        wdt = gw * 1.15
        pts = [(guard_p[0] + px_ * wdt / 2, guard_p[1] + py_ * wdt / 2),
               (blade_end[0] + px_ * wdt * 0.18, blade_end[1] + py_ * wdt * 0.18),
               tip,
               (blade_end[0] - px_ * wdt * 0.18, blade_end[1] - py_ * wdt * 0.18),
               (guard_p[0] - px_ * wdt / 2, guard_p[1] - py_ * wdt / 2)]
        poly(surf, pts, shade(steel, 0.72))
        pts2 = [(guard_p[0] + px_ * wdt / 2, guard_p[1] + py_ * wdt / 2),
                (blade_end[0] + px_ * wdt * 0.18, blade_end[1] + py_ * wdt * 0.18),
                tip,
                (guard_p[0] + px_ * wdt * 0.08, guard_p[1] + py_ * wdt * 0.08)]
        poly(surf, pts2, steel)
        # guard
        g1 = (guard_p[0] + px_ * wdt * 0.95, guard_p[1] + py_ * wdt * 0.95)
        g2 = (guard_p[0] - px_ * wdt * 0.95, guard_p[1] - py_ * wdt * 0.95)
        seg_line(surf, g1, g2, gw * 0.8, spec["accent"])
        circle(surf, guard_p[0] - d[0] * 4, guard_p[1] - d[1] * 4, gw * 0.55, spec["accent"])
    elif w == "axe":
        seg_line(surf, hand, tip, 5.5 * h_unit, (120, 92, 62))
        hg = (hand[0] + d[0] * L * 0.72, hand[1] + d[1] * L * 0.72)
        # crescent head forward of shaft (fwd is a direction vector)
        fwd = (d[0] * L, d[1] * L)
        pts = [hg,
               (hg[0] + fwd[0] * 0.10 - px_ * L * 0.09, hg[1] + fwd[1] * 0.10 - py_ * L * 0.09),
               (hg[0] + fwd[0] * 0.20, hg[1] + fwd[1] * 0.20),
               (hg[0] + fwd[0] * 0.10 + px_ * L * 0.09, hg[1] + fwd[1] * 0.10 + py_ * L * 0.09),
               (hg[0] + fwd[0] * 0.02 + px_ * L * 0.09, hg[1] + fwd[1] * 0.02 + py_ * L * 0.09)]
        poly(surf, pts, shade(steel, 0.8))
    elif w == "spear":
        seg_line(surf, (hand[0] - d[0] * L * 0.3, hand[1] - d[1] * L * 0.3), tip, 4 * h_unit, (128, 98, 66))
        hd = (hand[0] + d[0] * L * 0.82, hand[1] + d[1] * L * 0.82)
        pts = [(hd[0] + px_ * 5 * h_unit, hd[1] + py_ * 5 * h_unit), tip,
               (hd[0] - px_ * 5 * h_unit, hd[1] - py_ * 5 * h_unit)]
        poly(surf, pts, steel)
    elif w == "cross_staff":
        seg_line(surf, (hand[0] - d[0] * L * 0.34, hand[1] - d[1] * L * 0.34), tip, 5 * h_unit, (118, 88, 52))
        top = (hand[0] + d[0] * L * 0.86, hand[1] + d[1] * L * 0.86)
        seg_line(surf, (top[0] + px_ * L * 0.20, top[1] + py_ * L * 0.20),
                 (top[0] - px_ * L * 0.20, top[1] - py_ * L * 0.20), 6 * h_unit, spec["accent"])
        seg_line(surf, (top[0] + px_ * L * 0.20, top[1] + py_ * L * 0.20),
                 (top[0] - px_ * L * 0.20, top[1] - py_ * L * 0.20), 3 * h_unit, mix(spec["accent"], (255, 255, 255), 0.35))
        if glow_tip:
            draw_glow(surf, top[0], top[1], 90, (255, 210, 110))
    elif w == "staff_orb":
        seg_line(surf, (hand[0] - d[0] * L * 0.3, hand[1] - d[1] * L * 0.3), tip, 4.5 * h_unit, (92, 60, 44))
        orb_r = 9 * h_unit * (1 + 0.12 * math.sin(t * 6))
        draw_glow(surf, tip[0], tip[1], 80, (180, 120, 255))
        circle(surf, tip[0], tip[1], orb_r, (196, 150, 255))
        circle(surf, tip[0] - orb_r * 0.3, tip[1] - orb_r * 0.35, orb_r * 0.4, (240, 225, 255))


def draw_shield(surf, cx, cy, spec, h_unit):
    wdt, hgt = 30 * h_unit, 44 * h_unit
    pts = [(cx - wdt / 2, cy - hgt / 2), (cx + wdt / 2, cy - hgt / 2),
           (cx + wdt / 2, cy + hgt * 0.05), (cx, cy + hgt / 2),
           (cx - wdt / 2, cy + hgt * 0.05)]
    poly(surf, pts, shade(spec["armor"] or spec["cloth"], 0.85))
    pts2 = [(cx - wdt * 0.32, cy - hgt * 0.36), (cx + wdt * 0.32, cy - hgt * 0.36),
            (cx + wdt * 0.32, cy + hgt * 0.02), (cx, cy + hgt * 0.36),
            (cx - wdt * 0.32, cy + hgt * 0.02)]
    poly(surf, pts2, spec["armor"] or spec["cloth"])
    circle(surf, cx, cy - hgt * 0.05, 5 * h_unit, spec["accent"])


# --------------------------------------------------------------------------
# character drawing
# --------------------------------------------------------------------------

def _cc(spec, name, flash):
    c = spec[name]
    if flash:
        return (255, 250, 244)
    return c


def draw_character(surf, kind, x, ground_y, facing, state, t, dur=0.5,
                   scale=1.0, flash=False, alpha=255, cast_glow=False):
    """Draw one articulated figure. (x, ground_y) = feet center."""
    spec = KINDS[kind]
    if state not in ("dead", "roll"):
        sh_w = spec["h"] * scale * (1.15 if spec["seated"] else 0.62)
        draw_shadow(surf, x, ground_y + 3, sh_w, 115)
    if alpha < 255 or state in ("dead", "roll"):
        # render to temp for rotation/fade
        hs = spec["h"] * scale
        sz = int(hs * 2.4) + 40
        tmp = pygame.Surface((sz, sz), pygame.SRCALPHA)
        cx, cy = sz // 2, sz - int(hs * 0.55)
        _figure(tmp, kind, cx, cy, facing, state, t, dur, scale, flash, cast_glow)
        if state == "dead":
            q = min(1.0, t / 0.55)
            rot = -facing * 82 * (q * q * (3 - 2 * q))
            img = pygame.transform.rotate(tmp, rot)
        elif state == "roll":
            q = min(1.0, t / max(0.01, dur))
            rot = -facing * 360 * q
            img = pygame.transform.rotate(tmp, rot)
        else:
            img = tmp
        if alpha < 255:
            img = img.copy()
            img.set_alpha(alpha)
        surf.blit(img, (int(x - img.get_width() / 2), int(ground_y - (sz - cy) + (img.get_height() - sz) // 2)))
        return
    _figure(surf, kind, x, ground_y, facing, state, t, dur, scale, flash, cast_glow)


def _figure(surf, kind, x, ground_y, facing, state, t, dur, scale, flash, cast_glow):
    spec0 = KINDS[kind]
    spec = dict(spec0)
    if flash:
        for key in ("skin", "cloth", "cloth2", "armor", "accent", "hair", "weapon_col"):
            if spec.get(key):
                spec[key] = (255, 250, 244)
        if spec.get("cloak"):
            spec["cloak"] = (255, 250, 244)
    h = spec["h"] * scale
    hu = h / 112.0
    bulk = spec["bulk"]
    pose = _pose(kind, state, t, dur, spec)
    if spec.get("posture"):
        pose["lean"] += spec["posture"]
        pose["head"] += spec["posture"] * 0.7
        pose["hip_drop"] += 4
    if spec["weapon"] in ("cross_staff", "staff_orb") and state in ("idle", "walk", "run", "block"):
        sway = math.sin(t * (9.0 if state != "idle" else 1.9)) * (10 if state != "idle" else 3)
        pose["wpn"] = 148 + sway
    seated = spec["seated"] and state in ("idle", "cast", "hurt")

    leg_len = h * 0.44
    torso_len = h * 0.33
    hip_y = ground_y - leg_len + pose["hip_drop"] + (pose["bob"] if not spec["robe"] else 0)
    if seated:
        hip_y = ground_y - h * 0.30
    lean_a = math.radians(pose["lean"])
    # torso direction: up rotated toward facing by lean
    upx = math.sin(lean_a) * facing
    upy = -math.cos(lean_a)
    hip = (x, hip_y)
    chest = (hip[0] + upx * torso_len, hip[1] + upy * torso_len)
    shoulder_y = chest[1] + h * 0.02
    sh_off = h * 0.115 * bulk
    # shoulder axis perpendicular to torso
    ax, ay = facing * math.cos(lean_a), math.sin(lean_a)
    shF = (chest[0] + ax * sh_off * 0.55, shoulder_y + ay * sh_off * 0.55)
    shB = (chest[0] - ax * sh_off * 0.55, shoulder_y - ay * sh_off * 0.55)
    neck = (chest[0] + upx * h * 0.045, chest[1] + upy * h * 0.045)
    head_r = h * 0.105
    head = (neck[0] + upx * head_r * 0.9 + facing * head_r * 0.12,
            neck[1] + upy * head_r * 0.95 + math.radians(pose["head"]) * head_r * 0.4)

    skin = spec["skin"]
    cloth = spec["cloth"]
    cloth2 = spec["cloth2"]
    armor = spec["armor"]

    def limb(base, a1, a2, l1, l2, w1, col1, col2):
        d1 = _dir(a1, facing)
        el = (base[0] + d1[0] * l1, base[1] + d1[1] * l1)
        d2 = _dir(a1 + a2, facing)
        hd = (el[0] + d2[0] * l2, el[1] + d2[1] * l2)
        capsule(surf, base, el, w1, w1 * 0.82, col1)
        capsule(surf, el, hd, w1 * 0.82, w1 * 0.6, col2)
        return hd

    upper_arm = h * 0.20
    fore_arm = h * 0.18
    thigh = leg_len * 0.52
    shin = leg_len * 0.48

    # --- cloak (behind everything) ---
    if spec["cloak"] and not seated:
        sway = math.sin(t * 3.1 + (1 if state in ("walk", "run") else 0)) * (4 if state in ("walk", "run") else 2)
        top = (chest[0] - facing * 4, chest[1] + 4)
        hem_y = ground_y - h * 0.06 + pose["hip_drop"] * 0.5
        pts = [top,
               (hip[0] - facing * (h * 0.16 + sway), hem_y - h * 0.05),
               (hip[0] - facing * (h * 0.10 + sway * 1.4), hem_y + 3),
               (hip[0] - facing * (h * 0.05 + sway), hem_y - 2),
               (hip[0] + facing * h * 0.05, hem_y - h * 0.04)]
        poly(surf, pts, shade(spec["cloak"], 0.72))

    # --- back leg / robe ---
    if spec["robe"]:
        robe_top_y = hip_y - torso_len * 0.35
        sway = pose["robe_sway"] + (math.sin(t * 8) * 2 if state in ("walk", "run") else math.sin(t * 1.7) * 1.5)
        base_w = h * (0.42 if seated else 0.34) * bulk
        gy = ground_y - 2
        waist_w = h * 0.17 * bulk
        wl = (x - facing * waist_w * 0.4, robe_top_y)
        wr = (x + facing * waist_w * 0.6, robe_top_y)
        bl = (x - facing * base_w * 0.42 + sway, gy)
        br = (x + facing * base_w * 0.58 + sway * 0.6, gy)
        poly(surf, [wl, wr, br, bl], cloth)
        # hem wave
        for i in range(5):
            fx = i / 4
            hx = bl[0] + (br[0] - bl[0]) * fx
            hy2 = gy - 2 + math.sin(t * 2.5 + i * 1.7) * (1.6 if state == "idle" else 3)
            circle(surf, hx, hy2, 3.2 * hu, cloth)
        # robe shading (front light fold)
        poly(surf, [(x + facing * waist_w * 0.1, robe_top_y + 4),
                    (x + facing * base_w * 0.30, gy - 2),
                    (x + facing * base_w * 0.10, gy - 2)], shade(cloth, 1.13))
        poly(surf, [(x - facing * waist_w * 0.05, robe_top_y + 4),
                    (x - facing * base_w * 0.34, gy - 2),
                    (x - facing * base_w * 0.12, gy - 2)], shade(cloth, 0.78))
        # sash / belt accent
        seg_line(surf, (wl[0], robe_top_y + 6 * hu), (wr[0], robe_top_y + 6 * hu), 4.5 * hu, spec["accent"])
    else:
        limb(hip, pose["legB1"], pose["legB2"], thigh, shin, 10.5 * hu * bulk,
             shade(cloth2, 0.8), shade(cloth2, 0.62))
        # back foot
        d = _dir(pose["legB1"] + pose["legB2"], facing)
        fk = (hip[0] + d[0] * 0, 0)

    # --- back arm ---
    handB = limb(shB, pose["armB"], pose["elbB"], upper_arm, fore_arm,
                 8.5 * hu * bulk, shade(cloth2, 0.85), shade(cloth2, 0.7))
    if kind == "skeleton":
        # bone segments look: joints already round; add rib hint later
        pass

    # --- front leg ---
    if not spec["robe"]:
        limb(hip, pose["legF1"], pose["legF2"], thigh, shin, 10.5 * hu * bulk,
             shade(cloth, 0.95), shade(cloth, 0.75))

    # --- torso ---
    hip_w = h * 0.13 * bulk
    sh_w = h * 0.155 * bulk
    perp = (facing * math.cos(lean_a), math.sin(lean_a))
    hl = (hip[0] - perp[0] * hip_w, hip[1] - perp[1] * hip_w)
    hr = (hip[0] + perp[0] * hip_w, hip[1] + perp[1] * hip_w)
    sl = (chest[0] - perp[0] * sh_w, chest[1] - perp[1] * sh_w)
    sr = (chest[0] + perp[0] * sh_w, chest[1] + perp[1] * sh_w)
    torso_col = armor if armor else cloth
    # gradient bands
    for i in range(6):
        f0, f1 = i / 6, (i + 1) / 6
        def L(pa, pb, f):
            return (pa[0] + (pb[0] - pa[0]) * f, pa[1] + (pb[1] - pa[1]) * f)
        quad = [L(hl, sl, f0), L(hr, sr, f0), L(hr, sr, f1), L(hl, sl, f1)]
        poly(surf, quad, mix(shade(torso_col, 0.66), shade(torso_col, 1.12), f1))
    # chest emblem for robe bosses
    if kind in ("jesus",):
        cxp = (chest[0] + facing * hu * 4, chest[1] + h * 0.10)
        seg_line(surf, (cxp[0], cxp[1] - 9 * hu), (cxp[0], cxp[1] + 9 * hu), 4.5 * hu, spec["accent"])
        seg_line(surf, (cxp[0] - 6 * hu, cxp[1] - 3 * hu), (cxp[0] + 6 * hu, cxp[1] - 3 * hu), 4.5 * hu, spec["accent"])
    if kind == "bach":
        cxp = (chest[0] + facing * hu * 3, chest[1] + h * 0.09)
        poly(surf, [(cxp[0] - 7 * hu, cxp[1]), (cxp[0] + 7 * hu, cxp[1]),
                    (cxp[0] + 3 * hu, cxp[1] + 12 * hu), (cxp[0] - 3 * hu, cxp[1] + 12 * hu)],
             spec["accent"])
    if kind == "omid":
        cxp = (chest[0] + facing * hu * 4, chest[1] + h * 0.11)
        circle(surf, cxp[0], cxp[1], 5.5 * hu, spec["accent"])
        circle(surf, cxp[0] - hu, cxp[1] - hu, 2 * hu, (255, 240, 200))
    if kind == "skeleton":
        # ribs
        for i in range(3):
            fy = 0.18 + i * 0.16
            ry = hip[1] + (chest[1] - hip[1]) * fy
            rx = hip[0] + (chest[0] - hip[0]) * fy
            seg_line(surf, (rx - perp[0] * hip_w * 0.8, ry - perp[1] * hip_w * 0.8),
                     (rx + perp[0] * hip_w * 0.8, ry + perp[1] * hip_w * 0.8), 3.2 * hu, shade(cloth, 0.8))

    # rim light on the back edge
    seg_line(surf, (sl[0], sl[1]), (hl[0], hl[1]), 2 * hu, shade(mix(torso_col, (255, 255, 255), 0.45), 0.9))

    # --- front arm + weapon ---
    arm_col = armor if armor else cloth
    handF = limb(shF, pose["armF"], pose["elbF"], upper_arm, fore_arm,
                 8.5 * hu * bulk, arm_col, shade(arm_col, 0.82))
    circle(surf, handF[0], handF[1], 4.6 * hu, skin if kind != "skeleton" else shade(skin, 0.9))

    if state == "drink":
        fl = (handF[0], handF[1])
        flask(surf, fl[0], fl[1], 15 * hu)
    elif spec["shield"] and state in ("block", "idle", "walk"):
        if state == "block":
            sx_ = handB[0] + facing * 6 * hu
            draw_shield(surf, sx_, handB[1] + 8 * hu, spec, hu)
        draw_weapon(surf, handF, pose["wpn"], facing, spec, t)
    else:
        draw_weapon(surf, handF, pose["wpn"], facing, spec, t, glow_tip=cast_glow)

    # --- head ---
    _head(surf, kind, spec, head, head_r, facing, state, t, hu, flash)
    if cast_glow and spec["weapon"] in ("cross_staff", "staff_orb", "none"):
        d = _dir(pose["wpn"], facing)
        tip = (handF[0] + d[0] * _weapon_len(spec) * 0.9,
               handF[1] + d[1] * _weapon_len(spec) * 0.9)
        if spec["weapon"] == "none":
            tip = handF
        draw_glow(surf, tip[0], tip[1], 90, (255, 210, 120) if kind in ("jesus", "buddha", "bach") else (180, 120, 255))


def _head(surf, kind, spec, head, r, facing, state, t, hu, flash):
    hg = spec["headgear"]
    skin = spec["skin"]
    hx, hy = head
    # back hair / hood mass
    if hg == "hood":
        poly(surf, [(hx - facing * r * 0.95, hy + r * 0.55),
                    (hx - facing * r * 0.55, hy - r * 1.05),
                    (hx + facing * r * 0.45, hy - r * 1.12),
                    (hx + facing * r * 0.95, hy + r * 0.2),
                    (hx + facing * r * 0.55, hy + r * 0.75),
                    (hx - facing * r * 0.4, hy + r * 0.8)], shade(spec["cloth"], 0.85))
    if hg == "skull":
        # cranium
        ell(surf, (hx - r * 1.02, hy - r * 1.15, r * 2.04, r * 2.15), skin)
        # jaw
        poly(surf, [(hx - r * 0.72, hy + r * 0.55), (hx + r * 0.72, hy + r * 0.55),
                    (hx + r * 0.55, hy + r * 1.02), (hx - r * 0.55, hy + r * 1.02)], shade(skin, 0.92))
        # eye sockets
        for sgn in (-1, 1):
            ex = hx + sgn * r * 0.38 + facing * r * 0.1
            ell(surf, (ex - r * 0.24, hy - r * 0.18, r * 0.48, r * 0.55), (18, 16, 20))
            if not flash:
                circle(surf, ex, hy + r * 0.08, r * 0.1, spec["eye"])
        # nose + teeth
        poly(surf, [(hx + facing * r * 0.08, hy + r * 0.18), (hx - facing * r * 0.05, hy + r * 0.42),
                    (hx + facing * r * 0.2, hy + r * 0.44)], (40, 36, 40))
        for i in range(4):
            tx = hx - r * 0.42 + i * r * 0.28
            seg_line(surf, (tx, hy + r * 0.62), (tx, hy + r * 0.92), 1.6 * hu, (70, 64, 58))
        return
    # normal head
    circle(surf, hx, hy, r, skin)
    if kind == "buddha":
        circle(surf, hx, hy - r * 0.95, r * 0.42, skin)  # ushnisha
        for sgn in (-1, 1):
            ell(surf, (hx + sgn * r * 0.86 - r * 0.16, hy - r * 0.1, r * 0.32, r * 0.85), shade(skin, 0.92))
    # ears / hair top-back
    if hg == "wig":
        for sgn in (-1, 1):
            ell(surf, (hx + sgn * r * 0.82 - r * 0.34, hy - r * 0.95, r * 0.68, r * 1.5), spec["hair"])
        ell(surf, (hx - r * 0.95, hy - r * 1.25, r * 1.9, r * 0.9), spec["hair"])
    elif hg == "jester":
        for sgn, tilt in ((-1, -0.7), (0, 0.0), (1, 0.7)):
            bx = hx + sgn * r * 0.55
            tip = (bx + tilt * r * 0.7 + facing * r * 0.2, hy - r * 1.45)
            poly(surf, [(bx - r * 0.34, hy - r * 0.55), (bx + r * 0.34, hy - r * 0.55), tip],
                 spec["cloth2"] if sgn != 0 else spec["cloth"])
            circle(surf, tip[0], tip[1], r * 0.16, spec["accent"])
        ell(surf, (hx - r * 0.8, hy - r * 0.95, r * 1.6, r * 0.55), spec["cloth"])
    elif hg == "turban":
        ell(surf, (hx - r * 1.0, hy - r * 1.28, r * 2.0, r * 0.85), spec["hair"])
        ell(surf, (hx - r * 0.8, hy - r * 1.45, r * 1.6, r * 0.6), shade(spec["hair"], 1.06))
        circle(surf, hx + facing * r * 0.3, hy - r * 0.85, r * 0.16, spec["cloth"])
    elif hg == "helm":
        poly(surf, [(hx - r * 0.98, hy + r * 0.35), (hx - r * 0.8, hy - r * 0.85),
                    (hx + r * 0.55, hy - r * 1.1), (hx + r * 0.98, hy - r * 0.2),
                    (hx + r * 0.7, hy + r * 0.45), (hx - r * 0.3, hy + r * 0.5)],
             spec["armor"] or shade(spec["cloth"], 1.2))
        # plume
        wave = math.sin(t * 3.0) * r * 0.08
        poly(surf, [(hx - facing * r * 0.2, hy - r * 1.05),
                    (hx - facing * r * 1.15, hy - r * 1.35 + wave),
                    (hx - facing * r * 0.85, hy - r * 0.75),
                    (hx + facing * r * 0.1, hy - r * 0.95)], spec["hair"])
    elif hg == "hood":
        # hood opening shade
        ell(surf, (hx - r * 0.62, hy - r * 0.72, r * 1.24, r * 1.44), shade(spec["cloth"], 0.55))
        circle(surf, hx, hy, r * 0.82, skin)
    else:
        # hair cap
        poly(surf, [(hx - r * 0.98, hy + r * 0.15), (hx - r * 0.75, hy - r * 0.9),
                    (hx + r * 0.5, hy - r * 1.08), (hx + r * 0.98, hy - r * 0.25),
                    (hx + r * 0.6, hy + r * 0.1), (hx, hy - r * 0.45),
                    (hx - r * 0.7, hy - r * 0.1)], spec["hair"])
    if hg == "crown":
        y0 = hy - r * 0.95
        poly(surf, [(hx - r * 0.85, y0 + r * 0.3), (hx - r * 0.85, y0 - r * 0.45),
                    (hx - r * 0.4, y0 - r * 0.05), (hx, y0 - r * 0.55),
                    (hx + r * 0.4, y0 - r * 0.05), (hx + r * 0.85, y0 - r * 0.45),
                    (hx + r * 0.85, y0 + r * 0.3)], spec["accent"])
        circle(surf, hx, y0 + r * 0.05, r * 0.14, spec["cloth2"])
    if hg == "halo":
        draw_glow(surf, hx, hy - r * 1.55, 130 * hu, (255, 214, 110))
        # ring of beads
        for i in range(14):
            a = i / 14 * math.tau
            circle(surf, hx + math.cos(a) * r * 1.05, hy - r * 1.55 + math.sin(a) * r * 0.34,
                   r * 0.13, (255, 222, 130))
    if hg == "beard":
        poly(surf, [(hx - r * 0.75, hy + r * 0.25), (hx + r * 0.75, hy + r * 0.25),
                    (hx + r * 0.4, hy + r * 1.5), (hx - r * 0.4, hy + r * 1.5)], spec["hair"])
    # face (skip upper face if hood opening redrawn it)
    closed = kind == "buddha"
    for sgn in (-1, 1):
        ex = hx + sgn * r * 0.36 + facing * r * 0.14
        ey = hy - r * 0.08
        if closed:
            seg_line(surf, (ex - r * 0.16, ey), (ex + r * 0.16, ey + r * 0.05), 2 * hu, spec["eye"])
        else:
            ell(surf, (ex - r * 0.11, ey - r * 0.16, r * 0.22, r * 0.3), spec["eye"])
            if not flash:
                circle(surf, ex + r * 0.03, ey - r * 0.08, r * 0.05, (255, 252, 240))
    # mouth
    seg_line(surf, (hx + facing * r * 0.16 - r * 0.14, hy + r * 0.42),
             (hx + facing * r * 0.16 + r * 0.14, hy + r * 0.42), 1.8 * hu, shade(skin, 0.55))


def flask(surf, x, y, s):
    """Estus flask drawn at hand position, size s."""
    body = [(x - s * 0.42, y + s * 0.1), (x + s * 0.42, y + s * 0.1),
            (x + s * 0.34, y + s * 0.68), (x - s * 0.34, y + s * 0.68)]
    poly(surf, body, (214, 120, 36))
    poly(surf, [(x - s * 0.3, y), (x + s * 0.3, y), (x + s * 0.2, y + s * 0.4), (x - s * 0.2, y + s * 0.4)],
         (244, 164, 60))
    pygame.draw.rect(surf, (90, 64, 38), (int(x - s * 0.16), int(y - s * 0.32), int(s * 0.32), int(s * 0.34)))
    circle(surf, x - s * 0.14, y + s * 0.28, s * 0.07, (255, 230, 170))
    draw_glow(surf, x, y + s * 0.3, s * 4.2, (255, 160, 60), alpha=120)


# --------------------------------------------------------------------------
# backdrops + floor + props
# --------------------------------------------------------------------------

THEMES = {
    "crypt": dict(sky_top=(24, 32, 48), sky_bot=(8, 10, 18), far=(20, 26, 40), mid=(30, 38, 56),
                  near=(38, 46, 68), floor_top=(52, 58, 78), floor_bot=(20, 22, 34),
                  accent=(186, 52, 62), glow=(255, 170, 70), fog=(120, 132, 168), moon=(210, 222, 240)),
    "flood": dict(sky_top=(16, 44, 52), sky_bot=(6, 20, 26), far=(14, 36, 42), mid=(20, 50, 56),
                  near=(26, 62, 66), floor_top=(40, 72, 74), floor_bot=(12, 28, 32),
                  accent=(222, 182, 96), glow=(255, 196, 96), fog=(110, 160, 158), moon=(196, 226, 214)),
    "cathedral": dict(sky_top=(34, 26, 48), sky_bot=(12, 10, 22), far=(30, 24, 46), mid=(42, 34, 62),
                      near=(52, 42, 76), floor_top=(64, 54, 84), floor_bot=(24, 20, 36),
                      accent=(216, 176, 88), glow=(255, 190, 90), fog=(140, 120, 170), moon=(226, 214, 200)),
    "castle": dict(sky_top=(40, 26, 32), sky_bot=(14, 10, 16), far=(36, 24, 32), mid=(50, 34, 40),
                   near=(62, 42, 48), floor_top=(72, 56, 60), floor_bot=(26, 20, 26),
                   accent=(198, 44, 54), glow=(255, 156, 64), fog=(150, 110, 116), moon=(240, 205, 180)),
}


def _hash(a, b):
    v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - math.floor(v)


def draw_backdrop(surf, theme_name, cam_x, time, seed=0):
    th = THEMES[theme_name]

    def off(f):
        return -int((cam_x * f) % 1600)

    vgrad(surf, (0, 0, W, H), th["sky_top"], th["sky_bot"], bands=36)
    # moon + halo
    mx = 980 - int((cam_x * 0.06) % 500)
    my = 84
    draw_glow(surf, mx, my, 460, th["moon"], alpha=150)
    circle(surf, mx, my, 44, th["moon"])
    circle(surf, mx - 12, my - 8, 9, shade(th["moon"], 0.88))
    circle(surf, mx + 16, my + 12, 6, shade(th["moon"], 0.9))

    # far skyline (factor .18): towers/ruins silhouette
    base_y = GROUND_Y - 120
    pts = []
    x = off(0.18)
    rng_idx = int(cam_x * 0.18 // 1600)
    while x < W + 200:
        seg_w = 300 + _hash(rng_idx, seed) * 220
        pts.append((x, base_y))
        pts.append((x, base_y - 90 - _hash(rng_idx, 3) * 150))
        pts.append((x + seg_w * 0.3, base_y - 130 - _hash(rng_idx, 5) * 160))
        pts.append((x + seg_w * 0.55, base_y - 60 - _hash(rng_idx, 7) * 60))
        pts.append((x + seg_w, base_y))
        x += seg_w
        rng_idx += 1
    if pts:
        poly(surf, pts + [(W, base_y + 140), (0, base_y + 140)], th["far"])

    # mid architecture (factor .45): repeating bays with arches & lit windows
    bay = 340
    start = int(cam_x * 0.45 // bay)
    for i in range(start - 1, start + int(W / bay) + 3):
        bx = i * bay - cam_x * 0.45
        top = 130 + _hash(i, seed + 4) * 30
        # wall slab
        poly(surf, [(bx, GROUND_Y), (bx, top), (bx + bay - 26, top), (bx + bay - 26, GROUND_Y)], th["mid"])
        # arch opening (dark) with lighter frame
        ax = bx + bay * 0.28
        aw = bay * 0.44
        ah = GROUND_Y - top - 36
        poly(surf, arch_poly(ax - 7, GROUND_Y, aw + 14, ah + 8), shade(th["mid"], 1.22))
        poly(surf, arch_poly(ax, GROUND_Y, aw, ah), shade(th["mid"], 0.42))
        # cornice line on slab top
        pygame.draw.rect(surf, shade(th["mid"], 1.18), (int(bx), int(top), int(bay - 26), 7))
        if theme_name == "cathedral" and _hash(i, 31) > 0.55:
            rcx = bx + bay * 0.5
            rcy = top + 92
            circle(surf, rcx, rcy, 34, shade(th["mid"], 0.4))
            circle(surf, rcx, rcy, 26, mix(th["glow"], (255, 240, 200), 0.35))
            for k in range(6):
                a = k / 6 * math.tau
                seg_line(surf, (rcx, rcy), (rcx + math.cos(a) * 26, rcy + math.sin(a) * 26), 3, shade(th["mid"], 0.5))
            draw_glow(surf, rcx, rcy, 130, th["glow"], alpha=100)
        # banners on some bays
        if _hash(i, 9) > 0.45:
            sway = math.sin(time * 1.6 + i) * 3
            bxx = bx + 24
            poly(surf, [(bxx, top + 16), (bxx + 34, top + 16),
                        (bxx + 34, top + 118 + sway), (bxx + 17, top + 104 + sway),
                        (bxx, top + 118 + sway)], shade(th["accent"], 0.8))
            # lit windows
        for wy in (0.25, 0.45):
            if _hash(i, int(wy * 100)) > 0.5:
                wx = bx + bay * (0.12 + _hash(i, int(wy * 50)) * 0.6)
                wyy = top + (GROUND_Y - top) * wy
                pygame.draw.rect(surf, mix(th["glow"], (255, 240, 200), 0.4),
                                 (int(wx), int(wyy), 10, 16))
                draw_glow(surf, wx + 5, wyy + 8, 54, th["glow"], alpha=110)

    # cathedral god-rays
    if theme_name == "cathedral":
        for i in range(3):
            rx = ((i * 520 + 200 - cam_x * 0.3) % (W + 500)) - 200
            pts = [(rx, 40), (rx + 130, 40), (rx + 330, GROUND_Y), (rx + 40, GROUND_Y)]
            tmp = pygame.Surface((W, H), pygame.SRCALPHA)
            poly(tmp, pts, (255, 230, 170, 44))
            surf.blit(tmp, (0, 0))

    # near pillars (factor .78) + torches
    spacing = 520
    start = int(cam_x * 0.78 // spacing)
    for i in range(start - 1, start + int(W / spacing) + 3):
        px = i * spacing - cam_x * 0.78
        pw = 66
        vgrad(surf, (int(px), 60, pw, GROUND_Y - 40), shade(th["near"], 1.08), shade(th["near"], 0.55), bands=10)
        pygame.draw.rect(surf, shade(th["near"], 1.22), (int(px - 5), 52, pw + 10, 16))
        pygame.draw.rect(surf, shade(th["near"], 0.4), (int(px), int(GROUND_Y - 60), pw, 22))
        # torch on pillar
        if _hash(i, 21) > 0.3:
            tx = px + pw / 2
            ty = 300 + _hash(i, 7) * 40
            torch(surf, tx, ty, 1.0, time, i * 3 + seed, th)


def torch(surf, x, y, s, time, seed, th):
    draw_glow(surf, x, y - 16 * s, 170 * s * (1 + 0.05 * math.sin(time * 9 + seed)), th["glow"], alpha=170)
    seg_line(surf, (x, y + 14 * s), (x, y - 4 * s), 5 * s, (52, 40, 30))
    fl = math.sin(time * 13 + seed * 7) * 2.4 * s
    pts = [(x - 8 * s, y - 2 * s), (x - 3 * s, y - 18 * s + fl), (x + 1 * s, y - 11 * s),
           (x + 4 * s, y - 26 * s + fl), (x + 8 * s, y - 2 * s)]
    poly(surf, pts, (240, 116, 30))
    pts2 = [(x - 3 * s, y - 2 * s), (x + 1 * s, y - 14 * s + fl), (x + 4 * s, y - 2 * s)]
    poly(surf, pts2, (252, 202, 84))


def draw_floor(surf, theme_name, cam_x, time, seed=0, level_w=4000):
    th = THEMES[theme_name]
    vgrad(surf, (0, GROUND_Y, W, H - GROUND_Y), th["floor_top"], th["floor_bot"], bands=14)
    # top edge highlight
    pygame.draw.line(surf, shade(th["floor_top"], 1.35), (0, GROUND_Y + 1), (W, GROUND_Y + 1), 2)
    # slab joints (world space)
    jx = -int(cam_x % 170)
    shade_flip = int(cam_x // 170) % 2
    for i, xx in enumerate(range(jx, W + 170, 170)):
        t = (i + shade_flip) % 2
        pygame.draw.line(surf, shade(th["floor_top"], 0.52), (xx, GROUND_Y + 3), (xx - 26, H), 2)
        if t == 0:
            pygame.draw.line(surf, shade(th["floor_top"], 1.12), (0, 0), (0, 0), 0)
    # horizontal slab seams
    for yy, f in ((GROUND_Y + 16, 0.8), (GROUND_Y + 38, 0.66), (GROUND_Y + 66, 0.55)):
        pygame.draw.line(surf, shade(th["floor_top"], f), (0, yy), (W, yy), 2)
    # scattered detail per world chunk
    start = int(cam_x // 260)
    for i in range(start - 1, start + 8):
        rng = random.Random(i * 91 + seed)
        bx = i * 260 - cam_x
        for _ in range(3):
            dx = rng.random() * 240
            dy = rng.random() * 60
            r = 2 + rng.random() * 5
            ell(surf, (bx + dx - r, GROUND_Y + 8 + dy, r * 2, r * 1.1), shade(th["floor_top"], 0.8 + rng.random() * 0.3))
        # cracks
        if rng.random() > 0.45:
            cx0 = bx + rng.random() * 220
            pts = [(cx0, GROUND_Y + 6)]
            cxp, cyp = cx0, GROUND_Y + 6
            for _ in range(4):
                cxp += rng.uniform(-14, 18)
                cyp += rng.uniform(3, 9)
                pts.append((cxp, cyp))
            for a_, b_ in zip(pts, pts[1:]):
                seg_line(surf, a_, b_, 1.6, shade(th["floor_top"], 0.5))
        # grass tufts / rubble on surface
        for _ in range(2):
            gx = bx + rng.random() * 240
            if theme_name == "flood":
                seg_line(surf, (gx, GROUND_Y + 2), (gx + rng.uniform(-3, 3), GROUND_Y - 8 - rng.random() * 6),
                         2, shade(th["floor_top"], 1.35))
            else:
                for k in range(3):
                    seg_line(surf, (gx + k * 3 - 3, GROUND_Y + 2),
                             (gx + k * 4 - 4 + math.sin(time * 0 + k) * 0, GROUND_Y - 6 - (k % 2) * 4),
                             2, shade(th["floor_top"], 1.25))
    if theme_name == "flood":
        # water sheen band
        for i in range(26):
            wx = (i * 137 + int(time * 22) + seed * 40) % W
            wy = GROUND_Y + 14 + _hash(i, seed) * 60
            seg_line(surf, (wx, wy), (wx + 14 + _hash(i, 5) * 22, wy), 2, (140, 200, 190))
    # drifting ground fog
    fog_surf = pygame.Surface((W, 90), pygame.SRCALPHA)
    for i in range(90):
        a = int(46 * math.sin(math.pi * i / 90))
        pygame.draw.line(fog_surf, th["fog"] + (a,), (0, i), (W, i))
    surf.blit(fog_surf, (0, GROUND_Y - 26))


def draw_centerpiece(surf, kind, cx, ground_y, time, seed=0):
    """Arena backdrop feature at world center screen-x cx."""
    if kind == "jesus":
        # altar + glowing cross
        pygame.draw.rect(surf, (96, 78, 58), (int(cx - 90), int(ground_y - 46), 180, 46))
        pygame.draw.rect(surf, (120, 100, 74), (int(cx - 90), int(ground_y - 52), 180, 10))
        draw_glow(surf, cx, ground_y - 190, 340, (255, 205, 105), alpha=150)
        seg_line(surf, (cx, ground_y - 300), (cx, ground_y - 80), 14, (196, 140, 60))
        seg_line(surf, (cx, ground_y - 300), (cx, ground_y - 80), 7, (255, 220, 140))
        seg_line(surf, (cx - 52, ground_y - 238), (cx + 52, ground_y - 238), 14, (196, 140, 60))
        seg_line(surf, (cx - 52, ground_y - 238), (cx + 52, ground_y - 238), 7, (255, 220, 140))
        for sx in (-120, 120):
            draw_glow(surf, cx + sx, ground_y - 60, 120, (255, 170, 70), alpha=140)
    elif kind == "buddha":
        # halo disc directly behind the seated figure's head
        hy = ground_y - 168
        draw_glow(surf, cx, hy, 340, (255, 196, 90), alpha=110)
        tmp = pygame.Surface((240, 180), pygame.SRCALPHA)
        pygame.draw.ellipse(tmp, (248, 196, 94, 105), (8, 12, 224, 156))
        pygame.draw.ellipse(tmp, (255, 222, 142, 115), (8, 12, 224, 156), 5)
        pygame.draw.ellipse(tmp, (255, 228, 158, 55), (34, 34, 172, 112))
        surf.blit(tmp, (int(cx - 120), int(hy - 90)))
        for i in range(36):
            a = i / 36 * math.tau + time * 0.04
            x = cx + math.cos(a) * 112
            y = hy + math.sin(a) * 82
            circle(surf, x, y, 3, (255, 220, 130))
        # lotus pedestal: pointed petals row
        ell(surf, (cx - 128, ground_y - 18, 256, 30), (140, 72, 34))
        for i in range(6):
            px = cx - 108 + i * 43
            base = ground_y - 14
            poly(surf, [(px - 24, base), (px - 8, base - 30), (px, base - 38),
                        (px + 8, base - 30), (px + 24, base)], (196, 106, 50))
        poly(surf, [(cx - 24, ground_y - 10), (cx, ground_y - 52), (cx + 24, ground_y - 10)],
             (214, 122, 58))
    elif kind == "bach":
        # organ pipes wall
        for i in range(9):
            px = cx - 240 + i * 60
            ph = 300 - abs(i - 4) * 34
            vgrad(surf, (int(px), int(ground_y - ph), 42, ph), (196, 178, 132), (120, 102, 70), bands=8)
            ell(surf, (int(px), int(ground_y - ph - 8), 42, 16), (88, 74, 50))
        pygame.draw.rect(surf, (104, 84, 56), (int(cx - 270), int(ground_y - 30), 540, 30))
    elif kind == "omid":
        # throne
        draw_glow(surf, cx, ground_y - 200, 420, (255, 90, 70), alpha=110)
        poly(surf, [(cx - 78, ground_y), (cx - 78, ground_y - 250), (cx - 40, ground_y - 292),
                    (cx + 40, ground_y - 292), (cx + 78, ground_y - 250), (cx + 78, ground_y)],
             (44, 32, 42))
        poly(surf, [(cx - 52, ground_y - 8), (cx - 52, ground_y - 196), (cx + 52, ground_y - 196),
                    (cx + 52, ground_y - 8)], (66, 26, 36))
        circle(surf, cx - 58, ground_y - 258, 17, (44, 32, 42))
        circle(surf, cx + 58, ground_y - 258, 17, (44, 32, 42))
        circle(surf, cx, ground_y - 300, 10, (232, 192, 92))
        # steps
        pygame.draw.rect(surf, (70, 58, 66), (int(cx - 110), int(ground_y - 16), 220, 16))
        pygame.draw.rect(surf, (82, 68, 76), (int(cx - 84), int(ground_y - 32), 168, 16))


def draw_bonfire_prop(surf, x, ground_y, time, seed=0):
    draw_glow(surf, x, ground_y - 34, 280, (255, 150, 60), alpha=190)
    # stones
    for i in range(8):
        a = i / 8 * math.tau
        sx = x + math.cos(a) * 34
        sy = ground_y - 4 + math.sin(a) * 7
        ell(surf, (sx - 11, sy - 7, 22, 14), (120, 112, 100) if i % 2 else (96, 90, 82))
    # logs
    seg_line(surf, (x - 28, ground_y - 2), (x + 16, ground_y - 20), 9, (96, 64, 38))
    seg_line(surf, (x + 28, ground_y - 2), (x - 14, ground_y - 20), 9, (78, 50, 30))
    # coiled sword
    seg_line(surf, (x + 6, ground_y - 66), (x + 10, ground_y - 18), 5, (205, 212, 228))
    seg_line(surf, (x - 6, ground_y - 68), (x + 18, ground_y - 68), 5, (222, 180, 88))
    fl = math.sin(time * 11 + seed) * 4
    pts = [(x - 20, ground_y - 6), (x - 10, ground_y - 44 + fl), (x - 1, ground_y - 28),
           (x + 6, ground_y - 64 + fl), (x + 13, ground_y - 34), (x + 21, ground_y - 8)]
    poly(surf, pts, (242, 116, 30))
    pts2 = [(x - 10, ground_y - 8), (x - 2, ground_y - 36 + fl), (x + 5, ground_y - 14)]
    poly(surf, pts2, (252, 198, 76))


def draw_chest(surf, x, ground_y, opened=False):
    draw_shadow(surf, x, ground_y + 4, 96, 130)
    vgrad(surf, (int(x - 42), int(ground_y - 34), 84, 34), (140, 98, 58), (96, 64, 38), bands=6)
    # lid
    if opened:
        poly(surf, [(x - 42, ground_y - 34), (x + 42, ground_y - 34),
                    (x + 30, ground_y - 52), (x - 30, ground_y - 52)], (110, 74, 44))
    else:
        ell(surf, (x - 42, ground_y - 52, 84, 22), (128, 88, 52))
    for bx in (-30, 0, 30):
        pygame.draw.rect(surf, (52, 40, 30), (int(x + bx - 4), int(ground_y - 36), 8, 36))
    if not opened:
        pygame.draw.rect(surf, (222, 180, 88), (int(x - 6), int(ground_y - 34), 12, 14))
        circle(surf, x, ground_y - 27, 3, (60, 44, 28))


def draw_fog_gate(surf, x, ground_y, time, seed=0, locked=False):
    # stone arch
    poly(surf, [(x - 62, ground_y), (x - 62, ground_y - 210), (x - 30, ground_y - 258),
                (x + 30, ground_y - 258), (x + 62, ground_y - 210), (x + 62, ground_y)],
         (56, 58, 72))
    poly(surf, arch_poly(x - 44, ground_y, 88, 222), (30, 32, 44))
    # rolling fog inside
    fog_col = (214, 222, 232) if not locked else (110, 170, 205)
    for i in range(9):
        fx = x + math.sin(time * 0.7 + i * 1.9 + seed) * 16
        fy = ground_y - 30 - (i % 3) * 58 - math.sin(time * 1.3 + i) * 8
        draw_glow(surf, fx, fy, 150, fog_col, alpha=110)
    poly(surf, arch_poly(x - 40, ground_y, 80, 200), shade(fog_col, 0.92))
    tmp = pygame.Surface((84, 210), pygame.SRCALPHA)
    for i in range(210):
        a = int(120 * math.sin(math.pi * (1 - i / 210)))
        pygame.draw.line(tmp, fog_col + (a,), (0, i), (84, i))
    surf.blit(tmp, (int(x - 42), int(ground_y - 222)))
    draw_glow(surf, x, ground_y - 110, 240, fog_col, alpha=90)


def draw_doorway(surf, x, ground_y, flip_light=False):
    poly(surf, [(x - 52, ground_y), (x - 52, ground_y - 190), (x - 20, ground_y - 230),
                (x + 20, ground_y - 230), (x + 52, ground_y - 190), (x + 52, ground_y)],
         (48, 50, 62))
    poly(surf, arch_poly(x - 36, ground_y, 72, 198), (18, 18, 26))
    draw_glow(surf, x, ground_y - 90, 170, (255, 190, 110), alpha=100)
