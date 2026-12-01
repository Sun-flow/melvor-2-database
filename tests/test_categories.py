"""Item categories are read from fields of the items and of the recipes that make them."""
import collections
import os
import unittest

from m2db import categories, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class ItemCategoriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.data = categories.build(server.q)
        cls.by_key = {c["key"]: c for c in cls.data["categories"]}

    def names(self, key):
        return [i["name"] for i in self.by_key[key]["items"]]

    def test_every_category_has_its_own_address_and_at_least_one_item(self):
        paths = [c["path"] for c in self.data["categories"]]
        self.assertEqual([p for p, n in collections.Counter(paths).items() if n > 1], [])
        self.assertEqual([c["key"] for c in self.data["categories"] if c["count"] == 0], [])
        self.assertTrue(all(c["count"] == len(c["items"]) for c in self.data["categories"]))

    def test_no_two_categories_in_a_family_share_a_name(self):
        seen = collections.Counter((c["family"], c["label"]) for c in self.data["categories"])
        self.assertEqual([k for k, n in seen.items() if n > 1], [])

    def test_equipment_is_grouped_by_the_slot_the_data_gives(self):
        self.assertIn("Air Wizard Robe", self.names("slot-torso"))
        self.assertIn("Air Wizard Hat", self.names("slot-helmet"))
        self.assertNotIn("Air Wizard Hat", self.names("slot-torso"))
        self.assertIn("Copper Sword", self.names("weapon-sword"))

    def test_seeds_are_what_crops_take_to_plant_and_not_what_compost_bins_take(self):
        seeds = self.names("use-seeds")
        self.assertIn("Potato Seed", seeds)
        self.assertIn("Willow Tree Seed", seeds)
        for not_a_seed in ("Coal", "Charcoal", "Onion"):
            self.assertNotIn(not_a_seed, seeds)

    def test_seeds_split_into_one_subgroup_per_kind_of_farming_plot(self):
        seeds = self.by_key["use-seeds"]
        self.assertEqual([k["label"] for k in seeds["children"]],
                         ["Seeds: Allotments", "Seeds: Flowers", "Seeds: Herbs", "Seeds: Mill Farm", "Seeds: Orchard", "Seeds: Trees"])
        self.assertEqual(sum(k["count"] for k in seeds["children"]), seeds["count"])
        self.assertEqual(self.by_key["use-seeds-trees"]["parent"]["key"], "use-seeds")
        self.assertIn("Willow Tree Seed", self.names("use-seeds-trees"))
        potato = server.q1("SELECT uid FROM objects WHERE type='Item' AND name='Potato Seed'")["uid"]
        self.assertEqual([g["label"] for g in categories.of_items(self.data)[potato]], ["Seeds: Allotments"])

    def test_made_groups_come_from_the_recipe_that_makes_the_item(self):
        self.assertIn("Steel Bar", self.names("made-bars"))
        self.assertEqual(self.by_key["made-bars"]["skill_name"], "Smithing")

    def test_an_items_categories_can_be_looked_up_from_the_item(self):
        hat = server.q1("SELECT uid FROM objects WHERE type='Item' AND id='AirWizardHat'")["uid"]
        got = {c["key"] for c in categories.of_items(self.data)[hat]}
        self.assertEqual(got, {"slot-helmet", "made-air-wizard-gear"})


if __name__ == "__main__":
    unittest.main()
