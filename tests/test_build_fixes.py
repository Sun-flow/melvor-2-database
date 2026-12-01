"""References, bonus sentences and requirement fields the loader reads from the data's own wording."""
import json
import os
import sqlite3
import unittest

from m2db import server
from m2db.build import Loader, field_name_match

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
GATING = ("Requirements", "UnlockRequirements", "AccessRequirements")


class RulesTest(unittest.TestCase):
    def test_a_field_named_for_a_node_picks_the_node_type_not_the_star_type(self):
        cands = ["AstrologyNode", "AstrologyStarNode"]
        self.assertEqual(field_name_match(cands, "MajorNodes"), "AstrologyNode")
        self.assertEqual(field_name_match(cands, "MajorNode"), "AstrologyNode")
        self.assertEqual(field_name_match(cands, "StarNodes"), "AstrologyStarNode")
        self.assertIsNone(field_name_match(["DamageOverTimeEffect", "BleedEffect"], "Effect"))

    def test_the_type_beside_a_reference_is_read_from_the_data(self):
        effect = {"Type": "MelvorBase:DamageOverTime", "Data": {"Effect": "MelvorBase:Bleed"}}
        self.assertEqual(Loader.stated_type("Effect", "$.x.Effect.Data.Effect", [effect, effect["Data"]]),
                         "DamageOverTimeEffect")
        self.assertEqual(Loader.stated_type("Type", "$.x.Capabilities['MelvorBase:Weapon'].Type", []), "WeaponType")
        self.assertIsNone(Loader.stated_type("Type", "$.x.OnHitEffects[0].Effect.Type", []))

    def test_a_requirement_inside_a_list_entry_keeps_the_list_name(self):
        self.assertEqual(Loader.requirement_field(".BlockSlots[].UnlockRequirements[]"), "BlockSlots.UnlockRequirements")
        self.assertEqual(Loader.requirement_field(".UnlockRequirements[]"), "UnlockRequirements")
        self.assertEqual(Loader.requirement_field(".Capabilities.<cap>.Requirements[]"), "Requirements")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class BuiltDatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        server.DB_PATH = DB.replace(os.sep, "/")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def one(self, sql, *args):
        return self.db.execute(sql, args).fetchone()

    def uid(self, type_name, ident):
        return self.one("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)[0]

    # 1. Astrology major nodes
    def test_every_major_node_reference_resolves_to_an_astrology_node(self):
        self.assertEqual(self.one("SELECT count(*) FROM unresolved_refs WHERE rel IN ('MajorNodes','MajorNode')")[0], 0)
        n, bad = self.one("""SELECT count(*), sum(d.type <> 'AstrologyNode') FROM edges e
                             JOIN objects d ON d.uid=e.dst_uid WHERE e.rel IN ('MajorNodes','MajorNode')""")
        self.assertEqual((n, bad), (64, 0))
        listed = sum(len(json.loads(j).get("MajorNodes") or [])
                     for (j,) in self.db.execute("SELECT json FROM objects WHERE type='AstrologyConstellation'"))
        self.assertEqual(self.one("SELECT count(*) FROM edges WHERE rel='MajorNodes'")[0], listed)

    def test_a_listed_major_node_is_in_the_game_and_its_requirements_point_at_it(self):
        major = self.uid("AstrologyNode", "DeedreeMajor1")
        self.assertEqual(self.one("SELECT in_game FROM objects WHERE uid=?", major)[0], 1)
        self.assertEqual(self.one("SELECT count(*) FROM edges WHERE src_uid=? AND dst_uid=?",
                                  self.uid("AstrologyConstellation", "Deedree"), major)[0], 1)
        rows = self.db.execute("""SELECT d.type FROM requirements r LEFT JOIN objects d ON d.uid=r.target_uid
                                  WHERE r.type='AstrologyMajorNodeUnlocked'""").fetchall()
        self.assertEqual(len(rows), 16)
        self.assertEqual({t for (t,) in rows}, {"AstrologyNode"})

    # 2. Bleed
    def test_an_effect_whose_kind_is_stated_resolves_and_the_rest_stay_unresolved(self):
        self.assertEqual(self.one("""SELECT d.type FROM edges e JOIN objects d ON d.uid=e.dst_uid
                                     WHERE e.src_uid=? AND e.path='.OnHitEffects[].Effect.Data.Effect'""",
                                  self.uid("Attack", "SlicingCuts"))[0], "DamageOverTimeEffect")
        self.assertEqual(self.one("SELECT count(*) FROM unresolved_refs WHERE path LIKE '%Effect.Data.Effect'")[0], 0)
        # Bonus contexts and goals name Bleed with no type beside it: those stay unresolved.
        left = {p for (p,) in self.db.execute("SELECT DISTINCT path FROM unresolved_refs WHERE value='MelvorBase:Bleed'")}
        self.assertTrue(left)
        self.assertTrue(all(p.endswith("LocalContext.Effect") or p == ".Goal.Data.CombatEffect" for p in left), left)

    # 3. Type and Stat
    def test_every_weapon_points_at_its_weapon_type(self):
        weapons = [(uid, json.loads(j)["Capabilities"]["MelvorBase:Weapon"]["Type"]) for uid, j in self.db.execute(
            "SELECT uid, json FROM objects WHERE type='Item' AND json LIKE '%\"MelvorBase:Weapon\":%'")
            if "MelvorBase:Weapon" in (json.loads(j).get("Capabilities") or {})]
        self.assertGreater(len(weapons), 200)
        for uid, ref in weapons:
            got = self.one("""SELECT d.type, d.ref FROM edges e JOIN objects d ON d.uid=e.dst_uid
                              WHERE e.src_uid=? AND e.rel='Type' AND e.json_path LIKE '%MelvorBase:Weapon%'""", uid)
            self.assertEqual(got, ("WeaponType", ref))

    def test_equipment_type_and_stat_edges_go_to_one_type_each(self):
        self.assertEqual({t for (t,) in self.db.execute(
            """SELECT DISTINCT d.type FROM edges e JOIN objects d ON d.uid=e.dst_uid
               WHERE e.rel='Type' AND e.json_path LIKE '%MelvorBase:Equipment%'""")}, {"EquipmentType"})
        self.assertEqual({t for (t,) in self.db.execute(
            "SELECT DISTINCT d.type FROM edges e JOIN objects d ON d.uid=e.dst_uid WHERE e.rel='Stat'")}, {"CombatStat"})
        self.assertGreater(self.one("SELECT count(*) FROM edges WHERE rel='Stat'")[0], 9000)
        # An effect's own Type ("MelvorBase:Stun") is a kind of effect in game code, not the Stun object.
        self.assertEqual(self.one("SELECT count(*) FROM edges WHERE rel='Type' AND path LIKE '%Effect.Type'")[0], 0)
        self.assertEqual(self.one("SELECT count(*) FROM unresolved_refs WHERE rel IN ('Type','Stat')")[0], 0)

    # 5. Bonus sentences
    def test_no_bonus_text_contains_a_brace_placeholder(self):
        odd = [d for (d,) in self.db.execute("SELECT description FROM modifiers WHERE description IS NOT NULL")
               if "{" in d or "}" in d or "Placeholder" in d]
        self.assertEqual(odd, [])
        for (parts,) in self.db.execute("SELECT description_parts FROM modifiers WHERE description_parts IS NOT NULL"):
            self.assertFalse(any("placeholder" in p or "{" in p["t"] for p in json.loads(parts)), parts)

    def test_a_placeholder_is_named_from_its_one_holder_or_worded_neutrally(self):
        def bonus(type_name, ident):
            return self.one("SELECT description, description_basis FROM modifiers WHERE object_uid=? ORDER BY id",
                            self.uid(type_name, ident))
        text, basis = bonus("ThievingDistraction", "PebbleSling")
        self.assertEqual(text, "-5% Thieving Stun interval in Lowtown District")
        self.assertIn("filled in by the explorer", basis)
        self.assertEqual(bonus("ThievingHeistBonus", "ForbiddenLibrary1")[0], "-1 Stages for Forbidden Library in Thieving")
        # No heist lists the fourth bonus, so the sentence does not name one.
        self.assertEqual(bonus("ThievingHeistBonus", "ForbiddenLibrary4")[0], "+50 Fortune in Thieving for its recipe only")
        self.assertEqual(bonus("RanchingEnclosureUpgrade", "NightreedBedding")[0], "+1% Ranching XP")

    # 6. Slayer master block slots
    def test_block_slot_requirements_are_not_the_masters_own(self):
        kuren = self.uid("SlayerMaster", "Kuren")
        rows = self.db.execute("SELECT field, json_path FROM requirements WHERE object_uid=?", (kuren,)).fetchall()
        slots = [p for f, p in rows if f == "BlockSlots.UnlockRequirements"]
        self.assertEqual(len(slots), 3)
        self.assertTrue(all(".BlockSlots[" in p for p in slots))
        self.assertEqual([p for f, p in rows if ".BlockSlots[" in p and f != "BlockSlots.UnlockRequirements"], [])
        self.assertEqual(self.one("SELECT count(*) FROM requirements WHERE json_path LIKE '%.BlockSlots[%' AND field IN (?,?,?)",
                                  *GATING)[0], 0)
        # The page's own requirements list is the rows whose field is one of the gating fields.
        page = server.api_object(kuren)
        self.assertEqual([r for r in page["requirements"] if r["field"] in GATING], [])


if __name__ == "__main__":
    unittest.main()
