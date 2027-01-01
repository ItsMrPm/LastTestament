"""All 2D UI drawing (Souls style): bars, boss bar, dialogue, bonfire menu,
title/pause/help overlays and banners. Clickable rects are registered in
RECTS each frame for the game to hit-test."""
import pygame

VW, VH = 960, 540
GOLD = (214, 174, 84)
GOLD_LIGHT = (250, 220, 140)
PALE = (232, 228, 216)
DIM = (170, 164, 150)
PANEL = (10, 10, 16, 218)
HP_RED = (178, 34, 38)
HP_GHOST = (120, 52, 44)
ST_GREEN = (64, 164, 74)
BOSS_RED = (196, 40, 56)

RECTS = {}
_fonts = {}


def font(size, bold=False, serif=True):
    key = (size, bold, serif)
    if key not in _fonts:
        names = ["Georgia", "Times New Roman", "serif"] if serif else ["Segoe UI", "Arial", "sans-serif"]
        _fonts[key] = pygame.font.SysFont(names, size, bold=bold)
    return _fonts[key]


def text(surf, s, x, y, size=20, color=PALE, bold=False, align="left", serif=False, shadow=True):
    f = font(size, bold, serif)
    img = f.render(s, True, color)
    if align == "center":
        x -= img.get_width() // 2
    elif align == "right":
        x -= img.get_width()
    if shadow:
        sh = f.render(s, True, (0, 0, 0))
        surf.blit(sh, (x + 2, y + 2))
    surf.blit(img, (x, y))
    return img.get_size()


def panel(surf, rect, alpha=218):
    p = pygame.Surface(rect.size, pygame.SRCALPHA)
    p.fill(PANEL[:3] + (alpha,))
    surf.blit(p, rect.topleft)
    pygame.draw.rect(surf, GOLD, rect, 2)
    pygame.draw.rect(surf, (60, 48, 28), rect.inflate(-4, -4), 1)


def button(surf, rect_id, rect, label, mouse, enabled=True, size=20):
    RECTS[rect_id] = (rect, enabled)
    hover = enabled and rect.collidepoint(mouse)
    bg = (52, 42, 20, 235) if hover else (24, 22, 30, 235)
    if not enabled:
        bg = (18, 17, 20, 220)
    p = pygame.Surface(rect.size, pygame.SRCALPHA)
    p.fill(bg)
    surf.blit(p, rect.topleft)
    pygame.draw.rect(surf, GOLD_LIGHT if hover else GOLD, rect, 2)
    col = PALE if enabled else (110, 104, 92)
    if hover:
        col = GOLD_LIGHT
    text(surf, label, rect.centerx, rect.centery - 11, size, col, align="center", shadow=False)


def draw_bars(surf, hp_frac, st_frac, ghost_frac, estus, estus_max):
    x, y, w = 24, 18, 340
    # HP
    pygame.draw.rect(surf, (8, 8, 10), (x - 2, y - 2, w + 4, 18))
    pygame.draw.rect(surf, GOLD, (x - 2, y - 2, w + 4, 18), 1)
    pygame.draw.rect(surf, (40, 36, 34), (x, y, w, 14))
    gw = int(w * max(0.0, min(1.0, ghost_frac)))
    if gw > 0:
        pygame.draw.rect(surf, HP_GHOST, (x, y, gw, 14))
    hw = int(w * max(0.0, min(1.0, hp_frac)))
    if hw > 0:
        pygame.draw.rect(surf, HP_RED, (x, y, hw, 14))
        pygame.draw.rect(surf, (220, 90, 90), (x, y, hw, 4))
    # stamina
    y2 = y + 22
    sw = int(w * max(0.0, min(1.0, st_frac)))
    pygame.draw.rect(surf, (8, 8, 10), (x - 2, y2 - 2, w + 4, 12))
    pygame.draw.rect(surf, GOLD, (x - 2, y2 - 2, w + 4, 12), 1)
    pygame.draw.rect(surf, (30, 36, 30), (x, y2, w, 8))
    if sw > 0:
        pygame.draw.rect(surf, ST_GREEN, (x, y2, sw, 8))
    # estus
    import sprites as spr
    flask = spr.sprites()["flask"]
    surf.blit(flask, (x - 4, y2 + 14))
    col = GOLD_LIGHT if estus > 0 else (120, 110, 96)
    text(surf, "×%d/%d" % (estus, estus_max), x + 26, y2 + 16, 22, col, bold=True)


def draw_souls(surf, n):
    text(surf, "SOULS %d" % n, VW - 24, VH - 44, 26, GOLD_LIGHT, bold=True, align="right")


