"""The Mastery Guild and pets: a skill's ranks, tasks and pets, a task's chain, a bonus's reward."""
import os
import unittest

from m2db import guild, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")
WOODCUTTING = "MelvorBase:Woodcutting"


class TextTest(unittest.TestCase):
    def test_a_bare_placeholder_is_not_a_reward(self):
        self.assertEqual(guild.text_lines("Coming Soon"), ([], [], True))
        self.assertEqual(guild.text_lines("Another bonus coming soon"), ([], [], True))

    def test_words_after_the_placeholder_are_kept_as_coming_soon(self):
        stated, soon, _ = guild.text_lines("Unlocks the [color=#FFD16D]Priority Fishing[/color] mechanic.\n"
                                           "Coming Soon - Unlocks the Secret Cove Fishing Location")
        self.assertEqual(stated, ["Unlocks the Priority Fishing mechanic."])
        self.assertEqual(soon, ["Unlocks the Secret Cove Fishing Location"])
        self.assertEqual(guild.text_lines("(COMING SOON) You gain access to more.")[1], ["You gain access to more."])

    def test_formatting_and_pictures_are_taken_out_of_the_game_text(self):
        stated, _, _ = guild.text_lines("Unlocks [b]Finn's Shop[/b] in the [img height=1.25em]res://a.png[/img] [b]Shop[/b]")
        self.assertEqual(stated, ["Unlocks Finn's Shop in the Shop"])

    def test_a_bonus_with_nothing_but_the_placeholder_says_there_is_no_reward_yet(self):
        r = guild.reward({"json": {"CustomDescription": "Coming Soon"}}, [])
        self.assertEqual(r["note"], guild.NO_REWARD)
        self.assertEqual((r["gives"], r["game_text"], r["coming_soon"]), ([], [], []))


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class SkillGuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.g = guild.skill_guild(WOODCUTTING)

    def uid(self, type_name, ident):
        return server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)["uid"]

    def test_ranks_are_in_order_with_the_stated_percentages(self):
        ranks = self.g["ranks"]
        self.assertEqual(len(ranks), 7)
        self.assertEqual(ranks[0]["rank"]["name"], "Woodcutting Initiate")
        self.assertEqual([r["percent"] for r in ranks], [0, 0.05, 0.1, 0.2, 0.4, 0.65, 1])
        self.assertEqual(ranks[5]["percent_text"], "65%")
        self.assertIsNone(ranks[0]["bonus"])

    def test_a_rank_gives_its_bonus_sentences_and_unlocks_what_names_it(self):
        veteran = self.g["ranks"][4]
        self.assertEqual(veteran["bonus"]["name"], "Woodcutting Rank 5")
        self.assertIn("+10% Woodcutting XP", [m["text"] for m in veteran["gives"]])
        self.assertEqual(veteran["game_text"], ["Unlocks an extra Toolbelt Slot for this Skill"])
        self.assertEqual([(u["thing"]["name"], u["thing"]["type"]) for u in veteran["unlocks"]],
                         [("Woodcutting Utility 2", "ToolbeltSlot")])

    def test_a_placeholder_rank_says_the_data_gives_no_reward_yet(self):
        prime = self.g["ranks"][5]
        self.assertEqual(prime["rank"]["name"], "Prime Woodcutter")
        self.assertEqual(prime["gives"], [])
        self.assertEqual(prime["note"], guild.NO_REWARD)

    def test_every_bonus_hangs_on_one_rank(self):
        n = 0
        for eid in [r["entity"] for r in server.q("SELECT DISTINCT entity FROM objects WHERE type='MasteryGuildRank'")]:
            n += sum(1 for r in guild.skill_guild(eid)["ranks"] if r["bonus"])
        self.assertEqual(n, server.q1("SELECT count(*) AS n FROM objects WHERE type='MasteryGuildBonus'")["n"])

    def test_tasks_are_counted_by_difficulty_and_all_listed(self):
        rows, diffs = self.g["tasks"], self.g["difficulties"]
        self.assertEqual(sum(d["count"] + d["not_in_game"] for d in diffs), len(rows))
        self.assertEqual(self.g["task_in_game"], sum(d["count"] for d in diffs))
        self.assertEqual([d["base_points"] for d in diffs], [1, 2, 3, 5, 8, 12])
        points = [r["base_points"] for r in rows]
        self.assertEqual(points, sorted(points))

    def test_a_task_is_tied_by_its_skill_list_or_its_goal_never_by_its_id(self):
        tasks = guild._loaded("tasks", guild._tasks)
        listed = server.q1("""SELECT count(*) AS n FROM objects o WHERE o.type='MasteryGuildTask'
                              AND EXISTS (SELECT 1 FROM entity_members m WHERE m.object_uid=o.uid)""")["n"]
        self.assertEqual(sum(1 for t in tasks.values() if t["tie"] == guild.TIE_LISTED), listed)
        untied = [t for t in tasks.values() if not t["skill"]]
        self.assertTrue(untied)
        self.assertTrue(all(not t["registered"] for t in untied))
        # A task the build placed by the start of its id, whose goal names no skill, is not tied here.
        bow = tasks[self.uid("MasteryGuildTask", "FletchingTask3")]
        self.assertIsNone(bow["skill"])
        self.assertIn("not tied to a skill", guild.task_detail(bow["uid"])["tie_text"])

    def test_a_task_shows_its_whole_chain_in_order(self):
        detail = guild.task_detail(self.uid("MasteryGuildTask", "WoodcuttingTask29"))
        self.assertEqual(detail["difficulty"]["name"], "Easy")
        self.assertEqual(detail["base_points"], 2)
        chain = detail["chain"]
        self.assertEqual([c["name"] for c in chain][:2], ["Cut Redwood Tree × 100 (Novice)", "Cut Redwood Tree × 1,000 (Easy)"])
        self.assertEqual(len(chain), 5)
        self.assertEqual([c["current"] for c in chain], [False, True, False, False, False])
        self.assertEqual([c["base_points"] for c in chain], sorted(c["base_points"] for c in chain))

    def test_every_linked_task_is_in_one_chain(self):
        tasks = guild._loaded("tasks", guild._tasks)
        linked = sum(1 for t in tasks.values() if t["prev"])
        self.assertEqual(linked, server.q1("SELECT count(*) AS n FROM edges WHERE rel='LinkedTask'")["n"])
        heads = [u for u, t in tasks.items() if not t["prev"]]
        self.assertEqual(sum(len(guild.chain_of(u)) for u in heads), len(tasks))

    def test_a_skill_shows_its_pets_with_trigger_bonus_and_task(self):
        pets = {p["pet"]["name"]: p for p in self.g["pets"]}
        woody = pets["Woody"]
        self.assertEqual(woody["trigger"]["text"], "Chance per experience")
        self.assertEqual(woody["trigger"]["skill"], WOODCUTTING)
        self.assertEqual(woody["trigger"]["scale_factor"], 13034431)
        self.assertTrue(woody["gives"])
        self.assertEqual([t["name"] for t in woody["tasks"]], ["Unlock pet Woody (Expert)"])
        master = pets["Woodcutting Master Pet"]
        self.assertEqual((master["tie"], master["pet"]["registered"]), (guild.TIE_GOAL, 0))
        self.assertIsNone(woody["trigger"]["chance"])  # the data gives a scale factor, not a chance

    def test_every_pet_and_pet_task_is_on_one_skill_page(self):
        pets = tasks = 0
        for eid in [r["id"] for r in server.q("SELECT id FROM entities")]:
            g = guild.skill_guild(eid)
            if g:
                pets += len(g["pets"])
                tasks += sum(len(p["tasks"]) for p in g["pets"])
        self.assertEqual(pets, server.q1("SELECT count(*) AS n FROM objects WHERE type='Pet'")["n"])
        self.assertEqual(tasks, server.q1("""SELECT count(*) AS n FROM edges e JOIN objects t ON t.uid=e.dst_uid
                                             WHERE t.type='Pet' AND e.rel='Pet'""")["n"])

    def test_pages_get_the_guild_part(self):
        pet = server.api_object(self.uid("Pet", "WoodcuttingMasterPet"))
        self.assertEqual(pet["guild"]["trigger"]["skill"], WOODCUTTING)
        bonus = server.api_object(self.uid("MasteryGuildBonus", "WoodcuttingRank7"))
        self.assertEqual(bonus["guild"]["note"], guild.NO_REWARD)
        self.assertEqual(server.api_skill(WOODCUTTING)["guild"]["ranks"][0]["rank"]["name"], "Woodcutting Initiate")
        self.assertNotIn("guild", server.api_object(self.uid("MasteryGuildRank", "PrimeWoodcutter")))


if __name__ == "__main__":
    unittest.main()
