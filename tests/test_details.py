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
        self.assertEqual(details.percent(0.00005), "0.005%")
        self.assertEqual(details.percent(0.00069), "0.069%")

    def test_a_formula_reads_as_its_stated_terms(self):
        node = {"Character": "Source", "Formula": {"Type": "MelvorBase:MaxHit", "Data": {"Percent": 0.04}}}
        self.assertEqual(details.formula_text(node), "Max hit 4% (source)")
        node = {"Character": "Target", "Formula": {"Type": "MelvorBase:Fixed", "Data": {"Damage": 5}}}
        self.assertEqual(details.formula_text(node), "Fixed 5 (target)")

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

    def facts(self, type_name, ident):
        return {f["label"]: f for f in self.page(type_name, ident)["facts"]}

    def test_difficulty_names_a_difficulty_for_areas_and_is_a_number_elsewhere(self):
        for type_name, ident in (("CombatArea", "GolbinForest"), ("Dungeon", "HobgolbinCamp")):
            fact = self.facts(type_name, ident)["Difficulty"]
            self.assertEqual((fact["text"], fact["thing"]["type"]), ("Easy", "CombatAreaDifficulty"))
        self.assertEqual(self.facts("AgilityObstacle", "Climb1SimpleObstacle1")["Difficulty"]["text"], "2")

    def test_an_effect_shows_its_stated_mechanics(self):
        burn = self.facts("DamageOverTimeEffect", "Burn")
        self.assertEqual({k: burn[k]["text"] for k in ("Proc interval", "Procs", "Damage per proc", "Most stacks")},
                         {"Proc interval": "0.3 s", "Procs": "10", "Damage per proc": "Max hit 4% (source)",
                          "Most stacks": "1"})
        self.assertEqual(self.facts("EndOfTurnHealingEffect", "Rejuvenate")["Healing per turn"]["text"],
                         "Current hitpoints 5% (source)")
        removal = self.facts("StunEffect", "Stun")["Effect on removal"]
        self.assertEqual((removal["text"], removal["thing"]["type"]), ("Staggered", "TurnCountingEffect"))
        self.assertEqual(self.facts("AttackChargingEffect", "MeleeChaining")["Stacks required"]["text"], "3")

    def test_shop_prayer_pet_and_slayer_facts(self):
        shop = self.facts("ShopPurchase", "BankSpaceWoodcutting1")
        self.assertEqual((shop["Buy limit"]["text"], shop["Can buy in bulk"]["text"]), ("1", "No"))
        prayer = self.facts("Prayer", "Guard")
        self.assertEqual((prayer["Slot type"]["text"], prayer["Consumed on"]["text"]),
                         ("Standard Prayers", "Attack turn (enemy)"))
        pet = self.facts("Pet", "Woody")
        self.assertEqual((pet["Trigger"]["text"], pet["Scale factor"]["text"]),
                         ("Chance per experience (Woodcutting)", "13,034,431"))
        kuren = self.facts("SlayerMaster", "Kuren")
        self.assertEqual(kuren["Base task length"]["text"], "15")
        self.assertEqual((kuren["Reroll cost"]["amount"], kuren["Reroll cost"]["thing"]["name"]), ("250", "Slayer Coins"))
        self.assertEqual(kuren["Block cost"]["text"], "2,000 Slayer Coins")

    def test_mastery_guild_bonfire_and_event_facts(self):
        self.assertEqual(self.facts("MasteryGuildRank", "ApprenticeWoodcutter")["Points required"]["text"], "5%")
        self.assertNotIn("Points required", self.facts("MasteryGuildRank", "WoodcuttingInitiate"))
        self.assertEqual(self.facts("MasteryGuildCategory", "Easy")["Base points"]["text"], "2")
        task = self.facts("MasteryGuildTask", "WoodcuttingTask2")["Category"]
        self.assertEqual(task["thing"]["type"], "MasteryGuildCategory")
        self.assertEqual(self.facts("FiremakingBonfire", "Oak")["Previous bonfire"]["text"], "Normal Bonfire")
        aurora = self.facts("RareBonusesEvent", "CombatAurora")
        self.assertEqual((aurora["Chance"]["text"], aurora["Charges"]["text"], aurora["Consumed on"]["text"]),
                         ("0.069%", "180", "Rare event timer fired (Combat)"))

    def test_a_monster_page_does_not_repeat_its_element_as_a_fact(self):
        self.assertNotIn("Element", self.facts("Enemy", "Golbin"))

    def test_other_requirements_are_grouped_under_what_they_are_for(self):
        chicken = self.page("HuntingAnimal", "WildChicken")
        groups = {g["label"]: [r["text"] for r in g["rows"]] for g in chicken["other_requirements"]}
        self.assertEqual(groups, {"To hunt without a trap": ["Hunting level 40", "Strength level 30"]})
        potato = {g["field"]: g["label"] for g in self.page("FarmingRecipe", "Potato")["other_requirements"]}
        self.assertEqual(potato, {"AutomationRequirements": "To automate",
                                  "FreeAutoWateringRequirements": "For free automatic watering"})
        # Every requirement under one of these fields is shown, in its group.
        for field in details.OTHER_REQUIREMENTS:
            stated = server.q1("SELECT count(*) AS n FROM requirements WHERE field=?", field)["n"]
            shown = 0
            for row in server.q("SELECT DISTINCT object_uid FROM requirements WHERE field=?", field):
                shown += sum(len(g["rows"]) for g in server.api_object(row["object_uid"])["other_requirements"]
                             if g["field"] == field)
            self.assertEqual(shown, stated, field)
            self.assertGreater(stated, 0, field)

    def test_every_quest_goal_has_a_finished_sentence(self):
        odd = []
        for row in server.q("SELECT uid FROM objects WHERE type='Quest'"):
            for step in server.api_object(row["uid"])["quest"]["steps"]:
                for task in step["tasks"]:
                    odd += [g["text"] for g in task["goals"] + task["conditions"] if not g["text"] or "{" in g["text"] or "None" in g["text"]]
        self.assertEqual(odd, [])


if __name__ == "__main__":
    unittest.main()
