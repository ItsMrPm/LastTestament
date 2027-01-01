"""Floor + arena maps for the first-person crawler.

Legend (grid chars):
  # wall        . floor      P player start      < stairs up    > stairs down
  B bonfire     C chest      F fog gate          G gold fog gate
  W moses ward (solid until ward_open, then floor)
  J boss spawn (arenas only)
Enemies: e skeleton  h hollow  d drowned  k knight  c cultist  r royal guard
NPCs:    m marigold  o moses  i dio  a ali  n navabi  z prince reza
Coordinates: x east, y south. Facing dirs: 0=E 1=S 2=W 3=N.
"""

FLOORS = {
    "crypt": dict(
        name="THE ASHEN CRYPT", theme="crypt", fog_to="jesus",
        grid=[
            "#################",
            "#m......e.......#",
            "#..P....B..o....#",
            "#...............#",
            "#####.#####W#####",
            "#......e..#.....#",
            "#..e.......#..C.#",
            "#..........#e...#",
            "###.######.######",
            "#i.....#....>...#",
            "#..e...#........#",
            "#..F...#.....e..#",
            "#################",
        ],
        down_to="flood", up_to=None,
    ),
    "flood": dict(
        name="THE FLOODED HALLS", theme="flood", fog_to="buddha", gold=True,
        grid=[
            "#################",
            "#<......e.......#",
            "#...#...........#",
            "#.B.#..d....C...#",
            "#...#...........#",
            "##.######.#######",
            "#....e......#...#",
            "#..a........#k..#",
            "#....d..........#",
            "#.........G..>..#",
            "#..e............#",
            "#################",
        ],
        down_to="cathedral", up_to="crypt",
    ),
    "cathedral": dict(
        name="CATHEDRAL OF THE FUGUE", theme="cathedral", fog_to="bach",
        grid=[
            "#################",
            "#<..#....c#.....#",
            "#............F..#",
            "#.B.#....k#..C..#",
            "#...#....c#.....#",
            "##.##.....#.....#",
            "#h..#..e..#..k..#",
            "#...#.....#.....#",
            "#...#..........c#",
            "#C..#..h..#..>..#",
            "#...#.....#.....#",
            "#################",
        ],
        down_to="castle", up_to="flood",
    ),
    "castle": dict(
        name="CASTLE OF OMID DANA", theme="castle", fog_to="omid",
        grid=[
            "#################",
            "#<........#..B..#",
            "#..n..e...#.....#",
            "#..........r....#",
            "#....h....#..e..#",
            "####.#####.######",
            "#......k........#",
            "#..r............#",
            "#......F....C...#",
            "#..e............#",
            "#..........e....#",
            "#################",
        ],
        down_to=None, up_to="cathedral",
    ),
    "cell": dict(
        name="THE PRINCE'S CELL", theme="castle", fog_to=None,
        grid=[
            "###########",
            "#<........#",
            "#....#....#",
            "#..z.#....#",
            "#....#....#",
            "#.........#",
            "###########",
        ],
        down_to=None, up_to="castle",
    ),
}

ARENAS = {
    "jesus": dict(
        name="JESUS — SEAL OF THE DAWN", theme="cathedral", backdrop="jesus",
        grid=[
            "###########",
            "#.........#",
            "#....J....#",
            "#....C....#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#....P....#",
            "###########",
        ],
    ),
    "buddha": dict(
        name="THE DROWNED BUDDHA", theme="flood", backdrop="buddha",
        grid=[
            "###########",
            "#...C.....#",
            "#....J....#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#....P....#",
            "###########",
        ],
    ),
    "bach": dict(
        name="J.S. BACH — SEAL OF THE FUGUE", theme="cathedral", backdrop="bach",
        grid=[
            "###########",
            "#....J....#",
            "#.........#",
            "#C........#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#....P....#",
            "###########",
        ],
    ),
    "omid": dict(
        name="OMID DANA — THIEF OF TESTAMENTS", theme="castle", backdrop="omid",
        grid=[
            "###########",
            "#....>....#",
            "#....J....#",
            "#........C#",
            "#.........#",
            "#.........#",
            "#.........#",
            "#....P....#",
            "###########",
        ],
    ),
}

# dialogue scripts: list of (speaker, line) ; special markers handled in main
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


def validate():
    for group in (FLOORS, ARENAS):
        for key, spec in group.items():
            grid = spec["grid"]
            w = len(grid[0])
            for row in grid:
                assert len(row) == w, f"{key}: ragged row {row!r}"
                assert row[0] == "#" and row[-1] == "#", f"{key}: border {row!r}"
            assert set(grid[0]) == {"#"} and set(grid[-1]) == {"#"}, f"{key}: top/bottom border"


if __name__ == "__main__":
    validate()
    print("maps OK")
