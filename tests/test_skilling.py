"""Ranch animals list their variants and enclosures their upgrade chain, hunting animals their
rare species, agility courses their paths and obstacles, and constellations their nodes. Each
part names what it belongs to. Shares and total times are worked out; the rest is as stated."""
import json
import os
import unittest

from m2db import server, skilling

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class WeightShareTest(unittest.TestCase):
    def test_several_weights_get_their_share(self):
        total, shares = skilling.weight_shares([3, 1])
        self.assertEqual(total, 4)
        self.assertEqual(shares, [0.75, 0.25])

    def test_one_entry_or_a_missing_weight_gives_no_share(self):
        self.assertEqual(skilling.weight_shares([900]), (None, [None]))
        self.assertEqual(skilling.weight_shares([1, None]), (None, [None, None]))
        self.assertEqual(skilling.weight_shares([0, 0]), (None, [None, None]))


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class SkillingPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def page(self, type_, id_):
        row = server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_, id_)
        self.assertIsNotNone(row, id_)
        return server.api_object(row["uid"])

    # ranching

    def test_a_ranch_animal_lists_its_variants_with_weights_and_shares(self):
        s = self.page("RanchingAnimal", "Chicken")["skilling"]
        got = [(r["variant"]["name"], r["weight"]) for r in s["variants"]["rows"]]
        self.assertEqual(got[0], ("Adult", 5940))
        self.assertEqual([w for _, w in got], [5940, 66, 66, 66, 33, 6, 6, 1])
        self.assertEqual(s["variants"]["total"], 6184)
        self.assertEqual(s["variants"]["base"]["name"], "Child")
        shiny = s["variants"]["rows"][-1]
        self.assertEqual(shiny["variant"]["name"], "Shiny Chicken")
        self.assertAlmostEqual(shiny["share"], 1 / 6184)
        self.assertEqual(shiny["share_text"], "0.016%")
        self.assertIn({"part": "contents", "id": "variants", "label": "Variants", "count": "8"}, s["toc"])

    def test_every_listed_variant_resolves_and_shares_sum_to_one(self):
        for r in server.q("SELECT uid, json FROM objects WHERE type='RanchingAnimal'"):
            raw = json.loads(r["json"])
            v = server.api_object(r["uid"])["skilling"]["variants"]
            self.assertEqual(len(v["rows"]), len(raw["Variants"]), r["uid"])
            self.assertTrue(all(x["variant"]["uid"] for x in v["rows"]), r["uid"])
            if len(v["rows"]) > 1:
                self.assertAlmostEqual(sum(x["share"] for x in v["rows"]), 1.0)

    def test_a_variant_names_its_animal_with_the_same_figures(self):
        s = self.page("RanchingAnimalVariant", "ChickenShiny")["skilling"]
        self.assertEqual([(a["animal"]["name"], a["weight"], a["total"], a["share_text"]) for a in s["variant_of"]],
                         [("Chicken", 1, 6184, "0.016%")])

    def test_a_shared_variant_names_every_animal_and_a_base_variant_its_animal(self):
        s = self.page("RanchingAnimalVariant", "DragonGolden")["skilling"]
        self.assertEqual([a["animal"]["name"] for a in s["variant_of"]],
                         ["Green Dragon", "Blue Dragon", "Red Dragon", "Black Dragon"])
        s = self.page("RanchingAnimalVariant", "ChickenChild")["skilling"]
        self.assertEqual(s["variant_of"], [])
        self.assertEqual([a["name"] for a in s["base_of"]], ["Chicken"])

    def test_a_variant_no_animal_names_says_so(self):
        s = self.page("RanchingAnimalVariant", "ChickenBig")["skilling"]
        self.assertEqual((s["variant_of"], s["base_of"]), ([], []))
        self.assertEqual(s["toc"][0]["id"], "animal")

    def test_an_animal_shows_its_feeding_as_stated(self):
        f = self.page("RanchingAnimal", "Chicken")["skilling"]["feeding"]
        self.assertEqual([(e["item"]["name"], e["quantity"]) for e in f["eats"]], [("Grain", 10)])
        self.assertEqual([(t["item"]["name"], t["satisfaction_text"]) for t in f["treats"]],
                         [("Corn", "10%"), ("Mealworm", "12%")])
        self.assertEqual([(p["animals"], p["satisfaction"]) for p in f["pack"]], [(8, 0.04), (15, 0.06), (22, 0.1)])

    def test_an_enclosure_shows_its_whole_upgrade_chain(self):
        chain = self.page("RanchingEnclosure", "PigEnclosureIII")["skilling"]["chain"]
        self.assertEqual([c["enclosure"]["name"] for c in chain],
                         ["Pig Pen I", "Pig Pen II", "Pig Pen III", "Pig Pen IV", "Pig Pen V", "Pig Pen VI"])
        self.assertEqual([c["current"] for c in chain].index(True), 2)
        self.assertEqual(chain[2]["animal_limit"], 10)
        self.assertEqual(chain[2]["level"], 50)

    def test_every_upgrade_edge_is_in_a_chain(self):
        edges = server.q1("SELECT count(*) AS n FROM edges WHERE rel='UpgradesTo'")["n"]
        steps = 0
        seen = set()
        for r in server.q("SELECT uid FROM objects WHERE type='RanchingEnclosure'"):
            chain = server.api_object(r["uid"])["skilling"]["chain"]
            key = tuple(c["enclosure"]["uid"] for c in chain)
            if key not in seen:
                seen.add(key)
                steps += len(chain) - 1
        self.assertEqual(steps, edges)

    def test_animals_and_enclosures_list_each_other(self):
        lists = {c["key"]: [r["name"] for r in c["rows"]] for c in self.page("RanchingAnimal", "Chicken")["contains"]}
        self.assertEqual(len(lists["enclosures"]), 11)
        self.assertIn("Chicken Coop I", lists["enclosures"])
        lists = {c["key"]: [r["name"] for r in c["rows"]] for c in self.page("RanchingEnclosure", "DragonEnclosureI")["contains"]}
        self.assertEqual(sorted(lists["animals"]), ["Black Dragon", "Blue Dragon", "Green Dragon", "Red Dragon"])

    # hunting

    def test_a_hunting_animal_lists_its_rare_species(self):
        r = self.page("HuntingAnimal", "WildChicken")["skilling"]["rare_species"]
        self.assertEqual(r["base_chance"], 0.01)
        self.assertEqual([(x["species"]["name"], x["weight"], x["share_text"]) for x in r["rows"]],
                         [("Golden Chicken", 25, "11.1%"), ("Frostfeather Chicken", 100, "44.4%"),
                          ("Ashcrest Chicken", 100, "44.4%")])
        golden = r["rows"][0]["extra_products"]
        self.assertEqual([(p["item"]["name"], p["chance"], p["collectable"]) for p in golden], [("Golden Egg (c)", 0.2, True)])

    def test_every_species_names_its_animal(self):
        for r in server.q("SELECT uid FROM objects WHERE type='HuntingAnimalSpecies'"):
            s = server.api_object(r["uid"])["skilling"]
            self.assertEqual(len(s["species_of"]), 1, r["uid"])
        s = self.page("HuntingAnimalSpecies", "GoldenChicken")["skilling"]["species_of"][0]
        self.assertEqual((s["animal"]["name"], s["weight"], s["total"], s["base_chance_text"]), ("Wild Chicken", 25, 225, "1%"))

    def test_journal_bonuses_are_listed_by_unlock_level(self):
        rows = self.page("HuntingJournalBonus", "Level2")["skilling"]["journal"]
        self.assertEqual(len(rows), 24)
        self.assertEqual([r["level"] for r in rows], list(range(2, 26)))
        self.assertTrue(rows[0]["current"])
        self.assertIn("+1% Trapping chance in Hunting", [b["text"] for b in rows[0]["bonuses"]])

    # agility

    def test_a_course_shows_its_paths_and_obstacles_in_order(self):
        s = self.page("AgilityCourse", "Climb1")["skilling"]
        self.assertEqual(len(s["paths"]), 1)
        p = s["paths"][0]
        self.assertEqual(p["path"]["name"], "Simple Path")
        self.assertEqual((p["xp"], p["technique_xp"]), (3, 5))
        self.assertEqual([o["obstacle"]["name"] for o in p["obstacles"]],
                         ["Climb 1 Simple Obstacle1", "Climb 1 Simple Obstacle2"])
        self.assertEqual(p["obstacles"][0]["technique"]["name"], "Climbing")
        self.assertEqual(p["total_time"], sum(o["interval"] for o in p["obstacles"]))

    def test_every_course_path_and_obstacle_is_shown(self):
        paths = obstacles = 0
        for r in server.q("SELECT uid, json FROM objects WHERE type='AgilityCourse'"):
            s = server.api_object(r["uid"])["skilling"]
            self.assertEqual(len(s["paths"]), len(json.loads(r["json"])["Paths"]), r["uid"])
            paths += len(s["paths"])
            obstacles += sum(len(p["obstacles"]) for p in s["paths"])
            self.assertTrue(all(o["obstacle"]["uid"] for p in s["paths"] for o in p["obstacles"]))
        self.assertEqual(paths, 57)
        stated = sum(len(json.loads(r["json"])["Obstacles"]) for r in server.q(
            """SELECT json FROM objects o WHERE type='AgilityCoursePath' AND EXISTS
               (SELECT 1 FROM edges e WHERE e.dst_uid=o.uid AND e.rel='Paths')"""))
        self.assertEqual(obstacles, stated)

    def test_an_obstacle_names_its_path_and_place(self):
        s = self.page("AgilityObstacle", "Arena1AdvancedObstacle4")["skilling"]["obstacle_of"]
        self.assertEqual([(x["n"], x["of"], [c["name"] for c in x["courses"]]) for x in s], [(4, 6, ["Arena 1"])])

    def test_timed_rewards_are_shown_as_stated(self):
        s = self.page("AgilityCourse", "NightClimb")["skilling"]
        got = [(t["time"], t["chance"], [i["thing"]["name"] for i in t["items"]]) for t in s["timed_rewards"]]
        self.assertEqual(got, [(68910, 0.2, ["Night Climb Reward Box"]), (63610, 0.5, ["Night Climb Reward Box"]),
                               (58010, 1, ["Night Climb Reward Box"])])
        self.assertEqual(s["timed_rewards"][0]["time_text"], "68.91 s")
        self.assertIn("timed-rewards", [e["id"] for e in s["toc"] if e["part"] == "output"])

    # astrology

    def test_a_constellation_lists_its_nodes_and_a_node_its_constellation(self):
        s = self.page("AstrologyConstellation", "Deedree")["skilling"]
        self.assertEqual(len(s["nodes"]), 20)
        self.assertEqual([n["list"] for n in s["nodes"]].count("Major"), 4)
        self.assertEqual(s["nodes"][0]["bonuses"][0]["text"], "+2% Woodcutting XP")
        self.assertEqual(len(s["minor_unlock_knowledge"]), 16)
        lines = [x for n in s["nodes"] for x in n["requirements"]]
        self.assertTrue(lines)
        self.assertTrue(all(x["req"]["text"] == x["text"] for x in lines))
        node = self.page("AstrologyNode", "DeedreeMajor1")["skilling"]["node_of"]
        self.assertEqual([(n["constellation"]["name"], n["list"], n["n"], n["of"]) for n in node], [("Deedree", "Major", 1, 4)])

    # thieving

    def test_heists_and_their_bonuses_list_each_other(self):
        lists = {c["key"]: c for c in self.page("ThievingRecipe", "ForbiddenLibrary")["contains"]}
        self.assertEqual(sorted(r["name"] for r in lists["heist-bonuses"]["rows"]),
                         ["Forbidden Library 1", "Forbidden Library 2", "Forbidden Library 3"])
        lists = {c["key"]: c for c in self.page("ThievingHeistBonus", "ForbiddenLibrary1")["contains"]}
        self.assertEqual([r["name"] for r in lists["heists"]["rows"]], ["Forbidden Library"])

    def test_other_pages_get_nothing(self):
        self.assertNotIn("skilling", self.page("Item", "Egg"))


if __name__ == "__main__":
    unittest.main()
