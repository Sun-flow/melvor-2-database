"""Requirements read from the tags table (m2db/reqs.py) hold what the requirements table holds."""
import json
import os
import unittest

from m2db import goals, reqs, reverse, server, tags

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")

# Statistics the game's requirements and goals count that have no verb in vocab. Each is drawn as its text.
WITHOUT_VERB = set(tags.STATISTICS_WITHOUT_VERB)


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class RequirementReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.rows = server.q("SELECT * FROM requirements ORDER BY id")

    def test_every_requirement_has_exactly_one_tag(self):
        counts = {r["src_id"]: r["n"] for r in server.q(
            "SELECT src_id, count(*) AS n FROM tags WHERE src_table='requirements' GROUP BY src_id")}
        self.assertEqual(set(counts), {r["id"] for r in self.rows})
        self.assertEqual(set(counts.values()), {1})

    def test_the_reader_gives_back_the_row(self):
        for r in self.rows:
            x = reqs.of(r["id"])
            data = json.loads(r["data"])
            self.assertEqual((x["type"], x["entity"], x["level"], x["field"], x["is_or"]),
                             (r["type"], r["entity"], r["level"], r["field"], bool(r["is_or"])), r["id"])
            self.assertEqual(x["value"], r["value"], r["id"])
            self.assertEqual((x["target"] or {}).get("uid"), r["target_uid"], r["id"])
            self.assertEqual(x["rel"].split(".")[1], tags.REQUIREMENT_KINDS[r["type"]][0], r["id"])
            if isinstance(data.get("Step"), int):
                self.assertEqual(x["step"], data["Step"] + 1, r["id"])
            if data.get("Statistic"):
                self.assertEqual(x["statistic"], data["Statistic"], r["id"])
            if r["type"] == "AgilityNumTechniquesLevel":
                self.assertEqual(x["count"], data["NumTechniques"], r["id"])

    def test_the_words_from_the_tag_are_the_words_from_the_row(self):
        c = reqs.load()
        for r in self.rows:
            words = reqs.words(r["id"])
            self.assertEqual(words, reqs.phrase(reqs.fact_of_row(r), c), r["id"])
            self.assertEqual(reqs.of(r["id"])["text"], server.parts_text(words))

    def test_level_caps(self):
        cap = server.q1("SELECT value, origin FROM facts WHERE key='skill_level_cap'")
        self.assertEqual((cap["value"], cap["origin"]), (99, "owner"))
        for r in self.rows:
            x = reqs.of(r["id"])
            if r["type"] == "Level":
                self.assertEqual(x["level_cap"], 99, r["id"])
            elif r["type"] == "AgilityTechniqueLevel":
                own = json.loads(server.q1("SELECT json FROM objects WHERE uid=?", r["target_uid"])["json"])
                self.assertEqual(x["level_cap"], own["LevelCap"], r["id"])
            else:
                self.assertNotIn("level_cap", x, r["id"])

    def test_every_node_has_its_constellation(self):
        edges = {(e["dst_uid"], e["src_uid"]) for e in server.q("SELECT src_uid, dst_uid FROM edges WHERE rel='MajorNodes'")}
        tagged = {(t["uid"], t["target_uid"]) for t in server.q("SELECT uid, target_uid FROM tags WHERE rel='constellation'")}
        self.assertEqual(tagged, edges)

    def test_every_requirement_relation_says_how_it_is_drawn(self):
        rels = server.q("SELECT * FROM relations WHERE family='requirement'")
        self.assertEqual({r["rel"] for r in rels},
                         {r["rel"] for r in server.q("SELECT DISTINCT rel FROM tags WHERE src_table='requirements'")})
        for r in rels:
            d = json.loads(r["display"])
            self.assertEqual(r["display_origin"], "explorer", r["rel"])
            self.assertEqual(d["mode"], reqs.MODES[r["rel"].split(".")[0]], r["rel"])
            self.assertIn(d["shape"], ("level", "pill", "words"), r["rel"])
            if d["shape"] == "pill":
                self.assertTrue(d["lead"], r["rel"])
            for chip in d["chips"]:
                self.assertIn(chip, ("target", "constellation"), r["rel"])
        others = server.q("SELECT rel FROM relations WHERE family NOT IN ('requirement', 'goal', 'guild') AND display IS NOT NULL")
        self.assertEqual(others, [])

    def test_every_statistic_has_a_verb_or_is_listed(self):
        stats = {r["value_text"] for r in server.q("SELECT value_text FROM tag_details WHERE key='statistic'")}
        verbs = {r["key"] for r in server.q("SELECT key FROM vocab WHERE kind='statistic_verb'")}
        self.assertEqual(stats - verbs, WITHOUT_VERB)
        self.assertEqual(verbs - stats, set(), "a verb for a statistic no requirement counts")

    def test_the_catalogue_holds_every_relation(self):
        cat = reqs.catalogue()
        self.assertEqual(len(cat["relations"]), server.q1("SELECT count(*) AS n FROM relations")["n"])
        self.assertEqual({k["key"] for k in cat["detail_keys"]}, set(tags.DETAIL_KEYS) | set(goals.DETAIL_KEYS))
        self.assertTrue(all(v["origin"] == "explorer" for v in cat["vocab"]))


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class OrGroupTest(unittest.TestCase):
    """No exported "or" without its partner: a requirement flagged "or", or followed by one, carries its run."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        rows = server.q("SELECT t.src_id, t.uid, t.list_no, t.is_or FROM tags t WHERE src_table='requirements' ORDER BY id")
        lists = {}
        for r in rows:
            lists.setdefault((r["uid"], r["list_no"]), []).append(r)
        cls.in_run = set()
        for rows in lists.values():
            for i, r in enumerate(rows):
                if r["is_or"] or (i + 1 < len(rows) and rows[i + 1]["is_or"]):
                    cls.in_run.add(r["src_id"])
        cls.lists = lists

    def check_line(self, line, where):
        rid = server.q1("SELECT src_id FROM tags WHERE id=?", line["req"]["tag_id"])["src_id"]
        if rid not in self.in_run:
            self.assertNotIn("or_group", line, where)
            return
        g = line.get("or_group")
        self.assertTrue(g, (where, line["text"]))
        self.assertIn(line["req"]["tag_id"], [m["tag_id"] for m in g["members"]], where)
        self.assertIn(g["grouping"], reqs.GROUPINGS, where)
        if g["grouping"] != "no_partner":
            self.assertGreaterEqual(len(g["members"]), 2, where)
            self.assertFalse(g["members"][0]["is_or"], where)
        self.assertTrue(all(m["is_or"] for m in g["members"][1:]), where)

    def test_runs(self):
        for (uid, list_no), rows in self.lists.items():
            for r in rows:
                g = reqs.or_group(r["src_id"])
                if r["src_id"] not in self.in_run:
                    self.assertIsNone(g)
                    continue
                if g["grouping"] == "whole_list":
                    self.assertEqual(len(g["members"]), len(rows))
                elif g["grouping"] == "not_stated":
                    self.assertLess(len(g["members"]), len(rows))

    def test_thing_pages_unlocks_and_acquisition_rows_carry_the_run(self):
        uids = {uid for (uid, _) in self.lists if any(r["src_id"] in self.in_run for r in self.lists[(uid, _)])}
        targets = {r["target_uid"] for r in server.q(
            f"SELECT target_uid FROM requirements WHERE target_uid IS NOT NULL AND id IN ({','.join(map(str, self.in_run))})")}
        for uid in sorted(uids):
            page = server.api_object(uid)
            for r in page["requirements"]:
                self.check_line({"req": r["req"], "text": r["text"], **({"or_group": r["or_group"]} if "or_group" in r else {})},
                                ("requirements", uid))
            for g in page["other_requirements"]:
                for line in g["rows"]:
                    self.check_line(line, ("other_requirements", uid))
            area = page.get("area") or {}
            for line in area.get("display_requirements", []):
                self.check_line(line, ("display_requirements", uid))
            for slot in area.get("block_slots", []):
                for line in slot["requirements"]:
                    self.check_line(line, ("block_slots", uid))
        for uid in sorted(targets):
            found = reverse.unlocks(uid) or {"gating": [], "other": []}
            entries = found["gating"] + [e for g in found["other"] for e in g["rows"]]
            for e in entries:
                for line in e["requirements"]:
                    self.check_line(line, ("unlocks", uid))
        items = {r["item_uid"] for r in server.q(
            f"SELECT item_uid FROM item_sources WHERE source_uid IN ({','.join(map(str, uids))})")}
        for uid in sorted(items):
            for g in server.api_item_guide(uid)["groups"]:
                for opt in g["options"]:
                    for line in opt["other_requirements"]:
                        self.check_line(line, ("guide", uid))


if __name__ == "__main__":
    unittest.main()
