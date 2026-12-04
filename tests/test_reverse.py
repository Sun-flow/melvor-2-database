"""Reverse lookups: member lists, what a thing unlocks, where a currency goes, goals that name a thing."""
import os
import unittest

from m2db import reverse, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class TableTest(unittest.TestCase):
    def test_each_container_list_has_a_unique_key_per_type(self):
        for type_name, specs in reverse.CONTAINS_BY_TYPE.items():
            keys = [s["key"] for s in specs]
            self.assertEqual(len(keys), len(set(keys)), type_name)

    def test_combat_stats_are_not_a_container(self):
        self.assertNotIn("CombatStat", reverse.CONTAINS_BY_TYPE)


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class ReversePagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def uid(self, type_name, name):
        return server.q1("SELECT uid FROM objects WHERE type=? AND name=?", type_name, name)["uid"]

    def page(self, type_name, name):
        return server.api_object(self.uid(type_name, name))

    def lists(self, type_name, name):
        return {l["key"]: l for l in self.page(type_name, name).get("contains", [])}

    def test_a_shop_subcategory_lists_every_purchase_with_its_cost_and_requirement(self):
        purchases = self.lists("ShopSubcategory", "Bank Capacity Upgrades")["purchases"]
        expected = server.q1("""SELECT count(*) AS n FROM edges e JOIN objects o ON o.uid=e.src_uid
                                WHERE e.dst_uid=? AND e.path='.Subcategory' AND o.type='ShopPurchase'""",
                             self.uid("ShopSubcategory", "Bank Capacity Upgrades"))["n"]
        self.assertEqual(purchases["total"], expected)
        self.assertEqual(len(purchases["rows"]), expected)
        first = purchases["rows"][0]
        self.assertEqual([c["name"] for c in first["cost"]], ["Gold Pieces"])
        self.assertTrue(first["requires"][0]["text"].startswith("Complete "))

    def test_a_spellbook_lists_its_spells_in_level_order_with_the_magic_level(self):
        spells = self.lists("SpellBook", "Standard Spells")["spells"]["rows"]
        self.assertEqual(spells[0]["name"], "Air Strike")
        self.assertEqual([(n["name"], n["level"]) for n in spells[0]["needs"]], [("Magic", 1)])
        levels = [max(n["level"] for n in s["needs"]) for s in spells if s["needs"]]
        self.assertEqual(levels, sorted(levels))

    def test_a_guild_difficulty_keeps_every_task_and_counts_them_by_skill(self):
        tasks = self.lists("MasteryGuildCategory", "Easy")["tasks"]
        self.assertEqual(tasks["total"], len(tasks["rows"]))
        self.assertGreater(tasks["total"], 800)
        # A task whose goals name no skill belongs to none, so it is in no skill's count.
        untied = sum(1 for r in tasks["rows"] if not r["entity"])
        self.assertEqual(sum(s["count"] for s in tasks["by_skill"]) + untied, tasks["total"])

    def test_a_character_lists_each_quest_once_with_its_number_of_lines(self):
        quests = self.lists("NPC", "Talm")["quests"]
        names = [r["name"] for r in quests["rows"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(quests["total"], 7)
        self.assertTrue(all(r["n"] >= 1 for r in quests["rows"]))

    def test_a_thieving_location_lists_targets_it_is_named_by_and_distractions_it_names(self):
        got = self.lists("ThievingLocation", "Lowtown District")
        self.assertEqual(got["targets"]["direction"], "in")
        self.assertEqual(got["distractions"]["direction"], "out")
        self.assertIn("Citizen", [r["name"] for r in got["targets"]["rows"]])

    def test_a_weapon_type_lists_its_weapons(self):
        weapons = self.lists("WeaponType", "Dagger")["weapons"]["rows"]
        self.assertIn("Iron Dagger", [r["name"] for r in weapons])
        self.assertTrue(all(r["type"] == "Item" for r in weapons))

    def test_a_dungeon_shows_what_its_completions_unlock(self):
        u = self.page("Dungeon", "Black Dragon's Lair")["unlocks"]
        lines = {e["thing"]["name"]: e["requirements"][0]["text"] for e in u["gating"]}
        self.assertEqual(lines["+50 Bank Slots"], "Complete Black Dragon's Lair 10 times")

    def test_unlock_wording_matches_the_requirements_section_of_the_unlocked_thing(self):
        u = self.page("Item", "Abyssal Vault Key")["unlocks"]
        entry = next(e for e in u["gating"] if e["thing"]["name"] == "Abyssal Vault Door")
        own = [r["text"] for r in server.requirements_for(entry["thing"]["uid"])]
        for line in entry["requirements"]:
            self.assertIn(line["text"], own)

    def test_only_gating_fields_count_as_unlocks_and_the_rest_are_labelled(self):
        # A quest's page shows its quest_gates lists instead (m2db/quests.py); the lookup is the same.
        u = reverse.unlocks(self.uid("Quest", "Boarish Bonfire"))
        for e in u["gating"]:
            for r in e["requirements"]:
                self.assertIn(r["field"], reverse.GATING_FIELDS)
        shown = next(g for g in u["other"] if g["field"] == "DisplayRequirements")
        self.assertEqual(shown["label"], "Needed for these to be shown")

    def test_a_guild_rank_shows_the_bonus_it_unlocks(self):
        u = self.page("MasteryGuildRank", "Veteran Woodcutter")["unlocks"]
        bonus = next(e for e in u["gating"] if e["thing"]["type"] == "MasteryGuildBonus")
        self.assertTrue(bonus["gives"])

    def test_currency_rows_add_up_to_the_currency_amounts_table(self):
        uid = self.uid("Currency", "Gold Pieces")
        flows = server.api_object(uid)["currency_flows"]
        n = server.q1("""SELECT count(*) AS n FROM currency_amounts
                         WHERE currency_uid=? AND role IN ('produce','consume')""", uid)["n"]
        self.assertEqual(flows["earned_total"] + flows["spent_total"], n)
        sale = next(g for g in flows["earned"] if g["key"] == "earned-sale")
        self.assertEqual(len(sale["rows"]), reverse.SALE_CAP)
        self.assertGreater(sale["count"], reverse.SALE_CAP)

    def test_slayer_coin_rewards_say_the_amount_is_not_in_the_data(self):
        flows = self.page("Currency", "Slayer Coins")["currency_flows"]
        slayer = next(g for g in flows["earned"] if g["key"] == "earned-slayer")
        self.assertTrue(all(r["amount_unknown"] and r["qty_min"] is None for r in slayer["rows"]))
        self.assertIn("no amount", slayer["note"])

    def test_a_monster_shows_the_goals_that_name_it(self):
        uid = server.q1("""SELECT e.dst_uid AS uid FROM edges e JOIN objects s ON s.uid=e.src_uid
                           JOIN objects d ON d.uid=e.dst_uid WHERE d.type='Enemy' AND s.type='Quest'
                           AND e.path LIKE '.Steps[].TasksInOrder[].Goals[].%' LIMIT 1""")["uid"]
        named = {l["key"]: l for l in server.api_object(uid)["named_in"]}
        self.assertIn("quests", named)

    def test_items_get_no_named_in_list_because_uses_has_it(self):
        self.assertNotIn("named_in", self.page("Item", "Bird Nest"))

    def test_most_pages_gain_nothing(self):
        o = server.q1("""SELECT uid, type FROM objects o WHERE type='Item'
                         AND NOT EXISTS (SELECT 1 FROM requirements r WHERE r.target_uid=o.uid) LIMIT 1""")
        self.assertEqual(reverse.page_extras(o), {})


@unittest.skipUnless(os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data",
                                                 "melvor2.db")), "run python -m m2db.build first")
