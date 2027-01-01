"""Pixel-art factory for the first-person dungeon crawler.

Characters are assembled from head/torso/legs pixel blocks at a larger,
more detailed resolution than the previous side-scroller, with per-type
palettes, shading columns and white-flash variants. Bosses get bespoke maps.
The player's foreground sword/gauntlet, shield and flask live here too.
"""
import pygame

OUTLINE = (14, 12, 18, 255)


def _pal(**kw):
    base = {
        ".": None, "K": (28, 26, 34), "W": (238, 236, 228), "w": (196, 192, 180),
        "E": (16, 10, 12), "R": (196, 40, 48), "r": (134, 28, 38),
        "S": (178, 186, 202), "s": (110, 118, 138), "D": (72, 78, 98),
        "G": (222, 180, 88), "g": (168, 134, 58), "Y": (242, 214, 140),
        "B": (124, 88, 56), "b": (84, 58, 38), "F": (228, 186, 146),
        "f": (198, 154, 116), "H": (168, 164, 156), "h": (104, 100, 94),
        "T": (56, 116, 110), "t": (38, 84, 80), "O": (220, 132, 52),
        "o": (172, 98, 38), "U": (130, 62, 146), "u": (92, 44, 104),
        "N": (52, 60, 118), "n": (36, 42, 88), "P": (198, 48, 58),
        "L": (255, 80, 60), "V": (84, 150, 84), "C": (148, 40, 48),
        "c": (104, 28, 38), "M": (214, 64, 116), "Z": (96, 140, 150),
        "z": (62, 98, 108),
    }
    base.update(kw)
    return base


PAL = {
    "skeleton": _pal(W=(240, 238, 230), w=(198, 194, 182), E=(24, 8, 10), R=(210, 30, 36)),
    "hollow": _pal(S=(126, 120, 110), s=(96, 90, 82), D=(88, 78, 64), d=(64, 56, 44),
                   F=(202, 184, 154), f=(174, 156, 126), C=(120, 110, 96), c=(92, 84, 72)),
    "knight": _pal(S=(168, 178, 198), s=(112, 120, 140), D=(80, 86, 106), P=(196, 44, 56)),
    "ashen": _pal(S=(104, 108, 130), s=(70, 74, 96), D=(50, 48, 64), d=(36, 34, 48), P=(170, 40, 50)),
    "drowned": _pal(S=(120, 128, 124), s=(88, 98, 96), D=(72, 92, 88), d=(52, 70, 68),
                    F=(190, 196, 178), f=(158, 168, 150), C=(104, 118, 110), c=(78, 92, 86)),
    "cultist": _pal(D=(88, 48, 110), d=(62, 32, 80), C=(110, 60, 132), c=(78, 42, 96),
                    F=(214, 204, 182), G=(222, 180, 88)),
    "royal": _pal(S=(188, 172, 120), s=(140, 126, 86), D=(96, 84, 56), P=(150, 30, 44), C=(150, 30, 44), c=(110, 22, 34)),
    "jesus": _pal(W=(244, 240, 226), w=(208, 200, 182), G=(230, 192, 96), F=(232, 196, 154), H=(196, 188, 172)),
    "buddha": _pal(G=(232, 180, 84), g=(186, 140, 60), Y=(246, 204, 120), R=(196, 84, 40), r=(158, 62, 30),
                   F=(238, 196, 110), B=(70, 44, 30)),
    "bach": _pal(S=(74, 70, 88), s=(54, 52, 68), D=(46, 44, 62), d=(34, 32, 48),
                 W=(236, 232, 222), H=(228, 224, 214), F=(230, 200, 162), B=(42, 38, 44)),
    "omid": _pal(S=(156, 146, 126), s=(98, 92, 82), D=(64, 26, 36), d=(44, 18, 26),
                 F=(214, 184, 154), G=(232, 192, 92), R=(204, 42, 54), C=(118, 26, 38), c=(84, 18, 28)),
    "namjoo": _pal(D=(130, 62, 146), d=(92, 44, 104), V=(84, 150, 84), G=(232, 200, 96), F=(230, 204, 164)),
    "marigold": _pal(D=(56, 116, 110), d=(38, 84, 80), F=(230, 200, 168)),
    "ali": _pal(D=(220, 132, 52), d=(172, 98, 38), W=(242, 236, 222), F=(210, 164, 120)),
    "moses": _pal(D=(126, 104, 74), d=(96, 78, 54), W=(226, 218, 202), H=(204, 198, 184), F=(200, 162, 120)),
    "dio": _pal(D=(146, 48, 126), d=(104, 34, 92), F=(236, 208, 176), Y=(232, 200, 96)),
    "navabi": _pal(D=(154, 46, 56), d=(114, 34, 44), F=(234, 204, 166)),
    "prince": _pal(D=(52, 60, 118), d=(36, 42, 88), F=(234, 204, 172)),
    "player": _pal(),
}


