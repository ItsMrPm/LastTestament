"""First-person corridor painter: one-point-perspective dungeon views drawn
procedurally per floor theme (blue crypt, flooded halls, cathedral, castle),
plus boss-arena backdrops. Everything is posterized pixel shading."""
import math
import random

import pygame

import art

VW, VH = 960, 540
VP = (480, 252)
BW = (312, 108, 648, 392)  # back wall rect (x0,y0,x1,y1) in corridor view

THEMES = {
    "crypt": dict(wall=(94, 100, 128), dark=(58, 62, 86), light=(132, 138, 166),
                  trim=(178, 44, 56), floor_a=(50, 54, 78), floor_b=(66, 70, 98),
                  ceil=(42, 44, 62), fog=(104, 112, 148), glow=(255, 170, 60)),
    "flood": dict(wall=(66, 98, 106), dark=(40, 64, 76), light=(100, 134, 140),
                  trim=(240, 200, 110), floor_a=(44, 72, 84), floor_b=(58, 88, 100),
                  ceil=(34, 54, 66), fog=(96, 132, 142), glow=(255, 190, 90)),
    "cathedral": dict(wall=(106, 90, 122), dark=(66, 54, 86), light=(144, 124, 162),
                      trim=(214, 174, 84), floor_a=(60, 50, 78), floor_b=(76, 64, 96),
                      ceil=(48, 40, 66), fog=(124, 106, 152), glow=(255, 180, 80)),
    "castle": dict(wall=(82, 70, 78), dark=(50, 40, 50), light=(114, 98, 106),
                   trim=(196, 42, 48), floor_a=(54, 46, 54), floor_b=(70, 58, 66),
                   ceil=(36, 30, 42), fog=(114, 86, 98), glow=(255, 150, 50)),
}

_glow_cache = {}
_vignette = None


def glow_sprite(size, color):
    k = (size, color)
    if k not in _glow_cache:
        _glow_cache[k] = art.make_glow(size, color)
    return _glow_cache[k]


def vignette():
    global _vignette
    if _vignette is None:
        _vignette = art.make_vignette(VW, VH)
    return _vignette


def _shade(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col[:3])


def _hash(a, b):
    v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
    return v - math.floor(v)


def _lerp(a, b, t):
    return a + (b - a) * t


def _poly(surf, col, pts):
    pygame.draw.polygon(surf, col, [(int(x), int(y)) for x, y in pts])


def _banded_wall(surf, pts, theme, seed, horizontal=False):
    """Base fill + posterized depth bands + brick courses."""
    if pts:
        _poly(surf, theme["wall"], pts)
    # depth shading: darker toward the back (handled by caller via overlay),
    # here add brick courses
    x0, y0, x1, y1 = BW
    if horizontal:  # back wall
        rows = 9
        for i in range(1, rows):
            y = int(_lerp(y1, y0, i / rows))
            pygame.draw.line(surf, theme["dark"], (x0, y), (x1, y), 2)
        for r in range(rows):
            ytop = int(_lerp(y1, y0, r / rows))
            ybot = int(_lerp(y1, y0, (r + 1) / rows))
            off = (r % 2) * 28
            bx = x0 - 56 + off
            while bx < x1:
                f = 0.92 + _hash(bx + seed, r * 7) * 0.16
                cx0, cx1 = max(bx, x0), min(bx + 54, x1)
                if cx1 > cx0:
                    pygame.draw.rect(surf, _shade(theme["wall"], f), (cx0, ytop + 2, cx1 - cx0, max(2, ybot - ytop - 3)))
                    if bx >= x0:
                        pygame.draw.line(surf, theme["dark"], (bx, ytop), (bx, ybot), 2)
                bx += 56


