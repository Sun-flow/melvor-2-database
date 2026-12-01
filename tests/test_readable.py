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

    def test_player_text_uses_the_multiplication_sign_and_no_times_one(self):
        names = [n for (n,) in self.q("SELECT name FROM objects WHERE type='MasteryGuildTask'")]
        self.assertFalse([n for n in names if " x " in n][:3])
        # a count of one adds nothing at the end of a counted action ("Gain Bandit Gloves × 1")
        self.assertFalse([n for n in names if n.endswith(" × 1") or " × 1 (" in n][:3])
        self.assertFalse([n for n in names if "enemies" in n][:3])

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
        self.assertEqual(rows, [("Recipes", "Smithing", level)])

    # ----- labels -----
    def test_every_type_and_method_has_a_plain_label(self):
        types = [t for (t,) in self.q("SELECT DISTINCT type FROM objects")]
        lab = labels.all_labels(types)
        for t in types:
            self.assertTrue(lab["types"][t])
        methods = {m for (m,) in self.q("SELECT DISTINCT method FROM item_sources")}
        self.assertEqual(methods - set(lab["methods"]), set())
        for (method, typ) in self.q("""SELECT DISTINCT s.method, o.type FROM item_sources s
                                       JOIN objects o ON o.uid=s.source_uid"""):
            self.assertIn(labels.category_of(method, typ), labels.CATEGORY_BY_KEY)
        for entry in lab["glossary"]:
            self.assertTrue(entry["term"] and entry["text"] and entry["basis"])

    def test_every_task_goal_has_a_phrase_and_a_name(self):
        missing = json.loads(self.q("SELECT value FROM meta WHERE key='task_goal_types_without_phrase'")[0][0])
        self.assertEqual(missing, {}, "goal types with no entry in labels.TASK_PHRASES")
        rows = self.q("SELECT id, name, name_is_id FROM objects WHERE type='MasteryGuildTask'")
        self.assertGreater(len(rows), 3000)
        for oid, name, flag in rows:
            self.assertEqual(flag, 2, oid)
            self.assertNotEqual(name, oid)
            self.assertNotIn("{", name)
            self.assertNotIn("MelvorBase:", name)

    def test_task_name_is_built_from_the_goal_fields(self):
        task = next(t for t in self.doc["Objects"]["MasteryGuildTask"] if t["Id"] == "WoodcuttingTask1")
        goal = task["Goal"]["Data"]
        tree = next(r for r in self.doc["Objects"]["WoodcuttingRecipe"] if "MelvorBase:" + r["Id"] == goal["Recipe"])
        name = self.q("SELECT name FROM objects WHERE type='MasteryGuildTask' AND id='WoodcuttingTask1'")[0][0]
        category = next(c for c in self.doc["Objects"]["MasteryGuildCategory"]
                        if "MelvorBase:" + c["Id"] == task["Category"])
        self.assertEqual(name, f"Cut {tree['DisplayName']} × {goal['MaxProgress']:,} ({category['DisplayName']})")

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


@unittest.skipUnless(os.path.isfile(DB) and os.path.isfile(RAW), "build the database first")
class LinkedSentences(unittest.TestCase):
    """Sentences the explorer writes are returned as parts so every name in them can be a link."""

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        server.DB_PATH = DB.replace(os.sep, "/")

    def check_parts(self, parts, text):
        self.assertEqual("".join(p["t"] for p in parts), text)
        for p in parts:
            if "uid" in p:
                row = self.db.execute("SELECT name, type FROM objects WHERE uid=?", (p["uid"],)).fetchone()
                self.assertEqual(row, (p["t"], p["type"]))
            if "entity" in p:
                row = self.db.execute("SELECT name FROM entities WHERE id=?", (p["entity"],)).fetchone()
                self.assertEqual(row, (p["t"],))

    def test_headline_links_skill_source_ingredients_and_place(self):
        uid = self.db.execute("SELECT uid FROM objects WHERE type='Item' AND name='Rune Sword'").fetchone()[0]
        guide = server.api_item_guide(uid)
        for line in guide["headline"]:
            self.check_parts(line["parts"], line["text"])
        make = next(h for h in guide["headline"] if h["way"] == "crafting")
        self.assertEqual([p["t"] for p in make["parts"] if "entity" in p], ["Smithing"])
        self.assertEqual({p["type"] for p in make["parts"] if "uid" in p}, {"ArtisanRecipe", "Item"})
        fight = next(h for h in guide["headline"] if h["way"] == "combat")
        self.assertEqual([p["type"] for p in fight["parts"] if "uid" in p], ["Enemy", "CombatArea"])

    def test_requirement_sentences_link_their_targets(self):
        rows = self.db.execute("SELECT DISTINCT object_uid FROM requirements WHERE target_uid IS NOT NULL LIMIT 400").fetchall()
        linked = 0
        for (uid,) in rows:
            for r in server.requirements_for(uid):
                self.check_parts(r["parts"], r["text"])
                if r["target_uid"]:
                    self.assertIn(r["target_uid"], [p.get("uid") for p in r["parts"]])
                    linked += 1
                if r["type"] == "Level" and r["entity_name"]:
                    self.assertEqual(r["parts"][0].get("entity"), r["entity"])
        self.assertGreater(linked, 20)

    def test_bonus_sentences_link_the_names_in_them(self):
        rows = self.db.execute("""SELECT description, description_parts FROM modifiers
                                  WHERE description_parts IS NOT NULL""").fetchall()
        self.assertGreater(len(rows), 1000)
        for text, parts in rows:
            self.check_parts(json.loads(parts), text)
