"""Recipe facts and quest steps are fields of the data, shown under reader labels."""
import os
import unittest

from m2db import details, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class WordingTest(unittest.TestCase):
    def test_times_read_as_seconds_minutes_or_hours(self):
        self.assertEqual(details.duration(2500), "2.5 s")
        self.assertEqual(details.duration(90_000), "1 m 30 s")
        self.assertEqual(details.duration(5_400_000), "1 h 30 m")
        self.assertEqual(details.duration(7_200_000), "2 h")

    def test_small_chances_keep_their_decimals(self):
        self.assertEqual(details.percent(0.5), "50%")
        self.assertEqual(details.percent(0.0125), "1.25%")
        self.assertEqual(details.percent(1), "100%")

    def test_dialogue_loses_formatting_marks_but_keeps_name_placeholders(self):
        self.assertEqual(details.plain_text("Hello [i]{0}[/i], meet [Companion Name]."), "Hello {0}, meet [Companion Name].")
        self.assertEqual(details.plain_text("a [color=#FFD16D]Combat Level 1[/color] Enemy"), "a Combat Level 1 Enemy")

    def test_facts_skip_what_does_not_apply(self):
        raw = {"BaseExperience": 7, "BaseInterval": 2500, "RegrowInterval": 0, "CanWater": False, "Steps": None,
               "Products": [1, 2], "Unlisted": 5}
        got = [(f["label"], f["text"]) for f in details.facts(lambda *a: [], raw)]
        self.assertEqual(got, [("XP", "7"), ("Time", "2.5 s"), ("Can be watered", "No")])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class DetailPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def page(self, type_name, ident):
        return server.api_object(server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)["uid"])

    def test_a_recipe_shows_its_xp_time_and_category(self):
        facts = {f["label"]: f for f in self.page("ArtisanRecipe", "SteelBar")["facts"]}
        self.assertEqual(facts["XP"]["text"], "7")
        self.assertEqual(facts["Time"]["text"], "2.5 s")
        self.assertEqual(facts["Category"]["text"], "Smelting")
        self.assertIsNotNone(facts["Category"]["thing"]["uid"])

    def test_every_level_requirement_shown_equals_the_level_in_the_raw_data(self):
        # The requirement tags on a page read `entity` and `level` from these rows, so each row
        # must match the requirement it was read from in the thing's own data.
        checked = 0
        for row in server.q("SELECT uid FROM objects WHERE type='Item' AND json LIKE '%\"Requirements\"%'"):
            page = server.api_object(row["uid"])
            caps = page["object"]["json"].get("Capabilities") or {}
            # An item can state a requirement under more than one capability (worn, and in the toolbelt).
            raw = [r for cap in caps.values() if isinstance(cap, dict) for r in cap.get("Requirements") or []]
            wanted = sorted((r["Data"]["Component"]["Entity"], r["Data"]["Level"]) for r in raw
                            if r.get("Type", "").endswith(":Level"))
            shown = sorted((r["entity"], r["level"]) for r in page["requirements"]
                           if r["type"] == "Level" and r["field"] == "Requirements")
            self.assertEqual(shown, wanted, page["object"]["name"])
            checked += len(wanted)
        self.assertGreater(checked, 1000)

    def test_a_requirement_carries_the_skill_and_the_place_it_was_read_from(self):
        reqs = [r for r in self.page("Item", "DragonPlatebody")["requirements"] if r["type"] == "Level"]
        self.assertEqual([(r["entity_name"], r["level"]) for r in reqs], [("Defence", 80)])
        self.assertIn("Capabilities['MelvorBase:Equipment'].Requirements[0]", reqs[0]["json_path"])

    def test_a_quest_lists_its_steps_goals_and_dialogue(self):
        quest = self.page("Quest", "MQ1")["quest"]
        self.assertEqual([s["n"] for s in quest["steps"]], list(range(1, len(quest["steps"]) + 1)))
        first, second = quest["steps"][0], quest["steps"][1]
        self.assertEqual([(c["thing"]["name"], c["quantity"]) for t in first["tasks"] for c in t["hand_over"]],
                         [("Stone Arrows", 24)])
        goal = second["tasks"][0]["goals"][0]
        self.assertEqual(goal["text"], "Kill Archery Target with Ranged × 3")
        self.assertEqual([x["name"] for x in goal["things"]], ["Archery Target"])
        self.assertTrue(first["dialogue"])
        self.assertTrue(quest["advice"][0]["required"])

    def test_every_quest_goal_has_a_finished_sentence(self):
        odd = []
        for row in server.q("SELECT uid FROM objects WHERE type='Quest'"):
            for step in server.api_object(row["uid"])["quest"]["steps"]:
                for task in step["tasks"]:
                    odd += [g["text"] for g in task["goals"] + task["conditions"] if not g["text"] or "{" in g["text"] or "None" in g["text"]]
        self.assertEqual(odd, [])


if __name__ == "__main__":
    unittest.main()
