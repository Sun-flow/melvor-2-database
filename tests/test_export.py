"""The export writes one file per thing, at an address no two things share."""
import json
import os
import unittest

from m2db import export

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "export")


class KebabTest(unittest.TestCase):
    def test_names_become_lowercase_kebab(self):
        self.assertEqual(export.kebab("MasteryGuildTask"), "mastery-guild-task")
        self.assertEqual(export.kebab("Coal_Ore"), "coal-ore")
        self.assertEqual(export.kebab("XPBoost2"), "xp-boost2")

    def test_clashing_addresses_get_the_uid(self):
        rows = [{"uid": 1, "type": "Item", "id": "Coal_Ore"}, {"uid": 2, "type": "Item", "id": "CoalOre"}]
        self.assertEqual(export.page_paths(rows), {1: "item/coal-ore", 2: "item/coal-ore-2"})


@unittest.skipUnless(os.path.isfile(os.path.join(OUT, "index.json")), "run python -m m2db.export first")
class ExportedFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(OUT, "index.json"), encoding="utf8") as f:
            cls.index = json.load(f)

    def test_every_thing_has_its_own_address_and_file(self):
        paths = [r["path"] for r in self.index]
        self.assertEqual(len(paths), len(set(paths)))
        missing = [r["uid"] for r in self.index if not os.path.isfile(os.path.join(OUT, "object", f"{r['uid']}.json"))]
        self.assertEqual(missing, [])

    def test_an_item_file_carries_its_guide_and_uses(self):
        coal = next(r for r in self.index if r["type"] == "Item" and r["name"] == "Coal")
        with open(os.path.join(OUT, "object", f"{coal['uid']}.json"), encoding="utf8") as f:
            page = json.load(f)
        self.assertEqual(page["path"], "item/coal")
        self.assertFalse(page["guide"]["unknown"])
        self.assertIn("groups", page["uses"])

    def test_every_skill_has_a_file(self):
        with open(os.path.join(OUT, "skills.json"), encoding="utf8") as f:
            skills = json.load(f)["entities"]
        for s in skills:
            self.assertTrue(os.path.isfile(os.path.join(OUT, s["path"] + ".json")), s["path"])


if __name__ == "__main__":
    unittest.main()
