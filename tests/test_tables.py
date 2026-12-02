"""A skill's own tables: its prayers, ... one row per thing, each figure from the thing's own data."""
import os
import unittest

from m2db import overviews, server, tables

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class SkillTablesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.tables = tables.build(server.q, server.api_object, server.summary, server.entity_name)
        cls.prayers = next(t for t in cls.tables if t["key"] == "prayers")

    def test_every_table_has_a_list_page_and_a_skill(self):
        for t in tables.TABLES:
            self.assertIn(t["type"], overviews.TYPE_LISTS)
            self.assertIsNotNone(server.entity_name(t["owner"]))

    def test_every_row_needs_a_level_in_the_skill_that_owns_the_table(self):
        # This is what ties a group to a skill: the game's data files a prayer under Combat.
        for t in self.tables:
            self.assertTrue(t["rows"])
            for r in t["rows"]:
                self.assertIn("level", r["cells"], (t["key"], r["thing"]["name"]))

    def test_rows_are_in_level_order(self):
        levels = [r["cells"]["level"]["v"] for r in self.prayers["rows"]]
        self.assertEqual(levels, sorted(levels))

    def test_a_prayer_row_carries_its_level_cost_and_bonuses(self):
        guard = next(r for r in self.prayers["rows"] if r["thing"]["name"] == "Guard")["cells"]
        self.assertEqual(guard["level"]["v"], 1)
        self.assertEqual([(a["quantity"], a["thing"]["name"]) for a in guard["cost"]["amounts"]], [(1, "Prayer Points")])
        self.assertEqual(guard["when"]["text"], "Attack turn (enemy)")
        self.assertEqual(len(guard["bonuses"]["lines"]), 4)
        self.assertNotIn("needs", guard)

    def test_other_requirements_are_kept_apart_from_the_level(self):
        revelation = next(r for r in self.prayers["rows"] if r["thing"]["name"] == "Revelation")["cells"]
        self.assertEqual(revelation["level"]["v"], 95)
        self.assertEqual(len(revelation["needs"]["lines"]), 2)

    def test_a_spell_row_carries_its_book_runes_and_max_hit(self):
        spells = next(t for t in self.tables if t["key"] == "spells")
        self.assertEqual(spells["owner"], "MelvorBase:Magic")
        blast = next(r for r in spells["rows"] if r["thing"]["name"] == "Air Blast")["cells"]
        self.assertEqual(blast["level"]["v"], 30)
        self.assertEqual(blast["book"]["thing"]["name"], "Standard Spells")
        self.assertEqual(blast["element"]["text"], "Air")
        self.assertEqual([(a["quantity"], a["thing"]["name"]) for a in blast["runes"]["amounts"]],
                         [(4, "Air Rune"), (2, "Chaos Rune")])
        self.assertEqual(blast["max_hit"]["v"], 60)
        self.assertEqual(len(spells["rows"]), 48)

    def test_alternative_requirements_say_or(self):
        spells = next(t for t in self.tables if t["key"] == "spells")
        words = lambda line: "".join(p["t"] for p in line)
        with_two = [r["cells"]["needs"]["lines"] for r in spells["rows"] if len(r["cells"].get("needs", {}).get("lines", [])) == 2]
        self.assertTrue(with_two)
        for lines in with_two:
            self.assertTrue(words(lines[1]).startswith("or "), lines)

    def test_an_imbuement_row_carries_its_effect(self):
        imbuements = next(t for t in self.tables if t["key"] == "imbuements")
        burn = next(r for r in imbuements["rows"] if r["thing"]["name"] == "Burn I")["cells"]
        self.assertEqual(burn["level"]["v"], 36)
        self.assertEqual("".join(p["t"] for p in burn["effects"]["lines"][0]),
                         "Burn · 4% chance · On first hit · Stacks added 1")
        self.assertEqual(len(imbuements["rows"]), 16)
        # No imbuement has a second requirement, so the table has no column for one.
        self.assertNotIn("needs", [c["key"] for c in imbuements["columns"]])

    def test_a_skills_own_things_leave_its_unlocks_elsewhere(self):
        elsewhere = server.api_skill_progression("MelvorBase:Prayer")["elsewhere"]
        own = tables.of_skill(self.tables, "MelvorBase:Prayer")
        left = tables.without_own(elsewhere, own)
        self.assertEqual(len(elsewhere) - len(left), 41)
        self.assertFalse([r for r in left if r["object"]["type"] == "Prayer"])
        self.assertEqual(tables.of_skill(self.tables, "MelvorBase:Mining"), [])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class ItemBoostsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.boosts = tables.item_boosts(server.q, server.summary, server.entity_name, server.api_item_guide)

    def row(self, skill, item):
        return next(r for r in self.boosts["MelvorBase:" + skill]["rows"] if r["thing"]["name"] == item)["cells"]

    def words(self, lines):
        return ["".join(p["t"] for p in line) for line in lines]

    def test_an_item_is_listed_under_the_skill_its_bonus_names(self):
        cells = self.row("Herblore", "Mortar and Pestle")
        self.assertEqual(self.words(cells["bonuses"]["lines"]),
                         ["+3% Output Doubling chance in Herblore", "+2% Herblore XP", "-1% Herblore Preparation interval"])
        self.assertEqual(cells["slot"]["thing"]["name"], "Herblore Tool")
        self.assertEqual(self.words(cells["sources"]["lines"]), ["Thieving level 38: Herbalist, 0.06% per action"])
        self.assertEqual(self.row("Farming", "Straw Hat")["slot"]["text"], "Farming Helmet")

    def test_only_the_bonuses_to_that_skill_are_listed(self):
        for eid, table in self.boosts.items():
            uids = [r["thing"]["uid"] for r in table["rows"]]
            self.assertEqual(len(uids), len(set(uids)), eid)
            for r in table["rows"]:
                n = server.q("SELECT count(*) AS n FROM modifiers WHERE object_uid=? AND target_entity=?", r["thing"]["uid"], eid)[0]["n"]
                self.assertEqual(len(r["cells"]["bonuses"]["lines"]), n, (eid, r["thing"]["name"]))

    def test_mining_lists_its_thirty_items(self):
        self.assertEqual(self.boosts["MelvorBase:Mining"]["count"], 30)
        self.assertEqual(self.row("Mining", "Gem Vein Lantern")["slot"]["text"], "Mining Utility")

    def test_an_item_with_no_known_source_says_unknown(self):
        for table in self.boosts.values():
            for r in table["rows"]:
                self.assertTrue(r["cells"]["sources"]["lines"], r["thing"]["name"])


if __name__ == "__main__":
    unittest.main()
