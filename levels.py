"""Level layouts for the 2D side-view build.

Coordinates are world pixels; ground is flat at y=606 except `platforms`
(one-way ledges: (x0, x1, top_y)). Doors/fogs are interacted with E.
`arrive` points: from_left / from_right / from_fog (x, facing).
"""

LEVELS = {
    "crypt": dict(
        name="THE ASHEN CRYPT", theme="crypt", length=3600, seed=11,
        bonfire_x=720, start_x=460,
        npcs=[("dio", 250), ("marigold", 385), ("moses", 2900)],
        enemies=[("skeleton", 1150), ("hollow", 1500), ("skeleton", 2000),
                 ("hollow", 2400), ("skeleton", 2720)],
        chests=[(3180, "souls", 200)],
        fogs=[{"x": 140, "arena": "jesus"}],
        doors=[{"x": 3420, "to": "flood", "arrive": "from_left",
                "label": "Descend — the Flooded Halls", "ward": True}],
        platforms=[],
    ),
    "flood": dict(
        name="THE FLOODED HALLS", theme="flood", length=3800, seed=23,
        bonfire_x=760, start_x=300,
        npcs=[("ali", 1420)],
        enemies=[("drowned", 1100), ("cultist", 1680), ("skeleton", 1980),
                 ("drowned", 2320), ("knight", 2920), ("cultist", 3220)],
        chests=[(3320, "souls", 350)],
        fogs=[{"x": 2520, "arena": "buddha"}],
        doors=[{"x": 120, "to": "crypt", "arrive": "from_right", "label": "Climb — the Ashen Crypt"},
               {"x": 3620, "to": "cathedral", "arrive": "from_left", "label": "Ascend — the Cathedral of the Fugue"}],
        platforms=[(1850, 2050, 500), (2150, 2350, 452)],
    ),
    "cathedral": dict(
        name="CATHEDRAL OF THE FUGUE", theme="cathedral", length=3900, seed=37,
        bonfire_x=720, start_x=300,
        npcs=[],
        enemies=[("cultist", 1200), ("knight", 1720), ("cultist", 2120),
                 ("knight", 2580), ("royal", 2980)],
        chests=[(2820, "souls", 400)],
        fogs=[{"x": 3560, "arena": "bach"}],
        doors=[{"x": 120, "to": "flood", "arrive": "from_right", "label": "Descend — the Flooded Halls"},
               {"x": 3260, "to": "castle", "arrive": "from_left", "label": "Ascend — the Castle Approach"}],
        platforms=[(1500, 1720, 500), (2380, 2620, 452), (3050, 3250, 500)],
    ),
    "castle": dict(
        name="CASTLE OF OMID DANA", theme="castle", length=3400, seed=41,
        bonfire_x=980, start_x=300,
        npcs=[("navabi", 520)],
        enemies=[("royal", 1450), ("knight", 1920), ("royal", 2320), ("cultist", 2680)],
        chests=[(2620, "souls", 500)],
        fogs=[{"x": 3140, "arena": "omid", "sealed": True}],
        doors=[{"x": 120, "to": "cathedral", "arrive": "from_right", "label": "Descend — the Cathedral"}],
        platforms=[(1650, 1880, 500), (2450, 2680, 452)],
    ),
    "cell": dict(
        name="THE PRINCE'S CELL", theme="castle", length=1250, seed=53,
        bonfire_x=None, start_x=280,
        npcs=[("reza", 760)],
        enemies=[],
        chests=[],
        fogs=[],
        doors=[{"x": 130, "to": "castle", "arrive": "from_fog", "label": "Return to the throne hall"}],
        platforms=[],
    ),
}

ARENAS = {
    "jesus": dict(name="JESUS — SEAL OF THE DAWN", theme="cathedral", length=1650, seed=71,
                  centerpiece="jesus", boss_x=1120, entry_x=260,
                  chest=(1420, "souls", 300)),
    "buddha": dict(name="THE DROWNED BUDDHA", theme="flood", length=1650, seed=83,
                   centerpiece="buddha", boss_x=1080, entry_x=260,
                   chest=(1400, "shard", 1)),
    "bach": dict(name="J.S. BACH — SEAL OF THE FUGUE", theme="cathedral", length=1700, seed=97,
                 centerpiece="bach", boss_x=1150, entry_x=260,
                 chest=(1450, "souls", 300)),
    "omid": dict(name="OMID DANA — THIEF OF TESTAMENTS", theme="castle", length=1750, seed=103,
                centerpiece="omid", boss_x=1050, entry_x=260,
                chest=(180, "souls", 600)),
}

