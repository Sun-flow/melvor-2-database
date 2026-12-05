"""Rates and sale-value comparisons are the explorer's arithmetic over stated fields, each
with its basis, and are shown only where the data states what one action is."""
import json
import os
import unittest

from m2db import derived, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class WordingTest(unittest.TestCase):
    def test_figures_have_separators_and_at_most_two_decimals(self):
        self.assertEqual(derived.figure(5400.0), "5,400")
        self.assertEqual(derived.figure(130 * 3_600_000 / 14_000), "33,428.57")
        self.assertEqual(derived.figure(0.5), "0.5")

    def test_a_rate_keeps_its_number_text_and_basis(self):
        row = derived.rate("xp_per_hour", "XP per hour", 6, 4000, "XP divided by time: 6 XP ÷ 4 s",
                           ["BaseExperience", "BaseInterval"])
        self.assertEqual((row["value"], row["text"], row["per"]), (5400, "5,400", "hour"))
        self.assertIn("÷ 4 s", row["basis"])


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class DerivedPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def derived(self, type_name, ident):
        uid = server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)["uid"]
        return server.api_object(uid)["derived"]

    def worked_out(self, uid):
        """The same data api_object gives a page under "derived", without the rest of the page."""
        o = server.q1("SELECT * FROM objects WHERE uid=?", uid)
        o["json"] = json.loads(o["json"])
        return derived.detail(server.q, o)

    def rates(self, type_name, ident):
        return {r["key"]: r for r in self.derived(type_name, ident)["rates"]["rows"]}

    def test_firemaking_xp_per_hour_is_xp_divided_by_time(self):
        normal = self.rates("FiremakingRecipe", "NormalLog")      # 6 XP every 4 s
        self.assertEqual(normal["xp_per_hour"]["value"], 5400)
        self.assertEqual(normal["xp_per_hour"]["text"], "5,400")
        self.assertEqual(normal["xp_per_hour"]["basis"], "XP divided by time: 6 XP ÷ 4 s")
        self.assertEqual(normal["actions_per_hour"]["text"], "900")
        self.assertEqual(normal["input_per_hour:MelvorBase:NormalLog"]["text"], "900")
        self.assertEqual(self.rates("FiremakingRecipe", "MagicLog")["xp_per_hour"]["text"], "52,600")    # 263 / 18 s
        mahogany = self.rates("FiremakingRecipe", "MahoganyLog")["xp_per_hour"]                         # 130 / 14 s
        self.assertAlmostEqual(mahogany["value"], 130 * 3600 / 14)
        self.assertEqual(mahogany["text"], "33,428.57")

    def test_a_currency_reward_and_a_sure_product_have_rates(self):
        blessed = self.rates("FiremakingRecipe", "BlessedLog")    # 55 Prayer Points every 5 s
        self.assertEqual((blessed["currency_per_hour"]["thing"]["name"], blessed["currency_per_hour"]["text"]),
                         ("Prayer Points", "39,600"))
        # Blessed Fragments come only by chance, so they have no rate.
        self.assertFalse([k for k in blessed if k.startswith("output_per_hour")])
        lantern = self.rates("FiremakingRecipe", "SteelLanternLit")   # 10 lit lanterns every 4 s
        self.assertEqual(lantern["output_per_hour:MelvorBase:SteelLanternLit"]["text"], "9,000")
        self.assertEqual(lantern["output_per_hour:MelvorBase:SteelLanternLit"]["suffix"], " made per hour")

    def test_astrology_xp_and_knowledge_per_hour(self):
        deedree = self.rates("AstrologyConstellation", "Deedree")  # 4 XP and 1 Knowledge every 3 s
        self.assertEqual(deedree["xp_per_hour"]["text"], "4,800")
        self.assertEqual(deedree["baseknowledge_per_hour"]["text"], "1,200")

    def test_rates_say_they_are_base_figures(self):
        note = self.derived("FiremakingRecipe", "NormalLog")["rates"]["note"]
        self.assertIn("Worked out by the explorer", note)
        self.assertIn("no bonuses, levels or equipment", note)

    def test_no_rate_for_a_kind_whose_action_is_not_established(self):
        for type_name in derived.WHY_NO_RATE:
            for row in server.q("SELECT type, json FROM objects WHERE type=?", type_name):
                self.assertIsNone(derived.rates(server.q, dict(row, json=json.loads(row["json"]))), type_name)

    def test_every_kind_with_an_xp_and_a_time_is_decided(self):
        undecided = set()
        for row in server.q("SELECT DISTINCT type, json FROM objects WHERE json LIKE '%Experience%'"):
            raw = json.loads(row["json"])
            if isinstance(raw, dict) and any("Experience" in k for k in raw) and any("Interval" in k for k in raw):
                if row["type"] not in derived.RATE_TYPES and row["type"] not in derived.WHY_NO_RATE:
                    undecided.add(row["type"])
        self.assertEqual(undecided, set())

    def test_every_rate_equals_the_stated_amount_over_the_stated_time(self):
        checked, seen = 0, set()
        for type_name in derived.RATE_TYPES:
            for row in server.q("SELECT uid, json FROM objects WHERE type=?", type_name):
                raw = json.loads(row["json"])
                rates = {r["key"]: r for r in self.worked_out(row["uid"])["rates"]["rows"]}
                per_hour = 3_600_000 / raw["BaseInterval"]
                self.assertAlmostEqual(rates["xp_per_hour"]["value"], raw["BaseExperience"] * per_hour)
                self.assertAlmostEqual(rates["actions_per_hour"]["value"], per_hour)
                checked += 1
                seen.add(type_name)
        # Every rate type has things to check (29 Firemaking and 12 Astrology at the 4 December build).
        self.assertEqual(seen, set(derived.RATE_TYPES))
        self.assertGreater(checked, 0)

    def test_sale_value_compares_output_with_inputs(self):
        bar = self.derived("ArtisanRecipe", "SteelBar")["value"]  # 1 Steel Bar (29) from 1 Iron Ore (6) and 1 Coal (5)
        self.assertTrue(bar["possible"])
        self.assertEqual((bar["output_total"]["text"], bar["input_total"]["text"], bar["difference"]["text"]),
                         ("29", "11", "+18"))
        self.assertEqual(bar["currency"]["name"], "Gold Pieces")
        potato = self.derived("FarmingRecipe", "Potato")["value"]  # 50 Potatoes (2 each) from 3 seeds (1 each)
        self.assertEqual((potato["output_total"]["value"], potato["input_total"]["value"]), (100, 3))

    def test_sale_value_totals_match_the_items_stated_sale_values(self):
        checked = 0
        for row in server.q("SELECT uid FROM objects WHERE type IN ('ArtisanRecipe','CookingRecipe','HerbloreRecipe')"):
            v = self.worked_out(row["uid"])["value"]
            if not v["possible"]:
                continue
            for side, total in (("outputs", "output_total"), ("inputs", "input_total")):
                want = 0
                for r in v[side]:
                    sale = server.q1("SELECT sells_for_quantity FROM items WHERE object_uid=?", r["thing"]["uid"])
                    want += r["quantity"] * sale["sells_for_quantity"]
                self.assertAlmostEqual(v[total]["value"], want)
            checked += 1
        self.assertGreater(checked, 900)

    def test_a_comparison_that_cannot_be_made_says_why(self):
        log = self.derived("FiremakingRecipe", "NormalLog")["value"]
        self.assertFalse(log["possible"])
        self.assertNotIn("output_total", log)
        self.assertIn("Ash is given only by chance (25%)", log["reason"])
        tree = server.q1("""SELECT id FROM objects WHERE type='FarmingRecipe'
                            AND json_extract(json, '$.Product.Quantity')=0""")["id"]
        self.assertIn("quantity of 0", self.derived("FarmingRecipe", tree)["value"]["reason"])

    def test_the_page_carries_what_the_module_works_out(self):
        uid = server.q1("SELECT uid FROM objects WHERE type='FiremakingRecipe' AND id='NormalLog'")["uid"]
        self.assertEqual(server.api_object(uid)["derived"], self.worked_out(uid))

    def test_things_that_are_not_recipes_have_nothing_worked_out(self):
        self.assertIsNone(self.derived("Item", "SteelBar"))
        self.assertIsNone(self.derived("Enemy", "Golbin"))


if __name__ == "__main__":
    unittest.main()
