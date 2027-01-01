"""Pixel-art sprite factory for The Last Testament 2D.

Sprites are authored as string pixel-maps and baked to Surfaces at import.
Humanoids are assembled from head / torso / legs blocks with per-character
palettes, so knights, hollows, bosses and NPCs share one skeleton.
"""
import pygame

PX = 3  # pixels per art-pixel on the 960x540 render buffer
OUTLINE = (16, 14, 20, 255)

# ----------------------------------------------------------------- palettes
def _pal(**kw):
    base = {
        ".": None, "K": (30, 28, 36), "S": (175, 183, 198), "s": (105, 113, 130),
        "G": (214, 174, 84), "g": (176, 138, 58), "R": (158, 46, 54), "r": (110, 32, 42),
        "P": (190, 44, 56), "F": (224, 182, 142), "f": (196, 152, 110), "E": (20, 16, 14),
        "B": (122, 86, 54), "b": (84, 58, 38), "W": (238, 234, 222), "w": (196, 190, 176),
        "T": (52, 110, 104), "t": (36, 80, 76), "O": (214, 128, 52), "o": (170, 96, 38),
        "U": (124, 58, 140), "u": (88, 40, 104), "N": (48, 56, 110), "n": (34, 40, 84),
        "Y": (232, 200, 96), "H": (150, 148, 140), "h": (96, 94, 88),
        "D": (90, 84, 78), "d": (62, 58, 54), "L": (255, 70, 50), "V": (74, 140, 74),
        "C": (70, 30, 44), "M": (210, 60, 120),
    }
    base.update(kw)
    return base

PAL = {
    "player": _pal(D=(150, 44, 52), d=(110, 32, 42)),
    "hollow": _pal(S=(120, 116, 108), s=(92, 88, 82), D=(96, 88, 74), d=(70, 64, 52),
                   F=(198, 180, 150), f=(172, 154, 124), R=(120, 110, 96), r=(92, 84, 72)),
    "soldier": _pal(S=(150, 156, 170), s=(100, 106, 122), D=(88, 90, 106), P=(120, 90, 50)),
    "ashen": _pal(S=(96, 100, 120), s=(64, 68, 88), D=(52, 50, 66), d=(38, 36, 48), P=(150, 44, 56)),
    "jesus": _pal(W=(242, 238, 224), w=(206, 198, 180), G=(226, 188, 96), F=(230, 192, 150)),
    "bach": _pal(S=(70, 66, 84), s=(50, 48, 64), D=(44, 42, 60), d=(32, 30, 46),
                W=(232, 228, 218), H=(228, 224, 212), F=(226, 196, 158), B=(40, 36, 40)),
    "omid": _pal(S=(150, 140, 120), s=(90, 84, 78), D=(60, 24, 34), d=(40, 16, 24),
                F=(210, 180, 150), E=(255, 70, 50), G=(230, 190, 90), R=(200, 40, 50)),
    "namjoo": _pal(D=(124, 58, 140), d=(88, 40, 104), V=(74, 140, 74), G=(232, 200, 96),
                   F=(226, 200, 160)),
    "marigold": _pal(D=(52, 110, 104), d=(36, 80, 76), F=(226, 196, 164)),
    "ali": _pal(D=(214, 128, 52), d=(170, 96, 38), W=(240, 234, 220), F=(206, 160, 116)),
    "moses": _pal(D=(122, 100, 72), d=(94, 76, 54), W=(224, 216, 200), H=(200, 196, 186), F=(196, 158, 116)),
    "dio": _pal(D=(140, 44, 120), d=(100, 30, 88), F=(232, 204, 172), Y=(232, 200, 96)),
    "navabi": _pal(D=(150, 44, 54), d=(110, 32, 42), F=(230, 198, 162)),
    "prince": _pal(D=(48, 56, 110), d=(34, 40, 84), F=(230, 200, 168)),
}

# ------------------------------------------------------------- humanoid blocks
def _rows(*lines):
    w = max(len(x) for x in lines)
    return [x.ljust(w, ".") for x in lines]

