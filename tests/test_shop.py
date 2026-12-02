"""The shop catalogue: every purchase once, under its subcategory and category, in the game's order."""
import json
import os
import unittest

from m2db import reverse, server, shop

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class ShopCatalogueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.shop = server.api_shop({})
        cls.subs = [s for c in cls.shop["categories"] for s in c["subcategories"]]

    def sub(self, name):
        return next(s for s in self.subs if s["name"] == name)

    def test_every_purchase_in_the_data_is_in_exactly_one_group(self):
        expected = sorted(r["uid"] for r in server.q("SELECT uid FROM objects WHERE type='ShopPurchase'"))
        listed = [p["uid"] for s in self.subs for p in s["purchases"]]
        self.assertEqual(len(listed), len(set(listed)))
        self.assertEqual(sorted(listed), expected)
        self.assertGreater(len(expected), 400)

    def test_no_group_is_empty(self):
        for c in self.shop["categories"]:
            self.assertTrue(c["subcategories"], c["name"])
            for s in c["subcategories"]:
                self.assertTrue(s["purchases"], s["name"])

    def test_counts_match_the_rows(self):
        for c in self.shop["categories"]:
            self.assertEqual(c["count"], sum(s["count"] for s in c["subcategories"]), c["name"])
            for s in c["subcategories"]:
                self.assertEqual(s["count"], len(s["purchases"]), s["name"])
        self.assertEqual(self.shop["total"], sum(c["count"] for c in self.shop["categories"]))

    def test_each_purchase_is_under_the_subcategory_and_category_the_data_names(self):
        named = {r["uid"]: (r["subcategory"], r["category"]) for r in server.q(
            """SELECT p.object_uid AS uid, p.subcategory, p.category FROM shop_purchases p""")}
        ref = {r["uid"]: r["ref"] for r in server.q(
            "SELECT uid, ref FROM objects WHERE type IN ('ShopCategory', 'ShopSubcategory')")}
        for c in self.shop["categories"]:
            for s in c["subcategories"]:
                for p in s["purchases"]:
                    self.assertEqual(named[p["uid"]], (ref[s["uid"]], ref[c["uid"]]), p["name"])

    def test_every_category_and_subcategory_is_a_group_or_listed_as_empty(self):
        groups = [c["uid"] for c in self.shop["categories"]] + [s["uid"] for s in self.subs]
        empty = [e["uid"] for e in self.shop["empty"]]
        expected = sorted(r["uid"] for r in server.q(
            "SELECT uid FROM objects WHERE type IN ('ShopCategory', 'ShopSubcategory')"))
        self.assertEqual(sorted(groups + empty), expected)
        with_purchases = {r["dst_uid"] for r in server.q(
            """SELECT DISTINCT e.dst_uid FROM edges e JOIN objects o ON o.uid=e.src_uid
               WHERE e.path='.Subcategory' AND o.type='ShopPurchase'""")}
        self.assertEqual({s["uid"] for s in self.subs}, with_purchases)

    def test_groups_follow_the_priority_the_shops_own_lists_give(self):
        priority = {r["object_uid"]: r["priority"] for r in server.q(
            "SELECT object_uid, priority FROM entity_members WHERE entity='MelvorBase:Shop'")}
        cats = [priority[c["uid"]] for c in self.shop["categories"] if c["uid"] in priority]
        self.assertEqual(cats, sorted(cats))
        self.assertEqual(self.shop["categories"][0]["name"], "Bank Slots")
        for c in self.shop["categories"]:
            subs = [priority[s["uid"]] for s in c["subcategories"] if s["uid"] in priority]
            self.assertEqual(subs, sorted(subs), c["name"])
        for s in self.subs:
            listed = [p["uid"] in priority for p in s["purchases"]]
            # Purchases the Shop's list does not name come after the ones it does.
            self.assertEqual(listed, sorted(listed, reverse=True), s["name"])
            got = [priority[p["uid"]] for p in s["purchases"] if p["uid"] in priority]
            self.assertEqual(got, sorted(got), s["name"])

    def test_a_series_keeps_the_order_of_the_games_list(self):
        tools = [p["name"] for p in self.sub("Woodcutting Tools")["purchases"]]
        self.assertEqual(tools[:3], ["Copper Axe Head", "Iron Axe Head", "Steel Axe Head"])
        bank = self.sub("Bank Capacity Upgrades")["purchases"]
        self.assertEqual([p["id"] for p in bank[1:4]],
                         ["BankSpaceWoodcutting1", "BankSpaceWoodcutting2", "BankSpaceWoodcutting3"])

    def test_rows_are_the_ones_the_subcategory_page_lists(self):
        bank = self.sub("Bank Capacity Upgrades")
        page = next(l for l in reverse.contains(bank["uid"], "ShopSubcategory") if l["key"] == "purchases")
        by_uid = {r["uid"]: r for r in page["rows"]}
        for p in bank["purchases"]:
            for key in ("needs", "requires", "cost"):
                self.assertEqual(p[key], by_uid[p["uid"]][key], p["id"])
        first = bank["purchases"][1]
        self.assertEqual([(n["name"], n["level"]) for n in first["needs"]], [("Woodcutting", 20)])
        self.assertEqual([(c["amount"], c["name"]) for c in first["cost"]], [("5,000 ", "Gold Pieces")])

    def test_the_buy_limit_is_the_datas_and_zero_means_none(self):
        raw = {r["uid"]: json.loads(r["json"]).get("DefaultBuyLimit") for r in server.q(
            "SELECT uid, json FROM objects WHERE type='ShopPurchase'")}
        for s in self.subs:
            for p in s["purchases"]:
                self.assertEqual(p["buy_limit"], raw[p["uid"]] or None, p["id"])
        self.assertTrue(all(p["buy_limit"] == 1 for p in self.sub("Bank Capacity Upgrades")["purchases"]))
        self.assertTrue(any(p["buy_limit"] is None for s in self.subs for p in s["purchases"]))

    def test_things_not_reachable_in_the_game_are_kept_and_marked(self):
        unreachable = server.q1("SELECT count(*) AS n FROM objects WHERE type='ShopPurchase' AND NOT in_game")["n"]
        marked = sum(1 for s in self.subs for p in s["purchases"] if not p["registered"])
        self.assertEqual(marked, unreachable)
        self.assertGreater(marked, 0)

    def test_hunting_tools_are_grouped_by_the_tool_the_data_states(self):
        sub = next(s for s in self.subs if s["id"] == "HuntingTools")
        self.assertEqual([g["name"] for g in sub["groups"]],
                         ["Tracking Stick", "Binoculars", "Animal Whistle", "Spirit Lantern"])
        self.assertEqual(sum(g["count"] for g in sub["groups"]), sub["count"])
        groups = {g["uid"]: g["name"] for g in sub["groups"]}
        for p in sub["purchases"]:
            # every purchase is named after its tool, so the grouping can be read off the name
            self.assertTrue(p["name"].endswith(groups[p["group"]]), p["name"])
        by_icon = [p["name"] for p in sub["purchases"] if not p["group_basis"].startswith("the tool")]
        self.assertEqual(by_icon, ["Copper Binoculars", "Iron Binoculars"])

    def test_a_subcategory_with_no_stated_tools_is_not_grouped(self):
        self.assertEqual([s["id"] for s in self.subs if s.get("groups")], ["HuntingTools"])


if __name__ == "__main__":
    unittest.main()
