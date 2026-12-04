"""A skill's own tables: its prayers, ... one row per thing, each figure from the thing's own data."""
import os
import unittest

from m2db import boosts, overviews, server, tables

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


def bonus_rows(eid, uid):
    """An item's modifier rows that count for a skill or system: those aimed at it, and for Combat
    and the combat skills the Combat bonuses (and the Prayer Point cost rows aimed at nothing)."""
    if eid != boosts.COMBAT and eid not in boosts.COMBAT_SKILLS:
        return server.q("SELECT * FROM modifiers WHERE object_uid=? AND target_entity=? ORDER BY id", uid, eid)
    rows = server.q("""SELECT * FROM modifiers WHERE object_uid=? AND (target_entity=? OR target_entity=?
                       OR (target_entity IS NULL AND stats_type='Prayer')) ORDER BY id""", uid, boosts.COMBAT, eid)
    return rows if eid == boosts.COMBAT else [r for r in rows if eid in boosts.names_of(r) or r["target_entity"] == eid]


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class SkillTablesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.tables = tables.build(server.q, server.api_object, server.summary, server.entity_name)
        cls.prayers = next(t for t in cls.tables if t["key"] == "prayers")

    def test_a_level_cell_carries_its_requirement(self):
        """A level column's cell gives the requirement its figure comes from, for the page to draw."""
        cells = [r["cells"]["level"] for t in self.tables for r in t["rows"] if "level" in r["cells"]]
        self.assertTrue(cells)
        for c in cells:
            self.assertEqual((c["req"]["kind"], c["req"]["level"]), ("level", c["v"]))

    def test_every_table_has_a_list_page_and_a_skill(self):
        for t in tables.TABLES:
            self.assertIn(t["type"], overviews.TYPE_LISTS)
            if t["owner"] is not None:  # None: the table spans several skills (toolbelt slots)
                self.assertIsNotNone(server.entity_name(t["owner"]))

    def test_every_row_is_tied_to_the_skill_that_owns_the_table(self):
        # A level table: each row needs a level in the skill (the game's data files a prayer under
        # Combat; its Prayer level is what ties it to Prayer). A criteria table: each row's thing is
        # filed under the skill, and the row opens on its unlock criteria. The quest table is the
        # Quests system's own (m2db/quests.py).
        for t in self.tables:
            self.assertTrue(t["rows"])
            for r in t["rows"]:
                where = (t["key"], r["thing"]["name"])
                if t["basis"] == "level":
                    self.assertIn("level", r["cells"], where)
                elif t["basis"] == "criteria":
                    self.assertIn("criteria", r["cells"], where)
                    self.assertNotIn("level", r["cells"], where)
                    self.assertEqual(r["entity"], t["owner"] or r["entity"], where)
                    self.assertIsNotNone(r["entity"], where)
                else:
                    self.assertEqual(t["basis"], "quests")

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
        self.assertEqual([t["key"] for t in tables.of_skill(self.tables, "MelvorBase:Mining")], ["toolbelt-slots"])

    def test_a_distraction_gated_by_another_skills_level_stays_in_that_skills_global_unlocks(self):
        elsewhere = server.api_skill_progression("MelvorBase:Agility")["elsewhere"]
        left = tables.without_own(elsewhere, tables.of_skill(self.tables, "MelvorBase:Agility"))
        mischief = [r for r in left if r["object"]["name"] == "Mischief"]
        self.assertEqual([(r["level"], r["belongs"]) for r in mischief], [(10, "MelvorBase:Thieving")])
        self.assertEqual(len([r for r in left if r["object"]["type"] == "ThievingHeistBonus"]), 4)

    # --- Tables that open on unlock criteria ---

    def table(self, key):
        return next(t for t in self.tables if t["key"] == key)

    def cells(self, key, name):
        return next(r for r in self.table(key)["rows"] if r["thing"]["name"] == name)["cells"]

    def words(self, cell):
        return ["".join(p["t"] for p in line) for line in cell["lines"]]

    def test_a_distraction_row_carries_its_criteria_location_and_bonus(self):
        self.assertEqual(self.table("distractions")["count"], 36)
        self.assertEqual(self.table("distractions")["owner"], "MelvorBase:Thieving")
        mischief = self.cells("distractions", "Mischief")
        self.assertEqual(self.words(mischief["criteria"]), ["Agility level 10"])
        self.assertEqual(self.words(mischief["locations"]), ["Lowtown District"])
        self.assertEqual(self.words(mischief["bonuses"]),
                         ["+5% chance to avoid being Stunned in Lowtown District (Does not avoid damage)"])
        self.assertEqual(self.words(self.cells("distractions", "Pebble Sling")["criteria"]), ["Buy Pebble Sling in the shop"])

    def test_a_heist_bonus_row_names_its_heist(self):
        self.assertEqual(self.table("heist-bonuses")["count"], 12)
        row = self.cells("heist-bonuses", "Forbidden Library 2")
        self.assertEqual(self.words(row["criteria"]),
                         ["Agility technique Climbing at level 20 and Agility technique Jumping at level 20"])
        self.assertEqual(self.words(row["heists"]), ["Forbidden Library"])
        self.assertEqual(self.words(row["bonuses"]), ["-1 Stages for Forbidden Library in Thieving"])

    def test_toolbelt_slots_are_one_table_shown_per_skill(self):
        slots = self.table("toolbelt-slots")
        self.assertIsNone(slots["owner"])
        self.assertEqual(slots["count"], 175)
        herblore = tables.of_skill(self.tables, "MelvorBase:Herblore")[0]
        self.assertEqual((herblore["key"], herblore["count"], herblore["owner"]), ("toolbelt-slots", 11, "MelvorBase:Herblore"))
        self.assertNotIn("skill", [c["key"] for c in herblore["columns"]])
        self.assertIn("skill", [c["key"] for c in slots["columns"]])
        gated = [r for r in slots["rows"] if self.words(r["cells"]["criteria"]) != ["No requirement"]]
        self.assertEqual(len(gated), 20)
        utility = self.cells("toolbelt-slots", "Agility Utility 2")
        self.assertEqual(self.words(utility["criteria"]), ["Reach the Agility Mastery Guild rank Veteran Runner"])
        self.assertEqual(utility["slot_type"]["text"], "Agility Utility")
        self.assertEqual(utility["fits"]["lines"][0][0]["hash"], "contains-items")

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
                n = len(bonus_rows(eid, r["thing"]["uid"]))
                self.assertEqual(len(r["cells"]["bonuses"]["lines"]), n, (eid, r["thing"]["name"]))

    def test_mining_lists_its_thirty_items(self):
        self.assertEqual(self.boosts["MelvorBase:Mining"]["count"], 30)
        self.assertEqual(self.row("Mining", "Gem Vein Lantern")["slot"]["text"], "Mining Utility")

    def test_an_item_with_no_known_source_says_unknown(self):
        for table in self.boosts.values():
            for r in table["rows"]:
                self.assertTrue(r["cells"]["sources"]["lines"], r["thing"]["name"])

    # --- Combat and the combat skills ---

    def names(self, skill):
        return {r["thing"]["name"] for r in self.boosts.get("MelvorBase:" + skill, {"rows": []})["rows"]}

    def test_each_combat_skill_lists_the_items_whose_bonus_names_it(self):
        counts = {s: len(self.names(s)) for s in ("Combat", "Attack", "Strength", "Defence", "Hitpoints", "Ranged", "Magic", "Prayer")}
        self.assertEqual(counts, {"Combat": 312, "Attack": 9, "Strength": 10, "Defence": 2, "Hitpoints": 0,
                                  "Ranged": 18, "Magic": 44, "Prayer": 9})
        self.assertNotIn("MelvorBase:Hitpoints", self.boosts)

    def test_every_combat_skills_items_are_also_under_combat(self):
        for s in boosts.COMBAT_SKILLS:
            self.assertLessEqual(self.names(s.split(":")[-1]), self.names("Combat"), s)

    def test_a_ranged_bonus_is_under_ranged_and_combat(self):
        self.assertEqual(self.words(self.row("Ranged", "Super Ranged Potion P2-A")["bonuses"]["lines"]), ["+10% Ranged max hit"])
        combat = self.words(self.row("Combat", "Super Ranged Potion P2-A")["bonuses"]["lines"])
        self.assertIn("+10% Ranged max hit", combat)
        self.assertIn("+30 Normal Damage Protection Rating", combat)
        self.assertNotIn("Super Ranged Potion P2-A", self.names("Magic"))
        # A combat stat whose id names Ranged.
        self.assertEqual(self.words(self.row("Ranged", "Thorned Buckle")["bonuses"]["lines"]), ["+1 Ranged Strength Bonus"])

    def test_a_melee_bonus_is_under_attack_and_strength_in_its_own_words(self):
        for skill in ("Attack", "Strength"):
            self.assertEqual(self.words(self.row(skill, "Super Melee Potion P2-A")["bonuses"]["lines"]), ["+10% Melee max hit"])
        self.assertNotIn("Super Melee Potion P2-A", self.names("Defence"))
        self.assertEqual(self.words(self.row("Defence", "Cursed Circlet")["bonuses"]["lines"]), ["+1 Hidden Defence Level"])

    def test_prayer_point_cost_bonuses_are_under_prayer_and_combat(self):
        for skill in ("Prayer", "Combat"):
            self.assertEqual(self.words(self.row(skill, "Gold Diamond Amulet")["bonuses"]["lines"]), ["-3 Prayer Point cost (Cannot go below 1)"])
        self.assertIn("Prayer Potion P1-A", self.names("Prayer"))

    def test_a_rune_cost_bonus_is_under_magic(self):
        self.assertEqual(self.words(self.row("Magic", "Air Wand")["bonuses"]["lines"]), ["-1 Air Rune cost for Magic Spells (Cannot go below 1)"])

    def test_a_bonus_that_names_no_combat_skill_is_under_combat_only(self):
        self.assertEqual(self.words(self.row("Combat", "Beef Sandwich")["bonuses"]["lines"]), ["+1% maximum hit"])
        for s in boosts.COMBAT_SKILLS:
            self.assertNotIn("Beef Sandwich", self.names(s.split(":")[-1]), s)
        self.assertEqual(self.words(self.row("Combat", "Beef Sandwich")["skills"]["lines"]), [boosts.GENERIC])

    def test_combats_table_names_each_items_groups(self):
        table = self.boosts["MelvorBase:Combat"]
        self.assertEqual(table["columns"][1]["label"], "Boosts")
        self.assertEqual(self.words(self.row("Combat", "Super Ranged Potion P2-A")["skills"]["lines"]), ["Ranged", boosts.GENERIC])
        self.assertEqual(self.words(self.row("Combat", "Super Melee Potion P2-A")["skills"]["lines"]), ["Attack", "Strength", boosts.GENERIC])
        options = {o["label"]: o["count"] for o in table["pick"]["options"]}
        self.assertEqual(options, {"Attack": 9, "Strength": 10, "Defence": 2, "Ranged": 18, "Magic": 44, "Prayer": 9,
                                   boosts.GENERIC: 262})
        for s in ("Ranged", "Magic", "Prayer"):
            self.assertNotIn("skills", self.row(s, next(iter(self.names(s)))))


if __name__ == "__main__":
    unittest.main()