HEADS = {
    "helmet": _rows(
        "....PPPP........",
        "...PPPPPPPP.....",
        "..SSSSSSSSSS....",
        "..SSssssSSsS....",
        "..SsKKKKsSS.....",
        "...SSSSSSS......",
    ),
    "hood": _rows(
        ".....DDDDDD.....",
        "....DDDDDDDD....",
        "...DDFFFFDD.....",
        "...DFEFFFF......",
        "...DDFFFFDD.....",
        "....DDDDDD......",
    ),
    "bare": _rows(
        "....HHHHHH......",
        "...HHHHHHHH.....",
        "...HFFFFFFH.....",
        "...FFEFFEFF.....",
        "...FFFFFFF......",
        "....FfFFFF......",
    ),
    "crown": _rows(
        "..G..GG..G......",
        "..GGGGGGGGG.....",
        "...GGGGGGG......",
        "...FFFFFF.......",
        "...FEFFEF.......",
        "....FFFFFF......",
    ),
    "jester": _rows(
        "..D.D.D.D.......",
        "...DDDDDDD......",
        "..DVUVUVDVD.....",
        "..DFFFFFFD.D....",
        "...FEFFEF..D....",
        "....DDDDDD......",
    ),
    "turban": _rows(
        "....WWWWWW......",
        "...WWWWWWWW.....",
        "..WwWWWWWWwW....",
        "...FFFFFFFF.....",
        "...FEFFEFF......",
        "...FFFFffF......",
    ),
    "wig": _rows(
        "..WW....WW......",
        ".WWWWWWWWWW.....",
        ".WWFFFFFFWW.....",
        ".WWFEFFEF WW....".replace(" ", "."),
        "..WFFFFFFW......",
        "...FFFFFF.......",
    ),
    "hoodless": _rows(
        "....DDDDDD......",
        "...DDDDDDDD.....",
        "...DFFFFFFD.....",
        "...DFEFFEFD.....",
        "...DFFFFFFD.....",
        "....DDDDDD......",
    ),
}

def _torso(arm="down"):
    if arm == "attack":
        arms = [
            "..SS........SSSS",
            "..SS.......SSSSS",
            "..FF........FFFF",
        ]
    elif arm == "drink":
        arms = [
            "..SS........FF..",
            "..SS.......FF...",
            "..FF.........s..",
        ]
    else:  # down (cast also uses the extended arm)
        arms = [
            "..SS........SS..",
            "..SS........SS..",
            "..FF........FF..",
        ]
    if arm == "cast":
        arms = [
            "..SS........SSSS",
            "..SS.......SSSSS",
            "..FF........FFFF",
        ]
    chest = [
        ".SSSSSSSSSSSS...",
        ".SSSSssssssSS...",
        ".SSSSssssssSS...",
        "..gGGGGGGGGg....",
        "..BBBBBBBBBB....",
    ]
    return arms + chest

LEGS = {
    "stand": _rows(
        "..sss....sss....",
        "..sss....sss....",
        "..sss....sss....",
        "..bb.....bb.....",
        ".bbb.....bbb....",
        ".KKK.....KKK....",
    ),
    "run1": _rows(
        ".sss............",
        ".sss....sss.....",
        "..ss...ss.ss....",
        "..ss..ss...bb...",
        ".bb...bb....bb..",
        "KKK...KKK...KK..",
    ),
    "run2": _rows(
        ".....sss.sss....",
        "....sss...sss...",
        "...ss......ss...",
        "..bb.......bb...",
        ".bbb......bbb...",
        "KKK.......KKK...",
    ),
}

ROBE = _rows(
    ".DDDDDDDDDDDD...",
    ".DDDDDDDDDDDD...",
    "..DDDDDDDDDD....",
    "..DdDDDDDDdD....",
    "..DDDDDDDDDD....",
    ".DDDDDDDDDDDD...",
    ".DDDDDDDDDDDD...",
    "..DDDDDDDDDD....",
    ".bbDDDDDDDDbb...",
    ".KKDDDDDDDDKK...",
)