def _rows(*lines):
    w = max(len(x) for x in lines)
    return [x.ljust(w, ".") for x in lines]


# ---- heads (8 rows, ~24 wide) ----------------------------------------------
HEADS = {
    "skull": _rows(
        "......WWWWWWWW..........",
        "....WWWWWWWWWWWW........",
        "...WWWWWWWWWWWWWW.......",
        "...WWERWWWWWREWW........",
        "...WWWWWEEWWWWWW........",
        "....WWWWWWWWWW..........",
        ".....W.W.W.W.W..........",
        "......WWWWWW............",
    ),
    "hood": _rows(
        ".....DDDDDDDDDDD........",
        "....DDDDDDDDDDDDD.......",
        "...DDDFFFFFFFDDD........",
        "...DDFEFFFFFEFDD........",
        "...DDFFFFFFFDDD.........",
        "....DDdFFFFFddD.........",
        ".....DDDDDDDDD..........",
        "......DDDDDD............",
    ),
    "helmet": _rows(
        "....PPPPPP..............",
        "...PPPPPPPPPP...........",
        "..SSSSSSSSSSSSSS........",
        "..SSSssssssSSSSS........",
        "..SsKKKKKKKsssSS........",
        "..SSSSSSSSSSSSS.........",
        "...SSSSSSSSSS...........",
        "....ssssssss............",
    ),
    "crown": _rows(
        "..G...G...G...G.........",
        "..GGGGGGGGGGGGGG........",
        "...GGGGGGGGGGGG.........",
        "....FFFFFFFFFF..........",
        "....FEFFFFFEEF..........",
        "....FFFFFFFFFF..........",
        ".....FFFFFFFF...........",
        "......ffffff............",
    ),
    "wig": _rows(
        "..WW......WW............",
        ".WWWWWWWWWWWW...........",
        ".WWFFFFFFFFWW...........",
        "..WFEFFFFFEFW...........",
        "..WFFFFFFFFW............",
        "...FFFFFFFF.............",
        "....FFFFFFf.............",
        ".....fffff..............",
    ),
    "buddha": _rows(
        ".........GG...........",
        "........GGGG..........",
        "......GGGGGGGG........",
        ".....GGGGGGGGGG.......",
        "....GFEFGFGFEFG.......",
        "....GGGGGGGGGGG.......",
        ".....GGgGGgGGG........",
        "......GGGGGG..........",
    ),
    "beard": _rows(
        "....HHHHHHHHH...........",
        "...HHFFFFFFFHH..........",
        "...HFEFFFFFEFH..........",
        "...HFFFFFFFFH...........",
        "....HFWFFFFWH...........",
        "....HHWWWWWHH...........",
        ".....HWWWWWH............",
        "......WWWWW.............",
    ),
    "turban": _rows(
        ".....WWWWWWWW...........",
        "....WWWWWWWWWW..........",
        "...WWwWWWWWWwWW.........",
        "....FFFFFFFFFF..........",
        "....FEFFFFEFF...........",
        "....FFFFFFFFF...........",
        ".....FFFFFFFF...........",
        "......ffffff............",
    ),
    "bare": _rows(
        "....HHHHHHHH............",
        "...HHHHHHHHHH...........",
        "...HFFFFFFFFH...........",
        "...FFEFFEFF.............",
        "...FFFFFFFF.............",
        "....FfFFFFf.............",
        ".....FFFFFF.............",
        "......ffff..............",
    ),
    "jester": _rows(
        "..D.D..D.D..D...........",
        "...DDDDDDDDDDD..........",
        "..DVUVUVUVUVUD..........",
        "..DFFFFFFFFFDD..........",
        "...FEFFFEFFD.D..........",
        "....FFFFFFFF............",
        ".....FFFFFF.............",
        "......ffff..............",
    ),
    "hoodless": _rows(
        "....DDDDDDDD............",
        "...DDDDDDDDDD...........",
        "...DFFFFFFFFD...........",
        "...DFEFFFFEFD...........",
        "...DFFFFFFFFD...........",
        "....DDDDDDDD............",
        ".....DDDDDD.............",
        "......dddd..............",
    ),
}

