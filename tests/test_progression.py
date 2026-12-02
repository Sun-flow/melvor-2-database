"""A skill page's by-level table: which things it lists, and each row's products, XP and time,
each from the thing's own data."""
import os
import unittest

from m2db import server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


def here(skill):
    return server.api_skill_progression("MelvorBase:" + skill)["here"]


def row(skill, name):
    rows = [r for r in here(skill) if r["object"]["name"] == name]
    if not rows:
        raise AssertionError(f"{name} is not in the {skill} table")
    return rows[0]


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class SkillProgressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def names(self, skill):
        return [r["object"]["name"] for r in here(skill)]

    def test_things_not_in_the_game_are_left_out(self):
        self.assertNotIn("Torag Trap", self.names("Crafting"))
        self.assertNotIn("Distillery", self.names("Farming"))
        beast = self.names("Beastcrafting")
        for name in ("Bone Arrows", "Spectre Arrows", "Dragon Bone Bolts"):
            self.assertNotIn(name, beast)
        for skill in ("Crafting", "Farming", "Beastcrafting", "Thieving"):
            self.assertTrue(all(r["object"]["registered"] for r in here(skill)), skill)

    def test_every_product_is_listed(self):
        stolen = row("Thieving", "Stolen Goods")
        self.assertEqual(len(stolen["products"]), 31)
        self.assertEqual(len({p["uid"] for p in stolen["products"]}), 31)
        self.assertEqual(len(stolen["products"]), len(server.api_object(stolen["object"]["uid"])["produces"]))

    def test_xp_comes_from_the_things_own_data(self):
        self.assertEqual(row("Hunting", "Wild Chicken")["experience"], 80)
        self.assertEqual(row("Ranching", "Sheep")["experience"], 34)
        self.assertEqual(row("Astrology", "Deedree")["experience"], 4)
        # A Hunting location states no XP of its own.
        self.assertIsNone(row("Hunting", "Moonlit Hills")["experience"])

    def test_time_is_what_the_data_states(self):
        pools = row("Fishing", "Shallow Pools")
        self.assertEqual((pools["interval"], pools["interval_max"]), (4000, 8000))
        self.assertEqual(row("Astrology", "Deedree")["interval"], 3000)
        potion = row("Herblore", "Fishing Potion P1-A")
        self.assertIsNone(potion["interval"])
        self.assertEqual([(p["label"], p["ms"]) for p in potion["phases"]],
                         [("Preparing", 10500), ("Heating", 35000), ("Stirring", 19500), ("Bottling", 500)])
        # A recipe's own interval is kept as it was.
        log = row("Firemaking", "Normal Log")
        self.assertEqual((log["interval"], log["interval_max"], log["phases"]), (4000, None, None))

    def test_things_with_no_level_requirement_are_listed_first_with_no_level(self):
        for skill, name in (("Slayer", "Kuren"), ("Firemaking", "Normal Bonfire"),
                            ("Farming", "Allotment 1"), ("Farming", "Herb 1"),
                            ("Runecrafting", "Dust Rune Pack")):
            r = row(skill, name)
            self.assertIsNone(r["level"], name)
        self.assertEqual(here("Slayer")[0]["object"]["name"], "Kuren")
        packs = [r for r in here("Runecrafting") if r["object"]["name"].endswith("Rune Pack")]
        self.assertEqual(len(packs), 7)
        for skill in ("Slayer", "Firemaking", "Farming", "Runecrafting"):
            levels = [r["level"] for r in here(skill)]
            first_level = next(i for i, lv in enumerate(levels) if lv is not None)
            self.assertTrue(all(lv is None for lv in levels[:first_level]))
            self.assertEqual(levels[first_level:], sorted(levels[first_level:]), skill)


if __name__ == "__main__":
    unittest.main()