# --------------------------------------------------------------- full bosses
JESUS = _rows(
    ".....GGGGGG.......",
    "....G......G......",
    ".....GGGGGG.......",
    "....HHHHHHHH......",
    "...HHFFFFFFHH.....",
    "...HFEFFFFEH......",
    "...HFFFFFFfH......",
    "....HFFFFFF.......",
    ".....FFFFFF.......",
    "..WWWWWWWWWWW.....",
    ".WWWWwWWWWWWWW....",
    ".WWWWWWGGWWWWW.F..",
    ".WWWWGGGWWWWW..F..",
    ".WWWWWWWWWWW......",
    "..WWWWwWWWWW......",
    ".WWWWWWWWWWWW.....",
    ".WWwWWWWWWwWW.....",
    ".WWWWWWWWWWW......",
    "..WWWWWWWWWW......",
    "..WWwWWWWwWW......",
    ".WWWWWWWWWWWW.....",
    ".WWWWWWWWWWWW.....",
    "..WWWWWWWWWW......",
    "..bbWWWWWWbb......",
    ".KKKWWWWWWKKK.....",
)
JESUS_ATK = _rows(
    ".....GGGGGG.......",
    "....G......G......",
    ".....GGGGGG.......",
    "....HHHHHHHH......",
    "...HHFFFFFFHH.....",
    "...HFEFFFFEH......",
    "...HFFFFFFfH......",
    "....HFFFFFF.......",
    ".....FFFFFF.......",
    "..WWWWWWWWWWW..FF.",
    ".WWWWwWWWWWWWWFFF.",
    ".WWWWWWGGWWWWW....",
    ".WWWWGGGWWWWW.....",
    ".WWWWWWWWWWW......",
    "..WWWWwWWWWW......",
    ".WWWWWWWWWWWW.....",
    ".WWwWWWWWWwWW.....",
    ".WWWWWWWWWWW......",
    "..WWWWWWWWWW......",
    "..WWwWWWWwWW......",
    ".WWWWWWWWWWWW.....",
    ".WWWWWWWWWWWW.....",
    "..WWWWWWWWWW......",
    "..bbWWWWWWbb......",
    ".KKKWWWWWWKKK.....",
)

BACH = _rows(
    "..WW....WW........",
    ".WWWWWWWWWW.......",
    ".WWFFFFFFWW.......",
    ".WWFEFFEF WW......".replace(" ", "."),
    "..WFFFFFFW........",
    "...FFFFFF.........",
    "..WWWWWWWWWW......",
    ".SSSSSSSSSSSS..F..",
    ".SSSWWWWWWSSS.FF..",
    ".SSSWWWWWWSSS.....",
    ".SSSSSSSSSSSS.....",
    ".sSSSSSSSSSSs.....",
    "..BBBBBBBBBB......",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    "..DDDBBBDDD.......",
    "..bb.BBB.bb.......",
    ".KKK.BBB.KKK......",
)
BACH_ATK = _rows(
    "..WW....WW........",
    ".WWWWWWWWWW.......",
    ".WWFFFFFFWW.......",
    ".WWFEFFEF WW......".replace(" ", "."),
    "..WFFFFFFW........",
    "...FFFFFF.........",
    "..WWWWWWWWWW..FF..",
    ".SSSSSSSSSSSSFFF..",
    ".SSSWWWWWWSSS.....",
    ".SSSWWWWWWSSS.....",
    ".SSSSSSSSSSSS.....",
    ".sSSSSSSSSSSs.....",
    "..BBBBBBBBBB......",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    ".DDDDBBBBDDDD.....",
    "..DDDBBBDDD.......",
    "..bb.BBB.bb.......",
    ".KKK.BBB.KKK......",
)