# ---- torsos (14 rows) -------------------------------------------------------
def _torso(style="armor", arm="down"):
    if style == "ribs":  # skeleton ribcage
        rows = [
            "..WWWWWWWWWWWWWWWW......",
            ".W..WW..WW..WW..WW......",
            ".W..WW..WW..WW..WW......",
            "..WWWWWWWWWWWWWW........",
            ".W..WW..WW..WW..WW......",
            ".W..WW..WW..WW..WW......",
            "..WWWWWWWWWWWWWW........",
            "....WWWWWWWWWW..........",
            "...WW..WW..WW..WW.......",
            "...WW..........WW.......",
            "....WWWWWWWWWW..........",
        ]
        return rows
    chest = {
        "armor": [
            ".SSSSSSSSSSSSSSSS.......",
            "SSSSSSSSSSssssSS......",
            ".SSSSSSSSSSSSSSS......",
            ".SsSSSSSSSSsSSSS......",
            "..BBBBBBBBBBBBBB......",
            "..BBGGGBBBBBBGGG......",
            "..BBBBBBBBBBBBBB......",
            "..DDDDDDDDDDDDDD......",
            "..DDDDDDDDDDDDDD......",
            "..DDdDDDDDDDDdDD......",
        ],
        "tattered": [
            ".CCCCCCCCCCCCCCC......",
            "CCCCcccCCCCCCCCc......",
            ".CCCCCCCCCCCCCCC......",
            ".CcCCCCCCCCCCCCc......",
            "..BBBBBBBBBBBBBB......",
            "..cccccccccccccc......",
            "..cCcCcCCCcCcCCC......",
            "..cccccccccccccc......",
            "...cccccccccccc.......",
            "...ccCCCCCcccC........",
        ],
        "robe": [
            ".DDDDDDDDDDDDDDD......",
            "DDDDDDDDDDDDDDDD......",
            ".DDDDDdDDDDDDdDD......",
            ".DDDDDDDDDDDDDDD......",
            "..DDDDDDDDDDDDDD......",
            "..BBBBBBBBBBBBBB......",
            "..DDDDDDDDDDDDDD......",
            "..DDdDDDDDDDDdDD......",
            "..DDDDDDDDDDDDDD......",
            "..DDDDDDDDDDDDDD......",
        ],
        "coat": [
            ".SSSSSSSSSSSSSSS......",
            ".SSSSWWWWWWSSSS.......",
            ".SSSSWwWWwWSSSS.......",
            ".SSSSSWWWSSSSSS.......",
            ".SSSSSWWWSSSSSS.......",
            "..BBBBBBBBBBBBBB......",
            ".DDDDDBBBBDDDDDD......",
            ".DDDDDBBBBDDDDDD......",
            ".DDDDDBBBBDDDDDD......",
            ".DDDDBBBBBDDD...........",
        ],
        "belly": [  # buddha golden torso
            ".GGGGGGGGGGGGGGG......",
            "GGGGGGGGGGGGGGGGG.....",
            ".GGGGGYGGGGGGGGG......",
            ".GGGGGGGGGGGGGG.......",
            "..BBBBBBBBBBBB..........",
            ".RRRRRRRRRRRRRRR......",
            ".RRRrRRRRRrRRRRR......",
            "..RRRRRRRRRRRRR.......",
            "..RRRRRRRRRRRR........",
            "...RRRRRRRRRRR........",
        ],
    }[style]
    if arm == "raised":
        arms = [
            "..SS...........SSS......",
            "..SS..........SSSS......",
            "..FF.........FF.........",
            "..FF........sS..........",
        ]
    elif arm == "attack":
        arms = [
            "..SS........................",
            "..SS........SSSSSSSSSSS.....",
            "..FF........FFFFFFFFFF......",
            "..FF........SSSSSSSSSSS.....",
        ]
    elif arm == "cast":
        arms = [
            "..SS..................SS..",
            "..FF...SSSS....SSSS.FF....",
            ".......SSSS....SSSS.......",
            ".......FFFF.FFFF..........",
        ]
    else:  # down
        arms = [
            "..SS..........SS..........",
            "..SS..........SS..........",
            "..FF..........FF..........",
            "..FF..........FF..........",
        ]
    if style == "robe":
        return arms + chest
    return arms + chest

