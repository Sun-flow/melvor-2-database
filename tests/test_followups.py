"""Follow-up fixes: things that only point outward, timed rewards' stated chance and time, the
game's formatting marks kept out of page text, Mastery Guild tasks' skill, costs grouped by
what they are for, Darkness 0, and the neighbourhood graph without stat and type links."""
import json
import os
import re
import sqlite3
import unittest

from m2db import guild, labels, server, skilling
from m2db.build import OUTWARD_ONLY_BASIS, TIMED_BASIS, Loader

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
MARKS = re.compile(r"\[(?:/?b|/?i|/?u|/?s|/?color|/?url|/?center|/?img)[\]= ]", re.I)


class RulesTest(unittest.TestCase):
    def test_formatting_marks_go_and_an_image_tag_goes_whole(self):
        raw = ("[color=#E9DFC1]Unlocks [color=#FFD16D]Cedric's Counter[/color] in the "
               "[img height=1.25em]res://Assets/Icons/Shop_64.png[/img] [b]Shop[/b][/color]")
        self.assertEqual(labels.plain_text(raw), "Unlocks Cedric's Counter in the Shop")
        self.assertEqual(labels.plain_text("[Companion Name] waits."), "[Companion Name] waits.")
        self.assertIsNone(labels.plain_text(None))

    def test_cost_fields_get_their_plain_names_and_the_main_cost_none(self):
        self.assertEqual(labels.cost_group("AutomationCosts[].Item"), "To automate")
        self.assertEqual(labels.cost_group("RerollCost"), "To reroll")
        self.assertIsNone(labels.cost_group("Ingredients[].Item"))
        self.assertIsNone(labels.cost_group("Costs.Currencies"))

    def test_outward_only_needs_an_unlisted_unreferenced_type_and_references_into_the_game(self):
        def obj(uid, type_, registered=0, in_game=0):
            return {"uid": uid, "type": type_, "registered": registered, "in_game": in_game}
        objects = [obj(1, "Thing", 1, 1), obj(2, "Upgrade"), obj(3, "Upgrade"), obj(4, "Upgrade"),
                   obj(5, "Lonely"), obj(6, "Referred"), obj(7, "Referred"), obj(8, "Listed", 1, 1),
                   obj(9, "Listed")]
        out = {2: [1], 3: [1, 5], 6: [1], 7: [6], 9: [1]}
        has_in = {d for ds in out.values() for d in ds}
        # 2: qualifies. 3: refers to something not in the game. 4: refers to nothing.
        # 6, 7: something refers to an object of their type. 9: its type has a listed object.
        self.assertEqual(Loader.outward_only_rule(objects, out, has_in), [2])

    def test_a_timed_reward_gives_its_chance_and_time_to_each_item(self):
        holder = {"TimeInMS": 68910, "Chance": 0.2, "Items": [{"Item": "MelvorBase:Box", "Quantity": 1}]}
        entry = holder["Items"][0]
        self.assertEqual(Loader.timed_reward(entry, ["TimedCompletionRewards", "Items", "Item"],
                                             [holder, holder["Items"], entry]), (0.2, 68910))
        self.assertIsNone(Loader.timed_reward({"Item": "x", "Chance": 0.5}, ["Items", "Item"], [{}, [], {}]))


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class BuiltDatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        server.DB_PATH = DB.replace(os.sep, "/")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def all(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def uid(self, type_, id_):
        return self.all("SELECT uid FROM objects WHERE type=? AND id=?", type_, id_)[0][0]

    def page(self, type_, id_):
        return server.api_object(self.uid(type_, id_))

    # 1. things that only point outward

    def test_outward_only_things_by_type(self):
        got = dict(self.all("SELECT type, count(*) FROM objects WHERE outward_only=1 GROUP BY 1"))
        self.assertEqual(got, {"ItemUpgrade": 124, "EquipmentSetBonus": 42, "ElementalBonus": 8,
                               "CombatTriangleBonus": 6, "BankNavigationOption": 1, "CombatNavigationOption": 1,
                               "QuestsNavigationOption": 1, "ShopNavigationOption": 1,
                               "SimpleNavigationOption": 1})

    def test_outward_only_things_keep_in_game_0_and_have_their_own_basis(self):
        rows = self.all("SELECT in_game, registered, in_game_basis, outward_only_basis FROM objects WHERE outward_only=1")
        self.assertEqual({r[:3] for r in rows}, {(0, 0, None)})
        self.assertEqual({r[3] for r in rows}, {OUTWARD_ONLY_BASIS})
        self.assertEqual(self.all("SELECT count(*) FROM objects WHERE outward_only=0 AND outward_only_basis IS NOT NULL")[0][0], 0)

    def test_the_rule_holds_for_every_outward_only_thing(self):
        bad = self.all("""SELECT o.uid FROM objects o WHERE o.outward_only=1 AND (
            EXISTS (SELECT 1 FROM objects x WHERE x.type=o.type AND x.registered=1)
            OR EXISTS (SELECT 1 FROM edges e JOIN objects x ON x.uid=e.dst_uid WHERE x.type=o.type)
            OR NOT EXISTS (SELECT 1 FROM edges e WHERE e.src_uid=o.uid)
            OR EXISTS (SELECT 1 FROM edges e JOIN objects d ON d.uid=e.dst_uid WHERE e.src_uid=o.uid AND d.in_game<>1))""")
        self.assertEqual(bad, [])

    def test_page_data_carries_the_state(self):
        o = server.api_object(self.all("SELECT uid FROM objects WHERE outward_only=1 LIMIT 1")[0][0])["object"]
        self.assertEqual((o["outward_only"], o["registered"]), (1, 0))

    # 2. timed rewards

    def test_timed_rewards_state_their_chance_and_time(self):
        rows = self.all("""SELECT s.chance, s.chance_estimate, s.time_limit_ms, s.chance_basis, s.json_path, o.json
                           FROM item_sources s JOIN objects o ON o.uid=s.source_uid
                           WHERE s.detail LIKE 'TimedCompletionRewards%'""")
        self.assertEqual(len(rows), 9)
        for chance, est, ms, basis, path, raw in rows:
            i = int(re.search(r"TimedCompletionRewards\[(\d+)\]", path).group(1))
            stated = json.loads(raw)["TimedCompletionRewards"][i]
            self.assertEqual((chance, est, ms, basis), (stated["Chance"], stated["Chance"], stated["TimeInMS"], TIMED_BASIS))
        self.assertEqual(self.all("SELECT count(*) FROM item_sources WHERE time_limit_ms IS NOT NULL")[0][0], 9)

    def test_the_output_table_agrees_with_the_timed_rewards_section(self):
        d = self.page("AgilityCourse", "NightClimb")
        out = [(p["chance"], p["time_limit_text"]) for p in d["produces"] if p["time_limit_ms"]]
        timed = [(t["chance"], t["time_text"]) for t in d["skilling"]["timed_rewards"]]
        self.assertEqual(out, timed)
        self.assertIn((0.2, "68.91 s"), out)

    def test_the_reward_box_acquisition_says_the_time(self):
        g = server.api_item_guide(self.uid("Item", "NightClimbRewardBox"))
        opts = [o for grp in g["groups"] for o in grp["options"]]
        self.assertEqual(sorted(o["chance_estimate"] for o in opts), [0.2, 0.5, 1.0])
        self.assertTrue(all("when finished within" in o["list_name"] for o in opts))
        self.assertIn("when finished within 58.01 s", g["headline"][0]["text"])

    # 3 and 4. formatting marks and placeholders

    def test_no_bonus_sentence_or_description_holds_formatting_marks(self):
        for desc, parts in self.all("SELECT description, description_parts FROM modifiers"):
            self.assertIsNone(MARKS.search(desc or ""), desc)
            self.assertIsNone(MARKS.search(parts or ""), parts)
        for (desc,) in self.all("SELECT description FROM objects WHERE description IS NOT NULL"):
            self.assertIsNone(MARKS.search(desc), desc)

    def test_page_text_of_things_whose_data_holds_marks_has_none(self):
        uids = [u for (u,) in self.all("""SELECT uid FROM objects WHERE json LIKE '%[b]%' OR json LIKE '%[color%'
                                          OR json LIKE '%[img%' OR json LIKE '%[i]%'""")]
        self.assertGreater(len(uids), 50)
        for uid in uids:
            d = server.api_object(uid)
            texts = [d["object"]["description"] or ""] + [m["text"] or "" for m in d["modifiers"]]
            texts += [f.get("text") or "" for f in d["facts"]]
            texts += [p["t"] for m in d["modifiers"] for p in (m["parts"] or [])]
            g = d.get("guild") or {}
            texts += g.get("game_text", []) + g.get("coming_soon", [])
            for t in texts:
                self.assertIsNone(MARKS.search(t), (uid, t))
        for b in server.api_bonuses({})["bonuses"]:
            for r in b["rows"]:
                self.assertIsNone(MARKS.search(r["text"] or ""), r["text"])

    def test_a_coming_soon_placeholder_is_not_a_description(self):
        self.assertTrue(self.page("MasteryGuildBonus", "WoodcuttingRank6")["object"]["description_placeholder"])
        self.assertFalse(self.page("MasteryGuildBonus", "FishingRank4")["object"]["description_placeholder"])

    def test_the_astrology_rank_bonus_names_meteor_shower_plainly(self):
        d = self.page("MasteryGuildBonus", "AstrologyRank3")
        self.assertIn("+25% increased chance to observe Meteor Shower events in Astrology",
                      [m["text"] for m in d["modifiers"]])
        parts = next(m["parts"] for m in d["modifiers"] if "Meteor Shower" in m["text"])
        self.assertEqual([p["t"] for p in parts if "uid" in p], ["Meteor Shower"])

    # 5. Mastery Guild tasks

    def test_a_task_belongs_to_the_skill_the_guild_section_names(self):
        self.assertEqual(self.all("SELECT count(*) FROM objects WHERE entity_basis LIKE '%id starts with%'")[0][0], 0)
        tasks = guild._loaded("tasks", guild._tasks)
        for uid, t in tasks.items():
            entity = self.all("SELECT entity FROM objects WHERE uid=?", uid)[0][0]
            self.assertEqual(entity, t["skill"], uid)
        self.assertEqual(sum(1 for t in tasks.values() if not t["skill"]), 36)

    # 6. costs

    def test_a_crops_automation_cost_is_its_own_group_after_its_seeds(self):
        groups = self.page("FarmingRecipe", "Potato")["cost_groups"]
        self.assertEqual([g["label"] for g in groups], [None, "To automate"])
        self.assertEqual([i["name"] for i in groups[1]["items"]], ["Wine"])
        self.assertTrue(groups[0]["items"])

    def test_a_ranch_animal_and_a_slayer_master_label_each_kind_of_cost(self):
        labels_of = lambda d: [g["label"] for g in d["cost_groups"]]
        self.assertEqual(labels_of(self.page("RanchingAnimal", "Chicken")), [None, "Eats", "Treats"])
        self.assertEqual(sorted(labels_of(self.page("SlayerMaster", "Kuren"))), ["To block", "To reroll"])

    def test_only_used_up_rows_are_costs(self):
        d = self.page("EquipmentSetBonus", self.all("SELECT id FROM objects WHERE type='EquipmentSetBonus' LIMIT 1")[0][0])
        self.assertTrue(d["consumes"])
        self.assertEqual(d["cost_groups"], [])

    # 7. Darkness

    def test_darkness_0_is_left_out_and_a_stated_darkness_kept(self):
        self.assertEqual(self.all("""SELECT count(*) FROM objects WHERE type IN ('CombatArea','Dungeon')
                                     AND json_extract(json,'$.Darkness') IS NULL""")[0][0], 0)
        zero = self.all("""SELECT uid FROM objects WHERE type='CombatArea' AND json_extract(json,'$.Darkness')=0 LIMIT 1""")[0][0]
        self.assertNotIn("Darkness", [f["key"] for f in server.api_object(zero)["facts"]])
        self.assertIn("Darkness", [f["key"] for f in self.page("CombatArea", "Murkwoods")["facts"]])

    # 8. neighbourhood graph

    def test_the_neighbourhood_leaves_out_stat_and_type_links(self):
        uid = self.all("""SELECT e.src_uid FROM edges e JOIN objects o ON o.uid=e.src_uid
                          WHERE e.rel='Stat' AND o.type='Item' GROUP BY 1 ORDER BY count(*) DESC LIMIT 1""")[0][0]
        g = server.api_graph({"uid": uid, "depth": 2})
        rels = {r for e in g["edges"] for r in e["rels"]}
        self.assertFalse(rels & {"Stat", "Type"})
        self.assertNotIn("CombatStat", {n["type"] for n in g["nodes"]})


if __name__ == "__main__":
    unittest.main()