OMID = _rows(
    "..G..G..G..G..G...",
    "..GGGGGGGGGGGGG...",
    "..GGGGGGGGGGGGG...",
    "..SSSSSSSSSSSSS...",
    "..SSEEESSSEESSS...",
    "..SSSSSSSSSSSSS...",
    "..sSSSSSSSSSSSs...",
    ".SSSSSSSSSSSSSSS..",
    "SSSSSSSSSSSSSSSSF.",
    "SSSssSSSSSSssSSSS.",
    "SSSSsSSRRSSsSSSS..",
    "SSSSSSSSSSSSSSSS..",
    ".SSSSSSSSSSSSSS...",
    "..BBBBBBBBBBBB....",
    "..DDDDDDDDDDDD....",
    "..DDDDDDDDDDDD....",
    "..DDDDdDDdDDDD....",
    "..DDDDDDDDDDDD....",
    "..DDDDDDDDDDDD....",
    "..DDDDBBBDDDDD....",
    "..DDDDBBBBDDDD....",
    "..DDDDBBBBDDDD....",
    "...DDDBBBDDD......",
    "...bbbBBBbbb......",
    "..KKKKBBBKKKK.....",
    "..................",
    "..................",
)
OMID_ATK = _rows(
    "..G..G..G..G..G...",
    "..GGGGGGGGGGGGG...",
    "..GGGGGGGGGGGGG...",
    "..SSSSSSSSSSSSS...",
    "..SSEEESSSEESSS...",
    "..SSSSSSSSSSSSS...",
    "..sSSSSSSSSSSSs...",
    ".SSSSSSSSSSSSSSS..",
    "SSSSSSSSSSSSSSS...",
    "SSSssSSSSSSssSSSS.",
    "SSSSsSSRRSSsSSSSFF",
    "SSSSSSSSSSSSSSFFFF",
    ".SSSSSSSSSSSSSS...",
    "..BBBBBBBBBBBB....",
    "..DDDDDDDDDDDD....",
    "..DDDDDDDDDDDD....",
    "..DDDDdDDdDDDD....",
    "..DDDDDDDDDDDD....",
    "..DDDDDDDDDDDD....",
    "..DDDDBBBDDDDD....",
    "..DDDDBBBBDDDD....",
    "..DDDDBBBBDDDD....",
    "...DDDBBBDDD......",
    "...bbbBBBbbb......",
    "..KKKKBBBKKKK.....",
    "..................",
    "..................",
)

NAMJOO = _rows(
    "..D.D.D.D.........",
    "...DDDDDDD........",
    "..DVUVUVDVD.......",
    "..DFFFFFFD........",
    "...FEFFEF.D.......",
    "....DDDDDD........",
    ".UVUVUVUVUVU......",
    ".VUVUVUVUVUV..FF..",
    ".UVUVUVUVUVU..FF..",
    "..BBBBBBBBBB......",
    "..UVUVUVUVUV......",
    "..VUVUVUVUV.......",
    "...ss....ss.......",
    "...ss....ss.......",
    "..bb......bb......",
    ".KKK......KKK.....",
)

SWORD = _rows(
    "BBBBSSSSSSSSSSW",
    "KBGGSSSSSSSSSWW",
    "BBBBSSSSSSSSSSW",
)
GREATSWORD = _rows(
    "BBSSSSSSSSSSSSSSSSSW",
    "KBGGSSSSSSSSSSSSSSWW",
    "BBSSSSSSSSSSSSSSSSSW",
)
AXE = _rows(
    ".....SSSS",
    "....SSSSSS",
    "B..SSSSSSS",
    "BB.SSSSSSS",
    "BBB.SSSS..",
    "BBB.BB....",
    "BBB.BB....",
    "KB..BB....",
)
STAFF = _rows(
    ".YY.",
    "YWGY",
    ".GGG",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    "..B.",
    ".KK.",
)
FLASK = _rows(
    "...KK...",
    "...WW...",
    "..WWWW..",
    ".WKOOOKW",
    ".WOOOOOW",
    ".WOOOOOW",
    "..WOOOW.",
    "..WWWW..",
)
HALO = _rows(
    "...GGGGGG...",
    "..G......G..",
    ".G........G.",
    "..G......G..",
    "...GGGGGG...",
)

ROLL = _rows(
    "....PPPP........",
    "..SSSSSSSSSS....",
    ".SSSSSSSSSSss...",
    ".SSsKKKKsSSSS...",
    "SSSSSSSSSSSSs...",
    "SSSSsGGsSSSS....",
    "..sSSSSSSSs.....",
    "...ss..ss.......",
    "..bbb..bbb......",
    ".KKK....KKK.....",
)

# -------------------------------------------------------------------- factory
def _bake(rows, palette, px=PX):
    w = max(len(r) for r in rows) * px
    h = len(rows) * px
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            c = palette.get(ch)
            if c is not None:
                surf.fill(c + (255,), (x * px, y * px, px, px))
    # outline pass
    try:
        mask = pygame.mask.from_surface(surf)
        sil = mask.to_surface(setcolor=OUTLINE, unsetcolor=(0, 0, 0, 0))
    except Exception:
        return surf
    out = pygame.Surface((w + px * 2, h + px * 2), pygame.SRCALPHA)
    for dx, dy in ((-px, 0), (px, 0), (0, -px), (0, px)):
        out.blit(sil, (px + dx, px + dy))
    out.blit(surf, (px, px))
    return out