LEGS = {
    "armor": _rows(
        "..sss............sss......",
        "..sss............sss......",
        "..sss............sss......",
        "..DDD............DDD......",
        "..DDDD..........DDDD......",
        "..KKKK..........KKKK......",
    ),
    "cloth": _rows(
        "..ccc............ccc......",
        "..ccc............ccc......",
        "..ccc............ccc......",
        "..ccc............ccc......",
        "..bbb............bbb......",
        "..KKK............KKK......",
    ),
    "bone": _rows(
        "...WW............WW.......",
        "...WW............WW.......",
        "...Ww............Ww.......",
        "....WW..........WW........",
        "....WW..........WW........",
        "...WWWW........WWWW.......",
    ),
    "robe": _rows(
        ".DDDDDDDDDDDDDDDDD.......",
        ".DDDDDDDDDDDDDDDDD.......",
        "..DDDDDDDDDDDDDDD........",
        "..DDdDDDDDDDDDdDD........",
        ".bbDDDDDDDDDDDDbb........",
        ".KKDDDDDDDDDDDDKK........",
    ),
}

LEG_RUN1 = _rows(
    ".sss....................",
    "..sss......sss..........",
    "...ss.....ss.ss.........",
    "..ss.....ss...bbb.......",
    ".bb.....bb.....bbb......",
    "KKK....KKK......KKK.....",
)
LEG_RUN2 = _rows(
    "................sss.sss.",
    "...............sss...sss",
    "..............ss......ss",
    ".............bb......bb.",
    "............bbb......bbb",
    "...........KKK......KKK.",
)
LEG_RUNS = {"run1": LEG_RUN1, "run2": LEG_RUN2}

