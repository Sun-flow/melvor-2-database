"""Quest and Mastery Guild goals as tags (m2db/goals.py), the guild's tags (m2db/guild.py) and the verbs."""
import json
import os
import unittest

from m2db import details, goals, guild, server, tags

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class GoalTagsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.walked = []
        for o in server.q("SELECT uid, type, json, json_path FROM objects WHERE type IN ('Quest', 'MasteryGuildTask')"):
            for field, found, step, task in goals.goal_lists(json.loads(o["json"]), o["json_path"], o["type"]):
                for at, g in found:
                    cls.walked.append((o["uid"], field, at, g, step, task))

    def test_every_goal_has_one_tag(self):
        tagged = server.q("""SELECT uid, json_path, qualifier FROM tags WHERE rel LIKE 'goal.%' OR rel LIKE 'goal_while.%'
                             OR rel LIKE 'goal_trigger.%'""")
        self.assertEqual(sorted((t["uid"], t["json_path"], t["qualifier"]) for t in tagged),
                         sorted((uid, at, field) for uid, field, at, *_ in self.walked))

    def test_the_tag_holds_the_goal_s_fields(self):
        by_path = {t["json_path"]: t for t in server.q("SELECT * FROM tags WHERE src_table='objects' AND rel LIKE 'goal%'")}
        edges = {e["json_path"]: e["dst_uid"] for e in server.q("SELECT json_path, dst_uid FROM edges")}
        det = {}
        for d in server.q("SELECT * FROM tag_details"):
            det.setdefault(d["tag_id"], {})[d["key"]] = d["value_text"] if d["value"] is None else d["value"]
        for uid, field, at, g, step, task in self.walked:
            t, data, k = by_path[at], g["Data"], goals.kind_of(g["Type"])
            self.assertEqual(t["rel"], f"{goals.PREFIX_OF_FIELD[field]}.{k['kind']}", at)
            amount = data.get("Level") if k["unit"] == "level" else next(
                (data[f] for f in goals.AMOUNT_FIELDS if isinstance(data.get(f), (int, float)) and not isinstance(data.get(f), bool)), None)
            self.assertEqual(t["value"], amount, at)
            target = next((f for f in k["targets"] if isinstance(data.get(f), str)), None)
            self.assertEqual(t["target_uid"], edges.get(f"{at}.Data.{target}") if target else None, at)
            self.assertEqual(t["target_entity"], (data.get("Component") or {}).get("Entity"), at)
            d = det.get(t["id"], {})
            self.assertEqual(d.get("type"), g["Type"].split(":")[-1], at)
            self.assertEqual(d.get("step"), step, at)
            self.assertEqual(d.get("task"), task, at)
            if data.get("Statistic"):
                self.assertEqual(d["statistic"], data["Statistic"], at)
            self.assertEqual(len(server.q("SELECT 1 FROM tags WHERE rel LIKE 'goal_condition.%' AND json_path LIKE ?",
                                          at + ".Data.Conditions[%")) if data.get("Conditions") else 0,
                             len(data.get("Conditions") or []), at)

    def test_every_goal_type_has_a_kind(self):
        types = {w[3]["Type"].split(":")[-1] for w in self.walked}
        self.assertEqual(types - set(goals.GOAL_KINDS), set())

    def test_every_goal_relation_says_how_it_is_drawn(self):
        for r in server.q("SELECT * FROM relations WHERE family='goal'"):
            d = json.loads(r["display"])
            self.assertEqual(r["display_origin"], "explorer", r["rel"])
            self.assertEqual(d["mode"], goals.MODES[r["rel"].split(".")[0]], r["rel"])
            self.assertIn(d["shape"], ("level", "pill", "words"), r["rel"])
            if d["shape"] == "pill":
                self.assertTrue(d["lead"], r["rel"])
            for chip in d["chips"]:
                self.assertTrue(chip in ("target", "constellation") or set(chip) == {"named"}, r["rel"])

    def test_quest_pages_carry_each_goal_beside_its_words(self):
        n = 0
        for o in server.q("SELECT uid FROM objects WHERE type='Quest'"):
            page = server.api_object(o["uid"])
            for s in page["quest"]["steps"]:
                for t in s["tasks"]:
                    for line in t["goals"] + t["conditions"]:
                        n += 1
                        g = line["goal"]
                        self.assertEqual(g["text"], line["text"], o["uid"])
                        self.assertEqual(g["step"], s["n"], o["uid"])
                        # The words' things come from combat.by_ref, which names no thing for an id two kinds
                        # share (ClimbingHook); the tag reads the build's edge, so it names one there too.
                        if g["target"] and line["things"]:
                            self.assertIn(g["target"]["uid"], [x["uid"] for x in line["things"]], o["uid"])
                    for line in t["goals"]:
                        self.assertEqual(line["goal"]["mode"], "goal")
                    for line in t["conditions"]:
                        self.assertEqual(line["goal"]["mode"], "while")
        self.assertEqual(n, sum(1 for w in self.walked if server.q1("SELECT type FROM objects WHERE uid=?", w[0])["type"] == "Quest"))

    def test_named_examples(self):
        wolf = server.q1("SELECT uid FROM objects WHERE type='Quest' AND json LIKE '%ArcheryTarget%'")["uid"]
        g = [x for x in goals.of_thing(wolf).values() if x["rel"] == "goal.kill"][0]
        self.assertEqual((g["target"]["name"], g["value"], g["named"]["PlayerCombatStyle"]["name"]), ("Archery Target", 3, "Ranged"))
        task = server.q1("""SELECT uid FROM objects WHERE type='MasteryGuildTask'
                            AND json LIKE '%EnemyCombatLevelCondition%' ORDER BY uid""")["uid"]
        kill = goals.of_task(task)[0]
        self.assertEqual(kill["conditions"][0]["kind"], "combat_level")
        self.assertEqual(kill["conditions"][0]["text"], "Enemy combat level 1 to 9")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class GuildTagsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_ranks_and_difficulties(self):
        for r in server.q("SELECT uid, json FROM objects WHERE type='MasteryGuildRank'"):
            t = server.q1("SELECT value, target_entity FROM tags WHERE uid=? AND rel='points_required'", r["uid"])
            self.assertEqual(t["value"], json.loads(r["json"])["PointPercentRequired"], r["uid"])
            listed = server.q("SELECT DISTINCT entity FROM entity_members WHERE object_uid=?", r["uid"])
            self.assertEqual([t["target_entity"]], [x["entity"] for x in listed])
        for c in server.q("SELECT uid, json FROM objects WHERE type='MasteryGuildCategory'"):
            t = server.q1("SELECT value FROM tags WHERE uid=? AND rel='base_points'", c["uid"])
            self.assertEqual(t["value"], json.loads(c["json"])["BasePoints"])

    def test_tasks_chain_skill_and_difficulty_are_the_page_s(self):
        guild._cache.clear()
        tasks = guild._loaded("tasks", guild._tasks)
        follows = {t["uid"]: t["target_uid"] for t in server.q("SELECT uid, target_uid FROM tags WHERE rel='follows_task'")}
        skill = {t["uid"]: (t["target_entity"], t["qualifier"]) for t in server.q("SELECT * FROM tags WHERE rel='guild_skill'")}
        cats = {t["uid"]: t["target_uid"] for t in server.q("""SELECT t.uid, t.target_uid FROM tags t JOIN objects o ON o.uid=t.uid
                                                              WHERE o.type='MasteryGuildTask' AND t.rel='parent.category'""")}
        for uid, t in tasks.items():
            self.assertEqual(follows.get(uid), t["prev"], uid)
            self.assertEqual(skill.get(uid), (t["skill"], t["tie"]) if t["skill"] else None, uid)
            self.assertEqual(cats.get(uid), (t["difficulty"] or {}).get("uid"), uid)

    def test_skill_pages_carry_the_tags(self):
        g = guild.skill_guild("MelvorBase:Woodcutting")
        for r in g["ranks"]:
            self.assertEqual(r["points_required"]["value"], r["percent"])
        for t in g["tasks"]:
            self.assertTrue(t["goals"], t["uid"])
            self.assertEqual(t["goals"], goals.of_task(t["uid"]))
            self.assertEqual(t["tags"]["parent.category"],
                             server.q1("SELECT id FROM tags WHERE uid=? AND rel='parent.category'", t["uid"])["id"])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class VerbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_goal_statistics_have_a_verb_or_a_reason(self):
        stats = {r["value_text"] for r in server.q("""SELECT d.value_text FROM tag_details d JOIN tags t ON t.id=d.tag_id
                                                      WHERE d.key='statistic' AND t.rel LIKE 'goal%'""")}
        verbs = {r["key"]: r for r in server.q("SELECT * FROM vocab WHERE kind='statistic_verb'")}
        self.assertEqual(stats - set(verbs), set(tags.STATISTICS_WITHOUT_VERB))
        for key in ("MelvorBase:FletchingItemGained", "MelvorBase:CombatItemGained", "MelvorBase:RanchingItemGained"):
            self.assertEqual(verbs[key]["origin"], "explorer")

    def test_a_statistic_without_a_verb_falls_back_to_its_words(self):
        d = json.loads(server.q1("SELECT display FROM relations WHERE rel='goal_while.statistic'")["display"])
        self.assertIn("verb", d["needs"])
        self.assertIn("target", d["needs"])


if __name__ == "__main__":
    unittest.main()
