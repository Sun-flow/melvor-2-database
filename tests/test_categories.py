"""Item categories are read from fields of the items and of the recipes that make them."""
import collections
import os
import unittest

from m2db import categories, server, tables

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class ItemCategoriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.data = categories.build(server.q)
        cls.by_key = {c["key"]: c for c in cls.data["categories"]}
        cls.of_items = categories.of_items(cls.data)

    def names(self, key):
        return [i["name"] for i in self.by_key[key]["items"]]

    def tags(self, item_name):
        uid = server.q1("SELECT uid FROM objects WHERE type='Item' AND name=?", item_name)["uid"]
        return {(g["family"], g["label"]) for g in self.of_items[uid]}

    def test_every_category_has_its_own_address_and_at_least_one_item(self):
        paths = [c["path"] for c in self.data["categories"]]
        self.assertEqual([p for p, n in collections.Counter(paths).items() if n > 1], [])
        self.assertEqual([c["key"] for c in self.data["categories"] if c["count"] == 0], [])
        self.assertTrue(all(c["count"] == len(c["items"]) for c in self.data["categories"]))

    def test_no_two_categories_in_a_family_share_a_name(self):
        seen = collections.Counter((c["family"], c["label"]) for c in self.data["categories"])
        self.assertEqual([k for k, n in seen.items() if n > 1], [])

    def test_every_family_is_one_the_page_knows(self):
        known = {f["key"] for f in self.data["families"]}
        self.assertEqual({c["family"] for c in self.data["categories"]} - known, set())

    def test_equipment_is_grouped_by_the_slot_the_data_gives(self):
        self.assertIn("Air Wizard Robe", self.names("slot-torso"))
        self.assertIn("Air Wizard Hat", self.names("slot-helmet"))
        self.assertNotIn("Air Wizard Hat", self.names("slot-torso"))
        self.assertIn("Copper Sword", self.names("weapon-sword"))

    def test_an_item_carries_every_tag_it_fits(self):
        got = self.tags("Dragon Platebody")
        for tag in (("found", "Smithing"), ("used", "Upgrade"), ("slot", "Torso"), ("tier", "Dragon Gear"), ("made", "Armour")):
            self.assertIn(tag, got)

    def test_skill_requirements_are_not_categories(self):
        # The page shows them as requirement tags with their level, read from the item's requirements.
        self.assertEqual([c["key"] for c in self.data["categories"] if c["family"] == "needs"], [])

    def test_found_in_and_used_in_follow_the_games_bank_tags(self):
        self.assertIn("Steel Bar", self.names("found-smithing"))
        self.assertIn("Steel Bar", self.names("used-smithing"))
        self.assertEqual(self.by_key["found-smithing"]["thing"]["type"], "BankTagCategory")

    def test_recipe_categories_give_the_gear_tiers(self):
        dragon = self.names("tier-dragon-gear")
        self.assertIn("Dragon Platebody", dragon)
        self.assertIn("Dragon Helmet", dragon)
        self.assertNotIn("Rune Platebody", dragon)

    def test_an_upgraded_item_is_grouped_with_the_item_it_comes_from(self):
        self.assertIn("Dragon Platebody (u)", self.names("tier-dragon-gear"))

    def test_a_variant_named_after_an_item_joins_that_items_tier(self):
        self.assertIn("Mithril Helmet (c)", self.names("tier-mithril-gear"))
        self.assertIn(("tier", "Mithril Gear"), self.tags("Mithril Helmet (c)"))
        self.assertNotIn("name-mithril", self.by_key)

    def test_potions_have_four_tiers_and_tier_2_holds_both_classes(self):
        potions = self.by_key["potion-potions"]
        self.assertEqual([k["label"] for k in potions["children"]],
                         ["Potions: Super", "Potions: Super 2", "Potions: Tier 1", "Potions: Tier 2"])
        self.assertEqual(sum(k["count"] for k in potions["children"]), potions["count"])
        tier2 = self.names("potion-potions-tier-2")
        self.assertIn("Woodcutting Potion P2-A", tier2)
        self.assertIn("Woodcutting Potion P2-B", tier2)
        self.assertIn("Woodcutting Potion P1-A", self.names("potion-potions-tier-1"))
        self.assertTrue(all(n.startswith("Super ") for n in self.names("potion-potions-super")))
        self.assertTrue(all(n.startswith("Super ") for n in self.names("potion-potions-super-2")))

    def test_two_categories_with_the_same_items_give_an_item_one_tag(self):
        got = self.tags("Fire Wizard Hat")
        self.assertIn(("set", "Fire Wizard"), got)
        self.assertNotIn(("made", "Fire Wizard Gear"), got)
        gear = self.by_key["made-fire-wizard-gear"]
        self.assertEqual(gear["same_as"]["key"], "set-fire-wizard")
        self.assertEqual([x["key"] for x in self.by_key["set-fire-wizard"]["also"]], ["made-fire-wizard-gear"])

    def test_no_item_carries_two_tags_for_identical_categories(self):
        items_of = {c["key"]: frozenset(i["uid"] for i in c["items"]) for c in self.data["categories"]}
        doubled = []
        for uid, groups in self.of_items.items():
            keys = [g["key"] for g in groups if g["family"] not in ("found", "used")]
            sets = [items_of[k] for k in keys]
            if len(set(sets)) != len(sets):
                doubled.append(uid)
        self.assertEqual(doubled, [])

    def test_seeds_are_what_crops_take_to_plant_and_not_what_compost_bins_take(self):
        seeds = self.names("use-seeds")
        self.assertIn("Potato Seed", seeds)
        self.assertIn("Willow Tree Seed", seeds)
        for not_a_seed in ("Coal", "Charcoal", "Onion"):
            self.assertNotIn(not_a_seed, seeds)

    def test_seeds_split_into_one_subgroup_per_kind_of_farming_plot(self):
        seeds = self.by_key["use-seeds"]
        self.assertEqual([k["label"] for k in seeds["children"]],
                         ["Seeds: Allotments", "Seeds: Flowers", "Seeds: Herbs", "Seeds: Mill Farm", "Seeds: Orchard", "Seeds: Trees"])
        self.assertEqual(sum(k["count"] for k in seeds["children"]), seeds["count"])
        self.assertEqual(self.by_key["use-seeds-trees"]["parent"]["key"], "use-seeds")
        self.assertIn("Willow Tree Seed", self.names("use-seeds-trees"))

    def test_an_item_in_a_subgroup_is_tagged_with_the_subgroup_only(self):
        got = self.tags("Potato Seed")
        self.assertIn(("use", "Seeds: Allotments"), got)
        self.assertNotIn(("use", "Seeds"), got)

    def test_name_groups_hold_only_equipment_nothing_else_ties_together(self):
        tied = {i["uid"] for c in self.data["categories"] if c["family"] in ("tier", "set") for i in c["items"]}
        for c in self.data["categories"]:
            if c["family"] == "name":
                self.assertGreaterEqual(c["count"], categories.NAME_GROUP_MIN_ITEMS)
                self.assertEqual([i["name"] for i in c["items"] if i["uid"] in tied], [])
                self.assertTrue(all(i["name"].startswith(c["label"] + " ") for i in c["items"]))

    def test_boosts_holds_the_items_of_the_skill_pages_items_that_boost_table(self):
        found = tables.item_boosts(server.q, server.summary, server.entity_name, server.api_item_guide)
        cats = {c["skill"]: c for c in self.data["categories"] if c["family"] == "boosts"}
        self.assertEqual(set(cats), set(found))
        for eid, table in found.items():
            self.assertEqual({i["uid"] for i in cats[eid]["items"]}, {r["thing"]["uid"] for r in table["rows"]}, eid)
            self.assertEqual(cats[eid]["label"], table["owner_name"])
        mining = self.by_key["boosts-mining"]
        self.assertEqual(mining["count"], 30)
        self.assertEqual(sorted(self.names("boosts-mining")), sorted(r["thing"]["name"] for r in found["MelvorBase:Mining"]["rows"]))
        self.assertEqual(mining["basis"], "the item has a bonus that names this skill or system")

    def test_an_item_is_tagged_with_the_skills_it_boosts(self):
        got = self.tags("Mortar and Pestle")
        self.assertIn(("boosts", "Herblore"), got)
        self.assertIn("Mortar and Pestle", self.names("boosts-herblore"))
        self.assertNotIn("Mortar and Pestle", self.names("boosts-mining"))
        # A Combat bonus that names a combat skill tags the item with that skill too.
        self.assertLessEqual({("boosts", "Magic"), ("boosts", "Combat")}, self.tags("Air Wand"))
        self.assertLessEqual({("boosts", "Prayer"), ("boosts", "Combat")}, self.tags("Gold Diamond Amulet"))
        self.assertLessEqual({("boosts", "Attack"), ("boosts", "Strength")}, self.tags("Melee Potion P1-A"))
        self.assertNotIn(("boosts", "Hitpoints"), {t for item in ("Air Wand",) for t in self.tags(item)})
        self.assertEqual({t for t in self.tags("Beef Sandwich") if t[0] == "boosts"}, {("boosts", "Combat")})
        self.assertEqual(self.by_key["boosts-prayer"]["count"], 9)

    def test_the_combat_skills_boosts_are_subgroups_of_combats(self):
        boosting = [c for c in self.data["categories"] if c["family"] == "boosts"]
        children = {c["skill_name"] for c in boosting if c["parent"]}
        self.assertEqual(children, {"Attack", "Strength", "Defence", "Ranged", "Magic", "Prayer"})
        self.assertTrue(all(c["parent"]["key"] == "boosts-combat" for c in boosting if c["parent"]))
        # Listed under Combat in the order of the combat skills (boosts.COMBAT_SKILLS), with their counts.
        combat_cat = self.by_key["boosts-combat"]
        self.assertEqual([(k["label"], k["count"]) for k in combat_cat["children"]],
                         [("Attack", 9), ("Strength", 10), ("Defence", 2), ("Ranged", 18), ("Magic", 44), ("Prayer", 9)])
        self.assertEqual([c["key"] for c in boosting if c["children"]], ["boosts-combat"])
        combat_items = {i["uid"] for i in combat_cat["items"]}
        for c in boosting:
            if c["parent"]:
                self.assertLessEqual({i["uid"] for i in c["items"]}, combat_items, c["key"])

    def test_made_groups_come_from_the_recipe_that_makes_the_item(self):
        self.assertIn("Steel Bar", self.names("made-bars"))
        self.assertEqual(self.by_key["made-bars"]["skill_name"], "Smithing")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class FamiliesFromTagsTest(unittest.TestCase):
    """The families that read definitions over tags (views.CATEGORY_*), checked against the item's own data."""

    @classmethod
    def setUpClass(cls):
        import json
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.by_key = {c["key"]: c for c in categories.build(server.q)["categories"]}
        cls.caps = {r["uid"]: json.loads(r["json"]).get("Capabilities") or {}
                    for r in server.q("SELECT uid, json FROM objects WHERE type='Item'")}

    def test_capability_categories_hold_the_items_with_the_capability(self):
        for cap, use in categories.CAPABILITY_USE.items():
            want = {u for u, c in self.caps.items() if isinstance(c, dict) and cap in c}
            got = {i["uid"] for i in self.by_key["use-" + categories.kebab(categories.USES[use][0])]["items"]}
            self.assertEqual(got, want, cap)

    def test_food_with_a_bonus_and_special_attacks(self):
        bonus = {u for u, c in self.caps.items() if isinstance(c.get("MelvorBase:Food"), dict) and c["MelvorBase:Food"].get("Bonuses")}
        self.assertEqual({i["uid"] for i in self.by_key["use-" + categories.kebab("Food: with a bonus")]["items"]}, bonus)
        special = {u for u, c in self.caps.items() if isinstance(c.get("MelvorBase:Equipment"), dict)
                   and c["MelvorBase:Equipment"].get("Attacks")}
        self.assertEqual({i["uid"] for i in self.by_key["use-" + categories.kebab("Equipment with a special attack")]["items"]}, special)

    def test_the_food_comparison_rows_are_the_food_capability_tags(self):
        from m2db import compare, views
        uids = views.rows(server.q, views.COMPARE_FOOD)
        food = compare.food_group(server.q, compare.Look(server.q) if hasattr(compare, "Look") else None, {}) \
            if False else None
        self.assertEqual(set(uids), {u for u, c in self.caps.items() if "MelvorBase:Food" in c})

    def test_explorer_rules_are_listed_with_their_origin(self):
        from m2db import reqs
        rules = {r["key"]: r for r in reqs.catalogue()["category_rules"]}
        self.assertEqual({r["origin"] for r in rules.values()}, {"explorer"})
        self.assertIn("name", rules)
