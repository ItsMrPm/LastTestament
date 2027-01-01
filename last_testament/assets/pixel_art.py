"""Procedural dark-fantasy pixel art, generated with the stdlib only.

No image files are shipped: every scene is drawn pixel-by-pixel onto a
small canvas and nearest-neighbour scaled ×4 (chunky pixel look), then
encoded as a PNG (zlib + manual chunks). Deterministic per scene id.

Religious figures are NEVER drawn: their scenes use symbolic imagery
(light beams, books, staffs, waves) instead of portraits.
"""
from __future__ import annotations

import struct
import zlib

from ..content.countries import get_country
from ..content.enemies import get_enemy

_SYMBOLIC = {"jesus_first", "muhammad", "moses", "buddha", "imam_ali", "imam_hussain", "zoroaster"}


def _png(width: int, height: int, rows: list[list[tuple[int, int, int]]]) -> bytes:
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for (r, g, b) in row:
            raw += bytes((r, g, b))

    def chunk(tag: bytes, data: bytes) -> bytes:
        out = tag + data
        return struct.pack(">I", len(data)) + out + struct.pack(">I", zlib.crc32(out) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def _hex(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _seeded_rand(seed_text: str):
    state = zlib.crc32(seed_text.encode("utf-8")) & 0xFFFFFFFF or 1

    def rnd() -> float:
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return state / 0x7FFFFFFF

    return rnd


class Canvas:
    def __init__(self, w: int, h: int, sky_top, sky_low):
        self.w, self.h = w, h
        self.px: list[list[tuple[int, int, int]]] = []
        for y in range(h):
            t = y / max(1, h - 1)
            col = tuple(int(sky_top[i] + (sky_low[i] - sky_top[i]) * t) for i in range(3))
            self.px.append([col] * w)

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(self.h, y + h)):
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[yy][xx] = color

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if 0 <= yy < self.h and 0 <= xx < self.w and (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px[yy][xx] = color

    def tri(self, x0, y0, x1, y1, x2, y2, color):
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        area = abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) or 1

        def bary(px, py):
            a = abs((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py))
            b = abs((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py))
            c = abs((x0 - px) * (y1 - py) - (x1 - px) * (y0 - py))
            return a + b + c <= area + 2

        for yy in range(max(0, miny), min(self.h, maxy + 1)):
            for xx in range(max(0, minx), min(self.w, maxx + 1)):
                if bary(xx, yy):
                    self.px[yy][xx] = color

    def scaled_rows(self, scale: int = 4):
        rows = []
        for row in self.px:
            wide = []
            for col in row:
                wide.extend([col] * scale)
            for _ in range(scale):
                rows.append(list(wide))
        return rows


DARK = (16, 12, 24)
SILHOUETTE = (10, 8, 18)


def _draw_building(cv: Canvas, style: str, accent, rnd, base_y: int):
    w = cv.w
    if style == "castle":
        for bx in (8, w // 2 - 14, w - 26):
            cv.rect(bx, base_y - 26, 10, 26, SILHOUETTE)
            cv.tri(bx - 2, base_y - 26, bx + 5, base_y - 36, bx + 12, base_y - 26, accent)
            cv.rect(bx + 4, base_y - 18, 2, 3, (255, 214, 120))
        cv.rect(14, base_y - 14, w - 28, 14, SILHOUETTE)
    elif style == "torii":
        cv.rect(w // 2 - 18, base_y - 20, 36, 4, accent)
        cv.rect(w // 2 - 14, base_y - 14, 28, 3, accent)
        cv.rect(w // 2 - 12, base_y - 11, 4, 11, accent)
        cv.rect(w // 2 + 8, base_y - 11, 4, 11, accent)
        cv.rect(10, base_y - 12, 10, 12, SILHOUETTE)
        cv.rect(w - 20, base_y - 12, 10, 12, SILHOUETTE)
    elif style == "church":
        cv.rect(w // 2 - 12, base_y - 22, 24, 22, SILHOUETTE)
        cv.tri(w // 2 - 16, base_y - 22, w // 2, base_y - 34, w // 2 + 16, base_y - 22, SILHOUETTE)
        cv.rect(w // 2 - 1, base_y - 40, 2, 7, accent)  # generic spire finial (no sacred figure)
        cv.rect(w // 2 - 3, base_y - 38, 6, 2, accent)
        cv.rect(w // 2 - 2, base_y - 16, 4, 6, (255, 220, 140))
    elif style == "pyramid":
        cv.tri(10, base_y, w // 2, base_y - 30, w - 10, base_y, SILHOUETTE)
        cv.tri(w // 2, base_y - 30, w - 10, base_y, w // 2 + 2, base_y, (accent[0] // 2, accent[1] // 2, accent[2] // 2))
    elif style == "dome":
        cv.rect(16, base_y - 14, w - 32, 14, SILHOUETTE)
        cv.disc(w // 2, base_y - 14, 10, SILHOUETTE)
        cv.rect(w // 2 - 1, base_y - 28, 2, 5, accent)
        for i in range(6):
            x = 22 + i * ((w - 44) // 6)
            cv.rect(x, base_y - 9, 2, 3, (255, 214, 120))
    elif style == "columns":
        for i in range(5):
            x = 14 + i * ((w - 28) // 5)
            cv.rect(x, base_y - 22, 5, 22, SILHOUETTE)
        cv.rect(10, base_y - 26, w - 20, 4, SILHOUETTE)
        cv.tri(10, base_y - 26, w // 2, base_y - 34, w - 10, base_y - 26, accent)
    elif style == "ship":
        cv.tri(14, base_y - 4, w - 14, base_y - 4, w // 2, base_y - 26, SILHOUETTE)
        cv.rect(w // 2 - 1, base_y - 28, 2, 24, SILHOUETTE)
        cv.tri(w // 2, base_y - 28, w // 2 + 12, base_y - 12, w // 2, base_y - 10, accent)
    else:  # city
        for i in range(7):
            bw = 8 + int(rnd() * 8)
            bh = 16 + int(rnd() * 22)
            x = 6 + i * ((w - 12) // 7)
            cv.rect(x, base_y - bh, bw, bh, SILHOUETTE)
            for wy in range(base_y - bh + 3, base_y - 3, 4):
                if rnd() > 0.45:
                    cv.rect(x + 2, wy, 2, 2, (140, 220, 255))


def country_scene_png(country_id: str, width: int = 120, height: int = 68, scale: int = 4) -> bytes:
    country = get_country(country_id)
    top, low, accent = (_hex(c) for c in country.palette)
    rnd = _seeded_rand(country_id)
    cv = Canvas(width, height, top, low)
    # stars / embers
    for _ in range(70):
        x, y = int(rnd() * width), int(rnd() * height // 2)
        cv.px[y][x] = (255, 240, 200) if rnd() > 0.4 else accent
    # moon
    cv.disc(width - 18, 10, 5, (240, 230, 190))
    cv.disc(width - 15, 9, 4, top)
    # mountains
    ground_y = height - 12
    for i in range(3):
        x0 = int(rnd() * width * 0.5)
        cv.tri(x0, ground_y, x0 + 26, ground_y - (10 + int(rnd() * 8)), x0 + 52, ground_y, SILHOUETTE)
    _draw_building(cv, country.style, accent, rnd, ground_y)
    # ground + bonfire
    cv.rect(0, ground_y, width, height - ground_y, (24, 18, 24))
    fx = 16
    cv.rect(fx, ground_y + 4, 10, 2, (90, 60, 30))
    cv.tri(fx + 1, ground_y + 5, fx + 5, ground_y - 2, fx + 9, ground_y + 5, (255, 140, 40))
    cv.tri(fx + 3, ground_y + 5, fx + 5, ground_y + 1, fx + 7, ground_y + 5, (255, 214, 120))
    # little traveller silhouette with sword
    tx = width // 2 + 14
    cv.rect(tx, ground_y - 6, 3, 6, (235, 220, 190))
    cv.disc(tx + 1, ground_y - 8, 2, (235, 220, 190))
    cv.rect(tx + 3, ground_y - 5, 5, 1, (200, 210, 220))
    rows = cv.scaled_rows(scale)
    return _png(width * scale, height * scale, rows)


def boss_scene_png(enemy_id: str, width: int = 120, height: int = 68, scale: int = 4) -> bytes:
    enemy = get_enemy(enemy_id)
    try:
        country = get_country(enemy.country_id)
        top, low, accent = (_hex(c) for c in country.palette)
    except KeyError:
        top, low, accent = _hex("#1b1035"), _hex("#4a2a6b"), _hex("#d9a441")
    rnd = _seeded_rand(enemy_id)
    cv = Canvas(width, height, top, low)
    for _ in range(50):
        x, y = int(rnd() * width), int(rnd() * height // 2)
        cv.px[y][x] = accent
    cv.disc(18, 10, 5, (240, 230, 190))
    ground_y = height - 10
    cv.rect(0, ground_y, width, height - ground_y, (20, 14, 22))
    if enemy_id in _SYMBOLIC:
        # Symbolic scene only: light beam, waves, an open book shape — no figure.
        for i in range(3):
            cv.tri(width // 2 - 14 + i * 4, 0, width // 2 + 14 - i * 4, 0, width // 2, ground_y - 8, (255, 240, 180) if i == 0 else accent)
        cv.rect(width // 2 - 12, ground_y - 8, 24, 5, (245, 235, 200))
        cv.rect(width // 2 - 1, ground_y - 8, 2, 5, SILHOUETTE)
        for wx in range(6, width - 6, 8):
            cv.rect(wx, ground_y - 2, 4, 1, accent)
    else:
        # imposing generic silhouette boss (never a likeness of a real person)
        cx, big = width // 2, 30 if enemy.is_boss else 20
        cv.rect(cx - 7, ground_y - big, 14, big, SILHOUETTE)
        cv.disc(cx, ground_y - big - 5, 6, SILHOUETTE)
        cv.rect(cx - 9, ground_y - big + 4, 4, big - 8, SILHOUETTE)
        cv.rect(cx + 5, ground_y - big + 4, 4, big - 8, SILHOUETTE)
        cv.rect(cx + 8, ground_y - big + 2, 9, 1, accent)  # weapon glint
        cv.rect(cx - 3, ground_y - big - 6, 2, 1, accent)  # glowing eye(s)
        cv.rect(cx + 1, ground_y - big - 6, 2, 1, accent)
        # aura shards
        for i in range(10):
            x = cx - 20 + int(rnd() * 40)
            y = ground_y - big - int(rnd() * 10)
            cv.rect(x, y, 1, 3, accent)
        # player silhouette facing it
        px = 16
        cv.rect(px, ground_y - 6, 3, 6, (235, 220, 190))
        cv.disc(px + 1, ground_y - 8, 2, (235, 220, 190))
        cv.rect(px + 3, ground_y - 5, 5, 1, (200, 210, 220))
    rows = cv.scaled_rows(scale)
    return _png(width * scale, height * scale, rows)


def scene_png_for(country_id: str) -> bytes:
    return country_scene_png(country_id)