def draw_boss_bar(surf, name, frac):
    w = 560
    x = (VW - w) // 2
    y = VH - 58
    text(surf, name.upper(), VW // 2, y - 30, 22, GOLD_LIGHT, bold=True, align="center", serif=True)
    pygame.draw.rect(surf, (8, 8, 10), (x - 2, y - 2, w + 4, 16))
    pygame.draw.rect(surf, GOLD, (x - 2, y - 2, w + 4, 16), 1)
    pygame.draw.rect(surf, (36, 26, 30), (x, y, w, 12))
    bw = int(w * max(0.0, min(1.0, frac)))
    if bw > 0:
        pygame.draw.rect(surf, BOSS_RED, (x, y, bw, 12))
        pygame.draw.rect(surf, (230, 110, 120), (x, y, bw, 4))


def draw_prompt(surf, text_str):
    if not text_str:
        return
    f = font(20, True)
    tw = f.size(text_str)[0] + 28
    rect = pygame.Rect((VW - tw) // 2, VH - 150, tw, 36)
    panel(surf, rect, 200)
    text(surf, text_str, VW // 2, VH - 142, 20, GOLD_LIGHT, bold=True, align="center")


def draw_objective(surf, s):
    if s:
        text(surf, s, VW // 2, 66, 18, GOLD, align="center", serif=True)


def draw_toast(surf, s, alpha):
    if not s or alpha <= 0:
        return
    f = font(19)
    tw = f.size(s)[0] + 24
    rect = pygame.Rect(VW - tw - 18, 74, tw, 34)
    p = pygame.Surface(rect.size, pygame.SRCALPHA)
    p.fill((10, 10, 16, int(205 * alpha)))
    surf.blit(p, rect.topleft)
    pygame.draw.rect(surf, GOLD, rect, 1)
    text(surf, s, VW - 18 - 12, 82, 19, PALE, align="right")


def wrap(s, fnt, max_w):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if fnt.size(trial)[0] <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_dialogue(surf, speaker, body, choices, mouse):
    rect = pygame.Rect(70, VH - 176, VW - 140, 150)
    panel(surf, rect)
    text(surf, speaker, 92, VH - 166, 22, GOLD_LIGHT, bold=True, serif=True)
    f = font(20)
    y = VH - 134
    for line in wrap(body, f, VW - 190)[:3]:
        text(surf, line, 92, y, 20, PALE)
        y += 26
    if choices:
        bw = 400
        for i, ch in enumerate(choices[:2]):
            bx = 92 + i * (bw + 16)
            by = VH - 84
            button(surf, "choice_%d" % i, pygame.Rect(bx, by, bw, 40), ch, mouse, size=18)
    else:
        text(surf, "[E] Continue", VW - 92, VH - 44, 16, DIM, align="right")


def draw_bonfire(surf, info, mouse):
    dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 120))
    surf.blit(dim, (0, 0))
    rect = pygame.Rect((VW - 520) // 2, (VH - 430) // 2, 520, 430)
    panel(surf, rect)
    cx = rect.centerx
    text(surf, info["title"].upper(), cx, rect.top + 20, 28, GOLD_LIGHT, bold=True, align="center", serif=True)
    text(surf, info["note"], cx, rect.top + 58, 16, DIM, align="center")
    souls = info["souls"]
    text(surf, "Level %d      Souls %d" % (info["level"], souls), cx, rect.top + 92, 20, PALE, align="center")
    text(surf, "VIT %d    STR %d    END %d      Estus ×%d/%d" % (
        info["vit"], info["str"], info["end"], info["estus"], info["estus_max"]),
        cx, rect.top + 120, 19, DIM, align="center")
    y = rect.top + 160
    bw = 400
    bx = (VW - bw) // 2
    button(surf, "bonfire_rest", pygame.Rect(bx, y, bw, 44), "REST AT BONFIRE", mouse, size=21)
    y += 58
    for stat, lbl, val, cost in (("vit", "Vitality", info["vit"], info["cost"]),
                                  ("str", "Strength", info["str"], info["cost"]),
                                  ("end", "Endurance", info["end"], info["cost"])):
        button(surf, "bonfire_" + stat, pygame.Rect(bx, y, bw, 40),
               "%s %d → %d        (%d souls)" % (lbl, val, val + 1, cost), mouse,
               enabled=souls >= cost, size=19)
        y += 52
    button(surf, "bonfire_leave", pygame.Rect(bx, y + 6, bw, 40), "LEAVE  [Esc]", mouse, size=19)
    text(surf, "Resting restores HP & Estus — and the dead stir anew.", cx, rect.bottom - 34, 15, DIM, align="center")


def draw_title(surf, has_save, mouse):
    dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
    dim.fill((4, 3, 10, 150))
    surf.blit(dim, (0, 0))
    text(surf, "THE LAST TESTAMENT", VW // 2, 108, 64, GOLD_LIGHT, bold=True, align="center", serif=True)
    text(surf, "Thou art Ashen. The Testament is broken.", VW // 2, 188, 21, PALE, align="center", serif=True)
    text(surf, "Go — and mend it by sword.", VW // 2, 216, 21, PALE, align="center", serif=True)
    bw, bx = 360, (VW - 360) // 2
    y = 288
    button(surf, "title_new", pygame.Rect(bx, y, bw, 50), "NEW GAME", mouse, size=24)
    y += 64
    button(surf, "title_continue", pygame.Rect(bx, y, bw, 50), "CONTINUE", mouse, enabled=has_save, size=24)
    y += 64
    button(surf, "title_help", pygame.Rect(bx, y, bw, 44), "HOW TO PLAY", mouse, size=21)
    text(surf, "A modern 2D Souls-like · Pixel art · Windows PC", VW // 2, VH - 52, 16, DIM, align="center")
    text(surf, "WASD/Arrows move · Mouse attacks · H help", VW // 2, VH - 30, 15, (120, 114, 100), align="center")


def draw_pause(surf, mouse):
    dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 150))
    surf.blit(dim, (0, 0))
    rect = pygame.Rect((VW - 380) // 2, (VH - 300) // 2, 380, 300)
    panel(surf, rect)
    text(surf, "PAUSED", VW // 2, rect.top + 24, 30, GOLD_LIGHT, bold=True, align="center", serif=True)
    bw, bx = 300, (VW - 300) // 2
    y = rect.top + 84
    button(surf, "pause_resume", pygame.Rect(bx, y, bw, 44), "RESUME", mouse, size=21)
    y += 58
    button(surf, "pause_help", pygame.Rect(bx, y, bw, 44), "HOW TO PLAY", mouse, size=21)
    y += 58
    button(surf, "pause_quit", pygame.Rect(bx, y, bw, 44), "SAVE & QUIT TO TITLE", mouse, size=19)


HELP_LINES = [
    ("HOW TO PLAY", 28, GOLD_LIGHT, True),
    ("Move — A/D or Arrow Keys          Jump — Space", 19, PALE, False),
    ("Light attack — J / Left Mouse      Heavy — K / Right Mouse", 19, PALE, False),
    ("Roll — Shift (tap)                 Sprint — hold Shift", 19, PALE, False),
    ("Block (hold) — L / Middle Mouse    Drink Estus — R", 19, PALE, False),
    ("Lock-on — Tab                      Interact / Rest / Talk — E", 19, PALE, False),
    ("Pause — Esc    Help — H    Mute — M", 19, PALE, False),
    ("", 10, PALE, False),
    ("Death drops your souls where you fell.", 19, GOLD, False),
    ("Rest at bonfires to heal, save and level up.", 19, GOLD, False),
    ("Break the two Seals (Jesus west · Bach east) to face Omid Dana.", 19, GOLD, False),
]


def draw_help(surf, mouse):
    dim = pygame.Surface((VW, VH), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 165))
    surf.blit(dim, (0, 0))
    rect = pygame.Rect((VW - 640) // 2, (VH - 380) // 2, 640, 380)
    panel(surf, rect)
    y = rect.top + 26
    for line, size, col, bold in HELP_LINES:
        text(surf, line, VW // 2, y, size, col, bold=bold, align="center", serif=bold)
        y += size + 12
    button(surf, "help_close", pygame.Rect((VW - 260) // 2, rect.bottom - 62, 260, 42), "CLOSE  [H / Esc]", mouse, size=19)


def draw_banner(surf, main_text, sub_text, alpha, color=GOLD_LIGHT):
    if alpha <= 0:
        return
    a = max(0, min(255, int(255 * alpha)))
    # letter-spaced look for death
    t = pygame.Surface((VW, 90), pygame.SRCALPHA)
    f = font(58, True, serif=True)
    img = f.render(main_text, True, color + (a,) if len(color) == 3 else color)
    t.blit(img, ((VW - img.get_width()) // 2, 8))
    surf.blit(t, (0, VH // 2 - 90))
    if sub_text:
        text(surf, sub_text, VW // 2, VH // 2 + 2, 20, PALE, align="center", serif=True)


def draw_you_died(surf, alpha):
    if alpha <= 0:
        return
    a = max(0, min(255, int(255 * alpha)))
    f = font(84, True, serif=True)
    spaced = "Y O U   D I E D"
    img = f.render(spaced, True, (198, 26, 22, a))
    surf.blit(img, ((VW - img.get_width()) // 2, VH // 2 - 60))
