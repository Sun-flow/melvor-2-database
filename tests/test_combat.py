"""Stat blocks show the numbers in the data file, grouped as the game groups them."""
import os
import unittest

from m2db import combat, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class StatTextTest(unittest.TestCase):
    def test_a_value_follows_the_stats_own_number_format(self):
        self.assertEqual(combat.stat_text(2700, "{0:intervaltime:}"), "2.7s")
        self.assertEqual(combat.stat_text(1766, "{0:N0}"), "1,766")
        self.assertEqual(combat.stat_text(0.03, "{0:P0}"), "3%")
        self.assertEqual(combat.stat_text(-12, "{0:N0}"), "-12")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class CombatPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def combat_of(self, type_name, ident):
        uid = server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)["uid"]
        return server.api_object(uid)["combat"]

    def cells(self, block, group):
        return {c["short"]: c for g in block["groups"] if g["key"] == group for c in g["stats"]}

    def test_a_weapon_shows_the_stats_written_in_the_data(self):
        c = self.combat_of("Item", "CopperSword")
        melee = self.cells(c["stats"], "MeleeAttackBonus")
        self.assertEqual([melee[k]["value"] for k in ("Stab", "Slash", "Crush", "Block")], [17, 27, 0, 34])
        self.assertFalse(melee["Crush"]["listed"])
        self.assertEqual(self.cells(c["stats"], "Weapon")["Turn Interval"]["text"], "2.7s")
        self.assertEqual(c["stats"]["power"][0]["value"], 308)
        self.assertEqual(c["weapon"]["type"]["name"], "Sword")
        self.assertEqual(c["equipment"]["type"]["name"], "Weapon")

    def test_a_group_with_nothing_listed_is_left_out(self):
        groups = [g["key"] for g in self.combat_of("Item", "CopperSword")["stats"]["groups"]]
        self.assertNotIn("MeleeEvasion", groups)
        self.assertNotIn("MagicAttackBonus", groups)

    def test_every_stat_an_item_or_monster_lists_is_placed(self):
        rows = server.q("SELECT uid FROM objects WHERE type IN ('Item', 'Enemy')")
        unplaced = {}
        for r in rows:
            c = server.api_object(r["uid"]).get("combat")
            if c and c.get("stats") and c["stats"]["unmatched"]:
                unplaced[r["uid"]] = c["stats"]["unmatched"]
        self.assertEqual(unplaced, {})

    def test_food_shows_its_healing(self):
        self.assertEqual(self.combat_of("Item", "Beef"), {"food": {"healing": 21}})

    def test_a_set_piece_names_its_set_and_the_bonus_threshold(self):
        sets = self.combat_of("Item", "AirWizardHat")["sets"]
        self.assertEqual(len(sets), 1)
        self.assertEqual(sets[0]["set"]["name"], "Air Wizard")
        self.assertEqual(len(sets[0]["items"]), 4)
        self.assertEqual(sets[0]["bonuses"][0]["item_count"], 3)
        self.assertEqual(len(sets[0]["bonuses"][0]["lines"]), 1)

    def test_special_attack_chances_and_the_remainder_add_to_one(self):
        attacks = self.combat_of("Enemy", "WillowTreant")["attacks"]
        self.assertEqual([a["attack"]["name"] for a in attacks["specials"]], ["Crushing Branches"])
        self.assertAlmostEqual(attacks["specials"][0]["chance"], 0.2)
        self.assertAlmostEqual(attacks["normal"]["chance"], 0.8)
        self.assertEqual(attacks["specials"][0]["hits"][0]["count"], 2)

    def test_a_monster_with_no_special_attack_always_uses_the_normal_one(self):
        attacks = self.combat_of("Enemy", "GreenSlime")["attacks"]
        self.assertEqual(attacks["specials"], [])
        self.assertEqual(attacks["normal"]["chance"], 1)


if __name__ == "__main__":
    unittest.main()
