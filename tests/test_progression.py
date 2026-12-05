"""A skill page's by-level table: which things it lists, and each row's products, XP and time,
each from the thing's own data."""
import os
import unittest

from m2db import server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


def here(skill):
    return server.api_skill_progression("MelvorBase:" + skill)["here"]


def row(skill, name):
    rows = [r for r in here(skill) if r["object"]["name"] == name]
    if not rows:
        raise AssertionError(f"{name} is not in the {skill} table")
    return rows[0]


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class SkillProgressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def names(self, skill):
        return [r["object"]["name"] for r in here(skill)]

    def test_things_not_in_the_game_are_left_out(self):
        self.assertNotIn("Torag Trap", self.names("Crafting"))
        self.assertNotIn("Distillery", self.names("Farming"))
        beast = self.names("Beastcrafting")
        for name in ("Bone Arrows", "Spectre Arrows", "Dragon Bone Bolts"):
            self.assertNotIn(name, beast)
        for skill in ("Crafting", "Farming", "Beastcrafting", "Thieving"):
            self.assertTrue(all(r["object"]["registered"] for r in here(skill)), skill)

    def test_every_product_is_listed(self):
        stolen = row("Thieving", "Stolen Goods")
        self.assertEqual(len(stolen["products"]), 31)
        self.assertEqual(len({p["uid"] for p in stolen["products"]}), 31)
        self.assertEqual(len(stolen["products"]), len(server.api_object(stolen["object"]["uid"])["produces"]))

    def test_xp_comes_from_the_things_own_data(self):
        self.assertEqual(row("Hunting", "Wild Chicken")["experience"], 80)
        self.assertEqual(row("Ranching", "Sheep")["experience"], 34)
        self.assertEqual(row("Astrology", "Deedree")["experience"], 4)
        # A Hunting location states no XP of its own.
        self.assertIsNone(row("Hunting", "Moonlit Hills")["experience"])

    def test_time_is_what_the_data_states(self):
        pools = row("Fishing", "Shallow Pools")
        self.assertEqual((pools["interval"], pools["interval_max"]), (4000, 8000))
        self.assertEqual(row("Astrology", "Deedree")["interval"], 3000)
        potion = row("Herblore", "Fishing Potion P1-A")
        self.assertIsNone(potion["interval"])
        self.assertEqual([(p["label"], p["ms"]) for p in potion["phases"]],
                         [("Preparing", 10500), ("Heating", 35000), ("Stirring", 19500), ("Bottling", 500)])
        # A recipe's own interval is kept as it was.
        log = row("Firemaking", "Normal Log")
        self.assertEqual((log["interval"], log["interval_max"], log["phases"]), (4000, None, None))

    def test_a_thing_with_no_level_of_its_own_takes_its_parent_s(self):
        # Herb 1 has no requirement; its category, the Herbs plots, needs Farming 5 (the owner, 5 December
        # 2026: the plot comes as soon as herb plots are unlocked). Allotments' category has none.
        herb = row("Farming", "Herb 1")
        self.assertEqual((herb["level"], herb["group"], herb["level_through"]["name"]), (5, "level", "Herbs"))
        self.assertIn("Through Herbs: Farming level 5", [b["text"] for b in herb["criteria_blocks"]])
        self.assertNotIn("level_through", row("Farming", "Allotment 1"))
        self.assertEqual(sum(1 for r in here("Farming") if r.get("level_through")), 1)

    def test_things_with_no_level_requirement_are_their_own_group_after_the_levels(self):
        for skill, name in (("Slayer", "Kuren"), ("Firemaking", "Normal Bonfire"),
                            ("Farming", "Allotment 1"), ("Runecrafting", "Dust Rune Pack")):
            r = row(skill, name)
            self.assertIsNone(r["level"], name)
            self.assertEqual(r["group"], "no_level", name)
        self.assertEqual(here("Slayer")[-1]["object"]["name"], "Kuren")
        packs = [r for r in here("Runecrafting") if r["object"]["name"].endswith("Rune Pack")]
        self.assertEqual(len(packs), 7)
        self.assertTrue(all(r["group"] == "no_level" for r in packs))
        for skill in ("Slayer", "Firemaking", "Farming", "Runecrafting", "Thieving", "Hunting"):
            rows = here(skill)
            # A row is by level exactly when it has a level and is not quest content.
            for r in rows:
                if r["group"] != "quest":
                    self.assertEqual(r["group"] == "level", r["level"] is not None, r["object"]["name"])
            levels = [r["level"] for r in rows if r["group"] == "level"]
            self.assertEqual(levels, sorted(levels), skill)
            self.assertTrue(all(isinstance(lv, int) for lv in levels), skill)
            # The rows with a level come before the ones without.
            seen_none = False
            for r in rows:
                seen_none = seen_none or r["level"] is None
                self.assertFalse(seen_none and r["level"] is not None, r["object"]["name"])