def _side_wall(surf, theme, side, seed):
    """side: -1 left, +1 right. Trapezoid wall with converging brick courses."""
    x0, y0, x1, y1 = BW
    sx = 0 if side < 0 else VW
    bx = x0 if side < 0 else x1
    pts = [(sx, 0), (sx, VH), (bx, y1), (bx, y0)]
    _poly(surf, theme["wall"], pts)
    # depth bands (posterized): darker near back wall
    for i, (d0, d1, f) in enumerate([(0.0, 0.22, 1.0), (0.22, 0.45, 0.92), (0.45, 0.68, 0.84), (0.68, 0.88, 0.76), (0.88, 1.0, 0.68)]):
        p00 = (_lerp(sx, bx, d0), _lerp(0, y0, d0))
        p01 = (_lerp(sx, bx, d0), _lerp(VH, y1, d0))
        p10 = (_lerp(sx, bx, d1), _lerp(0, y0, d1))
        p11 = (_lerp(sx, bx, d1), _lerp(VH, y1, d1))
        _poly(surf, _shade(theme["wall"], f), [p00, p10, p11, p01])
    # brick courses converging to VP
    courses = 8
    for k in range(1, courses):
        t = k / courses
        y_front = _lerp(VH, VP[1], t)
        y_back = _lerp(y1, VP[1] + (y1 - VP[1]) * 0.35, t)
        pygame.draw.line(surf, theme["dark"], (sx, y_front), (bx, y_back), 2)
        y_front2 = _lerp(0, VP[1], t)
        y_back2 = _lerp(y0, VP[1], t)
        pygame.draw.line(surf, theme["dark"], (sx, y_front2), (bx, y_back2), 2)
    # vertical joints (short segments within each course band)
    def y_at(d, t, top):
        if top:
            return _lerp(_lerp(0, VP[1], t), _lerp(y0, VP[1], t), d)
        return _lerp(_lerp(VH, VP[1], t), _lerp(y1, VP[1], t), d)
    for d in (0.16, 0.34, 0.52, 0.70, 0.86):
        for k in range(courses):
            t0, t1 = k / courses, (k + 1) / courses
            off = 0.05 if k % 2 else 0.0
            dd = min(0.98, d + off)
            xa = _lerp(sx, bx, dd)
            pygame.draw.line(surf, theme["dark"], (xa, y_at(dd, t0, False)), (xa, y_at(dd, t1, False)), 2)
            pygame.draw.line(surf, theme["dark"], (xa, y_at(dd, t0, True)), (xa, y_at(dd, t1, True)), 2)
    # per-brick shade variation
    rng = random.Random(seed)
    for _ in range(26):
        d = rng.random()
        k = rng.randrange(courses)
        t0, t1 = k / courses, (k + 1) / courses
        dd = min(0.97, d + rng.uniform(0, 0.06))
        xa = _lerp(sx, bx, dd)
        xb = _lerp(sx, bx, min(1.0, dd + 0.09))
        ya = _lerp(_lerp(VH, VP[1], t0), _lerp(y1, VP[1], t0), dd)
        yb = _lerp(_lerp(VH, VP[1], t1), _lerp(y1, VP[1], t1), dd)
        yb2 = _lerp(_lerp(VH, VP[1], t1), _lerp(y1, VP[1], t1), min(1.0, dd + 0.09))
        ya2 = _lerp(_lerp(VH, VP[1], t0), _lerp(y1, VP[1], t0), min(1.0, dd + 0.09))
        f = rng.uniform(0.96, 1.05) * (1.0 - 0.32 * dd)
        _poly(surf, _shade(theme["wall"], f), [(xa, ya), (xb, ya2), (xb, yb2), (xa, yb)])


def _opening(surf, theme, side):
    """Dark doorway recess on a side wall."""
    x0, y0, x1, y1 = BW
    sx = 0 if side < 0 else VW
    bx = x0 if side < 0 else x1
    d0, d1 = 0.30, 0.78
    def top(d):
        return (_lerp(sx, bx, d), _lerp(0, y0, d))
    def bot(d):
        return (_lerp(sx, bx, d), _lerp(VH, y1, d))
    a, b, c, dd = top(d0), top(d1), bot(d1), bot(d0)
    mid_top = ((_lerp(sx, bx, (d0 + d1) / 2)), _lerp(0, y0, (d0 + d1) / 2) - 14)
    pts = [a, mid_top, b, c, dd]
    _poly(surf, _shade(theme["dark"], 0.8), pts)
    _poly(surf, _shade(theme["wall"], 0.75), [a, mid_top, b, ((a[0] + b[0]) / 2, _lerp(a[1], b[1], 0.5) + 26)])
    # inner edge highlight on far side
    pygame.draw.line(surf, theme["trim"], mid_top, b, 3)
    pygame.draw.line(surf, theme["trim"], b, c, 3)


