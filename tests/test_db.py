"""Integrity checks: the database must agree with the game's own data file.

Run after `python -m m2db.build`:   python -m unittest discover tests -v
"""
import json
import os
import re
import sqlite3
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
RAW = os.path.join(ROOT, "data", "extracted", "MelvorBase.json")
SEG = re.compile(r"\.([A-Za-z_]\w*)|\[(\d+)\]|\['([^']+)'\]")


def resolve(doc, path):
    assert path.startswith("$"), path
    node = doc
    pos = 1
    while pos < len(path):
        m = SEG.match(path, pos)
        assert m, f"bad path {path!r} at {pos}"
        key, idx, quoted = m.groups()
        node = node[int(idx)] if idx is not None else node[key or quoted]
        pos = m.end()
    return node


@unittest.skipUnless(os.path.isfile(DB) and os.path.isfile(RAW), "build the database first")
class DatabaseMatchesGameFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        with open(RAW, encoding="utf-8-sig") as f:
            cls.doc = json.load(f)

    def q(self, sql, *a):
        return self.db.execute(sql, a).fetchall()

    def test_every_object_is_loaded_once(self):
        expected = sum(len(v) for v in self.doc["Objects"].values())
        self.assertEqual(self.q("SELECT count(*) FROM objects")[0][0], expected)
        for typ, objs in self.doc["Objects"].items():
            self.assertEqual(self.q("SELECT count(*) FROM objects WHERE type=?", typ)[0][0], len(objs), typ)

    def test_object_paths_point_at_the_object(self):
        for uid, oid, path in self.q("SELECT uid, id, json_path FROM objects"):
            self.assertEqual(resolve(self.doc, path)["Id"], oid)

    def test_item_source_paths_point_at_the_item(self):
        rows = self.q("SELECT o.ref, s.json_path FROM item_sources s JOIN objects o ON o.uid=s.item_uid")
        self.assertGreater(len(rows), 1000)
        for ref, path in rows:
            self.assertEqual(resolve(self.doc, path), ref, path)

    def test_item_use_paths_point_at_the_item(self):
        for ref, path in self.q("SELECT o.ref, u.json_path FROM item_uses u JOIN objects o ON o.uid=u.item_uid"):
            self.assertEqual(resolve(self.doc, path), ref, path)

    def test_edge_paths_point_at_the_target(self):
        for ref, path in self.q("SELECT o.ref, e.json_path FROM edges e JOIN objects o ON o.uid=e.dst_uid"):
            self.assertEqual(resolve(self.doc, path), ref, path)

    def test_requirement_paths_match(self):
        for rtype, data, path in self.q("SELECT type, data, json_path FROM requirements"):
            node = resolve(self.doc, path)
            self.assertEqual(node["Type"].split(":")[-1], rtype)
            self.assertEqual(node["Data"], json.loads(data))

    def test_modifier_values_match(self):
        for value, path in self.q("SELECT value, json_path FROM modifiers"):
            self.assertEqual(resolve(self.doc, path)["Value"], value, path)

    def test_enemy_drops_recounted_independently(self):
        expected = 0
        for e in self.doc["Objects"]["Enemy"]:
            drops = e.get("Drops") or {}
            expected += len(drops.get("FixedItems") or [])
            expected += sum(len(t.get("Table") or []) for t in drops.get("ItemTables") or [])
        got = self.q("SELECT count(*) FROM item_sources WHERE method='monster_drop'")[0][0]
        self.assertEqual(got, expected)

    def test_recipe_products_and_shop_items_recounted(self):
        products = sum(len(r.get("Products") or []) for r in self.doc["Objects"]["ArtisanRecipe"])
        got = self.q("""SELECT count(*) FROM item_sources s JOIN objects o ON o.uid=s.source_uid
                        WHERE o.type='ArtisanRecipe'""")[0][0]
        self.assertEqual(got, products)
        shop = sum(len((p.get("Provides") or {}).get("Items") or []) for p in self.doc["Objects"]["ShopPurchase"])
        self.assertEqual(self.q("SELECT count(*) FROM item_sources WHERE method='shop'")[0][0], shop)

    def test_weight_shares_sum_to_one(self):
        for table_id, total in self.q("""SELECT drop_table_id, sum(weight_share) FROM item_sources
                                         WHERE weight_share IS NOT NULL GROUP BY 1"""):
            self.assertAlmostEqual(total, 1.0, places=6, msg=f"drop table {table_id}")

    def test_source_files_are_the_game_install_and_no_outside_data(self):
        # The data package, and the game's English text catalog where the build found it (game_text).
        files = self.q("SELECT archive_path, origin FROM source_files ORDER BY id")
        self.assertEqual(files[0], ("res://Data/Packages/MelvorBase.json", "Melvor Idle 2 game install (read-only)"))
        self.assertIn(files[1:], ([], [("res://Locale/en_GB.po", "Melvor Idle 2 game install (read-only)")]))
        self.assertEqual(self.q("SELECT count(*) FROM game_text WHERE source_file_id IS NOT 2 OR origin != 'game'")[0][0], 0)
        for table in ("objects", "item_sources", "item_uses", "requirements", "modifiers", "edges",
                      "drop_tables", "items", "monsters", "recipes", "shop_purchases", "entity_members"):
            bad = self.q(f"SELECT count(*) FROM {table} WHERE source_file_id IS NOT 1 OR json_path IS NULL")[0][0]
            self.assertEqual(bad, 0, table)

    def test_skill_links_trace_back_to_a_row(self):
        for table in ("requirements", "modifiers", "item_uses"):
            missing = self.q(f"""SELECT count(*) FROM skill_links l WHERE l.derived_from_table=?
                                 AND NOT EXISTS (SELECT 1 FROM {table} t WHERE t.id=l.derived_from_id)""", table)[0][0]
            self.assertEqual(missing, 0, table)


if __name__ == "__main__":
    unittest.main()
