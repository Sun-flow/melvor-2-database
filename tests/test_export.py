"""The export writes one file per thing, at an address no two things share."""
import json
import os
import unittest

from m2db import export, labels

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


class BonusLabelTest(unittest.TestCase):
    def test_flat_and_percent_prefixes_become_a_plain_name(self):
        self.assertEqual(labels.bonus_label("FlatStealth"), "Stealth")
        self.assertEqual(labels.bonus_label("PercentMaxHit"), "Max hit %")
        self.assertEqual(labels.bonus_label("PercentXPGained"), "XP gained %")
        self.assertEqual(labels.bonus_label("DoublingChance"), "Doubling chance")
        self.assertEqual(labels.bonus_label("GlobalPercentActionInterval"), "Global action interval %")

    def test_a_combat_stat_bonus_takes_the_stats_own_name(self):
        self.assertEqual(labels.bonus_label("FlatCombatStatValue", "Lifesteal"), "Lifesteal")
        self.assertEqual(labels.bonus_label("PercentCombatStatValue", "Armour"), "Armour %")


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

    def test_every_bonus_is_listed_once_under_one_address(self):
        with open(os.path.join(OUT, "bonuses.json"), encoding="utf8") as f:
            data = json.load(f)
        paths = [b["path"] for b in data["bonuses"]]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(sum(b["count"] for b in data["bonuses"]), data["total"])
        stealth = next(b for b in data["bonuses"] if b["label"] == "Stealth")
        self.assertEqual(stealth["item_count"], 23)
        self.assertTrue(all(r["target_entity_name"] == "Thieving" for r in stealth["rows"]))


class SlimPageTest(unittest.TestCase):
    """A page file leaves out null keys but keeps the game's own data whole."""

    def test_nulls_go_except_in_the_game_s_data(self):
        from m2db import export
        page = {"object": {"uid": 1, "description": None, "json": {"Id": "X", "Media": None}},
                "source_file": {"id": 1}, "rows": [{"a": None, "b": 2}, None]}
        self.assertEqual(export.slim_page(page),
                         {"object": {"uid": 1, "json": {"Id": "X", "Media": None}}, "rows": [{"b": 2}, None]})

    def test_a_goal_names_its_things_by_uid_name_and_type(self):
        from m2db import export
        goals = [{"target": {"uid": 1, "name": "Wolf", "type": "Enemy", "registered": 1, "entity": None},
                  "named": {"PlayerCombatStyle": {"uid": 2, "name": "Melee", "type": "CombatStyle", "id": "Melee"}},
                  "conditions": [{"target": {"uid": 3, "name": "Ranged", "type": "CombatStyle", "entity_name": None}}]}]
        g = export.slim_goals(goals)[0]
        self.assertEqual(g["target"], {"uid": 1, "name": "Wolf", "type": "Enemy"})
        self.assertEqual(g["named"]["PlayerCombatStyle"], {"uid": 2, "name": "Melee", "type": "CombatStyle"})
        self.assertEqual(g["conditions"][0]["target"], {"uid": 3, "name": "Ranged", "type": "CombatStyle"})
