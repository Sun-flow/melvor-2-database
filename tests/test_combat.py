"""Stat blocks show the numbers in the data file, grouped as the game groups them."""
import json
import os
import unittest

from m2db import combat, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


class StatTextTest(unittest.TestCase):
    def test_a_value_follows_the_stats_own_number_format(self):
        self.assertEqual(combat.stat_text(2700, "{0:intervaltime:}"), "2.7s")
        self.assertEqual(combat.stat_text(1766, "{0:N0}"), "1,766")
        self.assertEqual(combat.stat_text(0.03, "{0:P0}"), "3%")
        self.assertEqual(combat.stat_text(-12, "{0:N0}"), "-12")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class CombatPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def combat_of(self, type_name, ident):
        uid = server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)["uid"]
        return server.api_object(uid)["combat"]

    def cells(self, block, group):
        return {c["short"]: c for g in block["groups"] if g["key"] == group for c in g["stats"]}

    def test_a_weapon_shows_the_stats_written_in_the_data(self):
        c = self.combat_of("Item", "CopperSword")
        melee = self.cells(c["stats"], "MeleeAttackBonus")
        self.assertEqual([melee[k]["value"] for k in ("Stab", "Slash", "Crush", "Block")], [17, 27, 0, 34])
        self.assertFalse(melee["Crush"]["listed"])
        self.assertEqual(self.cells(c["stats"], "Weapon")["Turn Interval"]["text"], "2.7s")
        self.assertEqual(c["stats"]["power"][0]["value"], 308)
        self.assertEqual(c["weapon"]["type"]["name"], "Sword")
        self.assertEqual(c["equipment"]["type"]["name"], "Weapon")

    def test_a_group_with_nothing_listed_is_left_out(self):
        groups = [g["key"] for g in self.combat_of("Item", "CopperSword")["stats"]["groups"]]
        self.assertNotIn("MeleeEvasion", groups)
        self.assertNotIn("MagicAttackBonus", groups)

    def test_every_stat_an_item_or_monster_lists_is_placed(self):
        rows = server.q("SELECT uid FROM objects WHERE type IN ('Item', 'Enemy')")
        unplaced = {}
        for r in rows:
            c = server.api_object(r["uid"]).get("combat")
            if c and c.get("stats") and c["stats"]["unmatched"]:
                unplaced[r["uid"]] = c["stats"]["unmatched"]
        self.assertEqual(unplaced, {})

    def test_food_shows_its_healing(self):
        self.assertEqual(self.combat_of("Item", "Beef"), {"food": {"healing": 21}})

    def test_a_set_piece_names_its_set_and_the_bonus_threshold(self):
        sets = self.combat_of("Item", "AirWizardHat")["sets"]
        self.assertEqual(len(sets), 1)
        self.assertEqual(sets[0]["set"]["name"], "Air Wizard")
        self.assertEqual(len(sets[0]["items"]), 4)
        self.assertEqual(sets[0]["bonuses"][0]["item_count"], 3)
        self.assertEqual(len(sets[0]["bonuses"][0]["lines"]), 1)

    def test_special_attack_chances_and_the_remainder_add_to_one(self):
        attacks = self.combat_of("Enemy", "WillowTreant")["attacks"]
        self.assertEqual([a["attack"]["name"] for a in attacks["specials"]], ["Crushing Branches"])
        self.assertAlmostEqual(attacks["specials"][0]["chance"], 0.2)
        self.assertAlmostEqual(attacks["normal"]["chance"], 0.8)
        self.assertEqual(attacks["specials"][0]["hits"][0]["count"], 2)

    def test_a_monster_with_no_special_attack_always_uses_the_normal_one(self):
        attacks = self.combat_of("Enemy", "GreenSlime")["attacks"]
        self.assertEqual(attacks["specials"], [])
        self.assertEqual(attacks["normal"]["chance"], 1)


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class TriggeredEffectsTest(unittest.TestCase):
    """Effects applied through a trigger: shown on the thing that applies them and on the effect."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def combat_of(self, type_name, ident):
        uid = server.q1("SELECT uid FROM objects WHERE type=? AND id=?", type_name, ident)["uid"]
        return server.api_object(uid)["combat"]

    def test_every_combat_effect_entry_is_found_by_kind_of_holder(self):
        counts = {}
        for r in server.q("SELECT uid, type, json FROM objects WHERE json LIKE '%\"CombatEffect\": [{%'"):
            n = len(combat.triggered_effects(server.q, json.loads(r["json"])))
            counts[r["type"]] = counts.get(r["type"], 0) + n
        self.assertEqual(counts, {"Item": 85, "CombatPassive": 62, "Imbuement": 32, "AstrologyNode": 9,
                                  "CombatArea": 7, "Prayer": 3, "EquipmentSetBonus": 1})

    def test_each_effect_is_the_one_the_build_linked(self):
        # The effect a page names must be the thing the build's link at the same place names.
        checked = 0
        for r in server.q("SELECT uid, json, json_path FROM objects WHERE json LIKE '%\"CombatEffect\": [{%' OR type='Attack'"):
            raw = json.loads(r["json"])
            entries = combat.triggered_effects(server.q, raw)
            if "OnHitEffects" in raw:
                entries += combat.attack_detail(server.q, server.q1, "MelvorBase:" + raw["Id"])["effects"]
            for e in entries:
                suffix = ".Modifier.Effect.Data.Effect" if "CombatEffect" in e["path"] else ".Effect.Data.Effect"
                edge = server.q1("SELECT dst_uid FROM edges WHERE src_uid=? AND json_path=?", r["uid"], r["json_path"] + e["path"] + suffix)
                self.assertIsNotNone(edge, r["json_path"] + e["path"])
                self.assertEqual(e["effect"]["uid"], edge["dst_uid"], r["json_path"] + e["path"])
                checked += 1
        self.assertEqual(checked, 199 + 240)

    def test_a_passive_shows_the_effect_it_applies(self):
        e = self.combat_of("CombatPassive", "Stinger")["effects"]
        self.assertEqual(len(e), 1)
        self.assertEqual((e[0]["effect"]["name"], e[0]["trigger"], e[0]["chance"], e[0]["side"], e[0]["applies_to"]),
                         ("Sting", "On hit", 0.3, "enemy", "Target"))

    def test_imbuement_item_and_prayer_effects(self):
        imb = self.combat_of("Imbuement", "SuffocateI")["effects"][0]
        self.assertEqual((imb["effect"]["name"], imb["trigger"], imb["chance"]), ("Suffocate", "On first hit", 0.1))
        self.assertEqual(imb["settings"], [{"key": "StacksToAdd", "label": "Stacks added", "value": 1}])
        jar = self.combat_of("Item", "SkullButterflyinaJar")["effects"][0]
        self.assertEqual((jar["effect"]["name"], jar["trigger"], jar["chance"], jar["side"]), ("Poison", "When hit", 0.05, "player"))
        prayer = self.combat_of("Prayer", "PowerfulStrength")["effects"][0]
        self.assertEqual((prayer["effect"]["name"], prayer["settings"][0]["value"]), ("Stun", 1))
        area = self.combat_of("CombatArea", "SlimeForest")["effects"][0]
        self.assertEqual((area["effect"]["name"], area["trigger"], area["applies_to"]), ("Ensnared", "On attack", "Self"))

    def test_a_set_shows_its_effect_under_its_threshold(self):
        uid = server.q1("SELECT uid FROM objects WHERE type='EquipmentSetBonus' AND name='Drowned Wizard'")["uid"]
        t = server.api_object(uid)["combat"]["set_effects"]
        self.assertEqual(t[0]["effects"][0]["effect"]["name"], "Slowed")
        self.assertIsNotNone(t[0]["item_count"])

    def test_no_monster_passive_is_shown_as_a_bare_name(self):
        bare = []
        for r in server.q("SELECT uid, name FROM objects WHERE type='Enemy' AND json LIKE '%\"Passives\": [\"%'"):
            for p in server.api_object(r["uid"])["combat"]["passives"]:
                if not p["lines"] and not p["effects"]:
                    bare.append((r["name"], p["passive"]["name"]))
        self.assertEqual(bare, [])

    def test_an_effect_page_lists_what_applies_it(self):
        bleed = server.q1("SELECT uid FROM objects WHERE type='DamageOverTimeEffect' AND id='Bleed'")["uid"]
        groups = {g["type"]: g["rows"] for g in server.api_object(bleed)["combat"]["applied_by"]}
        cuts = [r for r in groups["Attack"] if r["thing"]["name"] == "Slicing Cuts"]
        self.assertEqual((cuts[0]["when"], cuts[0]["chance"]), ("On hit", 0.3))
        self.assertIn("Mangrove Mantis", [u["name"] for u in cuts[0]["users"]])
        burn = server.q1("SELECT uid FROM objects WHERE type='DamageOverTimeEffect' AND id='Burn'")["uid"]
        counts = {g["type"]: len(g["rows"]) for g in server.api_object(burn)["combat"]["applied_by"]}
        self.assertEqual(counts, {"Attack": 14, "CombatPassive": 4, "Imbuement": 4, "CombatArea": 1})

    def test_an_attack_page_shows_its_hits_and_users(self):
        c = self.combat_of("Attack", "SlicingCuts")
        self.assertEqual(c["attack"]["hits"][0]["count"], 2)
        self.assertEqual(c["attack"]["effects"][0]["effect"]["name"], "Bleed")
        self.assertIsNotNone(c["attack"]["effects"][0]["effect"]["uid"])
        users = {r["name"]: r["chance"] for g in c["attack_users"] for r in g["rows"]}
        self.assertEqual(users, {"Mangrove Mantis": 0.2})

    def test_a_spell_shows_its_stats_and_attack(self):
        c = self.combat_of("MagicSpell", "Gust")
        cells = {s["name"]: s["value"] for g in c["stats"]["groups"] for s in g["stats"]}
        self.assertEqual(cells["Spell Max Hit"], 110)
        self.assertEqual(c["attack"]["hits"][0]["count"], 4)
        spells = [server.api_object(r["uid"])["combat"] for r in server.q("SELECT uid FROM objects WHERE type='MagicSpell'")]
        self.assertEqual(sum(1 for s in spells if s and s.get("stats")), 48)
        self.assertEqual(sum(1 for s in spells if s and s.get("attack")), 16)

    def test_an_effect_that_cannot_be_matched_keeps_its_name_without_a_link(self):
        hit = combat.effect_thing(server.q, {"Type": "MelvorBase:NoSuchKind", "Data": {"Effect": "MelvorBase:Bleed"}})
        self.assertEqual(hit, {"uid": None, "name": "Bleed"})

    def test_trigger_words_follow_the_data_names(self):
        self.assertEqual(combat.trigger_words(server.q, {"Type": "MelvorBase:AtStartOfFight", "Data": {}}), "At start of fight")
        self.assertEqual(combat.trigger_words(server.q, {"Type": "MelvorBase:WhenAttacked", "Data": {"Type": "WhenFirstHit"}}),
                         "When first hit")
        food = {"Type": "MelvorBase:FoodEaten", "Data": {"Food": {"Entity": "MelvorBase:Combat", "Component": "Food"}, "IsAutoEat": True}}
        self.assertEqual(combat.trigger_words(server.q, food), "Food eaten, is auto eat")


if __name__ == "__main__":
    unittest.main()