def _arch(surf, cx, base_y, w, h, col):
    x0 = int(cx - w / 2)
    pygame.draw.rect(surf, col, (x0, int(base_y - h + w / 2), w, int(h - w / 2)))
    pygame.draw.circle(surf, col, (int(cx), int(base_y - h + w / 2)), w // 2)


def _torch(surf, x, y, s, time, seed, theme):
    # bracket
    pygame.draw.rect(surf, (30, 26, 24), (int(x - 3 * s), int(y), int(6 * s), int(16 * s)))
    pygame.draw.rect(surf, theme["dark"], (int(x - 6 * s), int(y - 4 * s), int(12 * s), int(8 * s)))
    fl = math.sin(time * 13 + seed * 7) * 2.2 * s
    pts = [(x - 7 * s, y - 4 * s), (x - 3 * s, y - 18 * s + fl), (x + 1 * s, y - 12 * s),
           (x + 4 * s, y - 24 * s + fl), (x + 7 * s, y - 6 * s), (x + 3 * s, y - 2 * s)]
    _poly(surf, (242, 116, 30), pts)
    pts2 = [(x - 3 * s, y - 4 * s), (x + 1 * s, y - 14 * s + fl), (x + 4 * s, y - 4 * s)]
    _poly(surf, (252, 200, 80), pts2)
    g = glow_sprite(int(150 * s), theme["glow"])
    surf.blit(g, (int(x - g.get_width() // 2), int(y - 14 * s - g.get_height() // 2)))


def _banner(surf, x, y, w, h, theme, time, seed):
    sway = int(math.sin(time * 1.8 + seed) * 3)
    trim = theme["trim"]
    pts = [(x, y), (x + w, y), (x + w, y + h - 12 + sway), (x + w // 2, y + h - 22 + sway), (x, y + h - 12 + sway)]
    _poly(surf, _shade(trim, 0.85), pts)
    _poly(surf, trim, [(x + 3, y + 3), (x + w - 3, y + 3), (x + w - 3, y + h - 16 + sway), (x + w // 2, y + h - 24 + sway), (x + 3, y + h - 16 + sway)])
    # emblem: diamond
    cx, cy = x + w // 2, y + h // 2
    pygame.draw.polygon(surf, (240, 214, 140), [(cx, cy - 13), (cx + 8, cy), (cx, cy + 13), (cx - 8, cy)])


def _floor(surf, theme, arena=False, carpet=None):
    x0, y0, x1, y1 = BW
    if arena:
        fx0, fx1, fy1 = 90, 870, 400
    else:
        fx0, fx1, fy1 = x0, x1, y1
    rows = 5
    cols = 6 if arena else 4
    # row boundaries (perspective)
    def row_y(i):
        t = i / rows
        return _lerp(fy1, VH, t ** 1.55)
    def col_x(j, t):
        left = _lerp(fx0, -140, t)
        right = _lerp(fx1, VW + 140, t)
        return _lerp(left, right, j / cols)
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        ya, yb = row_y(i), row_y(i + 1)
        for j in range(cols):
            col = theme["floor_a"] if (i + j) % 2 == 0 else theme["floor_b"]
            f = 0.94 + _hash(j * 3 + i, 11) * 0.12
            quad = [(col_x(j, t0), ya), (col_x(j + 1, t0), ya), (col_x(j + 1, t1), yb), (col_x(j, t1), yb)]
            _poly(surf, _shade(col, f), quad)
        pygame.draw.line(surf, theme["dark"], (col_x(0, t0), ya), (col_x(cols, t0), ya), 2)
    for j in range(cols + 1):
        pygame.draw.line(surf, theme["dark"], (col_x(j, 0), fy1), (col_x(j, 1), VH), 2)
    if carpet:
        # center carpet runner
        for i in range(rows):
            t0, t1 = i / rows, (i + 1) / rows
            ya, yb = row_y(i), row_y(i + 1)
            c0 = _lerp(col_x(2, t0) + 6, col_x(4, t0) - 6, 0)
            quad = [(col_x(2, t0) + 8, ya), (col_x(4, t0) - 8, ya), (col_x(4, t1) - 8, yb), (col_x(2, t1) + 8, yb)]
            _poly(surf, _shade(carpet, 0.95 + _hash(i, 3) * 0.1), quad)


def _ceiling(surf, theme, arena=False):
    x0, y0, x1, y1 = BW
    if arena:
        cx0, cx1 = 90, 870
    else:
        cx0, cx1 = x0, x1
    _poly(surf, theme["ceil"], [(0, 0), (VW, 0), (cx1, y0), (cx0, y0)])
    # beams converging
    for d in (0.18, 0.42, 0.66, 0.88):
        xa = _lerp(0, cx0, d)
        xb = _lerp(VW, cx1, d)
        ya = _lerp(0, y0, d)
        pygame.draw.line(surf, _shade(theme["ceil"], 0.72), (xa, ya + 16), (xb, ya + 16), max(2, int(9 * (1 - d))))
    # ribs to VP
    for fx in (0.22, 0.5, 0.78):
        pygame.draw.line(surf, _shade(theme["ceil"], 0.8), (_lerp(0, VW, fx), 0), (_lerp(cx0, cx1, fx), y0), 2)


def _fog_overlay(surf, theme, arena=False):
    # depth fog glow near vanishing point
    g = glow_sprite(420, theme["fog"])
    surf.blit(g, (480 - 210, 250 - 210))
    # floor mist band
    s = pygame.Surface((VW, 150), pygame.SRCALPHA)
    for i in range(150):
        a = int(58 * math.sin(math.pi * i / 150))
        pygame.draw.line(s, theme["fog"] + (a,), (0, i), (VW, i))
    surf.blit(s, (0, 285))


def draw_corridor(surf, theme_name, view, time, seed=0):
    """view keys: front ('wall'|'open'|'fog'|'mist'|'stairs'), front2 (bool),
    left/right (bool openings), props handled by caller."""
    theme = THEMES[theme_name]
    x0, y0, x1, y1 = BW
    _ceiling(surf, theme)
    _side_wall(surf, theme, -1, seed + 1)
    _side_wall(surf, theme, +1, seed + 2)
    if view.get("left"):
        _opening(surf, theme, -1)
    if view.get("right"):
        _opening(surf, theme, +1)
    # back wall
    _poly(surf, theme["wall"], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    _banded_wall(surf, None, theme, seed, horizontal=True)
    front = view.get("front", "wall")
    if front == "open":
        _arch(surf, 480, y1, 150, 240, (12, 12, 20))
        if view.get("front2"):
            _arch(surf, 480, y1 - 6, 92, 168, (22, 22, 34))
            _arch(surf, 480, y1 - 10, 44, 96, (34, 34, 52))
            g = glow_sprite(70, theme["glow"])
            surf.blit(g, (480 - 35, y1 - 150))
    elif front == "fog":
        _arch(surf, 480, y1, 170, 258, (236, 236, 244))
        _arch(surf, 480, y1, 140, 228, (210, 214, 228))
        a = int(150 + math.sin(time * 3.0) * 50)
        s = pygame.Surface((150, 230), pygame.SRCALPHA)
        s.fill((240, 240, 248, a // 2))
        surf.blit(s, (405, y1 - 228))
    elif front == "mist":
        _arch(surf, 480, y1, 150, 240, (70, 150, 190))
        _arch(surf, 480, y1, 118, 205, (110, 190, 220))
        for i in range(5):
            yy = y1 - int((time * 30 + i * 47) % 200)
            pygame.draw.rect(surf, (200, 240, 255), (430 + (i * 23) % 90, yy, 10, 4))
    elif front == "stairs":
        _arch(surf, 480, y1, 170, 250, (14, 14, 22))
        for i in range(6):
            t = i / 6
            w = _lerp(150, 60, t)
            yy = _lerp(y1, y1 - 190, t)
            pygame.draw.rect(surf, _shade(theme["floor_b"], 0.8 + t * 0.2), (480 - w // 2, yy - 14, w, 14))
    _floor(surf, theme)
    # banners on back wall when plain wall
    if front == "wall":
        _banner(surf, x0 + 26, y0 + 16, 36, 104, theme, time, seed + 5)
        _banner(surf, x1 - 62, y0 + 16, 36, 104, theme, time, seed + 9)
    # torches: near pair on side walls + far pair by doorway
    _torch(surf, 66, 232, 1.15, time, seed + 1, theme)
    _torch(surf, VW - 66, 232, 1.15, time, seed + 2, theme)
    if front in ("open", "fog"):
        _torch(surf, x0 + 44, 252, 0.8, time, seed + 3, theme)
        _torch(surf, x1 - 44, 252, 0.8, time, seed + 4, theme)
    _fog_overlay(surf, theme)
    surf.blit(vignette(), (0, 0))


def draw_arena(surf, theme_name, boss_kind, time, seed=0):
    theme = THEMES[theme_name]
    carpet = theme["trim"]
    _ceiling(surf, theme, arena=True)
    # side walls (narrower)
    for side in (-1, 1):
        sx = 0 if side < 0 else VW
        bx = 90 if side < 0 else 870
        _poly(surf, theme["wall"], [(sx, 0), (sx, VH), (bx, 400), (bx, 96)])
        _poly(surf, _shade(theme["wall"], 0.82), [(sx, 0), (bx, 96), (bx, 400), (sx, VH)])
        # pillar column mid-wall
        px = _lerp(sx, bx, 0.55)
        pw = 34
        pygame.draw.rect(surf, theme["dark"], (int(px - pw / 2), 96, pw, 304))
        pygame.draw.rect(surf, theme["light"], (int(px - pw / 2), 96, pw, 10))
    # back wall
    _poly(surf, theme["wall"], [(90, 96), (870, 96), (870, 400), (90, 400)])
    _banded_arena_wall(surf, theme, seed)
    if boss_kind == "jesus":
        _arch(surf, 480, 330, 150, 230, (255, 196, 84))
        _arch(surf, 480, 330, 104, 184, (255, 226, 150))
        pygame.draw.rect(surf, (150, 90, 30), (475, 150, 10, 180))
        pygame.draw.line(surf, (150, 90, 30), (430, 210), (530, 210), 8)
        _banner(surf, 150, 120, 44, 130, theme, time, seed + 3)
        _banner(surf, 766, 120, 44, 130, theme, time, seed + 6)
    elif boss_kind == "buddha":
        _arch(surf, 480, 360, 210, 250, _shade(theme["trim"], 0.75))
        _arch(surf, 480, 360, 168, 214, (40, 32, 24))
        pygame.draw.circle(surf, (242, 204, 120), (480, 210), 58, 5)
        pygame.draw.circle(surf, (214, 174, 84), (480, 210), 66, 3)
        for cx in (250, 330, 630, 710):
            _torch(surf, cx, 330, 0.8, time, cx, theme)
    elif boss_kind == "bach":
        # organ pipes across the back wall
        for i in range(11):
            px = 150 + i * 66
            ph = 210 - abs(i - 5) * 18
            pygame.draw.rect(surf, (150, 128, 92), (px, 360 - ph, 40, ph))
            pygame.draw.rect(surf, (196, 178, 132), (px + 4, 360 - ph + 6, 10, ph - 14))
            pygame.draw.ellipse(surf, (90, 76, 52), (px, 352 - ph, 40, 14))
        _banner(surf, 120, 120, 40, 120, theme, time, seed + 4)
        _banner(surf, 800, 120, 40, 120, theme, time, seed + 8)
    elif boss_kind == "omid":
        # throne silhouette center-back
        pygame.draw.rect(surf, (28, 22, 32), (420, 150, 120, 250))
        pygame.draw.rect(surf, (40, 32, 44), (436, 166, 88, 150))
        for sx in (420, 516):
            pygame.draw.circle(surf, (28, 22, 32), (sx + 12, 150), 12)
        pygame.draw.rect(surf, (120, 30, 40), (446, 240, 68, 70))
        _banner(surf, 140, 118, 46, 150, theme, time, seed + 2)
        _banner(surf, 774, 118, 46, 150, theme, time, seed + 7)
    _floor(surf, theme, arena=True, carpet=carpet if boss_kind in ("jesus", "omid") else None)
    _torch(surf, 120, 300, 1.0, time, seed + 11, theme)
    _torch(surf, VW - 120, 300, 1.0, time, seed + 12, theme)
    _fog_overlay(surf, theme, arena=True)
    surf.blit(vignette(), (0, 0))


def _banded_arena_wall(surf, theme, seed):
    for r in range(8):
        y0 = 96 + r * 38
        off = (r % 2) * 30
        for bx in range(90 - 30 + off, 870, 60):
            f = 0.92 + _hash(bx + seed, r * 5) * 0.16
            pygame.draw.rect(surf, _shade(theme["wall"], f), (bx, y0 + 2, 57, 34))
        pygame.draw.line(surf, theme["dark"], (90, y0), (870, y0), 2)


def draw_bonfire_prop(surf, x, ground_y, time, seed=0):
    """Bonfire drawn in-scene at (x, groundY)."""
    # glow
    g = glow_sprite(230, (255, 150, 50))
    surf.blit(g, (int(x - 115), int(ground_y - 90)))
    # stones
    for i in range(7):
        a = i / 7 * math.tau
        pygame.draw.ellipse(surf, (110, 102, 92), (x + math.cos(a) * 26 - 8, ground_y - 8 + math.sin(a) * 5, 16, 10))
    # logs
    pygame.draw.line(surf, (96, 64, 38), (x - 22, ground_y - 4), (x + 18, ground_y - 16), 7)
    pygame.draw.line(surf, (78, 50, 30), (x + 22, ground_y - 4), (x - 18, ground_y - 16), 7)
    # coiled sword
    pygame.draw.line(surf, (196, 202, 216), (x + 4, ground_y - 40), (x + 8, ground_y - 10), 4)
    pygame.draw.line(surf, (222, 180, 88), (x - 3, ground_y - 41), (x + 11, ground_y - 41), 4)
    fl = math.sin(time * 11 + seed) * 5
    pts = [(x - 16, ground_y - 8), (x - 8, ground_y - 38 + fl), (x - 1, ground_y - 24), (x + 5, ground_y - 56 + fl), (x + 11, ground_y - 30), (x + 17, ground_y - 10)]
    _poly(surf, (242, 116, 30), pts)
    pts2 = [(x - 9, ground_y - 10), (x - 2, ground_y - 30 + fl), (x + 4, ground_y - 42 + fl), (x + 10, ground_y - 12)]
    _poly(surf, (252, 196, 72), pts2)


def draw_chest(surf, x, ground_y):
    pygame.draw.rect(surf, (96, 64, 38), (int(x - 34), int(ground_y - 30), 68, 30))
    pygame.draw.rect(surf, (124, 86, 52), (int(x - 34), int(ground_y - 46), 68, 18))
    pygame.draw.rect(surf, (60, 44, 28), (int(x - 34), int(ground_y - 30), 68, 4))
    pygame.draw.rect(surf, (222, 180, 88), (int(x - 6), int(ground_y - 34), 12, 16))
