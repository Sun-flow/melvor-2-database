"""Groups by kind come from rules over the data in m2db/kinds.py."""
import os
import unittest

from m2db import categories, kinds, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")

# Keys other pages link to: they must not change.
NEEDED = {
    "kind-ores": "Ores", "kind-uncut-gems": "Uncut gems", "kind-essence": "Essence", "kind-logs": "Logs",
    "kind-raw-fish": "Raw fish", "kind-crops": "Crops", "kind-meat": "Meat", "kind-animal-products": "Animal products",
    "kind-arrowtips": "Arrowtips", "kind-javelin-heads": "Javelin heads", "kind-spear-heads": "Spear heads",
    "kind-beast-gear": "Beast gear",
}


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class KindsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.data = categories.build(server.q)
        cls.by_key = {c["key"]: c for c in cls.data["categories"]}

    def names(self, key):
        return {i["name"] for i in self.by_key[key]["items"]}

    def check(self, key, members, non_members=()):
        got = self.names(key)
        for n in members:
            self.assertIn(n, got, key)
        for n in non_members:
            self.assertNotIn(n, got, key)

    def test_every_needed_group_is_there_with_its_key_and_label(self):
        for key, label in NEEDED.items():
            self.assertIn(key, self.by_key)
            c = self.by_key[key]
            self.assertEqual((c["family"], c["label"]), ("kind", label))
            self.assertGreater(c["count"], 0)
            self.assertTrue(c["basis"])

    def test_every_entry_in_the_table_is_a_group_on_the_site(self):
        keys = {c["key"] for c in self.data["categories"] if c["family"] == "kind"}
        self.assertEqual(keys, {"kind-" + categories.kebab(k.label) for k in kinds.KINDS})
        self.assertIn("kind", [f["key"] for f in self.data["families"]])

    def test_no_kind_group_repeats_an_existing_group(self):
        self.assertEqual([c["key"] for c in self.data["categories"] if c["family"] == "kind" and c["same_as"]], [])

    def test_mining(self):
        self.check("kind-ores", ["Copper Ore", "Runite Ore", "Coal", "Clay", "Stone", "Stardust"], ["Geode", "Uncut Ruby", "Sulfur"])
        self.check("kind-uncut-gems", ["Uncut Ruby", "Uncut Diamond"], ["Ruby", "Copper Ore"])
        self.check("kind-essence", ["Rune Essence", "Pure Essence"], ["Copper Ore"])

    def test_woodcutting(self):
        self.check("kind-logs", ["Normal Log", "Oak Log", "Redwood Log"], ["Oak Tree Seed", "Bird Nest", "Flax", "Stick"])
        self.check("kind-nests", ["Bird Nest", "Eagle Nest"], ["Oak Log", "Oak Tree Seed"])

    def test_fishing_and_farming(self):
        self.check("kind-raw-fish", ["Raw Shrimp", "Raw Whale"], ["Junk", "Bait Box", "Raw Beef", "Shrimp"])
        self.check("kind-crops", ["Potato", "Apple", "Wheat", "Penril Herb"], ["Compost", "Oak Log", "Flour", "Potato Seed"])

    def test_animals(self):
        self.check("kind-meat", ["Raw Beef", "Raw Chicken"], ["Milk", "Egg", "Raw Shrimp"])
        self.check("kind-animal-products", ["Milk", "Egg", "Honey"], ["Raw Beef", "Wool", "Raw Shrimp"])
        self.check("kind-hides", ["Cowhide", "Elk Hide"], ["Leather", "Wool"])
        self.check("kind-animal-feed", ["Grain", "Raw Meat", "Geode Dust"], ["Apple", "Corn", "Milk"])
        self.check("kind-animal-treats", ["Apple", "Corn", "Mealworm"], ["Grain", "Milk"])

    def test_smithing_components(self):
        self.check("kind-arrowtips", ["Copper Arrowtips", "Dragon Arrowtips"], ["Copper Javelin Heads", "Arrow Shaft"])
        self.check("kind-javelin-heads", ["Copper Javelin Heads", "Meteorite Javelin Head"], ["Copper Arrowtips"])
        self.check("kind-spear-heads", ["Steel Spear Head", "Dragon Spear Head"], ["Steel Javelin Heads"])
        self.check("kind-crossbow-heads", ["Iron Crossbow Head"], ["Iron Arrowtips"])

    def test_beast_gear(self):
        self.check("kind-beast-gear", ["Black Dragon Bow", "Beastslayer Body I"], ["Bone Arrows", "Fur Camo Hat", "Monster Lure"])

    def test_the_basis_is_written_from_the_rule(self):
        self.assertEqual(self.by_key["kind-ores"]["basis"], "a Mining recipe in the Ore Vein category gives it as its product")
        self.assertIn("Firemaking recipe in the Logs category uses it up", self.by_key["kind-logs"]["basis"])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class RuleVocabularyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def resolve(self, rule):
        return kinds.resolve(server.q, [kinds.Kind("Test", "Test.", rule)])[0]

    def test_every_predicate_resolves(self):
        for rule in (kinds.has_capability("Compost"), kinds.made_by("Smithing", subcategory="SmithingBars"),
                     kinds.used_by("Ranching", what="animal"), kinds.any_of(kinds.given_by("Mining"), kinds.given_by("Fishing"))):
            got = self.resolve(rule)
            self.assertTrue(got["items"])
            self.assertTrue(got["basis"])

    def test_an_empty_group_is_an_error(self):
        with self.assertRaises(ValueError):
            self.resolve(kinds.all_of(kinds.given_by("Mining", category="Ore"), kinds.given_by("Fishing")))

    def test_a_name_the_data_does_not_have_is_an_error(self):
        for rule in (kinds.given_by("Minning"), kinds.given_by("Mining", category="NoSuchCategory"), kinds.kind("No such group")):
            with self.assertRaises(ValueError):
                self.resolve(rule)

    def test_a_group_that_refers_to_itself_is_an_error(self):
        with self.assertRaises(ValueError):
            self.resolve(kinds.kind("Test"))


if __name__ == "__main__":
    unittest.main()
