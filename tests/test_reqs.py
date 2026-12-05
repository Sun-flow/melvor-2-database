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
                self.assertTrue(d["lead"] or d["lead_picture"], r["rel"])
            for chip in d["chips"]:
                self.assertTrue(chip in ("target", "constellation") or chip == {"of": "target", "or_from": "noun"}
                                or set(chip) == {"template"},
                                r["rel"])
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

    def check_list(self, lines, where):
        """Each line of one list: a line in a run carries it, its members as tag ids, and the full
        requirement of each member the list does not carry as a partner."""
        carried = {line["req"]["tag_id"]: line["req"] for line in lines}
        for line in lines:
            rid = server.q1("SELECT src_id FROM tags WHERE id=?", line["req"]["tag_id"])["src_id"]
            if rid not in self.in_run:
                self.assertNotIn("or_group", line, where)
                continue
            g = line.get("or_group")
            self.assertTrue(g, (where, line["text"]))
            self.assertIn(line["req"]["tag_id"], g["members"], where)
            self.assertIn(g["grouping"], reqs.GROUPINGS, where)
            partners = {m["tag_id"]: m for m in g.get("partners", [])}
            self.assertEqual(set(partners), set(g["members"]) - set(carried), where)
            members = [carried.get(t) or partners[t] for t in g["members"]]
            if g["grouping"] != "no_partner":
                self.assertGreaterEqual(len(members), 2, where)
                self.assertFalse(members[0]["is_or"], where)
            self.assertTrue(all(m["is_or"] for m in members[1:]), where)

    def test_runs(self):
        for (uid, list_no), rows in self.lists.items():
            for r in rows:
                g = reqs.or_group(r["src_id"])
                if r["src_id"] not in self.in_run:
                    self.assertIsNone(g)
                    continue
                if g["grouping"] == "whole_list":
                    self.assertEqual(len(g["members"]), len(rows))
                elif g["grouping"] in ("not_stated", "all_then_one"):
                    self.assertLess(len(g["members"]), len(rows))
                if g["grouping"] == "all_then_one":
                    # The owner's reading: the rows before the run, then any one of the run.
                    last = server.q1("SELECT src_id FROM tags WHERE id=?", g["members"][-1]["tag_id"])["src_id"]
                    self.assertEqual(last, rows[-1]["src_id"])
                if g["grouping"] == "no_partner":
                    self.assertEqual(len(rows), 1)

    def test_thing_pages_unlocks_and_acquisition_rows_carry_the_run(self):
        uids = {uid for (uid, _) in self.lists if any(r["src_id"] in self.in_run for r in self.lists[(uid, _)])}
        targets = {r["target_uid"] for r in server.q(
            f"SELECT target_uid FROM requirements WHERE target_uid IS NOT NULL AND id IN ({','.join(map(str, self.in_run))})")}
        for uid in sorted(uids):
            page = server.api_object(uid)
            self.check_list(page["requirements"], ("requirements", uid))
            for g in page["other_requirements"]:
                self.check_list(g["rows"], ("other_requirements", uid))
            area = page.get("area") or {}
            self.check_list(area.get("display_requirements", []), ("display_requirements", uid))
            for slot in area.get("block_slots", []):
                self.check_list(slot["requirements"], ("block_slots", uid))
        for uid in sorted(targets):
            found = reverse.unlocks(uid) or {"gating": [], "other": []}
            for e in found["gating"] + [e for g in found["other"] for e in g["rows"]]:
                self.check_list(e["requirements"], ("unlocks", uid))
        items = {r["item_uid"] for r in server.q(
            f"SELECT item_uid FROM item_sources WHERE source_uid IN ({','.join(map(str, uids))})")}
        for uid in sorted(items):
            for g in server.api_item_guide(uid)["groups"]:
                for opt in g["options"]:
                    self.check_list(opt["other_requirements"], ("guide", uid))

    def test_shown_blocks_keep_their_run(self):
        """A shown block holds every member of its run but those worded as an earlier one, which the
        first of them counts in `rows`; its or_group references them all."""
        seen = 0
        for (uid, list_no), rows in self.lists.items():
            if not any(r["src_id"] in self.in_run for r in rows):
                continue
            o = server.summary(uid)
            for b in server.unlock_criteria(uid, o["entity"])["blocks"]:
                if b["kind"] not in ("shown", "shown_after") or "or_group" not in b:
                    continue
                seen += 1
                ids = [x["tag_id"] for x in b["reqs"]]
                g = b["or_group"]
                partners = {m["tag_id"]: m for m in g.get("partners", [])}
                self.assertEqual(set(partners), set(g["members"]) - set(ids))
                self.assertTrue(all("same_as" in m for m in partners.values()), uid)
                texts = [x["text"] for x in b["reqs"]]
                self.assertEqual(len(texts), len(set(texts)), uid)
                self.assertEqual(sum(x.get("rows", 1) for x in b["reqs"]), len(g["members"]), uid)
        self.assertGreater(seen, 10)

    def test_icy_doorway(self):
        o = server.q1("SELECT uid, entity FROM objects WHERE name='Icy Doorway'")
        shown = [b for b in server.unlock_criteria(o["uid"], o["entity"])["blocks"] if b["kind"] == "shown"]
        self.assertEqual(len(shown), 1)
        self.assertEqual(len(shown[0]["reqs"]), 1)
        self.assertEqual(shown[0]["reqs"][0]["rows"], 3)
        self.assertEqual(len(shown[0]["or_group"]["members"]), 3)
        self.assertEqual([p["quest_task"] for p in shown[0]["or_group"]["partners"]], [4, 6])

    def test_group_keys(self):
        """Alternatives of one run that one pill draws share a key; every other requirement has its own."""
        c = reqs.load()
        for t in c.tags.values():
            x = reqs.of(t["src_id"])
            run, _ = c.run_of_tag(t["id"])
            d = c.rels[t["rel"]]["display"]
            if len(run) > 1 and d["alternatives"] == "one_pill":
                self.assertTrue(x["group_key"].startswith(f"r{run[0]['id']}:{t['rel']}"), t["id"])
            else:
                self.assertEqual(x["group_key"], f"t{t['id']}")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class DrawingDataTest(unittest.TestCase):
    """What the site draws a requirement from, so it holds no wording or rule of its own."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_every_lead_icon_and_word_is_in_the_catalogue(self):
        cat = reqs.catalogue()
        icons = {i["key"] for i in cat["icons"]}
        for r in cat["relations"]:
            lead = (r["display"] or {}).get("lead") or {}
            if "icon" in lead:
                self.assertIn(lead["icon"], icons, r["rel"])
        self.assertIn("pay", icons)
        self.assertEqual(cat["words"], tags.DISPLAY_WORDS)
        self.assertLessEqual({"or", "through", "level", "none", "none_mark"}, set(cat["words"]))
        self.assertEqual(set(cat["origins"]), {r["origin"] for r in cat["facts"]} | {"game", "explorer"})

    def test_shown_mode_always_leads_with_its_icon(self):
        for r in server.q("SELECT rel, display FROM relations WHERE rel LIKE 'shown_when.%'"):
            self.assertEqual(json.loads(r["display"])["lead"]["icon"], "shown", r["rel"])

    def test_every_requirement_names_where_it_is_read_from(self):
        for r in server.q("SELECT id, json_path FROM requirements ORDER BY id LIMIT 500"):
            self.assertEqual(reqs.of(r["id"])["json_path"], r["json_path"], r["id"])

    def test_a_condition_of_the_enemy_says_so_in_its_lead(self):
        rel = server.q1("SELECT display FROM relations WHERE rel='goal_condition.combat_style'")
        self.assertEqual(json.loads(rel["display"])["lead"], {"word_from": "verb"})
        task = server.q1("SELECT uid FROM objects WHERE type='MasteryGuildTask' AND id='Attack_Task9'") or             server.q1("SELECT t.uid FROM tags t WHERE t.rel='goal_condition.combat_style' AND t.qualifier='Enemy'")
        conds = [c for g in goals.Reader(task["uid"]).all() for c in g.get("conditions", [])
                 if c["rel"] == "goal_condition.combat_style"]
        self.assertTrue(conds)
        for c in conds:
            self.assertEqual(c["verb"], c["whose"].lower() + " uses")

    def test_a_skill_unlock_option_worded_as_an_earlier_one_names_it(self):
        out = server.api_skill("MelvorBase:Agility")
        self.assertEqual(len(out["unlock"]), 2)
        self.assertNotIn("same_as", out["unlock"][0])
        self.assertEqual(out["unlock"][1]["same_as"], out["unlock"][0]["option"]["uid"])

    def test_a_source_in_the_item_tree_carries_its_requirements_as_data(self):
        o = server.q1("SELECT uid FROM objects WHERE type='Item' AND name='Refined Meteorite Air Sceptre'")
        lines = [x for s in server.item_tree(o["uid"], 1)["sources"] for x in s["requirements"]]
        self.assertTrue(lines)
        for x in lines:
            self.assertEqual((x["req"]["text"], x["req"]["field"]), (x["text"], x["field"]))

    def test_every_criteria_block_has_its_words(self):
        o = server.q1("SELECT uid, entity FROM objects WHERE name='Icy Doorway'")
        crit = server.unlock_criteria(o["uid"], o["entity"])
        self.assertEqual([b["text"] for b in crit["blocks"]], [server.parts_text(l) for l in crit["lines"]])


if __name__ == "__main__":
    unittest.main()