_outline_cache = {}
_flip_cache = {}
_flash_cache = {}

def flip(surf):
    k = id(surf)
    if k not in _flip_cache:
        _flip_cache[k] = pygame.transform.flip(surf, True, False)
    return _flip_cache[k]

def flash_of(surf):
    k = id(surf)
    if k not in _flash_cache:
        out = surf.copy()
        w, h = surf.get_size()
        px = pygame.PixelArray(out)
        # iterate opaque pixels only (small sprites: fine)
        for yy in range(h):
            for xx in range(w):
                if px[xx, yy][3] > 0:
                    px[xx, yy] = (255, 240, 230, 255)
        del px
        _flash_cache[k] = out
    return _flash_cache[k]

def _humanoid(name, head, palette, px=PX, robe=False):
    pal = PAL[name]
    frames = {}
    legsets = {"idle": LEGS["stand"], "run1": LEGS["run1"], "run2": LEGS["run2"],
               "attack": LEGS["run1"] if head != "hoodless" else LEGS["stand"]}
    if robe:
        return {"idle": _bake(HEADS[head] + _torso("down") + ROBE, pal, px)}
    for fname, legs in legsets.items():
        arm = "attack" if fname == "attack" else "down"
        frames[fname] = _bake(HEADS[head] + _torso(arm) + legs, pal, px)
    frames["drink"] = _bake(HEADS[head] + _torso("drink") + LEGS["stand"], pal, px)
    frames["cast"] = _bake(HEADS[head] + _torso("cast") + LEGS["stand"], pal, px)
    frames["roll"] = _bake(ROLL, pal, px)
    return frames

def build_library():
    lib = {}
    lib["player"] = _humanoid("player", "helmet", PAL["player"])
    lib["hollow"] = _humanoid("hollow", "hood", PAL["hollow"])
    lib["soldier"] = _humanoid("soldier", "helmet", PAL["soldier"])
    lib["ashen"] = _humanoid("ashen", "helmet", PAL["ashen"])
    lib["marigold"] = _humanoid("marigold", "hood", PAL["marigold"], robe=True)
    lib["ali"] = _humanoid("ali", "turban", PAL["ali"])
    lib["moses"] = _humanoid("moses", "bare", PAL["moses"], robe=True)
    lib["dio"] = _humanoid("dio", "hoodless", PAL["dio"])
    lib["navabi"] = _humanoid("navabi", "bare", PAL["navabi"])
    lib["prince"] = _humanoid("prince", "crown", PAL["prince"])
    lib["jesus"] = {"idle": _bake(JESUS, PAL["jesus"]), "attack": _bake(JESUS_ATK, PAL["jesus"]),
                    "cast": _bake(JESUS_ATK, PAL["jesus"])}
    lib["bach"] = {"idle": _bake(BACH, PAL["bach"]), "attack": _bake(BACH_ATK, PAL["bach"]),
                   "cast": _bake(BACH_ATK, PAL["bach"])}
    lib["omid"] = {"idle": _bake(OMID, PAL["omid"], 4), "attack": _bake(OMID_ATK, PAL["omid"], 4),
                   "cast": _bake(OMID, PAL["omid"], 4)}
    lib["namjoo"] = {"idle": _bake(NAMJOO, PAL["namjoo"]), "attack": _bake(NAMJOO, PAL["namjoo"]),
                     "run1": _bake(NAMJOO, PAL["namjoo"]), "run2": _bake(NAMJOO, PAL["namjoo"])}
    lib["weapons"] = {
        "sword": _bake(SWORD, PAL["player"], 2),
        "greatsword": _bake(GREATSWORD, PAL["omid"], 3),
        "axe": _bake(AXE, PAL["hollow"], 2),
        "staff": _bake(STAFF, PAL["jesus"], 2),
    }
    lib["flask"] = _bake(FLASK, PAL["player"], 2)
    lib["halo"] = _bake(HALO, PAL["jesus"], 3)
    return lib

LIB = None

def sprites():
    global LIB
    if LIB is None:
        LIB = build_library()
    return LIB
