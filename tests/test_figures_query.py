"""Combat stats, experience and time as tags (m2db/figures.py) equal what the pages export, and the
query module (m2db/query.py) reads the same rows from SQLite and from the columnar tags.json."""
import json
import os
import unittest

from m2db import combat, compare, query, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


def tagged(rel):
    """{(uid, target): value} for a relation's tags."""
    out = {}
    for t in query.select(server.q, rel=rel, columns=("uid", "target_uid", "target_text", "qualifier", "value", "value_max")):
        out[(t["uid"], t["target_uid"] if t["target_uid"] is not None else t["target_text"] or t["qualifier"])] = t
    return out


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class FiguresTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.look = compare.Lookup(server.q)

    def check_group(self, g, stats, power, protection):
        for col_key, col in g["columns"].items() if isinstance(g["columns"], dict) else ((c["key"], c) for c in g["columns"]):
            for r in g["rows"]:
                cell = r["cells"].get(col_key)
                uid = r["thing"]["uid"]
                if col.get("kind") == "stat":
                    t = stats.get((uid, col["thing"]["uid"]))
                elif col.get("kind") == "rating":
                    dt = server.q1("SELECT uid FROM objects WHERE ref=? AND type='DamageType'", col["ref"])["uid"]
                    t = (power if col["group"] == "power" else protection).get((uid, dt))
                else:
                    continue
                self.assertEqual(t["value"] if t else None, cell["v"] if cell else None, (g["key"], uid, col_key))

    def test_comparison_cells_are_the_tags(self):
        stats, power, protection = tagged("stat"), tagged("power_rating"), tagged("protection_rating")
        groups = compare.equipment_groups(server.q, self.look, None) + [compare.monster_group(server.q, self.look)]
        for g in groups:
            self.check_group(g, stats, power, protection)
        levels = tagged("enemy_level")
        for r in compare.monster_group(server.q, self.look)["rows"]:
            for key, cell in r["cells"].items():
                if key.startswith("level-"):
                    name = next(n for (u, n), t in levels.items() if u == r["thing"]["uid"] and "level-" + compare.kebab(n) == key)
                    self.assertEqual(levels[(r["thing"]["uid"], name)]["value"], cell["v"])
        heals = tagged("heals")
        for r in compare.food_group(server.q, self.look, None)["rows"]:
            t = heals.get((r["thing"]["uid"], None))
            self.assertEqual(t["value"] if t else None, (r["cells"].get("heals") or {}).get("v"), r["thing"]["uid"])

    def test_stat_blocks_list_the_tagged_stats(self):
        stats = tagged("stat")
        for o in server.q("SELECT uid, type, json FROM objects WHERE type IN ('Enemy', 'MagicSpell')"):
            block = combat.stat_block(server.q, json.loads(o["json"]).get("Stats"))
            listed = {(o["uid"], s["uid"]): s["value"] for g in (block or {}).get("groups", []) for s in g["stats"] if s["listed"]}
            mine = {k: v["value"] for k, v in stats.items() if k[0] == o["uid"]}
            self.assertEqual(mine, listed, o["uid"])

    def test_progression_experience_and_time_are_the_tags(self):
        xp = {t["uid"]: t["value"] for t in query.select(server.q, rel="experience", where={"qualifier": "BaseExperience"},
                                                         columns=("uid", "value"))}
        times = {}
        for t in query.select(server.q, rel="interval", columns=("uid", "qualifier", "value", "value_max")):
            times.setdefault(t["uid"], {})[t["qualifier"]] = t
        for e in server.q("SELECT id FROM entities WHERE is_skill=1"):
            prog = server.api_skill_progression(e["id"])
            for row in prog["here"]:
                uid = row["object"]["uid"]
                self.assertEqual(row["experience"], xp.get(uid), uid)
                mine = times.get(uid, {})
                if "BaseInterval" in mine:
                    self.assertEqual((row["interval"], row["interval_max"]), (mine["BaseInterval"]["value"], None), uid)
                elif "BaseMinInterval/BaseMaxInterval" in mine:
                    t = mine["BaseMinInterval/BaseMaxInterval"]
                    self.assertEqual((row["interval"], row["interval_max"]), (t["value"], t["value_max"]), uid)
                elif row["phases"]:
                    want = [mine[k]["value"] for k in server.PHASES if k in mine]
                    self.assertEqual([p["ms"] for p in row["phases"]], want, uid)
                else:
                    self.assertIsNone(row["interval"], uid)

    def test_every_stat_has_a_number_format(self):
        fmt = {t["uid"] for t in query.select(server.q, rel="number_format")}
        used = {t["target_uid"] for t in query.select(server.q, rel="stat", columns=("target_uid",))}
        self.assertEqual(used - fmt, set())


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class QueryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.data = json.loads(json.dumps(query.columnar(server.q)))

    def test_the_columnar_file_round_trips_to_the_table(self):
        rows = server.q(f"SELECT id, {', '.join(query.COLUMNS)} FROM tags ORDER BY id")
        plain = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        self.assertEqual(query.decode(self.data), [{k: plain(v) for k, v in r.items()} for r in rows])
        det = server.q("SELECT tag_id, key, value, value_text FROM tag_details ORDER BY rowid")
        self.assertEqual(query.decode_details(self.data), [dict(d, value=plain(d["value"])) for d in det])

    def test_select_reads_the_same_rows_from_both(self):
        asks = [
            dict(rel="found_in", target=server.q1("SELECT target_uid FROM tags WHERE rel='found_in'")["target_uid"]),
            dict(rel="unlocked_by.level", target="MelvorBase:Prayer", columns=("uid", "value"), where={"in_game": 1}),
            dict(rel="goal.*", where={"value": (">=", 1000)}, columns=("uid", "rel", "value")),
            dict(rel=["stat", "power_rating"], where={"value_max": None, "target_uid": [
                r["target_uid"] for r in server.q("SELECT DISTINCT target_uid FROM tags WHERE rel='stat' LIMIT 3")]}),
            dict(rel="goal_while.statistic", where={"detail.statistic": "MelvorBase:FletchingItemGained"},
                 columns=("uid", "value", "detail.statistic")),
            dict(rel="listed_by", order="list_no", columns=("uid", "list_no", "id")),
        ]
        for ask in asks:
            got = query.select(server.q, **ask)
            self.assertTrue(got, ask)
            plain = [{k: (int(v) if isinstance(v, float) and v.is_integer() else v) for k, v in r.items()} for r in got]
            self.assertEqual(query.select_columnar(self.data, **ask), plain, ask)

    def test_views_rows_are_select(self):
        from m2db import views
        for d in views.TABLES:
            spec = d["rows"]
            first = [r["uid"] for r in query.select(server.q, rel=spec["rel"], target=spec.get("target_text"),
                                                    where={"in_game": spec["in_game"]})]
            self.assertTrue(set(views.rows(server.q, d)) <= set(first), d["key"])


if __name__ == "__main__":
    unittest.main()
