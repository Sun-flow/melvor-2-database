"""The game's own text catalog (m2db/gametext.py) and the goal sentences filled from it (m2db/goaltext.py)."""
import glob
import json
import os
import re
import unittest

from m2db import gametext, goals, goaltext, pck, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
LEAK = re.compile(r"\{[^{}\s]*\}|\[/?b\]|\[color|\[img|\[/color\]")


def _exe():
    try:
        return os.path.join(pck.find_game_dir(), "Melvor2.exe")
    except FileNotFoundError:
        return None


class ParserTest(unittest.TestCase):
    SAMPLE = r'''msgid ""
msgstr ""
"Project-Id-Version: Test\n"

#. TRANSLATORS: a note
#: Entities/Combat/Goals/ActiveKillEnemyGoal.cs.uid
#: Other/Place.tscn
msgid ""
"Slay [b]{Current:N0} / {Max:N0}[/b] "
"Enemies"
msgstr "Slay [b]{Current:N0} / {Max:N0}[/b] Enemies"

#: Entities/Quests/QuestCompleteCondition.cs.uid
msgctxt "verb"
msgid "Say \"hi\"\tnow"
msgid_plural "Say them"
msgstr[0] "Say \"hi\"\tnow"
msgstr[1] "Say them"
'''

    def test_entries_fields_and_continuations(self):
        es = gametext.parse(self.SAMPLE)
        self.assertEqual(len(es), 3)
        e = es[1]
        self.assertEqual(e["comments"], ["TRANSLATORS: a note"])
        self.assertEqual(e["refs"], ["Entities/Combat/Goals/ActiveKillEnemyGoal.cs.uid", "Other/Place.tscn"])
        self.assertEqual(e["msgid"], "Slay [b]{Current:N0} / {Max:N0}[/b] Enemies")
        p = es[2]
        self.assertEqual((p["msgctxt"], p["msgid"], p["msgid_plural"]), ("verb", 'Say "hi"\tnow', "Say them"))
        self.assertEqual((p["msgstr"], p["msgstr_plural"]), ('Say "hi"\tnow', ['Say "hi"\tnow', "Say them"]))
        self.assertEqual(gametext.parse(gametext.to_po(es)), es)

    def test_family_rows_keep_goal_and_condition_sources_only(self):
        rows = gametext.family_rows(gametext.parse(self.SAMPLE))
        self.assertEqual([(r[0], r[1]) for r in rows], [
            ("Entities/Combat/Goals/ActiveKillEnemyGoal.cs.uid", "ActiveKillEnemyGoal"),
            ("Entities/Quests/QuestCompleteCondition.cs.uid", "QuestCompleteCondition")])
        self.assertEqual(json.loads(rows[0][6]), ["Current", "Max"])

    def test_a_missing_catalog_leaves_the_table_empty(self):
        import sqlite3

        class Info:
            entries, exe_path = {}, "none"
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE source_files (id, archive_path, container, container_kind, byte_offset, size, sha256, origin)")
        got = gametext.load(con, Info(), None, 2)
        self.assertIn("game_text is empty", got["status"])
        self.assertEqual(con.execute("SELECT count(*) FROM game_text").fetchone()[0], 0)

    @unittest.skipUnless(_exe(), "Melvor Idle 2 is not installed")
    def test_round_trip_on_the_game_s_catalog(self):
        info = pck.read_index(_exe())
        entries = gametext.parse(pck.read_file(info, gametext.CATALOG).decode("utf-8-sig"))
        self.assertGreater(len(entries), 1000)
        self.assertEqual(gametext.parse(gametext.to_po(entries)), entries)
        goal = [e for e in entries if any("/Goals/" in r for r in e["refs"])]
        self.assertGreater(len(goal), 150)
        slay = [e for e in goal if e["msgstr"].startswith("Slay ") and "{EnemyName}" in e["msgstr"]]
        self.assertTrue(slay)


