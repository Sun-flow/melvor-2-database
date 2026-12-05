"""Comparison tables hold exactly the figures each thing's own stat block shows."""
import collections
import json
import os
import unittest

from m2db import categories, combat, compare, server, tables, views

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class CompareTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.cats = categories.build(server.q)
        cls.data = compare.build(server.q, categories.of_items(cls.cats), kinds=categories.main_kinds(cls.cats))
        cls.by_key = {g["key"]: g for g in cls.data["groups"]}
        cls.raw = {r["uid"]: json.loads(r["json"]) for r in
                   server.q("SELECT uid, json FROM objects WHERE type IN ('Item', 'Enemy')")}

    def stats_node(self, uid):
        raw = self.raw[uid]
        if "Capabilities" in raw:
            return raw["Capabilities"]["MelvorBase:Equipment"]["Stats"]
        return raw.get("Stats")

    def row(self, key, name):
        return next(r for r in self.by_key[key]["rows"] if r["thing"]["name"] == name)

    def figure_groups(self):
        return [g for g in self.data["groups"] if g["family"] in ("slot", "weapon", "monster")]

    def test_every_figure_is_the_one_in_the_things_own_stat_block(self):
        checked = 0
        for g in self.figure_groups():
            cols = {c["key"]: c for c in g["columns"]}
            for r in g["rows"]:
                block = combat.stat_block(server.q, self.stats_node(r["thing"]["uid"])) or {"groups": [], "power": [], "protection": []}
                shown = {c["uid"]: c for grp in block["groups"] for c in grp["stats"] if c["listed"]}
                ratings = {("power", x["damage_type"]["uid"]): x["value"] for x in block["power"]}
                ratings.update({("protection", x["damage_type"]["uid"]): x["value"] for x in block["protection"]})
                mine = set()
                for key, cell in r["cells"].items():
                    col = cols[key]
                    if col["kind"] == "stat":
                        stat = shown[col["thing"]["uid"]]
                        self.assertEqual((cell["v"], cell["t"]), (stat["value"], stat["text"]), (g["key"], r["thing"]["name"], key))
                        mine.add(("stat", col["thing"]["uid"]))
                        checked += 1
                    elif col["kind"] == "rating":
                        self.assertEqual(cell["v"], ratings[(col["group"], col["thing"]["uid"])], (g["key"], r["thing"]["name"], key))
                        mine.add((col["group"], col["thing"]["uid"]))
                        checked += 1
                # Nothing the stat block lists is missing from the row.
                expected = {("stat", uid) for uid in shown} | set(ratings)
                self.assertEqual(mine, expected, (g["key"], r["thing"]["name"]))
        self.assertGreater(checked, 9000)

    def test_a_stat_the_data_leaves_out_is_blank_and_not_0(self):
        for g in self.figure_groups():
            for r in g["rows"]:
                listed = {x["Stat"] for x in (self.stats_node(r["thing"]["uid"]) or {}).get("Stats") or []}
                for col in g["columns"]:
                    if col["kind"] == "stat":
                        self.assertEqual(col["key"] in r["cells"], col["ref"] in listed, (g["key"], r["thing"]["name"], col["key"]))
        # Helmets state no Turn Interval, so the column is not there at all.
        self.assertNotIn("attack-interval", [c["key"] for c in self.by_key["slot-helmet"]["columns"]])
        self.assertNotIn("melee-strength-bonus", self.row("slot-helmet", "Adamant Helmet")["cells"])

    def test_a_0_the_data_states_is_shown(self):
        zeros = [(g["key"], r["thing"]["name"], k) for g in self.figure_groups() for r in g["rows"]
                 for k, c in r["cells"].items() if c["v"] == 0]
        stated = [(u, x["Stat"]) for u, raw in self.raw.items() if "Levels" in raw
                  for x in (raw.get("Stats") or {}).get("Stats") or [] if x.get("Value") == 0]
        self.assertEqual(len([z for z in zeros if z[0] == "monsters"]), len(stated))

    def test_every_column_is_stated_by_at_least_one_row(self):
        for g in self.data["groups"]:
            for col in g["columns"]:
                n = sum(1 for r in g["rows"] if col["key"] in r["cells"])
                self.assertEqual(n, col["count"], (g["key"], col["key"]))
                self.assertGreater(n, 0)
            self.assertTrue(any(c["default"] for c in g["columns"]) or not g["columns"], g["key"])

    def test_every_equipment_item_is_in_the_groups_its_slot_and_weapon_type_give(self):
        seen = collections.defaultdict(list)
        for g in self.data["groups"]:
            if g["family"] in ("slot", "weapon"):
                for r in g["rows"]:
                    seen[r["thing"]["uid"]].append(g["key"])
        names = {r["ref"]: r["name"] for r in server.q("SELECT ref, name FROM objects WHERE type IN ('EquipmentType', 'WeaponType')")}
        expected = {}
        for uid, raw in self.raw.items():
            caps = raw.get("Capabilities") or {}
            eq, weapon = caps.get("MelvorBase:Equipment"), caps.get("MelvorBase:Weapon")
            if isinstance(eq, dict):
                keys = ["slot-" + categories.kebab(names[eq["Type"]])]
                if isinstance(weapon, dict):
                    keys.append("weapon-" + categories.kebab(names[weapon["Type"]]))
                expected[uid] = sorted(keys)
        self.assertEqual(len(expected), 741)
        self.assertEqual({u: sorted(k) for u, k in seen.items()}, expected)

    def test_slot_and_weapon_groups_hold_the_same_items_as_their_item_categories(self):
        cats = {c["key"]: {i["uid"] for i in c["items"]} for c in self.cats["categories"]}
        for g in self.data["groups"]:
            if g["category_key"]:
                self.assertEqual({r["thing"]["uid"] for r in g["rows"]}, cats[g["category_key"]], g["key"])
        self.assertEqual(self.by_key["slot-weapon"]["count"], 218)
        self.assertEqual(self.by_key["food"]["category_key"], "use-food")

    def test_every_monster_is_compared_once_with_its_stated_levels(self):
        rows = self.by_key["monsters"]["rows"]
        self.assertEqual(sorted(r["thing"]["uid"] for r in rows), sorted(u for u, raw in self.raw.items() if "Levels" in raw))
        for r in rows:
            levels = {x["Key"].split(":")[-1]: x["Value"] for x in self.raw[r["thing"]["uid"]]["Levels"]}
            got = {k[len("level-"):]: c["v"] for k, c in r["cells"].items() if k.startswith("level-")}
            self.assertEqual(got, {categories.kebab(k): v for k, v in levels.items()})
        golbin = self.row("monsters", "Golbin")
        self.assertEqual(golbin["cells"]["level-hitpoints"]["t"], "2")
        self.assertIn("Golbin Forest", golbin["cells"]["areas"]["t"])
        self.assertIn("combat-areas", golbin["picks"]["area-category"])
        nowhere = [r for r in rows if "areas" not in r["cells"]]
        self.assertTrue(nowhere)
        self.assertTrue(all(r["picks"]["area-category"] == ["none"] for r in nowhere))

    def test_every_figure_column_names_a_figure_the_data_states(self):
        # No derived rating (accuracy, max hit, chance to hit, combat level): a stat column is a
        # CombatStat, a rating column a DamageType, a level column a key of a monster's Levels.
        stats = {r["uid"] for r in server.q("SELECT uid FROM objects WHERE type='CombatStat'")}
        damage = {r["uid"] for r in server.q("SELECT uid FROM objects WHERE type='DamageType'")}
        level_keys = {x["Key"].split(":")[-1] for raw in self.raw.values() for x in raw.get("Levels") or []}
        bonus_kinds = {b["key"] for b in server.api_bonuses({})["bonuses"]}
        for g in self.data["groups"]:
            for c in g["columns"]:
                if c["kind"] == "stat":
                    self.assertIn(c["thing"]["uid"], stats)
                elif c["kind"] == "rating":
                    self.assertIn(c["thing"]["uid"], damage)
                elif c["kind"] == "level":
                    self.assertIn(c["ref"], level_keys)
                elif c["kind"] == "bonus":
                    self.assertIn(c["bonus"], bonus_kinds)
                else:
                    self.assertIn(c["kind"], ("text", "number", "lines"), (g["key"], c["key"]))

    def test_weapon_figures_and_levels_needed(self):
        sword = self.row("weapon-sword", "Copper Sword")
        self.assertEqual(sword["cells"]["attack-interval"], {"v": 2700, "t": "2.7s"})
        self.assertEqual(sword["cells"]["power-normal"]["v"], 308)
        self.assertEqual([(n["name"], n["level"]) for n in sword["needs"]], [("Attack", 10)])
        bow = self.row("weapon-bow", "Bandit Bow")
        self.assertEqual(bow["cells"]["special-attack"]["t"], "Double Shot")
        # Every bow uses arrows, so that column says nothing to compare and is left out.
        self.assertNotIn("uses-ammo", [c["key"] for c in self.by_key["weapon-bow"]["columns"]])
        self.assertIn("weapon-type", [c["key"] for c in self.by_key["slot-weapon"]["columns"]])

    def test_levels_needed_are_the_items_level_requirements(self):
        for g in self.data["groups"]:
            if g["family"] != "slot":
                continue
            for r in g["rows"]:
                reqs = server.q("""SELECT entity, level FROM requirements WHERE object_uid=? AND type='Level'
                                   AND json_path LIKE ?""", r["thing"]["uid"], "%['MelvorBase:Equipment'].Requirements%")
                self.assertEqual(sorted((n["entity"], n["level"]) for n in r["needs"]), sorted((x["entity"], x["level"]) for x in reqs))
                self.assertEqual(sorted(r["picks"]["needs"]), sorted({n["key"] for n in r["needs"]}) or ["none"])

    def test_food_heals_what_its_data_states(self):
        rows = self.by_key["food"]["rows"]
        self.assertEqual(len(rows), 57)
        for r in rows:
            food = self.raw[r["thing"]["uid"]]["Capabilities"]["MelvorBase:Food"]
            self.assertEqual(r["cells"]["heals"]["v"], food["BaseHealing"])

    # --- Items by the skill they boost ---

    def boost_rows(self, eid, uid):
        from tests.test_tables import bonus_rows
        return bonus_rows(eid, uid)

    def test_a_skills_comparison_has_a_row_per_item_that_boosts_it(self):
        found = tables.item_boosts(server.q, server.summary, server.entity_name, server.api_item_guide)
        groups = [g for g in self.data["groups"] if g["family"] == "boosts"]
        self.assertEqual({g["skill"] for g in groups}, set(found))
        for g in groups:
            uids = [r["thing"]["uid"] for r in g["rows"]]
            self.assertEqual(len(uids), len(set(uids)), g["key"])
            self.assertEqual(set(uids), {r["thing"]["uid"] for r in found[g["skill"]]["rows"]}, g["key"])
        mining = self.by_key["boosts-mining"]
        self.assertEqual(mining["count"], 30)
        self.assertEqual(mining["category_key"], "boosts-mining")
        self.assertEqual(mining["columns"][0]["label"], "Used as")

    def test_a_bonus_column_holds_the_figure_of_the_items_own_bonus(self):
        mining = self.by_key["boosts-mining"]
        cols = {c["label"]: c["key"] for c in mining["columns"]}
        body = self.row("boosts-mining", "Elite Mining Body")
        ore = cols["Increase rock break chance %: Ore Vein"]
        gem = cols["Increase rock break chance %: Gem Vein"]
        rows = self.boost_rows("MelvorBase:Mining", body["thing"]["uid"])
        by_category = {json.loads(r["context"]).get("Category"): r for r in rows if r["stat_name"] == "PercentIncreaseRockBreakChance"}
        self.assertEqual(body["cells"][ore], {"v": by_category["MelvorBase:Ore"]["value"], "t": "8%"})
        self.assertEqual(body["cells"][gem], {"v": by_category["MelvorBase:Gem"]["value"], "t": "6%"})
        self.assertEqual(self.row("boosts-mining", "Ancient Stone Splint")["cells"][cols["Interval"]]["t"], "-0.1s")
        self.assertEqual(self.row("boosts-mining", "Essence Imbued Pickaxe")["cells"][cols["Essence item chance"]]["t"], "+5%")

    def test_no_two_bonuses_of_an_item_share_a_cell(self):
        # Every bonus row is its own cell, and each cell's figure is written as its sentence writes it.
        for g in self.data["groups"]:
            if g["family"] != "boosts":
                continue
            bonus_cols = {c["key"] for c in g["columns"] if c["kind"] == "bonus"}
            for r in g["rows"]:
                rows = self.boost_rows(g["skill"], r["thing"]["uid"])
                cells = [c for k, c in r["cells"].items() if k in bonus_cols]
                self.assertEqual(len(cells), len(rows), (g["key"], r["thing"]["name"]))
                self.assertEqual(sorted(c["v"] for c in cells), sorted(x["value"] for x in rows), (g["key"], r["thing"]["name"]))
                for c in cells:
                    self.assertTrue(any(x["description"].startswith(c["t"]) or (" " + c["t"]) in x["description"] for x in rows),
                                    (g["key"], r["thing"]["name"], c["t"]))
        # A hunting trap's bonus on a failed trap is kept apart from the same bonus on a trap.
        cols = {c["key"]: c["label"] for c in self.by_key["boosts-hunting"]["columns"]}
        box = {cols[k]: c["t"] for k, c in self.row("boosts-hunting", "Black Spirit Box")["cells"].items()}
        self.assertEqual(box["Trapping success chance: Trap bonuses"], "+8%")
        self.assertEqual(box["Trapping success chance: Fail bonuses"], "+3%")

    def test_combats_comparison_names_the_skills_each_items_bonuses_name(self):
        combat = self.by_key["boosts-combat"]
        self.assertEqual(combat["count"], 312)
        self.assertEqual([c["label"] for c in combat["columns"][:2]], ["Used as", "Boosts"])
        self.assertEqual(self.row("boosts-combat", "Super Melee Potion P2-A")["cells"]["skills"]["t"],
                         "Attack, Strength, Generic combat boosts")
        self.assertEqual(sorted(self.row("boosts-combat", "Gold Diamond Amulet")["picks"]["skills"]), ["prayer"])
        pick = next(p for p in combat["picks"] if p["key"] == "skills")
        self.assertEqual({o["label"]: o["count"] for o in pick["options"]},
                         {"Attack": 9, "Strength": 10, "Defence": 2, "Ranged": 18, "Magic": 44, "Prayer": 9, "Generic combat boosts": 262})
        self.assertEqual(self.by_key["boosts-magic"]["count"], 44)
        self.assertNotIn("skills", {c["key"] for c in self.by_key["boosts-magic"]["columns"]})

    def test_the_combat_skills_comparisons_are_children_of_combats(self):
        boosting = [g for g in self.data["groups"] if g["family"] == "boosts"]
        self.assertEqual({g["skill_name"] for g in boosting if g["parent"]},
                         {"Attack", "Strength", "Defence", "Ranged", "Magic", "Prayer"})
        self.assertTrue(all(g["parent"]["key"] == "boosts-combat" for g in boosting if g["parent"]))
        combat_g = self.by_key["boosts-combat"]
        self.assertIsNone(combat_g["parent"])
        self.assertEqual([(k["skill_name"], k["count"]) for k in combat_g["children"]],
                         [("Attack", 9), ("Strength", 10), ("Defence", 2), ("Ranged", 18), ("Magic", 44), ("Prayer", 9)])
        self.assertEqual([g["key"] for g in boosting if g["children"]], ["boosts-combat"])
        rows = {r["thing"]["uid"] for r in combat_g["rows"]}
        for g in boosting:
            if g["parent"]:
                self.assertLessEqual({r["thing"]["uid"] for r in g["rows"]}, rows, g["key"])

    # --- Items by the skill or system they are found in or used in ---

    def relation_groups(self):
        return [g for g in self.data["groups"] if g["family"] in ("found", "used")]

    def test_a_found_in_or_used_in_comparison_has_exactly_its_categorys_items(self):
        cats = {c["key"]: c for c in self.cats["categories"] if c["family"] in ("found", "used")}
        groups = {g["key"]: g for g in self.relation_groups()}
        self.assertEqual(set(groups), set(cats))
        for key, g in groups.items():
            uids = [r["thing"]["uid"] for r in g["rows"]]
            self.assertEqual(len(uids), len(set(uids)), key)
            self.assertEqual(set(uids), {i["uid"] for i in cats[key]["items"]}, key)
            self.assertEqual(g["category_key"], key)
            self.assertEqual(g["family"], cats[key]["family"])
            self.assertEqual(g["basis"], cats[key]["basis"])
        self.assertEqual(self.by_key["found-crafting"]["label"], "Items found in Crafting")
        self.assertEqual(self.by_key["used-runecrafting"]["label"], "Items used in Runecrafting")

    def test_a_found_in_row_reads_the_items_sources_in_that_skill(self):
        orb = self.row("found-crafting", "Unpowered Orb")
        guide = server.api_item_guide(orb["thing"]["uid"])
        self.assertIn("Crafting level 5: Unpowered Orb from 3 × Molten Glass", [h["text"] for h in guide["headline"]])
        self.assertEqual(orb["cells"]["level"], {"v": 5, "t": "5"})
        self.assertEqual(orb["cells"]["sources"]["v"], 1)
        # Recipes have no chance column on the item page, so Crafting has no Best chance column.
        self.assertNotIn("best-chance", {c["key"] for c in self.by_key["found-crafting"]["columns"]})
        # Thieving does: the best of the item's Thieving chances, written as its page writes it.
        stolen = self.row("found-thieving", "Unpowered Orb")
        best = max(o["chance_estimate"] for grp in guide["groups"] if grp["key"] == "thieving" for o in grp["options"])
        self.assertEqual(stolen["cells"]["best-chance"], {"v": best, "t": "8.4%"})
        self.assertEqual(stolen["cells"]["level"]["v"],
                         min(o["level"] for grp in guide["groups"] if grp["key"] == "thieving" for o in grp["options"]))
        lettuce = self.row("found-farming", "Lettuce")
        self.assertEqual(lettuce["cells"]["level"], {"v": 15, "t": "15"})

    def used_in(self, uid, entity):
        rows = [r for grp in server.api_item_uses(uid)["groups"] for r in grp["rows"]
                if r["role"] == "consume" and r["activity"] == entity]
        levels = [server.own_level(r["uid"], entity) for r in rows]
        return {r["uid"] for r in rows}, min(lv for lv in levels if lv is not None)

    def test_a_used_in_row_reads_what_uses_the_item_up_in_that_skill(self):
        for key, name, entity in (("used-runecrafting", "Unpowered Orb", "MelvorBase:Runecrafting"),
                                  ("used-cooking", "Lettuce", "MelvorBase:Cooking")):
            r = self.row(key, name)
            things, level = self.used_in(r["thing"]["uid"], entity)
            self.assertTrue(things, key)
            self.assertEqual(r["cells"]["uses"]["v"], len(things), key)
            self.assertEqual(r["cells"]["level"]["v"], level, key)
        self.assertEqual(self.row("used-cooking", "Lettuce")["cells"]["level"]["v"], 15)

    def words(self, cell):
        return ["".join(p["t"] for p in line) for line in cell["lines"]]

    def test_a_found_in_row_lists_its_sources_in_that_skill(self):
        # Combat: the monster, where it is fought and its chance per kill, as the item page words it.
        sword = self.row("found-combat", "Adamant 2H Sword")["cells"]["source-list"]
        self.assertEqual(self.words(sword), ["Wyvern in Dragon's Pass, 8.1% per kill",
                                             "Dire Wolf in Towering Divide, 6.1% per kill"])
        self.assertNotIn("more", sword)
        self.assertTrue(all(line[0].get("uid") for line in sword["lines"]))
        # A recipe skill: the recipe line with its level, the same words as the item page's headline.
        orb = self.row("found-crafting", "Unpowered Orb")["cells"]["source-list"]
        self.assertEqual(self.words(orb), ["Crafting level 5: Unpowered Orb from 3 × Molten Glass"])
        # Only the sources in the comparison's skill: Thieving's lines name no recipe.
        stolen = self.row("found-thieving", "Unpowered Orb")["cells"]["source-list"]
        self.assertEqual(self.words(stolen), ["Thieving level 50: Archivist, 8.4% per action",
                                              "Thieving level 17: Craftsman, 0.42% per action"])
        # Past the limit: the first lines, then how many more.
        bone = self.row("found-combat", "Bone")["cells"]
        self.assertEqual(len(bone["source-list"]["lines"]), tables.SOURCE_LINES)
        self.assertEqual(bone["source-list"]["more"], bone["sources"]["v"] - tables.SOURCE_LINES)
        self.assertEqual(bone["source-list"]["v"], bone["sources"]["v"])
        # The filter text holds every line, the ones past the limit too.
        self.assertEqual(bone["source-list"]["t"].count(";"), bone["sources"]["v"] - 1)
        # A container's contents are found where the container is got: Lettuce Seed from a Bird Nest.
        self.assertEqual(self.words(self.row("found-woodcutting", "Lettuce Seed")["cells"]["source-list"])[0][:11],
                         "Bird Nest, ")
        for g in self.relation_groups():
            count, listed = ("sources", "source-list") if g["family"] == "found" else ("uses", "use-list")
            for r in g["rows"]:
                if count in r["cells"]:
                    self.assertEqual(r["cells"][listed]["v"], r["cells"][count]["v"], (g["key"], r["thing"]["name"]))

    def test_a_used_in_row_lists_what_uses_the_item_up_in_that_skill(self):
        rune = self.row("used-runecrafting", "Air Rune")["cells"]
        self.assertEqual(self.words(rune["use-list"]), ["Runecrafting level 45: Air Battlestaff",
                                                        "Runecrafting level 35: Air Battlewand",
                                                        "Runecrafting level 90: Air Fury Staff"])
        self.assertEqual(rune["use-list"]["more"], rune["uses"]["v"] - 3)
        # Spells are filed under Combat in the data and need a Magic level: they are Magic's uses.
        magic = self.row("used-magic", "Air Rune")["cells"]
        self.assertEqual(magic["uses"]["v"], 20)
        self.assertEqual(magic["level"]["v"], 1)
        self.assertIn("Magic level 1: Air Strike", self.words(magic["use-list"]) + magic["use-list"]["t"].split("; "))
        # A list column (the pages leave it out of the sort choices; its count column sorts).
        self.assertEqual(next(c for c in self.by_key["found-combat"]["columns"] if c["key"] == "source-list")["kind"], "lines")

    def test_sells_for_is_the_items_own_sale_value(self):
        checked = 0
        for g in self.relation_groups():
            for r in g["rows"]:
                sells = self.raw[r["thing"]["uid"]].get("SellsFor") or {}
                if sells.get("Quantity") is None:
                    self.assertNotIn("sells-for", r["cells"], (g["key"], r["thing"]["name"]))
                    continue
                self.assertEqual(sells["Currency"], "MelvorBase:GoldPieces")
                self.assertEqual(r["cells"]["sells-for"]["v"], sells["Quantity"], (g["key"], r["thing"]["name"]))
                checked += 1
        self.assertGreater(checked, 3000)
        self.assertEqual(self.row("found-crafting", "Unpowered Orb")["cells"]["sells-for"]["t"], "9")
        sells = next(c for c in self.by_key["found-crafting"]["columns"] if c["key"] == "sells-for")
        self.assertEqual(sells["label"], "Sells for (Gold Pieces)")

    def test_an_item_tagged_with_no_source_or_use_there_has_blank_cells(self):
        for g in self.relation_groups():
            count = "sources" if g["family"] == "found" else "uses"
            blank = [r for r in g["rows"] if count not in r["cells"]]
            self.assertEqual(g["unmatched"], len(blank), g["key"])
            for r in blank:   # no figure about the skill without a source or use behind it
                self.assertEqual(set(r["cells"]) - {"sells-for"}, set(), (g["key"], r["thing"]["name"]))
        self.assertEqual(self.by_key["used-magic"]["unmatched"], 0)
        self.assertEqual(self.by_key["found-crafting"]["unmatched"], 0)

    def test_uses_read_from_bait_traps_compost_and_toolbelt_slots(self):
        # Fishing bait: the item's FishingBait capability, its bonuses Fishing's.
        self.assertEqual(self.words(self.row("used-fishing", "Basic Bait")["cells"]["use-list"]), ["Fishing bait"])
        # Hunting bait: the animals whose PreferredBait it is, at their Hunting level.
        self.assertIn("Hunting level 27: Scamp Toad", self.words(self.row("used-hunting", "Basic Bait")["cells"]["use-list"]))
        # A trap: the trap type its HuntingTrap capability names.
        self.assertEqual(self.words(self.row("used-hunting", "Basic Snare")["cells"]["use-list"]), ["Snare"])
        self.assertEqual(self.words(self.row("used-farming", "Compost")["cells"]["use-list"]), ["Compost"])
        self.assertEqual(self.words(self.row("used-herblore", "Geode Dust")["cells"]["use-list"]), ["Herblore Catalyst"])
        # Quest content: a recipe shown while a quest step is active.
        self.assertIn("sources", self.row("found-quests", "Climbing Hook")["cells"])
        # A monster listed by Slayer is fought in Combat.
        self.assertIn("Glowing Eel", self.row("found-combat", "Dragon Defender")["cells"]["source-list"]["t"])

    # --- Found in and Used in: sections by kind of item, and by where the items come from ---

    def test_every_item_is_in_exactly_one_section_and_one_kind(self):
        kinds = categories.main_kinds(self.cats)
        for g in self.relation_groups():
            sections = {s["key"]: s for s in g["sections"]}
            self.assertEqual(sum(s["count"] for s in g["sections"]), g["count"], g["key"])
            for s in g["sections"]:
                self.assertEqual(s["count"], sum(1 for r in g["rows"] if r["section"] == s["key"]), (g["key"], s["key"]))
                if s["groups"]:
                    self.assertEqual(sum(k["count"] for k in s["groups"]), s["count"], (g["key"], s["key"]))
            for r in g["rows"]:
                self.assertIn(r["section"], sections, (g["key"], r["thing"]["name"]))
                kind = kinds.get(r["thing"]["uid"])
                if r["section"] == compare.UNSOURCED:
                    self.assertIsNone(r["kind"])
                elif kind:   # the item's kind, in the section of that kind's family
                    self.assertEqual((r["section"], r["kind"]), (kind["family"], kind["key"]), (g["key"], r["thing"]["name"]))
                else:
                    self.assertEqual((r["section"], r["kind"]), (compare.OTHER_KIND, None), (g["key"], r["thing"]["name"]))

    def test_the_unsourced_section_holds_exactly_the_items_with_no_source_or_use_there(self):
        for g in self.relation_groups():
            count = "sources" if g["family"] == "found" else "uses"
            blank = {r["thing"]["uid"] for r in g["rows"] if count not in r["cells"]}
            listed = {r["thing"]["uid"] for r in g["rows"] if r["section"] == compare.UNSOURCED}
            self.assertEqual(listed, blank, g["key"])
            if blank:
                self.assertEqual(g["sections"][-1]["key"], compare.UNSOURCED, g["key"])
        # The section's words say what the explorer matched, not what the game holds.
        for d in (views.FOUND_IN, views.USED_IN):
            label = d["sections"]["unsourced"]["label"].format(name="Combat")
            self.assertIn("the explorer has not matched", label)
            self.assertNotIn("game's data", label)
        self.assertEqual(sum(g["unmatched"] for g in self.relation_groups()), 0)

    def test_sections_follow_the_item_categories_page(self):
        order = {c["key"]: i for i, c in enumerate(self.cats["categories"])}
        families = [f for f, _, _ in categories.FAMILIES]
        for g in self.relation_groups():
            keys = [s["key"] for s in g["sections"]]
            kinds = [k for k in keys if k not in (compare.OTHER_KIND, compare.UNSOURCED)]
            self.assertEqual(kinds, sorted(kinds, key=families.index), g["key"])
            self.assertEqual(keys[len(kinds):], [k for k in (compare.OTHER_KIND, compare.UNSOURCED) if k in keys], g["key"])
            for s in g["sections"]:
                ranks = [order[k["key"]] for k in s["groups"]]
                self.assertEqual(ranks, sorted(ranks), (g["key"], s["key"]))
        self.assertEqual([s["label"] for s in self.by_key["found-combat"]["sections"]][:5],
                         ["Equipment by slot", "Toolbelt items by slot", "Made by recipe group", "By what an item does", "By kind"])

    def test_an_items_section_is_its_first_kind_category(self):
        sword = self.row("found-combat", "Adamant 2H Sword")
        self.assertEqual((sword["section"], sword["kind"]), ("slot", "slot-weapon"))
        bone = self.row("found-combat", "Bone")
        self.assertEqual((bone["section"], bone["kind"]), ("use", "use-buriable-items"))
        weapons = next(k for s in self.by_key["found-combat"]["sections"] for k in s["groups"] if k["key"] == "slot-weapon")
        self.assertEqual((weapons["label"], weapons["path"]), ("Weapon", "category/slot-weapon"))

    def test_the_count_and_best_chance_are_kept_but_not_shown_at_first(self):
        cols = {c["key"]: c for c in self.by_key["found-combat"]["columns"]}
        self.assertEqual([k for k, c in cols.items() if c["default"]], ["source-list", "sells-for"])
        self.assertFalse(cols["sources"]["default"])
        self.assertFalse(cols["best-chance"]["default"])
        thieving = [c["key"] for c in self.by_key["found-thieving"]["columns"] if c["default"]]
        self.assertEqual(thieving, ["level", "source-list", "sells-for"])

    def test_by_source_lists_what_each_source_gives(self):
        b = self.by_key["found-combat"]["by_source"]
        self.assertTrue(b["places"])
        place = next(s for s in b["sections"] if s["thing"]["name"] == "Dragon's Pass")
        wyvern = next(s for s in place["sources"] if s["thing"]["name"] == "Wyvern")
        sword = next(r for r in wyvern["rows"] if r["thing"]["name"] == "Adamant 2H Sword")
        self.assertEqual("".join(p["t"] for p in sword["parts"]), "8.1% per kill")
        chances = [r["v"] for r in wyvern["rows"]]
        self.assertEqual(chances, sorted(chances, reverse=True))
        # The same rows regrouped: every item and source of the comparison, under each place of the source.
        rows = self.by_key["found-combat"]["rows"]
        sword_sources = {s["thing"]["name"] for x in b["sections"] for s in x["sources"]
                         for r in s["rows"] if r["thing"]["name"] == "Adamant 2H Sword"}
        self.assertEqual(sword_sources, {"Wyvern", "Dire Wolf"})
        pairs = {(r["thing"]["uid"], s["thing"]["uid"]) for x in b["sections"] for s in x["sources"] for r in s["rows"]}
        self.assertEqual(len({p[0] for p in pairs}), sum(1 for r in rows if "sources" in r["cells"]))
        # A source with no place of its own (a dungeon's reward) sits with the dungeon.
        self.assertTrue(all(x["thing"] for x in b["sections"]))
        # Offered only where most sources give more than one of the items.
        self.assertIsNone(self.by_key["found-crafting"]["by_source"])
        self.assertFalse(self.by_key["found-thieving"]["by_source"]["places"])


if __name__ == "__main__":
    unittest.main()