# ---- bespoke boss maps -------------------------------------------------------
JESUS = _rows(
    ".........GGGGGGG..........",
    "........G.......G.........",
    ".........GGGGGGG..........",
    "........HHHHHHHH..........",
    ".......HHFFFFFFHH.........",
    ".......HFEFFFFEF..........",
    ".......HFFFFFFfH..........",
    "........HFFFFFF...........",
    ".........FFFFFF...........",
    "....WWWWWWWWWWWWWW........",
    "...WWWWwWWWWWWWWWWW..FF...",
    "...WWWWWWGGWWWWWWWWW.FF...",
    "...WWwWWWGGGGWWWWWWw......",
    "...WWWWWWWGGWWWWWW........",
    "....WWWWWWWWWWWWWW........",
    "....WWwWWWWWWWWwWW........",
    "...WWWWWWWWWWWWWWWW.......",
    "...WWwWWWWWWWWWWwWW.......",
    "...WWWWWWWWWWWWWWWW.......",
    "...WWWWwWWWWWWWWwWW.......",
    "....WWWWWWWWWWWWWW........",
    "...WWWWWWWWWWWWWWWW.......",
    "...WWwWWWWWWWWWWwWW.......",
    "....WWWWWWWWWWWWWW........",
    "....WwWWWWWWWWWWwW........",
    "...WWWWWWWWWWWWWWWW.......",
    "...WWWWWWWWWWWWWWWW.......",
    "....bbbWWWWWWWWbbb........",
    "...KKK.WWWWWWWW.KKK.......",
)
BUDDHA = _rows(
    ".....GG...GG...GG..........",
    "....GGGGGGGGGGGGGGG........",
    "...GGGGgGGGGGGgGGGG........",
    "...YYYYYYYYYYYYYYY.........",
    "..YYYYYYYYYYYYYYYYY........",
    "..YYEEYYYYYYYYYYEEYY.......",
    "..YYYYYYYYYYYYYYYYY........",
    "..YYYYYgggggYYYYYYY........",
    "...YYYYYYYYYYYYYY..........",
    "..FFFFFFFFFFFFFFFFFF.......",
    ".FFFFfFFFFFFFFFFFfFFFF.FF..",
    ".FFFFfFFFFFFFFFFFfFFFF.FF..",
    "..FFFFFFFFFFFFFFFFFF.......",
    "..RRRRRRRRRRRRRRRRRR.......",
    "..RRrRRRRRRRRRRRrRRR.......",
    "..RRRRRRRRRRRRRRRRRR.......",
    ".RRRRRRRRRRRRRRRRRRRR......",
    ".RRRrrrRRRRRRRrrrRRR.......",
    "..RRRRRRRRRRRRRRRRRR.......",
    "..RRRRRRRRRRRRRRRRRR.......",
    "...BBBBBBBBBBBBBBBB........",
    "...bbbbbbbbbbbbbbbb........",
)
OMID = _rows(
    "..G...G...G...G...G.......",
    "..GGGGGGGGGGGGGGGGG.......",
    "..GGGGgGGgGGgGGGGGG.......",
    "..SSSSSSSSSSSSSSSSS.......",
    "..KKKKKKKKKKKKKKKKK.......",
    "..SKKSSSSSSSSSSKKSS.......",
    "..SSKKSSSSSSSSKKSSS.......",
    "..SSSSSSSSSSSSSSSSS.......",
    "..SSSSSSKKKKSSSSSSS.......",
    ".SSSSSSSSSSSSSSSSSSS......",
    "SSSSSSSSSSSSSSSSSSSSSF....",
    "SSSSSSSSSSSSSSSSSSSSsFF...",
    "SSSSSSSSSSSSSSSSSSS.SFF...",
    ".SSSSSSSSSSSSSSSS...FF....",
    "..DDDDDDDDDDDDDDDD........",
    "..DCCCCCCCCCCCCCCD........",
    "..DCCCCCCGGGCCCCCD........",
    "..DCCCCGGGGCCCCCCD........",
    "..DCCCCCCCCgCCCCCD........",
    "..DCCCCCCCCCCCCCCD........",
    "..GGGGGGGGGGGGGGGG........",
    "..DDDDDDDDDDDDDDDD........",
    "..DDDDdDDDDDDdDDDD........",
    "..DDDDDDDDDDDDDDDD........",
    "...DDDCCCCDDDDDDD.........",
    "...DDDCCCCDDDDDDD.........",
    "...cccCCCcccDDDD..........",
    "..KKKkCCCckKKKK...........",
    "..KKKKkCkKKKK.............",
)
BACH = _rows(
    "..WW......WW............",
    ".WWWWWWWWWWWW...........",
    ".WWFFFFFFFFWW...........",
    "..WFEFFFFFEFW...........",
    "..WFFFFFFFFW............",
    "...FFFFFFFF.............",
    "....FFfFFFFF..............",
    "..SSSSSSSSSSSSSS..FF......",
    ".SSSSSSSSSSSSSSSS.FF......",
    ".SSSSWWWWWWSSSSSS.......",
    ".SSSWwWWWWWSSSSSS.......",
    ".SSSSSWWWSSSSSSSS.......",
    ".SSSSSWWWSSSSSSSS.......",
    "..BBBBBBBBBBBBBB........",
    ".DDDDDBBBBDDDDDD........",
    ".DDDDDBBBBDDDDDD........",
    ".DDDDDBBBBDDDDDD........",
    ".DDDDDBBBBDDDDDD........",
    ".DDDDDBBBBDDDDDD........",
    "..DDDDBBBBDDDDD.........",
    "..DDDDBBBBDDDDD.........",
    "...bbbBBBbbb............",
    "..KKKB..BBBK............",
)

