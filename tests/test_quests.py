"""The quest table and what each quest gates (m2db/quests.py), pinned to real quests."""
import os
import unittest

from m2db import quests, server, tables

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


def words(line):
    return "".join(p["t"] for p in line)


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class QuestTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.table = quests.table()
        cls.rows = {r["thing"]["name"]: r["cells"] for r in cls.table["rows"]}

    def test_one_row_per_quest_in_the_game_in_the_games_order(self):
        names = [r["thing"]["name"] for r in self.table["rows"]]
        self.assertEqual(len(names), 17)
        self.assertEqual(names[:3], ["Pointy Preparation", "Fishin' for Trouble", "Boarish Bonfire"])
        self.assertEqual(names[-1], "The Sunken Tower")
        self.assertEqual([r["thing"]["id"] for r in self.table["rows"]], ["MQ%d" % n for n in range(1, 18)])

    def test_the_table_is_the_quests_systems_and_on_the_list_page(self):
        built = tables.build(server.q, server.api_object, server.summary, server.entity_name)
        own = tables.of_skill(built, quests.ENTITY)
        self.assertEqual([t["key"] for t in own], ["quests"])
        self.assertEqual(own[0]["rows"], self.table["rows"])

    def test_a_quest_needs_the_quest_before_it(self):
        self.assertEqual([words(l) for l in self.rows["Fishin' for Trouble"]["criteria"]["lines"]],
                         ["Complete the quest Pointy Preparation"])
        self.assertEqual([words(l) for l in self.rows["Pointy Preparation"]["criteria"]["lines"]], ["No requirement"])
        self.assertEqual(self.rows["Fishin' for Trouble"]["category"]["text"], "Act 1")
        self.assertEqual(self.rows["Sand in the Wind"]["category"]["text"], "Act 2")

    def test_rewards_are_items_then_currencies_then_the_datas_own_words(self):
        self.assertEqual([words(l) for l in self.rows["Fishin' for Trouble"]["rewards"]["lines"]],
                         ["100 × Copper Bar", "5,000 Gold Pieces"])
        path = [words(l) for l in self.rows["The Path to Melvor"]["rewards"]["lines"]]
        self.assertEqual(path[-1], "Unlocks the Silted Oasis Combat Area.")
        self.assertEqual(len([words(l) for l in self.rows["The Ivory Athenaeum"]["rewards"]["lines"]]), 3)

    def test_what_a_quest_gates_is_listed_when_short_and_counted_when_long(self):
        self.assertEqual([words(l) for l in self.rows["Pointy Preparation"]["after"]["lines"]], ["Fishin' for Trouble"])
        self.assertEqual([words(l) for l in self.rows["Boarish Bonfire"]["during"]["lines"]],
                         ["Stone Debris, step 1", "Wood Debris, step 1", "Act 1 - Boarish Bonfire, step 3"])
        count = self.rows["The Path to Melvor"]["during"]["lines"][0][0]
        self.assertEqual(count["t"], "17 things")
        self.assertEqual(count["hash"], "gates-step-1")
        self.assertNotIn("during", self.rows["Fishin' for Trouble"])

    def test_characters_leave_out_the_narration_and_the_player(self):
        self.assertEqual([words(l) for l in self.rows["Fishin' for Trouble"]["characters"]["lines"]], ["Companion, Nan, Jass"])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class QuestGatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def uid(self, quest_id):
        return server.q1("SELECT uid FROM objects WHERE type='Quest' AND id=?", quest_id)["uid"]

    def test_every_in_game_thing_with_a_quest_condition_is_gated_by_its_quest(self):
        gated = set()
        for uid in quests.order(server.q):
            g = quests.gates(uid)
            gated |= {t["uid"] for s in g["during"] for t in s["things"]} | {t["uid"] for t in g["after"]}
        self.assertEqual(len(gated), 135)

    def test_the_quests_chain(self):
        after = [t for uid in quests.order(server.q) for t in quests.gates(uid)["after"] if t["type"] == "Quest"]
        self.assertEqual(len(after), 16)

    def test_misty_reconnaissance_shows_things_during_its_first_step(self):
        g = quests.gates(self.uid("MQ4"))
        self.assertEqual([s["n"] for s in g["during"]], [1])
        self.assertEqual(g["during"][0]["description"], "I should be able to follow Gloob's schematics easy enough.")
        self.assertIn("Climbing Boots", [t["name"] for t in g["during"][0]["things"]])
        self.assertEqual([t["name"] for t in g["after"]], ["Rocky Rumble"])

    def test_a_quest_page_lists_each_step_then_after_with_unlock_criteria(self):
        lists = quests.page_lists(self.uid("MQ4"))
        self.assertEqual([l["key"] for l in lists], ["step-1", "after"])
        boots = next(r for r in lists[0]["rows"] if r["name"] == "Climbing Boots")
        self.assertEqual(boots["requires"][0]["text"], "Crafting level 12")
        self.assertTrue(boots["requires"][1]["text"].startswith("Shown during Misty Reconnaissance, step 1"))
        page = server.api_object(self.uid("MQ4"))
        self.assertEqual(page["quest_gates"], lists)
        self.assertNotIn("unlocks", page)


if __name__ == "__main__":
    unittest.main()
