"""Static integrity checks for the browser 3D game (game3d/)."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
G3 = ROOT / "game3d"


class Test3DGameFiles(unittest.TestCase):
    def test_files_exist_and_wired(self):
        for rel in ["index.html", "styles.css", "src/main.js", "src/data.js", "src/world.js", "src/combat.js", "vendor/three.module.min.js"]:
            self.assertTrue((G3 / rel).is_file(), rel)
        html = (G3 / "index.html").read_text(encoding="utf-8")
        self.assertIn("vendor/three.module.min.js", html)
        self.assertIn("src/main.js", html)
        # no external CDN / remote assets: the game must run fully offline
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))
        self.assertNotIn("https://cdn", html)

    def test_data_complete(self):
        data = (G3 / "src/data.js").read_text(encoding="utf-8")
        # all 58 design characters are registered in the data file
        char_ids = re.findall(r'C\("([a-z_]+)"', data)
        self.assertEqual(len(char_ids), 58, char_ids)
        self.assertEqual(len(set(char_ids)), 58)
        for zone in ["persia", "japan", "france", "usa", "scandinavia"]:
            self.assertIn(f'"{zone}"', data)
        for boss in ["jesus_first", "bach", "hawking", "obama", "omid_dana", "fidel_che"]:
            self.assertIn(f'"{boss}"', data)
        # the Lincoln/Sandy joke from the design doc is preserved verbatim
        self.assertIn("شیرینی بدون شکر دارید؟", data)
        self.assertIn("دستمال کاغذی", data)
        # main quest chain
        for qid in ["main_prologue", "main_first_boss", "main_sea_passage", "main_europe_war", "main_rescue_prince"]:
            self.assertIn(qid, data)

    def test_combat_rules_present(self):
        combat = (G3 / "src/combat.js").read_text(encoding="utf-8")
        for token in ["inspect", "feint", "phase", "dodge", "guardBroken", "dio"]:
            self.assertIn(token, combat)

    def test_main_wiring(self):
        main = (G3 / "src/main.js").read_text(encoding="utf-8")
        self.assertIn("buildWorld", main)
        self.assertIn("localStorage", main)
        self.assertIn("terrainHeight", main)


if __name__ == "__main__":
    unittest.main()