# ---- weapons -----------------------------------------------------------------
SWORD = _rows(
    "BBBBBSSSSSSSSSSSSSSSSSSW..",
    "BKBGGSSSSSSSSSSSSSSSSWWWW.",
    "BBBBBSSSSSSSSSSSSSSSSSSW..",
)
GREATSWORD = _rows(
    "BBBBSSSSSSSSSSSSSSSSSSSSSSSSSSSSW...",
    "BKKBGGSSSSSSSSSSSSSSSSSSSSSSSWWWW...",
    "BBBBSSSSSSSSSSSSSSSSSSSSSSSSSSSSW...",
)
RUSTY = _rows(
    "BBBBSSSSsSSSSSSSSSSSSSSsW...",
    "BKBbSSSSSSSSSSsssSSSSSWWW...",
    "BBBBSSSSsSSSSsSSSSSSSSsW....",
)
AXE = _rows(
    "......SSSSSS....",
    "....SSSSSSSS....",
    "BBSSSSSSSSSS....",
    "BBBBSSSSSSSS....",
    "BBBBBSSSS.......",
    "BBBBBB..........",
    "BBBBBB..........",
    "KBBB............",
)
CROSS_STAFF = _rows(
    "..G.G....",
    "..GGG....",
    ".GGGGGGG.",
    "..G.G....",
    "..GBG....",
    "..BBB....",
    "..BBB....",
    "..BBB....",
    "..bbb....",
    "..bbb....",
    "..bbb....",
    "..bbb....",
    "..bbb....",
    ".KKKKK...",
)
ORB_STAFF = _rows(
    ".YYY.....",
    "YWWWY....",
    "YGGGY....",
    ".GGG.....",
    "..U......",
    "..U......",
    "..U......",
    "..U......",
    "..U......",
    "..U......",
    "..U......",
    "..U......",
    ".uuu.....",
)

# ---- foreground (player view): sword + gauntlet, shield, flask ---------------
GAUNTLET = _rows(
    "..SSSSSS................",
    ".SSSSSSSSSS.............",
    "SSSSSSSSsSSSS...TT......",
    "SSSsSSSSsSSsSSTTTT......",
    "SSSSSSSsSSSSsTTTTT......",
    ".SSSSsSSSSsSTTTTTT......",
    "..SSSSsSSsTTTTTTT.......",
    "...SSSSsTTTTTTTT........",
    "....SSsTTTTTTTTT........",
    ".....sTTTTTTTTTT........",
    "..........TTTTTTT.......",
    "...........TTTTTT.......",
)
# gauntlet drawn big at bottom-right; hilt sits top-left of this sprite
BLADE = _rows(
    "BBBBSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSW",
    "KBGGSSSSSSSSSSSSSSSSSSSSSSSSsSSSSSSSSSSSSSSsSWWWW",
    "BBBBSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSW",
)
SHIELD = _rows(
    "..SSSSSSSSSSSSSS..",
    ".SSSSSSSSSSSSSSSS.",
    "SSSSSSSSGGGSSSSSSS",
    "SSsSSSSSSGSsSSSSsS",
    "SSSssSSSSSSSssSSS.",
    "SSSSssSSSSssSSSS..",
    "SSSSsSSGGSSsSSS...",
    ".SSSssSGGsSSsSS...",
    ".SSSSsSSsSSSSSS...",
    "..SSSsSSSSSSSS....",
    "...SSsSSSSSS......",
    "....SSSSSSS.......",
    ".....SSSSS........",
    "......SSS.........",
    ".......S..........",
)
FLASK_BIG = _rows(
    "......KKKK......",
    "......WWWW......",
    "....WWWWWWWW....",
    "...WWOOOOOOWW...",
    "..WOOOOOOOOOOW..",
    "..WOOwwOOwwOW...",
    "..WOOOOOOOOOOW..",
    "...WOOOOOOOW....",
    "....WWWWWWWW....",
)
HALO = _rows(
    "....GGGGGGGG....",
    "..GG........GG..",
    ".G............G.",
    "..GG........GG..",
    "....GGGGGGGG....",
)

# -------------------------------------------------------------------- factory
_out_cache = {}
_flip_cache = {}
_flash_cache = {}

