"""Checks for the plain-language layer: chance estimates, readable views, labels, guide API.

Run after `python -m m2db.build`:   python -m unittest discover tests -v
"""
import json
import os
import sqlite3
import unittest

from m2db import labels, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
RAW = os.path.join(ROOT, "data", "extracted", "MelvorBase.json")


@unittest.skipUnless(os.path.isfile(DB) and os.path.isfile(RAW), "build the database first")
class ReadableLayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        with open(RAW, encoding="utf-8-sig") as f:
            cls.doc = json.load(f)
        server.DB_PATH = DB.replace(os.sep, "/")

    def q(self, sql, *a):
        return self.db.execute(sql, a).fetchall()

    def uid(self, typ, name):
        return self.q("SELECT uid FROM objects WHERE type=? AND name=?", typ, name)[0][0]

    # ----- chance estimates -----
    def test_estimates_are_probabilities_with_a_stated_basis(self):
        rows = self.q("SELECT chance_estimate, chance_basis FROM item_sources")
        for est, basis in rows:
            self.assertTrue(basis, "every source row explains its chance")
            if est is not None:
                self.assertGreaterEqual(est, 0.0)
                self.assertLessEqual(est, 1.0 + 1e-9)

    def test_monster_drop_estimate_recomputed_from_the_game_file(self):
        for enemy in self.doc["Objects"]["Enemy"]:
            for table in (enemy.get("Drops") or {}).get("ItemTables") or []:
                total = sum(e["Weight"] for e in table["Table"])
                for entry in table["Table"]:
                    expected = table["Chance"] * entry["Weight"] / total
                    got = self.q("""SELECT s.chance_estimate FROM item_sources s
                                    JOIN objects m ON m.uid=s.source_uid JOIN objects i ON i.uid=s.item_uid
                                    WHERE m.type='Enemy' AND m.id=? AND i.ref=? AND s.weight=?
                                      AND s.qty_min=? AND s.qty_max=?""",
                                 enemy["Id"], entry["Item"], entry["Weight"],
                                 entry["MinQuantity"], entry["MaxQuantity"])
                    self.assertTrue(got, (enemy["Id"], entry["Item"]))
                    self.assertTrue(any(abs(g[0] - expected) < 1e-9 for g in got), (enemy["Id"], entry["Item"]))

    def test_no_estimate_when_a_weighted_list_has_no_roll_chance(self):
        rows = self.q("""SELECT s.chance_estimate, s.chance_basis FROM item_sources s
                         JOIN drop_tables t ON t.id=s.drop_table_id JOIN objects o ON o.uid=s.source_uid
                         WHERE t.kind='weighted' AND t.roll_chance IS NULL AND o.type<>'Item'""")
        self.assertGreater(len(rows), 0)
        for est, basis in rows:
            self.assertIsNone(est)
            self.assertIn("no roll chance", basis)

    # ----- readable views -----
    def test_views_exist_and_cover_their_tables(self):
        self.assertEqual(self.q("SELECT count(*) FROM how_to_get"), self.q("SELECT count(*) FROM item_sources"))
        self.assertEqual(self.q("SELECT count(*) FROM recipe_book"), self.q("SELECT count(*) FROM recipes"))
        self.assertEqual(self.q("SELECT count(*) FROM shop_catalogue"), self.q("SELECT count(*) FROM shop_purchases"))
        self.assertEqual(self.q("SELECT count(*) FROM monster_drops"),
                         self.q("SELECT count(*) FROM item_sources WHERE method='monster_drop'"))
        self.assertGreater(self.q("SELECT count(*) FROM skill_unlocks")[0][0], 1000)

    def test_how_to_get_matches_the_game_file_for_a_known_recipe(self):
        recipe = next(r for r in self.doc["Objects"]["ArtisanRecipe"] if r["Id"] == "RuneSword")
        level = next(r["Data"]["Level"] for r in recipe["Requirements"] if r["Type"] == "MelvorBase:Level")
        rows = self.q("SELECT way, skill, level_required FROM how_to_get WHERE item_id='RuneSword' AND method='craft'")
        self.assertEqual(rows, [("Make", "Smithing", level)])

    # ----- labels -----
    def test_every_type_and_method_has_a_plain_label(self):
        types = [t for (t,) in self.q("SELECT DISTINCT type FROM objects")]
        lab = labels.all_labels(types)
        for t in types:
            self.assertTrue(lab["types"][t])
        methods = {m for (m,) in self.q("SELECT DISTINCT method FROM item_sources")}
        self.assertEqual(methods - set(lab["methods"]), set())
        self.assertEqual(methods - set(labels.WAY_OF_METHOD), set())
        for entry in lab["glossary"]:
            self.assertTrue(entry["term"] and entry["text"] and entry["basis"])

    # ----- guide API -----
    def test_guide_groups_every_source_exactly_once(self):
        for name in ("Rune Sword", "Coal", "Gold Bar"):
            uid = self.uid("Item", name)
            guide = server.api_item_guide(uid)
            total = sum(len(g["options"]) for g in guide["groups"])
            self.assertEqual(total, self.q("SELECT count(*) FROM item_sources WHERE item_uid=?", uid)[0][0], name)
            self.assertEqual(len(guide["headline"]), len(guide["groups"]))
            self.assertFalse(guide["unknown"])

    def test_guide_reports_unknown_without_guessing(self):
        (uid,) = self.q("""SELECT i.object_uid FROM items i WHERE NOT EXISTS
                           (SELECT 1 FROM item_sources s WHERE s.item_uid=i.object_uid) LIMIT 1""")[0]
        guide = server.api_item_guide(uid)
        self.assertTrue(guide["unknown"])
        self.assertEqual(guide["headline"], [])
        self.assertEqual(guide["groups"], [])

    def test_progression_levels_come_from_requirements(self):
        prog = server.api_skill_progression("MelvorBase:Smithing")
        self.assertGreater(len(prog["here"]), 100)
        for row in prog["here"][:50]:
            lv = self.q("""SELECT max(level) FROM requirements WHERE object_uid=? AND type='Level'
                           AND entity='MelvorBase:Smithing'
                           AND field IN ('Requirements','UnlockRequirements','AccessRequirements')""",
                        row["object"]["uid"])[0][0]
            self.assertEqual(row["level"], lv)
        for row in prog["elsewhere"]:
            self.assertNotEqual(row["belongs"], "MelvorBase:Smithing")


if __name__ == "__main__":
    unittest.main()