# arrival x when coming back out of a fog / entering a level from a side
ARRIVE = {
    # level -> side -> (x, facing)
    "crypt": {"from_left": (460, 1), "from_right": (3300, -1), "from_fog": (300, 1)},
    "flood": {"from_left": (300, 1), "from_right": (3450, -1), "from_fog": (300, 1)},
    "cathedral": {"from_left": (300, 1), "from_right": (3350, -1), "from_fog": (300, 1)},
    "castle": {"from_left": (300, 1), "from_right": (3300, -1), "from_fog": (2960, 1)},
    "cell": {"from_left": (280, 1), "from_right": (1000, -1), "from_fog": (280, 1)},
}

DIALOGS = {
    "marigold": [
        ("MARIGOLD", "Ashen One... you came. The castle bells have not rung in a hundred years."),
        ("MARIGOLD", "Omid Dana stole the Last Testament — the book that binds heaven's covenant — and caged Prince Reza beyond the throne fog."),
        ("MARIGOLD", "Two Seals guard his throne: JESUS, Seal of the Dawn, west of here — and BACH, Seal of the Fugue, in the cathedral above the floods."),
        ("MARIGOLD", "Break both Seals and the way opens. Rest at bonfires to mend and to remember. Death is only a delay — your souls lie where you fell."),
        ("MARIGOLD", "Young Dio waits by the western fog. Eager, that one. Perhaps too eager."),
    ],
    "moses": [
        ("MOSES", "HOLD, ASHEN ONE. The stairs east are warded — the waters below would swallow you whole."),
        ("MOSES", "I am Moses. I parted a sea once; I can part a ward. There — the way down stands open. Drown bravely."),
    ],
    "dio_first": [
        ("DIO", "Dio! At your service, Ashen knight! Friend of the cause! Thrower of stones!"),
        ("DIO", "That Jesus fellow? Very holy. Very smitey. But I bring rocks of moral support — thrown from a safe, respectful distance."),
    ],
    "dio_accept": [
        ("DIO", "EXCELLENT! Solidarity rocks, incoming! Jesus won't know what hit him. Spiritually."),
    ],
    "dio_refuse": [
        ("DIO", "Refused?! Fine. FINE. I shall watch from here. Menacingly. And rock-curious."),
    ],
    "dio_talk": [
        ("DIO", "My stones are READY, knight. Say the word and the heavens rain gravel."),
    ],
    "ali_first": [
        ("ALI DAEI", "Ah, an Ashen customer! Ali Daei — finest merchant this side of the flood. Everything legal. Mostly."),
        ("ALI DAEI", "For you, friend: one Estus Shard. Grows the flask, stretches the drink. Five hundred souls. A bargain dressed as a bargain."),
    ],
    "ali_again": [
        ("ALI DAEI", "Back for more? The shard already sings in your flask, friend. I have no more wares — only wisdom, and it is free: rest often, roll far."),
    ],
    "ali_buy": [
        ("ALI DAEI", "A pleasure! Sip deep, knight — and mention Ali Daei to no one. Especially not the cathedral."),
    ],
    "navabi": [
        ("NAVABI", "Navabi. I guarded this castle approach when the Testament still sang."),
        ("NAVABI", "Omid fights dirty: bleed him to two-thirds and his jester Namjoo crawls out swinging knives. At one-third he stops smiling. Watch for the smile to stop."),
        ("NAVABI", "Rest at the bonfire, Ashen One. Then take back the book — and the Prince."),
    ],
    "reza": [
        ("PRINCE REZA", "You're... you're REAL? The Ashen One? I dreamed of you through this stone for so long."),
        ("PRINCE REZA", "Omid is dead? Then the fog is broken! Take the Last Testament — take it, and get me out of this damp hole!"),
    ],
}