def lines(skill, name):
    return [server.parts_text(line) for line in row(skill, name)["criteria"]]


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class UnlockCriteriaTest(unittest.TestCase):
    """The "Unlock criteria" cell of a skill's by-level table (server.unlock_criteria)."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_a_rune_pack_needs_a_guild_rank_and_no_level(self):
        r = row("Runecrafting", "Dust Rune Pack")
        self.assertEqual(lines("Runecrafting", "Dust Rune Pack"),
                         ["Reach the Runecrafting Mastery Guild rank Skilled Runecrafter"])
        self.assertEqual(r["group"], "no_level")

    def test_no_requirement_and_no_feature_conditions(self):
        # Kuren's block slots need Slayer master tasks and guild ranks: those unlock a feature, not Kuren.
        self.assertEqual(lines("Slayer", "Kuren"), ["No requirement"])
        self.assertEqual(lines("Hunting", "Bushlands"), ["No requirement"])

    def test_the_skill_level_comes_first(self):
        self.assertEqual(lines("Thieving", "Citizen"), ["Thieving level 1"])
        # In the data the shop purchase comes first; the skill's level is moved to the front.
        self.assertEqual(lines("Herblore", "Super Ward Breaker Potion P1-A")[0],
                         "Herblore level 82 and buy Super Potion Research in the shop")

    def test_a_farming_plot_is_paid_for_once(self):
        crit = row("Farming", "Allotment 1")["criteria"]
        self.assertEqual([server.parts_text(line) for line in crit], ["Pay 3,000 Gold Pieces"])
        gold = [p for p in crit[0] if p.get("uid")]
        self.assertEqual([p["t"] for p in gold], ["Gold Pieces"])
        self.assertIn("Pay 30,000,000 Gold Pieces", lines("Farming", "Herb 10"))

    def test_a_parents_conditions_apply_to_its_things(self):
        self.assertEqual(lines("Farming", "Wheat"),
                         ["Farming level 10", "Through Mill Farm: Buy The Grain Mill in the shop"])
        self.assertIn("Through Mage Tower: Have Fire Wizard Hat in the Thieving toolbelt and have Fire Wizard "
                      "Robe in the Thieving toolbelt", lines("Thieving", "Wizard Scholar"))
        # The parent's level is no higher than the thing's own, so it adds nothing and is left out.
        self.assertEqual(lines("Fishing", "Calm Shallows"), ["Fishing level 6"])
        self.assertEqual(lines("Herblore", "Woodcutting Potion P1-A"), ["Herblore level 1"])
        self.assertIn("Through Super Combat Potions: Buy Super Potion Research in the shop",
                      lines("Herblore", "Super Melee Potion P2-A"))
        # A condition the thing's own line already names is not repeated through its parent.
        self.assertEqual(lines("Herblore", "Super Melee Potion P1-A"),
                         ["Herblore level 80 and buy Super Potion Research in the shop"])

    def test_an_or_list_keeps_its_or(self):
        self.assertEqual(lines("Thieving", "Locked Thug Chest"),
                         ["Thieving level 10",
                          "Have Lockpick in the Thieving toolbelt or have Thug Chest Key in the Thieving toolbelt"])

    def test_an_astrology_node_is_named_with_its_constellation(self):
        self.assertEqual(lines("Smithing", "Ironsteel Bar"),
                         ["Smithing level 50 and unlock the Astrology node Major 2 of Iridan"])
        node = [p for p in row("Smithing", "Ironsteel Bar")["criteria"][0] if p.get("uid")]
        self.assertEqual([p["t"] for p in node], ["Major 2", "Iridan"])

    def test_quest_content_is_its_own_group_with_its_step_named(self):
        r = row("Agility", "Abyssal Vault Escape")
        self.assertEqual(r["group"], "quest")
        self.assertEqual(lines("Agility", "Abyssal Vault Escape"),
                         ["Agility level 45", 'Shown during The Ivory Athenaeum, step 4: "We need to escape, NOW!"'])
        quest = [p for p in r["criteria"][1] if p.get("uid")]
        self.assertEqual([p["type"] for p in quest], ["Quest"])
        # Icy Doorway names three tasks of one step: one line.
        self.assertEqual(sum(line.startswith("Shown during") for line in lines("Mining", "Icy Doorway")), 1)
        # A place with no conditions whose every thing is quest content is quest content.
        for name in ("Quests", "Quest - Sand in the Wind"):
            self.assertEqual(row("Hunting", name)["group"], "quest", name)
        self.assertEqual(row("Thieving", "Quests")["group"], "quest")
        self.assertEqual(row("Thieving", "Ivory Athenaeum")["group"], "quest")
        self.assertEqual(row("Hunting", "Bushlands")["group"], "no_level")

    def test_no_cell_repeats_a_line(self):
        for e in server.q("SELECT id FROM entities WHERE is_skill=1"):
            for r in server.api_skill_progression(e["id"])["here"]:
                texts = [server.parts_text(line) for line in r["criteria"]]
                self.assertTrue(texts, r["object"]["name"])
                self.assertEqual(len(texts), len(set(texts)), (e["id"], r["object"]["name"], texts))

    def test_each_line_is_its_block_in_words(self):
        # unlock_criteria gives the conditions as data (blocks) and in words (lines), one line per
        # block. Each requirement in a block is one of its rows, as data, with its words.
        for e in server.q("SELECT id FROM entities WHERE is_skill=1"):
            for r in server.api_skill_progression(e["id"])["here"]:
                blocks, lines = r["criteria_blocks"], r["criteria"]
                self.assertEqual([server.parts_text(server.criteria_words(b)) for b in blocks],
                                 [server.parts_text(line) for line in lines], (e["id"], r["object"]["name"]))
                own = {(x["entity"], x["level"]) for x in server.q(
                    f"""SELECT entity, level FROM requirements WHERE object_uid=? AND type='Level'
                        AND field IN {server.GATING_ORDER}""", r["object"]["uid"])}
                data = {(x["entity"], x["level"]) for b in blocks if b["kind"] == "own"
                        for x in b["reqs"] if x["type"] == "Level"}
                self.assertEqual(data, own, (e["id"], r["object"]["name"]))

    def test_a_requirement_as_data(self):
        # Examples found in the data, not by name, so a game update keeps them.
        rows = [(e["id"], r) for e in server.q("SELECT id FROM entities WHERE is_skill=1")
                for r in server.api_skill_progression(e["id"])["here"]]
        # An own block with two Level requirements in different skills: each as data, with the skill cap.
        both = next(b for _, r in rows for b in r["criteria_blocks"] if b["kind"] == "own"
                    and len({x["entity"] for x in b["reqs"] if x["type"] == "Level"}) >= 2)
        levels = [x for x in both["reqs"] if x["type"] == "Level"]
        cap = server.q1("SELECT value FROM facts WHERE key='skill_level_cap'")["value"]
        for x in levels:
            self.assertEqual((x["rel"], x["kind"], x["level_cap"]), ("unlocked_by.level", "level", cap))
            self.assertEqual(x["entity_name"], server.entity_name(x["entity"]))
            self.assertEqual(x["text"], f"{x['entity_name']} level {x['level']}")
        # An Astrology node requirement names the node and its constellation.
        node = next(x for _, r in rows for b in r["criteria_blocks"] for x in b.get("reqs", [])
                    if x["type"] == "AstrologyMajorNodeUnlocked")
        self.assertEqual((node["target"]["type"], node["constellation"]["type"]), ("AstrologyNode", "AstrologyConstellation"))
        lists = server.q1("""SELECT count(*) AS n FROM edges WHERE src_uid=? AND dst_uid=? AND rel='MajorNodes'""",
                          node["constellation"]["uid"], node["target"]["uid"])["n"]
        self.assertEqual(lists, 1)
        # A "via" block names the parent whose conditions apply.
        eid, via_row = next((e, r) for e, r in rows if any(b["kind"] == "via" for b in r["criteria_blocks"]))
        via = next(b for b in via_row["criteria_blocks"] if b["kind"] == "via")
        parents = [p["uid"] for p in server._parents(via_row["object"]["uid"], via_row["object"]["type"])]
        self.assertIn(via["via"]["uid"], parents)
        self.assertTrue(via["reqs"])


if __name__ == "__main__":
    unittest.main()
