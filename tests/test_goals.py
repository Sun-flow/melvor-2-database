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
                # A range condition has no lead: its word is the range's ("level 1–9"); nor has a
                # condition drawn as one plain chip ("on a Slayer task").
                self.assertTrue(d["lead"] or d["lead_picture"] or (d["value"] or {}).get("show") == "range"
                                or (d["mode"] == "condition" and d["chips"] and "text" in d["chips"][0]), r["rel"])
            for chip in d["chips"]:
                plain = chip if isinstance(chip, str) else {k: v for k, v in chip.items() if k not in ("count", "pictures", "name")}
                self.assertTrue(plain in ("target", "constellation") or set(plain) in ({"named"}, {"named", "word"})
                                or set(plain) == {"conditions"}
                                or set(plain) in ({"text"}, {"template"}) or set(plain) == {"of", "word"}
                                or (plain.get("of") == "target" and set(plain) & {"or_text", "or_from"}), r["rel"])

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


def first_goal(rel):
    """The first goal of a relation in the data, read back, with its raw Data."""
    t = server.q1("SELECT uid, json_path FROM tags WHERE rel=? ORDER BY id", rel)
    if not t:
        raise unittest.SkipTest(f"no {rel} goal in this game build")
    g = goals.of_thing(t["uid"])[t["json_path"]]
    return g, goals.Reader(t["uid"]).raw_at(t["json_path"])["Data"]


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class GoalDrawingsTest(unittest.TestCase):
    """The guild goals drawn as pills on 4 December 2026, checked on the first example of each in the data."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.display = {r["rel"]: json.loads(r["display"]) for r in server.q("SELECT rel, display FROM relations WHERE family='goal'")}

    def test_only_the_goals_whose_fields_are_not_explained_are_words(self):
        words = {rel for rel, d in self.display.items() if d["shape"] == "words"}
        self.assertEqual({rel.split(".", 1)[1] for rel in words} - set(goals.WORDS_ONLY), set())

    def test_every_drawn_goal_has_the_fields_its_drawing_needs(self):
        for rel, d in self.display.items():
            if d["shape"] != "pill" or rel.startswith("goal_condition."):
                continue
            for t in server.q("SELECT uid, json_path FROM tags WHERE rel=? ORDER BY id LIMIT 3", rel):
                g = goals.of_thing(t["uid"])[t["json_path"]]
                for need in d["needs"]:
                    self.assertTrue(any(g.get(f) not in (None, "", False) for f in need.split("|")), (rel, need, t["uid"]))

    def test_spending_prayer_points_at_base_cost(self):
        g, raw = first_goal("goal.spend")
        self.assertEqual(g["target"]["id"], raw["Currency"].split(":")[-1])
        self.assertEqual(g["value"], raw["MaxProgress"])
        self.assertEqual("use_base_cost" in (g.get("flags") or []), raw.get("UseBaseCost") is True)
        self.assertEqual(self.display["goal.spend"]["value"], {"show": "amount"})

    def test_an_effect_two_things_share_is_named_without_a_link(self):
        g, raw = first_goal("goal.effect_damage")
        ident = raw["CombatEffect"].split(":")[-1]
        names = {r["name"] for r in server.q("SELECT name FROM objects WHERE id=?", ident)}
        if g["target"]["uid"] is None:
            self.assertEqual((g["target"]["name"], g["target_ref"]), (names.pop(), raw["CombatEffect"]))
        else:
            self.assertEqual(g["target"]["id"], ident)

    def test_kill_within_a_time_and_hits_of_a_damage_carry_their_numbers(self):
        g, raw = first_goal("goal.kill_in_time")
        self.assertEqual((g["time_ms"], g["target"]["id"]), (raw["TimeMS"], raw["Enemy"].split(":")[-1]))
        g, raw = first_goal("goal.big_hits")
        self.assertEqual((g["min_damage"], g["value"]), (raw["MinDamage"], raw["MaxProgress"]))

    def test_animals_of_one_kind_in_one_enclosure(self):
        t = server.q1("""SELECT t.uid, t.json_path FROM tags t JOIN tag_details d ON d.tag_id=t.id AND d.key='same_enclosure'
                         WHERE t.rel='goal_trigger.same_animal' ORDER BY t.id""")
        if not t:
            self.skipTest("no same-enclosure trigger in this game build")
        g = goals.of_thing(t["uid"])[t["json_path"]]
        self.assertIs(goals.Reader(t["uid"]).raw_at(t["json_path"])["Data"]["SameEnclosure"], True)
        self.assertIn("same_enclosure", g["flags"])
        self.assertEqual([x["flag"] for x in self.display["goal_trigger.same_animal"]["extras"]], ["same_enclosure"])

    def test_trap_in_a_location_counts_the_animals(self):
        g, raw = first_goal("goal.trap_in")
        self.assertEqual(g["target"]["id"], raw["Location"].split(":")[-1])
        chips = self.display["goal.trap_in"]["chips"]
        self.assertEqual(chips[0], {"text": tags.DISPLAY_WORDS["animals"], "count": True})

    def test_prayer_cost_and_slayer_task_conditions(self):
        t = server.q1("SELECT uid, json_path FROM tags WHERE rel='goal_condition.prayer_cost' ORDER BY id")
        c = goals.Reader(t["uid"]).condition(server.q1("SELECT * FROM tags WHERE uid=? AND json_path=?", t["uid"], t["json_path"]))
        raw = goals.Reader(t["uid"]).raw_at(t["json_path"])["Data"]
        self.assertEqual((c["range_word"], c["value"]), (tags.DISPLAY_WORDS["prayer_cost"], raw["MinBaseTotalCost"]))
        self.assertEqual(self.display["goal_condition.slayer_task"]["chips"], [{"text": tags.DISPLAY_WORDS["on_slayer_task"]}])

    def test_lead_words_are_the_explorer_s_vocab_and_new_ones_are_unsure(self):
        from m2db import verbsdoc
        vocab = {r["key"]: r for r in server.q("SELECT * FROM vocab WHERE kind='goal_lead'")}
        for rel, d in self.display.items():
            kind = rel.split(".", 1)[1]
            if kind in goals.GOAL_DISPLAY and (d.get("lead") or {}).get("word"):
                self.assertEqual((vocab[kind]["word"], vocab[kind]["origin"]), (d["lead"]["word"], "explorer"), rel)
        for kind in ("damage_dealt", "evade", "big_hits", "auto_eat_healing", "hitpoints_stolen", "spend", "skip_step",
                     "early_break", "instant_cut", "same_animal", "shortcuts", "rare_species"):
            key = f"lead_word:{goals.GOAL_DISPLAY[kind]['lead']['word']}"
            self.assertTrue(key in verbsdoc.UNSURE or key in verbsdoc.ACCEPTED, kind)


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
        self.assertIn("target|noun", d["needs"])

    def test_a_total_with_no_target_counts_its_noun(self):
        uid = server.q1("""SELECT t.uid FROM tags t JOIN tag_details d ON d.tag_id=t.id AND d.key='statistic'
                           WHERE d.value_text='MelvorBase:AstrologyTotalMajorNodesUnlocked'""")["uid"]
        g = goals.of_task(uid)[0]
        self.assertIsNone(g["target"])
        self.assertEqual((g["verb"], g["noun"]), ("unlock", "major nodes"))


def task(name):
    return server.q1("SELECT uid, json FROM objects WHERE type='MasteryGuildTask' AND name=?", name)


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class OwnerAnswersTest(unittest.TestCase):
    """The owner's answers of 4 December 2026: time alive in hours, kill goals' conditions, rank points."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_time_alive_is_in_hours_by_the_owner(self):
        fact = server.q1("SELECT * FROM facts WHERE key='statistic_unit'")
        self.assertEqual((fact["subject"], fact["value_text"], fact["origin"]),
                         ("MelvorBase:RanchingAnimalTimeSpentAliveStatistic", "hours", "owner"))
        g = goals.of_task(task("Chicken time alive: 100 (Novice)")["uid"])[0]
        self.assertEqual((g["verb"], g["unit"], g["value"], g["target"]["name"]), ("keep alive", "hours", 100, "Chicken"))

    def check_whose(self, row):
        """Each condition's word is read from its Component (Enemy or Player); the goal's own
        PlayerCombatStyle is the player's, drawn with "with"."""
        raw = json.loads(row["json"])["Goal"]["Data"]
        g = goals.of_task(row["uid"])[0]
        if raw.get("PlayerCombatStyle"):
            self.assertEqual(g["named"]["PlayerCombatStyle"]["id"], raw["PlayerCombatStyle"].split(":")[-1])
            d = json.loads(server.q1("SELECT display FROM relations WHERE rel='goal.kill'")["display"])
            self.assertIn({"named": "PlayerCombatStyle", "word": tags.DISPLAY_WORDS["with"]}, d["chips"])
        for c, rc in zip(g["conditions"], raw["Conditions"]):
            whose = rc["Data"]["Component"]["Component"]
            self.assertEqual(c["whose"], whose)
            if c["kind"] in goals.CONDITION_SUBJECT_KINDS:
                self.assertEqual(c["verb"], tags.DISPLAY_WORDS[goals.CONDITION_WHOSE[whose]])
        return g

    def test_kill_any_monster_with_melee_against_a_ranged_enemy(self):
        g = self.check_whose(task("Kill monsters with Melee × 100 (Novice)"))
        self.assertIsNone(g["target"])
        self.assertEqual(g["named"]["PlayerCombatStyle"]["name"], "Melee")
        by = {c["kind"]: c for c in g["conditions"]}
        self.assertEqual((by["combat_style"]["whose"], by["combat_style"]["verb"], by["combat_style"]["target"]["name"]),
                         ("Enemy", "enemy uses", "Ranged"))
        self.assertEqual((by["combat_level"]["range_word"], by["combat_level"]["value"], by["combat_level"]["value_max"]),
                         ("level", 1, 9))

    def test_kill_reads_count_enemy_style_monsters_levels_then_player_style(self):
        """The owner's order of 4 December 2026, defined in the backend's display."""
        d = json.loads(server.q1("SELECT display FROM relations WHERE rel='goal.kill'")["display"])
        self.assertEqual(d["value"]["place"], "before")
        self.assertEqual(d["chips"][0]["pictures"], {"condition": "combat_style", "whose": "Enemy"})
        slots = [c.get("conditions") or c.get("named") for c in d["chips"][1:]]
        self.assertLess(slots.index(["combat_level", "armour", "ward"]), slots.index("PlayerCombatStyle"))
        g = self.check_whose(task("Kill monsters with Melee × 100 (Novice)"))
        level = next(c for c in g["conditions"] if c["kind"] == "combat_level")
        self.assertEqual((level["range_word"], level["range_word_many"]),
                         (tags.DISPLAY_WORDS["level"], tags.DISPLAY_WORDS["levels"]))

    def test_kill_any_monster_in_a_stance_is_the_player_s(self):
        g = self.check_whose(task("Kill monsters × 50 (Novice)"))
        stance = next(c for c in g["conditions"] if c["kind"] == "stance")
        self.assertEqual((stance["whose"], stance["verb"]), ("Player", "with"))

    def test_animals_at_a_level_are_a_pill(self):
        """At that level or above (the owner, 5 December 2026): drawn as techniques at a level are."""
        self.assertEqual(goals.WORDS_ONLY, ())
        d = json.loads(server.q1("SELECT display FROM relations WHERE rel='goal_while.animals_at_level'")["display"])
        self.assertEqual((d["shape"], d["lead_picture"]), ("pill", "entity"))
        self.assertEqual([c["template"] for c in d["chips"]], ["animals × {value}", "at level {level}"])
        o = server.q1("SELECT uid FROM objects WHERE type='MasteryGuildTask' AND json LIKE '%HuntingMaxLevelAnimals%' "
                      "ORDER BY uid")
        g = goals.of_task(o["uid"])[0]
        self.assertEqual((g["level"], g["value"], g["entity"]), (5, 1, "MelvorBase:Hunting"))
        self.assertTrue(g["text"].endswith("at level 5 or higher"))

    def test_rank_points_match_the_game_s_guild_screen(self):
        """The owner's screenshots of the game's Mastery Guild screen (4 December 2026, build 27079290; Prayer
        5 December 2026):
        tasks per difficulty, and the points of two ranks of each skill, share of the total rounded up."""
        seen = {"MelvorBase:Firemaking": ((15, 15, 15, 9, 7, 2), {0.05: 11, 0.1: 22}),
                "MelvorBase:Woodcutting": ((23, 29, 26, 18, 10, 7), {0.1: 42, 0.2: 83}),
                "MelvorBase:Fishing": ((28, 31, 31, 14, 9, 3), {0.2: 73, 0.4: 145}),
                # The owner's screenshot of the Prayer Mastery Guild (5 December 2026): "10 / 21 Points until
                # Apprentice Prayer"; 35+70+96+95+64+48 = 408 points, 5% of it rounded up.
                "MelvorBase:Prayer": ((35, 35, 32, 19, 8, 4), {0.05: 21})}
        cats = {r["ref"]: (json.loads(r["json"])["BasePoints"], r["name"])
                for r in server.q("SELECT ref, name, json FROM objects WHERE type='MasteryGuildCategory'")}
        order = sorted(cats, key=lambda k: cats[k][0])   # difficulties from fewest base points up
        for skill, (counts, points) in seen.items():
            tasks = [json.loads(r["json"])["Category"] for r in server.q(
                """SELECT o.json FROM tags t JOIN objects o ON o.uid=t.uid WHERE t.rel='guild_skill' AND t.target_entity=?
                   AND o.in_game=1""", skill)]
            self.assertEqual(tuple(tasks.count(c) for c in order), counts, skill)
            got = {round(r["value"], 4): guild.rank_points(r["uid"])["value"]
                   for r in server.q("SELECT uid, value FROM tags WHERE rel='points_required' AND target_entity=?", skill)}
            for share, want in points.items():
                self.assertEqual(got[share], want, (skill, share))

    def test_rank_points_are_the_share_of_the_skill_s_total(self):
        import math
        skill = "MelvorBase:Woodcutting"
        base = {r["ref"]: json.loads(r["json"])["BasePoints"]
                for r in server.q("SELECT ref, json FROM objects WHERE type='MasteryGuildCategory'")}
        total = sum(base[json.loads(r["json"])["Category"]] for r in server.q(
            """SELECT o.json FROM tags t JOIN objects o ON o.uid=t.uid WHERE t.rel='guild_skill' AND t.target_entity=?
               AND o.in_game=1""", skill))
        ranks = server.q("SELECT t.uid, t.value FROM tags t WHERE t.rel='points_required' AND t.target_entity=?", skill)
        self.assertTrue(ranks)
        for r in ranks:
            p = guild.rank_points(r["uid"])
            self.assertEqual(p["total"], total)
            self.assertEqual(p["value"], math.ceil(round(r["value"] * total, 9)))
        self.assertEqual(server.q1("SELECT origin FROM relations WHERE rel='rank_points'")["origin"], "owner")


if __name__ == "__main__":
    unittest.main()