class FillTest(unittest.TestCase):
    ROWS = {"ActiveX": [{"id": 1, "class": "ActiveX", "source_path": "A/Goals/ActiveX.cs", "msgid": "m",
                         "msgstr": "Cut [b][color=#{ProgressColor}]{Current:N0} / {Max:N0}[/color][/b] "
                                   "[img height=1.25em]{TreeIcon}[/img] [b]{TreeName}[/b]"},
                        {"id": 2, "class": "ActiveX", "source_path": "A/Goals/ActiveX.cs", "msgid": "m2",
                         "msgstr": "Cut [b][color=#{ProgressColor}]{Current:N0} / {Max:N0}[/color][/b] "
                                   "[img height=1.25em]{TreeIcon}[/img] [b]{TreeName}[/b] in "
                                   "[img height=1.25em]{EntityIcon}[/img] [b]{EntityName}[/b]"}]}

    class Names:
        def thing(self, at, value):
            return {"t": "Oak Tree", "uid": 7}

        def entity(self, eid):
            return {"t": "Woodcutting", "entity": eid}

    def test_a_template_fills_into_parts_with_the_amount_and_no_bbcode(self):
        d = goaltext._d("ActiveX", {"Recipe": "TreeName"})
        data = {"Recipe": "MelvorBase:Oak", "MaxProgress": 1500, "Component": {"Entity": "MelvorBase:Woodcutting"}}
        s = goaltext.sentence(d, self.ROWS, data, "$", self.Names())
        self.assertEqual(s["origin"], "game")
        self.assertEqual(s["text"], "Cut 1,500 Oak Tree")   # the variant without "in Woodcutting"
        self.assertEqual(s["parts"], [{"t": "Cut "}, {"t": "1,500", "n": 1500, "em": True}, {"t": " "},
                                      {"t": "Oak Tree", "uid": 7, "em": True}])
        self.assertEqual(s["template"]["id"], 1)

    def test_a_field_with_no_place_keeps_the_explorer_s_sentence(self):
        d = goaltext._d("ActiveX", {"Recipe": "TreeName"})
        s = goaltext.sentence(d, self.ROWS, {"Recipe": "x", "Other": "y", "MaxProgress": 1}, "$", self.Names())
        self.assertEqual(s["origin"], "explorer")
        self.assertIn("Other", s["reason"])

    def test_two_fitting_templates_keep_the_explorer_s_sentence(self):
        rows = {"ActiveX": [dict(self.ROWS["ActiveX"][0]), dict(self.ROWS["ActiveX"][0], id=3, msgstr="Fell "
                                                                     + self.ROWS["ActiveX"][0]["msgstr"][4:])]}
        s = goaltext.sentence(goaltext._d("ActiveX", {"Recipe": "TreeName"}), rows, {"Recipe": "x", "MaxProgress": 1},
                              "$", self.Names())
        self.assertEqual(s["origin"], "explorer")
        self.assertIn("fit equally", s["reason"])

    def test_the_list_join_follows_the_game_s_format(self):
        items = [[{"t": "A"}], [{"t": "B"}], [{"t": "C"}]]
        self.assertEqual(goaltext.text_of(goaltext.join_list(items, "1:list:0|, |, and ")), "A, B, and C")
        self.assertEqual(goaltext.text_of(goaltext.join_list(items[:2], "1:list:0|, |, and ")), "A, and B")

    def test_numbers_as_the_site_writes_them(self):
        self.assertEqual(goaltext.fmt_num(1500.0), "1,500")
        self.assertEqual(goaltext.fmt_num(0.12345), "0.1235")
        self.assertEqual(goaltext.fmt_secs(127940), "127.94 s")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class GoalSentencesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.has_text = server.q("SELECT count(*) AS n FROM game_text")[0]["n"] > 0
        cls.rows = goaltext.templates(server.q)
        cls.out = []   # (goal type, json_path, sentence, condition sentences)
        for o in server.q("SELECT uid, type, json, json_path FROM objects WHERE type IN ('Quest', 'MasteryGuildTask')"):
            res = goaltext.Resolver(server.q, src_uid=o["uid"])
            for field, found, step, task in goals.goal_lists(json.loads(o["json"]), o["json_path"], o["type"]):
                for at, g in found:
                    t, data = g["Type"].split(":")[-1], g.get("Data") or {}
                    conds = []
                    for i, c in enumerate(data.get("Conditions") or []):
                        cd = c.get("Data") or {}
                        conds.append(goaltext.sentence(goaltext.CONDITION_TEMPLATES.get(c["Type"].split(":")[-1]), cls.rows,
                                                       cd, f"{at}.Data.Conditions[{i}]", res,
                                                       (cd.get("Component") or {}).get("Component")))
                    cls.out.append((t, at, goaltext.sentence(goaltext.GOAL_TEMPLATES.get(t), cls.rows, data, at, res), conds))

    def test_every_goal_type_in_the_data_has_a_mapping_entry(self):
        self.assertEqual({t for t, *_ in self.out} - set(goaltext.GOAL_TEMPLATES), set())

    def test_every_mapped_goal_type_renders_with_nothing_left_unfilled(self):
        if not self.has_text:
            self.skipTest("the build found no game text")
        rendered = {}
        for t, at, s, conds in self.out:
            for x in [s, *conds]:
                if x["origin"] == "game":
                    self.assertIsNone(LEAK.search(x["text"]), (at, x["text"]))
                    self.assertEqual(x["text"], goaltext.text_of(x["parts"]))
            if s["origin"] == "game":
                rendered.setdefault(t, s["text"])
        # Mapped types whose templates the data cannot tell apart, or that have no place for a field.
        two_fit = {t for t, _, s, _ in self.out if "fit equally" in s.get("reason", "")}
        # Statistics whose class has a name only, or a template for a goal of one ("once").
        no_goal_text = {t for t, _, s, _ in self.out if "no goal template" in s.get("reason", "")
                        or 'says "once"' in s.get("reason", "")}
        mapped = {t for t, *_ in self.out if goaltext.GOAL_TEMPLATES.get(t)}
        self.assertEqual(mapped - set(rendered) - two_fit - no_goal_text, set())
        self.assertEqual(no_goal_text, {"AgilityCourseStatistic", "AstrologyEventStatistic"})
        self.assertGreater(len(rendered), 40)

    def test_a_kill_with_a_style_and_conditions_reads_as_the_game_s_sentence(self):
        if not self.has_text:
            self.skipTest("the build found no game text")
        kill = next((s, c) for t, at, s, c in self.out if t == "CombatKillEnemy" and len(c) == 2
                    and "PlayerCombatStyleOrStance" in s.get("template", {}).get("msgid", ""))
        both = goaltext.joined(kill[0], kill[1], self.rows)
        self.assertRegex(both["text"], r"^Slay [\d,]+ (Enemies|.+) using \w+ Combat Style for the entire fight while "
                                       r"Enemy Combat Level is .+, and .+$")

    def test_each_goal_tag_records_the_template_or_why_none(self):
        n = server.q("""SELECT count(*) AS n FROM tags t WHERE (t.rel LIKE 'goal.%' OR t.rel LIKE 'goal\\_%' ESCAPE '\\')
                        AND NOT EXISTS (SELECT 1 FROM tag_details d WHERE d.tag_id=t.id
                                        AND d.key IN ('game_text', 'game_text_reason'))""")[0]["n"]
        self.assertEqual(n, 0)
        by_path = {r["json_path"]: r for r in server.q(
            """SELECT t.json_path, d.key, d.value FROM tags t JOIN tag_details d ON d.tag_id=t.id
               WHERE d.key IN ('game_text', 'game_text_reason') AND t.rel NOT LIKE 'goal_condition.%'""")}
        for t, at, s, _ in self.out:
            self.assertEqual(by_path[at]["key"], "game_text" if s["origin"] == "game" else "game_text_reason", at)

    def by_path(self, path):
        """The goal sentences of the thing at a site path."""
        with open(os.path.join(ROOT, "data", "export", "index.json"), encoding="utf8") as f:
            uid = next(t["uid"] for t in json.load(f) if t["path"] == path)
        jp = server.q("SELECT json_path FROM objects WHERE uid=?", uid)[0]["json_path"]
        return [s for t, at, s, _ in self.out if at.startswith(jp + ".")]

    def test_statistic_goals_read_as_the_game_s_statistic_templates(self):
        if not self.has_text:
            self.skipTest("the build found no game text")
        cases = {"mastery-guild-task/firemaking-task57": ("Gain 10,000 Soot from Firemaking", "ItemGainedStatistic"),
                 "mastery-guild-task/slayer-task9": ("Complete 1 Slayer Tasks from Kuren", "TasksCompletedStatistic"),
                 "mastery-guild-task/ranching-task142": ("Have Chicken spend a total of 100 hours alive in Ranching",
                                                         "RanchingAnimalTimeSpentAliveStatistic"),
                 "mastery-guild-task/astrology-task7": ("Unlock 4 Major Nodes in Astrology",
                                                        "TotalMajorNodesUnlockedStatistic"),
                 "mastery-guild-task/hunting-task22": ("Trap 1 Tame Elk in Hunting", "HuntingAnimalSpeciesTrappedStatistic")}
        for path, (text, cls) in cases.items():
            s = self.by_path(path)[0]
            self.assertEqual((s["text"], s["template"]["class"]), (text, cls), path)
            self.assertIn("statistic_basis", s)
        # The item is a link; the skill is the entity the statistic's id begins with.
        parts = self.by_path("mastery-guild-task/firemaking-task57")[0]["parts"]
        self.assertTrue(any(p.get("uid") and p["t"] == "Soot" for p in parts))
        self.assertTrue(any(p.get("entity") == "MelvorBase:Firemaking" for p in parts))

    def test_a_guild_task_lists_its_conditions_under_the_game_s_heading(self):
        """As the owner's screenshot of the Prayer Mastery Guild shows it (5 December 2026): the goal's
        sentence alone, then "Progress Conditions:" and a line per condition; no "while" joining."""
        if not self.has_text:
            self.skipTest("the build found no game text")
        with open(os.path.join(ROOT, "data", "export", "index.json"), encoding="utf8") as f:
            uid = next(t["uid"] for t in json.load(f) if t["path"] == "mastery-guild-task/prayer-task10")
        g = goals.of_task(uid)[0]
        self.assertEqual(g["sentence"]["text"], "Spend 20,000 Prayer Points while fighting")
        self.assertNotIn("joined", g["sentence"])
        self.assertEqual([c["sentence"]["text"] for c in g["conditions"]],
                         ["Enemy Combat Level is 10 or higher", "Enemy is using Ranged Combat Style"])
        h = g["conditions_heading"]
        self.assertEqual((h["text"], h["origin"], h["template"]["class"]),
                         ("Progress Conditions:", "game", "mastery_guild_task_view"))
        # "At base cost" is the explorer's, from the data: kept for Data view, not in the sentence.
        self.assertEqual([n["text"] for n in g["sentence"]["notes"]], ["At base cost"])

    def test_pickpocket_goals_say_complete_for_a_heist_and_steal_from_otherwise(self):
        """The explorer's reading, owner agreed 5 December 2026."""
        if not self.has_text:
            self.skipTest("the build found no game text")
        heist = self.by_path("mastery-guild-task/thieving-task72")[0]
        self.assertEqual(heist["text"], "Successfully complete 10 Heists in Mage Tower")
        self.assertIn("owner agreed", heist["variant_basis"])
        self.assertEqual(self.by_path("mastery-guild-task/thieving-task14")[0]["text"],
                         "Successfully steal from 300 NPCs in Lowtown District")
        kinds = {}
        for t, _, s, _ in self.out:
            if t.startswith("ThievingPickpocket"):
                kinds.setdefault(s.get("text", "").split(" ")[1] if s["origin"] == "game" else "none", []).append(t)
        self.assertEqual({k: len(v) for k, v in kinds.items()}, {"complete": 17, "steal": 58, "pickpocket": 3})

    def test_a_statistic_with_only_a_name_keeps_the_explorer_s_sentence(self):
        s = self.by_path("mastery-guild-task/astrology-task115")[0]
        self.assertEqual(s["origin"], "explorer")
        self.assertIn('"Times Observed"', s["reason"])
        s = self.by_path("mastery-guild-task/agility-task53")[0]
        self.assertIn('says "once"', s["reason"])

    def test_every_statistic_is_mapped_to_a_class_or_says_why(self):
        rows = server.q("SELECT * FROM goal_templates WHERE kind='statistic'")
        self.assertEqual(len(rows), 31)
        by = {r["type"]: r for r in rows}
        self.assertEqual(by["MelvorBase:FiremakingItemSpent"]["class"], "ItemSpentStatistic")
        self.assertEqual(json.loads(by["MelvorBase:FiremakingItemSpent"]["definition"])["path"], "Components/Actions")
        self.assertEqual(by["MelvorBase:BankItemFound"]["class"], "ItemFoundStatistic")
        self.assertIsNone(by["MelvorBase:AstrologyTimesEventObserved"]["class"])
        self.assertIn("no goal template", by["MelvorBase:AstrologyTimesEventObserved"]["basis"])

    def test_the_mapping_is_stored_with_its_origin(self):
        rows = server.q("SELECT * FROM goal_templates")
        self.assertEqual({r["origin"] for r in rows}, {"explorer"})
        self.assertEqual({r["type"] for r in rows if r["kind"] == "goal"}, set(goaltext.GOAL_TEMPLATES))


def _dist():
    out = os.environ.get("M2_OUT")
    return os.path.join(ROOT, "site", out) if out else os.path.join(ROOT, "site", "dist")


@unittest.skipUnless(glob.glob(os.path.join(_dist(), "mastery-guild-task", "*", "index.html")), "build the site first")
class BuiltPagesTest(unittest.TestCase):
    def test_no_template_markup_leaks_into_task_or_quest_pages(self):
        pages = glob.glob(os.path.join(_dist(), "mastery-guild-task", "*", "index.html")) + \
            glob.glob(os.path.join(_dist(), "quest", "*", "index.html"))
        spans = re.compile(r'<span class="goal-text"[^>]*>(.*?)</span>', re.S)
        seen = 0
        for p in pages:
            with open(p, encoding="utf8") as f:
                # The raw game data the data view shows (a <pre>) keeps the game's own markup.
                html = re.sub(r"<pre[ >].*?</pre>", "", f.read(), flags=re.S)
            for bad in ("[b]", "[color", "[img", "[/color]"):
                self.assertNotIn(bad, html, p)
            for s in spans.findall(html):
                seen += 1
                self.assertNotIn("{", re.sub(r"<[^>]+>", "", s), p)
        self.assertGreater(seen, 1000)