def bake(rows, palette, px=4):
    w = max(len(r) for r in rows) * px
    h = len(rows) * px
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            c = palette.get(ch)
            if c is not None:
                surf.fill(c + (255,), (x * px, y * px, px, px))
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
        for yy in range(h):
            for xx in range(w):
                if px[xx, yy][3] > 0:
                    px[xx, yy] = (255, 244, 232, 255)
        del px
        _flash_cache[k] = out
    return _flash_cache[k]


def scaled(surf, factor):
    if factor == 1.0:
        return surf
    w = max(1, int(surf.get_width() * factor))
    h = max(1, int(surf.get_height() * factor))
    return pygame.transform.scale(surf, (w, h))


def _assemble(head, torso_style, legs_style, palette, px=4, arm="down", legs_rows=None):
    rows = HEADS[head] + _torso(torso_style, arm) + (legs_rows if legs_rows is not None else LEGS[legs_style])
    return bake(rows, palette, px)


def _humanoid(frames_spec, palette, px=4):
    out = {}
    for fname, (head, tstyle, lstyle, arm) in frames_spec.items():
        legs = LEG_RUNS.get(fname, None)
        out[fname] = _assemble(head, tstyle, lstyle, palette, px, arm, legs)
    return out


def build_library():
    lib = {}
    lib["skeleton"] = _humanoid({
        "idle": ("skull", "ribs", "bone", "down"),
        "windup": ("skull", "ribs", "bone", "raised"),
        "attack": ("skull", "ribs", "bone", "attack"),
        "run1": ("skull", "ribs", "bone", "down"),
        "run2": ("skull", "ribs", "bone", "down"),
    }, PAL["skeleton"])
    lib["hollow"] = _humanoid({
        "idle": ("hood", "tattered", "cloth", "down"),
        "windup": ("hood", "tattered", "cloth", "raised"),
        "attack": ("hood", "tattered", "cloth", "attack"),
        "run1": ("hood", "tattered", "cloth", "down"),
        "run2": ("hood", "tattered", "cloth", "down"),
    }, PAL["hollow"])
    lib["drowned"] = _humanoid({
        "idle": ("hood", "tattered", "cloth", "down"),
        "windup": ("hood", "tattered", "cloth", "raised"),
        "attack": ("hood", "tattered", "cloth", "attack"),
        "run1": ("hood", "tattered", "cloth", "down"),
        "run2": ("hood", "tattered", "cloth", "down"),
    }, PAL["drowned"])
    lib["knight"] = _humanoid({
        "idle": ("helmet", "armor", "armor", "down"),
        "windup": ("helmet", "armor", "armor", "raised"),
        "attack": ("helmet", "armor", "armor", "attack"),
        "run1": ("helmet", "armor", "armor", "down"),
        "run2": ("helmet", "armor", "armor", "down"),
    }, PAL["knight"])
    lib["ashen"] = _humanoid({
        "idle": ("helmet", "armor", "armor", "down"),
        "windup": ("helmet", "armor", "armor", "raised"),
        "attack": ("helmet", "armor", "armor", "attack"),
        "run1": ("helmet", "armor", "armor", "down"),
        "run2": ("helmet", "armor", "armor", "down"),
    }, PAL["ashen"])
    lib["royal"] = _humanoid({
        "idle": ("helmet", "armor", "armor", "down"),
        "windup": ("helmet", "armor", "armor", "raised"),
        "attack": ("helmet", "armor", "armor", "attack"),
        "run1": ("helmet", "armor", "armor", "down"),
        "run2": ("helmet", "armor", "armor", "down"),
    }, PAL["royal"])
    lib["cultist"] = _humanoid({
        "idle": ("hood", "robe", "robe", "down"),
        "windup": ("hood", "robe", "robe", "raised"),
        "attack": ("hood", "robe", "robe", "cast"),
        "cast": ("hood", "robe", "robe", "cast"),
        "run1": ("hood", "robe", "robe", "down"),
        "run2": ("hood", "robe", "robe", "down"),
    }, PAL["cultist"])
    lib["namjoo"] = _humanoid({
        "idle": ("jester", "tattered", "cloth", "down"),
        "windup": ("jester", "tattered", "cloth", "raised"),
        "attack": ("jester", "tattered", "cloth", "attack"),
        "run1": ("jester", "tattered", "cloth", "down"),
        "run2": ("jester", "tattered", "cloth", "down"),
    }, PAL["namjoo"])
    # bosses (bespoke)
    lib["jesus"] = {"idle": bake(JESUS, PAL["jesus"], 5),
                    "attack": bake(JESUS, PAL["jesus"], 5),
                    "cast": bake(JESUS, PAL["jesus"], 5),
                    "windup": bake(JESUS, PAL["jesus"], 5)}
    lib["buddha"] = {"idle": bake(BUDDHA, PAL["buddha"], 5),
                     "attack": bake(BUDDHA, PAL["buddha"], 5),
                     "cast": bake(BUDDHA, PAL["buddha"], 5),
                     "windup": bake(BUDDHA, PAL["buddha"], 5)}
    lib["bach"] = {"idle": bake(BACH, PAL["bach"], 5),
                   "attack": bake(BACH, PAL["bach"], 5),
                   "windup": bake(BACH, PAL["bach"], 5),
                   "cast": bake(BACH, PAL["bach"], 5)}
    lib["omid"] = {"idle": bake(OMID, PAL["omid"], 6),
                   "attack": bake(OMID, PAL["omid"], 6),
                   "windup": bake(OMID, PAL["omid"], 6),
                   "cast": bake(OMID, PAL["omid"], 6)}
    # npcs
    lib["marigold"] = _humanoid({"idle": ("hood", "robe", "robe", "down")}, PAL["marigold"])
    lib["ali"] = _humanoid({"idle": ("turban", "tattered", "cloth", "down"),
                            "attack": ("turban", "tattered", "cloth", "raised")}, PAL["ali"])
    lib["moses"] = _humanoid({"idle": ("beard", "robe", "robe", "down")}, PAL["moses"])
    lib["dio"] = _humanoid({"idle": ("hoodless", "tattered", "cloth", "down"),
                            "attack": ("hoodless", "tattered", "cloth", "raised")}, PAL["dio"])
    lib["navabi"] = _humanoid({"idle": ("bare", "armor", "armor", "down")}, PAL["navabi"])
    lib["prince"] = _humanoid({"idle": ("crown", "robe", "robe", "down"),
                               "attack": ("crown", "robe", "robe", "raised")}, PAL["prince"])
    # weapons & foreground
    lib["weapons"] = {
        "sword": bake(SWORD, PAL["knight"], 3),
        "greatsword": bake(GREATSWORD, PAL["omid"], 4),
        "rusty": bake(RUSTY, PAL["skeleton"], 3),
        "axe": bake(AXE, PAL["hollow"], 3),
        "cross_staff": bake(CROSS_STAFF, PAL["jesus"], 4),
        "orb_staff": bake(ORB_STAFF, PAL["cultist"], 4),
    }
    lib["gauntlet"] = bake(GAUNTLET, _pal(T=(84, 138, 92), S=(168, 178, 198), s=(110, 118, 138)), 6)
    lib["gauntlet_grip"] = (5 * 6 + 6, 4 * 6 + 6)  # fist grip, +outline pad, px=6
    lib["blade"] = bake(BLADE, PAL["knight"], 7)
    lib["shield"] = bake(SHIELD, PAL["knight"], 5)
    lib["flask_big"] = bake(FLASK_BIG, PAL["player"], 7)
    lib["flask"] = bake(FLASK_BIG, PAL["player"], 3)
    lib["halo"] = bake(HALO, PAL["jesus"], 4)
    return lib


LIB = None

def sprites():
    global LIB
    if LIB is None:
        LIB = build_library()
    return LIB


def make_glow(size=120, color=(255, 170, 60)):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2
    for r in range(size // 2, 0, -3):
        a = int(70 * (1.0 - r / (size / 2)) ** 1.5)
        pygame.draw.circle(s, color + (a,), (cx, cy), r)
    return s


def make_vignette(w=960, h=540):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    steps = 30
    for i in range(steps):
        inset = i * 8
        if w - 2 * inset <= 0 or h - 2 * inset <= 0:
            break
        a = int(135 * (1 - i / steps) ** 1.6)
        if a <= 0:
            continue
        pygame.draw.rect(s, (4, 2, 8, a), (inset, inset, w - 2 * inset, h - 2 * inset), 8)
    return s