class ContainsFromTagsTest(unittest.TestCase):
    """A container's member lists, read from tags, hold the edges reverse.CONTAINS names."""

    def test_every_list_is_its_edges(self):
        from m2db import reverse, server
        server.DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data",
                                      "melvor2.db").replace(os.sep, "/")
        for spec in reverse.CONTAINS:
            join, where = ("o.uid=e.dst_uid", "e.src_uid") if spec.get("out") else ("o.uid=e.src_uid", "e.dst_uid")
            members = spec["members"]
            type_filter = f"AND o.type IN ({','.join('?' * len(members))})" if members else ""
            rows = server.q(f"""SELECT {where} AS c, o.uid, count(*) AS n FROM edges e JOIN objects o ON {join}
                                JOIN objects k ON k.uid={where}
                                WHERE k.type=? AND e.rel=? AND e.path IN ({','.join('?' * len(spec['paths']))}) {type_filter}
                                GROUP BY 1, 2""", spec["container"], spec["rel"], *spec["paths"], *(members or ()))
            want = {}
            for r in rows:
                want.setdefault(r["c"], {})[r["uid"]] = r["n"]
            for c, got_want in want.items():
                got = {r["uid"]: r["n"] for r in reverse._member_rows(spec, c)}
                self.assertEqual(got, got_want, (spec["container"], spec["key"], c))
