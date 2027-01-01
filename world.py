"""Level geometry for the 2D Souls-like. Side view, y grows downward.

Solids are (rect, kind) pairs; kind drives ground texturing:
'grass' | 'stone' | 'wood' | 'sand'. Thin dynamic blockers (Moses' ward,
the castle seal) live outside SOLIDS and are added by the game when closed.
"""
import random

import pygame

# ground segment kinds by region
def G(x1, x2, y, kind="grass"):
    return (pygame.Rect(x1, y, x2 - x1, 1400 - y), kind)

def SLAB(x, y, w, h=16, kind="wood"):
    return (pygame.Rect(x, y, w, h), kind)

SOLIDS = [
    # castle plateau + approach (far west, high)
    G(-2650, -1680, 240, "stone"),
    # Ember Village
    G(-830, 900, 420, "grass"),
    # church descent + arena floor (west, low)
    G(-980, -830, 450, "grass"),
    G(-1750, -980, 480, "stone"),
    # east road, riverbed, east lands
    G(900, 1500, 445, "grass"),
    G(1500, 2060, 620, "sand"),
    G(2060, 2750, 430, "grass"),
    # cathedral steps + floor
    G(2750, 2950, 380, "grass"),
    G(2950, 3120, 325, "grass"),
    G(3120, 3950, 300, "stone"),
    # castle stairway: floating stone slabs above the church road
    SLAB(-1680, -1430, 270, 18, "stone"),
    SLAB(-1430, -1180, 315, 18, "stone"),
    SLAB(-1180, -980, 360, 18, "stone"),
    # bridge planks over the river gap
    SLAB(1520, 432, 95),
    SLAB(1680, 432, 95),
    SLAB(1840, 432, 95),
    SLAB(1990, 432, 70),
    # arena end walls + world bounds
    (pygame.Rect(-1795, 230, 45, 320), "stone"),   # church west wall
    (pygame.Rect(3945, 60, 45, 290), "stone"),     # cathedral east wall
    (pygame.Rect(-2720, -100, 40, 1000), "stone"),  # world west bound
    (pygame.Rect(3980, -100, 50, 1000), "stone"),   # world east bound
]

WARD_RECT = pygame.Rect(2075, 240, 42, 205)          # Moses' mist-door (dynamic)
CASTLE_SEAL_RECT = pygame.Rect(-2005, 80, 35, 165)   # castle seal (dynamic)
RIVER_ZONE = (1500, 2060)
WATER_Y = 598

# fog gates: E to enter -> teleport inside; boss arena clamped while active
FOG_GATES = [
    {"id": "church", "rect": pygame.Rect(-1008, 330, 38, 150),
     "spawn_in": (-1110, 480), "spawn_out": (-920, 450),
     "arena": (-1745, -1015), "boss": "jesus", "boss_pos": (-1520, 480)},
    {"id": "castle", "rect": pygame.Rect(-2048, 100, 38, 145),
     "spawn_in": (-2145, 240), "spawn_out": (-1900, 240),
     "arena": (-2645, -2055), "boss": "omid", "boss_pos": (-2380, 240)},
    {"id": "cathedral", "rect": pygame.Rect(3132, 150, 38, 150),
     "spawn_in": (3285, 300), "spawn_out": (3050, 325),
     "arena": (3175, 3938), "boss": "bach", "boss_pos": (3720, 300)},
]

BONFIRES = [
    {"zone": "village", "name": "Ember Village", "x": 60, "y": 420},
    {"zone": "cathedral_road", "name": "Roadside Camp — Cathedral Road", "x": 2450, "y": 430},
    {"zone": "castle_road", "name": "Castle Approach Camp", "x": -1880, "y": 240},
]

# npc_id, x, ground_y, facing
NPCS = [
    ("marigold", -160, 420, 1),
    ("ali", 300, 420, 1),
    ("moses", 1440, 445, 1),
    ("dio", -760, 420, 1),
    ("navabi", -1720, 240, -1),
    ("prince", -2560, 240, 1),
]

# kind, x, ground_y
ENEMIES = [
    ("hollow", -1080, 360),
    ("hollow", -930, 450),
    ("hollow", 1150, 445),
    ("hollow", 1725, 432),
    ("hollow", 2300, 430),
    ("hollow", 2620, 430),
    ("soldier", -1300, 315),
    ("soldier", 1350, 445),
    ("soldier", 2880, 380),
    ("ashen", -1550, 270),
    ("ashen", 3030, 325),
]

BOSS_SPAWNS = {"jesus": (-1520, 480), "bach": (3720, 300), "omid": (-2380, 240)}
PLAYER_START = (0, 420)
WORLD_MIN_X, WORLD_MAX_X = -2680, 3980

# background buildings (x1, x2, base_y, kind)
BUILDINGS = [
    (-1750, -980, 480, "church"),
    (3120, 3950, 300, "cathedral"),
    (-2650, -1980, 240, "castle"),
    (-680, -380, 420, "house"),
    (420, 820, 420, "house"),
    (150, 380, 420, "house"),
]


def dead_trees():
    rng = random.Random(31337)
    trees = []
    x = -2600
    while x < 3900:
        x += rng.randint(160, 340)
        # keep clear of bonfires/npcs/arena centers roughly
        if any(abs(x - b["x"]) < 130 for b in BONFIRES):
            continue
        if any(abs(x - n[1]) < 90 for n in NPCS):
            continue
        if any(a - 60 <= x <= b + 60 for a, b in [(-1750, -980), (3120, 3950), (-2650, -1980)]):
            continue
        trees.append((x, rng.randint(0, 2)))
    return trees


def ground_y_at(x):
    """Top surface y at world x (for placing things), or None over the river."""
    best = None
    for rect, _kind in SOLIDS:
        if rect.left <= x <= rect.right and rect.height > 60:
            if best is None or rect.top < best:
                # prefer the highest walkable surface that is not a wall
                if rect.width > 60:
                    best = rect.top
    return best
