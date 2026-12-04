"""The tags table holds the same memberships as the tables and rules it is made from."""
import collections
import os
import unittest

import json

from m2db import boosts, categories, server, tables, tags, views

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")

# Rows per relation in the current game data. A game update changes these; check the new
# counts against the source tables before pinning them again.
COUNTS = {
    "type": 10948, "owned_by": 8726, "about": 42, "listed_by": 8525, "found_in": 2639, "used_in": 1005,
    "boosts": 785, "gives_bonus": 2598,
    "unlocked_by.level": 3361, "unlocked_by.astrology_node": 16, "unlocked_by.shop_purchase": 289,
    "unlocked_by.guild_rank": 227, "unlocked_by.toolbelt": 28, "unlocked_by.statistic": 227,
    "unlocked_by.quest_complete": 30, "unlocked_by.species": 7, "unlocked_by.quest_step": 36,
    "unlocked_by.combat_style": 1, "unlocked_by.technique": 19, "unlocked_by.equipped": 25,
    "unlocked_by.farming_recipe": 2,
    "shown_when.quest_step": 146, "shown_when.quest_complete": 10, "shown_when.demo": 1, "shown_when.level": 1,
    "shown_when.shop_purchase": 10,
    "feature_needs.guild_rank": 17, "feature_needs.shop_purchase": 87, "feature_needs.level": 53,
    "feature_needs.technique_count": 4, "feature_needs.statistic": 20, "feature_needs.action_active": 23,
    "feature_needs.stance": 8, "feature_needs.combat_style": 2, "feature_needs.prayer_active": 1,
    "feature_needs.slayer_task": 1,
    "produces.craft": 1062, "produces.dungeon_reward": 14, "produces.event": 7, "produces.monster_drop": 794,
    "produces.open_container": 325, "produces.quest_reward": 52, "produces.reward_mode": 22, "produces.shop": 167,
    "produces.skill_action": 980, "produces.upgrade": 124,
    "uses_up.item": 3761, "references.item": 1250, "requires.item": 200, "costs.currency": 643,
    "gives.currency": 2054, "sells_for": 1811,
    "parent.category": 5074, "parent.subcategory": 1310, "parent.location": 106, "parent.potion_group": 155,
    "parent.book": 48, "element": 487, "equipment_slot": 741, "weapon_type": 218, "also_fills": 130,
    "fits_in_slot": 481, "slot_type": 190, "ammo_type": 50, "uses_ammo": 71, "located_in": 307,
    "heist_bonus_of": 12, "constellation": 48, "in_category": 5360, "level_cap": 5,
    # Quest and Mastery Guild goals (m2db.goals)
    "goal.kill": 534, "goal.gain_item": 122, "goal.cut": 50, "goal.mine": 77, "goal.make": 175, "goal.burn": 45,
    "goal.trap": 67, "goal.pickpocket": 4, "goal.clear": 1, "goal.complete_course": 3, "goal_while.technique": 28,
    "goal.observe": 3, "goal.plant": 3, "goal_while.major_nodes": 49, "goal_while.statistic": 640,
    "goal.tree_damage": 6, "goal_while.level": 150, "goal.instant_cut": 6, "goal.gain_item_value": 72,
    "goal.early_break": 6, "goal.fish": 69, "goal.harvest": 51, "goal.preserve": 51, "goal.skip_step": 6,
    "goal_while.pet_unlocked": 27, "goal.cook": 125, "goal_trigger.same_animal": 108, "goal.pet_animal": 6,
    "goal_while.animals_at_level": 6, "goal_while.rare_species": 5, "goal_while.collectables": 4,
    "goal_while.species": 2, "goal.trap_in": 35, "goal.pickpocket_type": 74, "goal_trigger.toolbelt": 4,
    "goal.brew": 168, "goal.complete_step": 86, "goal_while.technique_count": 5, "goal_while.shortcuts": 5,
    "goal_while.minor_nodes": 48, "goal.kill_in_time": 33, "goal_trigger.equipped": 140, "goal.damage_dealt": 182,
    "goal.big_hits": 34, "goal.apply_effect": 10, "goal.evade": 71, "goal.ward_negated": 9,
    "goal.hitpoints_stolen": 15, "goal.effect_damage": 15, "goal.auto_eat_healing": 17, "goal.spend": 51,
    "goal_condition.combat_level": 811, "goal_condition.combat_style": 490, "goal_condition.stance": 218,
    "goal_condition.armour": 16, "goal_condition.ward": 9, "goal_condition.slayer_task": 54,
    "goal_condition.prayer_cost": 40,
    # The Mastery Guild (m2db.guild)
    "points_required": 175, "base_points": 6, "follows_task": 1520, "guild_skill": 3367,
    # Combat stats, experience and time
    "stat": 9459, "power_rating": 416, "protection_rating": 526, "number_format": 26,
    "enemy_level": 1152, "heals": 57, "experience": 1453, "interval": 2178,
}


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class TagsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.cats = categories.build(server.q)["categories"]

    def members(self, rel, column="target_text", extra=""):
        out = collections.defaultdict(set)
        for r in server.q(f"SELECT uid, {column} AS t FROM tags WHERE rel=? {extra}", rel):
            out[r["t"]].add(r["uid"])
        return dict(out)

    def uid(self, name, typ):
        return server.q1("SELECT uid FROM objects WHERE name=? AND type=? ORDER BY in_game DESC", name, typ)["uid"]

    def has(self, uid, rel, **where):
        sql = " AND ".join(f"{k}=?" for k in where)
        return bool(server.q(f"SELECT 1 FROM tags WHERE uid=? AND rel=? AND {sql}", uid, rel, *where.values()))

    def test_rows_per_relation(self):
        got = {r["rel"]: r["n"] for r in server.q("SELECT rel, count(*) AS n FROM tags GROUP BY rel")}
        self.assertEqual(got, COUNTS)

    def test_every_relation_is_registered_with_an_origin_and_a_basis(self):
        rels = {r["rel"]: r for r in server.q("SELECT * FROM relations")}
        self.assertEqual(set(rels), set(COUNTS))
        for r in rels.values():
            self.assertIn(r["origin"], ("game", "explorer"), r["rel"])
            self.assertTrue(r["label"] and r["reverse_label"] and r["basis"] and r["family"], r["rel"])
            self.assertIn(r["target_kind"], ("thing", "entity", "text", "thing+entity", "none"), r["rel"])
        self.assertEqual({r for r, x in rels.items() if x["origin"] == "explorer"}, {"boosts", "in_category", "guild_skill"})

    def test_each_row_sets_the_target_its_relation_names(self):
        # A goal names a thing only where its data does (any monster, a total): its target_uid may be NULL.
        for r in server.q("SELECT rel, target_kind, family FROM relations"):
            kind = r["target_kind"]
            if r["family"] == "goal":
                bad = server.q1("SELECT count(*) AS n FROM tags WHERE rel=? AND target_text IS NOT NULL", r["rel"])["n"]
                self.assertEqual(bad, 0, r["rel"])
                continue
            if kind == "none":
                bad = server.q1("""SELECT count(*) AS n FROM tags WHERE rel=? AND (value IS NULL OR target_uid IS NOT NULL
                                   OR target_entity IS NOT NULL OR target_text IS NOT NULL)""", r["rel"])["n"]
                self.assertEqual(bad, 0, r["rel"])
                continue
            need = {"thing+entity": "target_uid"}.get(kind) or tags.TARGET_COLUMNS[kind]
            unset = [c for c in tags.TARGET_COLUMNS.values() if c != need and not (kind == "thing+entity" and c == "target_entity")]
            bad = server.q1(f"""SELECT count(*) AS n FROM tags WHERE rel=? AND ({need} IS NULL
                                {''.join(f' OR {c} IS NOT NULL' for c in unset)})""", r["rel"])["n"]
            self.assertEqual(bad, 0, r["rel"])

    def test_every_tag_points_at_a_row_that_exists(self):
        for r in server.q("SELECT DISTINCT src_table FROM tags"):
            key = tags.SRC_KEYS.get(r["src_table"], "id")
            missing = server.q1(f"""SELECT count(*) AS n FROM tags t WHERE t.src_table=? AND NOT EXISTS
                                    (SELECT 1 FROM {r['src_table']} s WHERE s.{key}=t.src_id)""", r["src_table"])["n"]
            self.assertEqual(missing, 0, r["src_table"])
        self.assertEqual(server.q1("SELECT count(*) AS n FROM tags WHERE uid NOT IN (SELECT uid FROM objects)")["n"], 0)

    def test_in_game_is_copied_from_the_subject_and_the_target(self):
        self.assertEqual(server.q1("""SELECT count(*) AS n FROM tags t JOIN objects o ON o.uid=t.uid
                                      WHERE t.in_game IS NOT o.in_game""")["n"], 0)
        self.assertEqual(server.q1("""SELECT count(*) AS n FROM tags t LEFT JOIN objects o ON o.uid=t.target_uid
                                      WHERE t.target_in_game IS NOT o.in_game""")["n"], 0)

    def test_in_category_holds_every_category_s_items_in_the_game_or_not(self):
        # Categories take items whether they are in the game or not (Boosts only counts items in
        # the game); the tags keep both, marked by in_game, so they match the categories exactly.
        tagged = self.members("in_category")
        for c in self.cats:
            if c["family"] in ("found", "used", "boosts"):
                self.assertNotIn(c["key"], tagged)
            else:
                self.assertEqual(tagged.get(c["key"]), {i["uid"] for i in c["items"]}, c["key"])
        families = {r["target_text"]: r["qualifier"] for r in server.q("SELECT DISTINCT target_text, qualifier FROM tags WHERE rel='in_category'")}
        self.assertEqual(families, {c["key"]: c["family"] for c in self.cats if c["family"] not in ("found", "used", "boosts")})

    def test_found_in_and_used_in_are_the_found_in_and_used_in_categories(self):
        for rel, family in (("found_in", "found"), ("used_in", "used")):
            tagged = self.members(rel, "target_uid")
            want = {}
            for c in self.cats:
                if c["family"] == family:
                    want[(c.get("thing") or {}).get("uid")] = {i["uid"] for i in c["items"]}
            self.assertEqual(tagged, want, rel)

    def test_boosts_are_exactly_the_rule_s_rows(self):
        rule = boosts.by_entity(server.q)
        tagged = server.q("SELECT uid, target_entity, qualifier FROM tags WHERE rel='boosts' ORDER BY id")
        self.assertEqual([(r["target_entity"], r["uid"]) for r in tagged],
                         [(eid, uid) for eid, items in rule.items() for uid in items])
        for r in tagged:
            if r["target_entity"] == boosts.COMBAT:
                want = ",".join(g or "generic" for g in boosts.groups_of(rule[boosts.COMBAT][r["uid"]]))
                self.assertEqual(r["qualifier"], want)
            else:
                self.assertIsNone(r["qualifier"])

    def test_requirement_lists_can_be_put_back_together(self):
        # A list's rows share the thing, the field and list_no, and come in the data's order.
        for r in server.q("""SELECT uid, list_no, count(DISTINCT qualifier) AS fields FROM tags
                             WHERE rel LIKE 'unlocked_by.%' OR rel LIKE 'shown_when.%' OR rel LIKE 'feature_needs.%'
                             GROUP BY uid, list_no"""):
            self.assertEqual(r["fields"], 1)
        n = server.q1("""SELECT count(*) AS n FROM requirements""")["n"]
        self.assertEqual(server.q1("SELECT count(*) AS n FROM tags WHERE src_table='requirements'")["n"], n)

    def test_named_examples(self):
        stone, mining = self.uid("Stone", "Item"), server.q1("SELECT uid FROM objects WHERE type='BankTagCategory' AND id='Mining'")["uid"]
        self.assertTrue(self.has(stone, "found_in", target_uid=mining, target_entity="MelvorBase:Mining"))
        guard = self.uid("Guard", "Prayer")
        self.assertTrue(self.has(guard, "unlocked_by.level", target_entity="MelvorBase:Prayer", value=1))
        pack = self.uid("Dust Rune Pack", "ArtisanRecipe")
        rank = self.uid("Skilled Runecrafter", "MasteryGuildRank")
        self.assertTrue(self.has(pack, "unlocked_by.guild_rank", target_uid=rank))
        self.assertTrue(self.has(self.uid("Golbin", "Enemy"), "produces.monster_drop", target_uid=self.uid("Bone", "Item")))
        self.assertTrue(self.has(self.uid("Air Strike", "MagicSpell"), "parent.book", target_uid=self.uid("Standard Spells", "SpellBook")))


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class BoostsDefinitionTest(unittest.TestCase):
    """The pilot: views.BOOSTS reads its members from the boosts tags, for three outputs."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")

    def test_the_definition_is_plain_data(self):
        self.assertEqual(json.loads(json.dumps(views.BOOSTS)), views.BOOSTS)
        for c in views.BOOSTS["columns"] + views.BOOSTS["compare"]["columns"]:
            self.assertIn(c["builder"], views.BUILDERS)

    def test_members_are_the_rule_s_items_with_the_groups_from_the_tags(self):
        members = views.members(server.q, views.BOOSTS)
        rule = boosts.by_entity(server.q)
        self.assertEqual({e: list(items) for e, items in members.items()}, {e: list(items) for e, items in rule.items()})
        for uid, item in members[boosts.COMBAT].items():
            self.assertEqual(item["groups"], boosts.groups_of(rule[boosts.COMBAT][uid]))

    def test_the_three_outputs_follow_the_tags_not_the_rule(self):
        # Hide one boosts tag: the item leaves the skill table, the category and the comparison.
        first = server.q1("SELECT id, uid, target_entity FROM tags WHERE rel='boosts' AND target_entity='MelvorBase:Herblore' ORDER BY id")

        def without(sql, *args):   # server.q, less the hidden tag
            if "FROM tags" not in sql:
                return server.q(sql, *args)
            rows = server.q(sql.replace("SELECT uid,", "SELECT id, uid,", 1), *args)
            return [r for r in rows if r["id"] != first["id"]]

        table = tables.item_boosts(without, server.summary, server.entity_name, lambda uid: None)["MelvorBase:Herblore"]
        self.assertNotIn(first["uid"], [r["thing"]["uid"] for r in table["rows"]])
        cat = next(c for c in categories.build(without)["categories"] if c["family"] == "boosts" and c["skill"] == "MelvorBase:Herblore")
        self.assertNotIn(first["uid"], [i["uid"] for i in cat["items"]])
        from m2db import compare
        group = next(g for g in compare.boost_groups(without) if g["skill"] == "MelvorBase:Herblore")
        self.assertNotIn(first["uid"], [r["thing"]["uid"] for r in group["rows"]])
        full = tables.item_boosts(server.q, server.summary, server.entity_name, lambda uid: None)["MelvorBase:Herblore"]
        self.assertIn(first["uid"], [r["thing"]["uid"] for r in full["rows"]])


def hiding(tag_id):
    """server.q, less one tag row: a definition reading the tags no longer sees it."""
    def q(sql, *args):
        if "FROM tags" not in sql:
            return server.q(sql, *args)
        rows = server.q(sql.replace("SELECT uid,", "SELECT id, uid,", 1), *args)
        return [r for r in rows if r["id"] != tag_id]
    return q


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class FoundUsedDefinitionTest(unittest.TestCase):
    """views.FOUND_IN and views.USED_IN: the categories, the comparisons and the item pages'
    tags all read their members from the found_in and used_in tags."""

    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        from m2db import compare
        cls.compare = compare
        cls.cats = categories.build(server.q)
        cls.item_tags = categories.of_items(cls.cats)
        cls.groups, _ = compare.relation_groups(server.q, cls.item_tags, server.api_item_guide, server.api_item_uses,
                                                categories.main_kinds(cls.cats))

    def tagged(self, rel):
        out = collections.defaultdict(set)
        for r in server.q("SELECT uid, target_uid FROM tags WHERE rel=?", rel):
            out[r["target_uid"]].add(r["uid"])
        return dict(out)

    def test_the_definitions_are_plain_data_naming_known_builders(self):
        for d in (views.FOUND_IN, views.USED_IN):
            self.assertEqual(json.loads(json.dumps(d)), d)
            for c in d["columns"]:
                self.assertIn(c["builder"], views.BUILDERS)
            self.assertIn(d["pick"]["builder"], views.BUILDERS)
            self.assertIn(d["row_detail"], views.ROW_DETAILS)
            self.assertEqual(sum(1 for c in d["columns"] if c.get("has_rows")), 1)

    def test_members_categories_comparisons_and_item_tags_are_the_tag_sets(self):
        for d in (views.FOUND_IN, views.USED_IN):
            family = d["category"]["family"]
            tagged = self.tagged(d["rows"]["rel"])
            members = {t: set(m) for t, m in views.members(server.q, d).items()}
            self.assertEqual(members, tagged)
            cats = {c["thing"]["uid"]: c for c in self.cats["categories"] if c["family"] == family}
            self.assertEqual({t: {i["uid"] for i in c["items"]} for t, c in cats.items()}, tagged)
            groups = {g["thing"]["uid"]: g for g in self.groups if g["family"] == family}
            self.assertEqual({t: {r["thing"]["uid"] for r in g["rows"]} for t, g in groups.items()}, tagged)
            on_pages = collections.defaultdict(set)
            for uid, tags in self.item_tags.items():
                for t in tags:
                    if t["family"] == family:
                        on_pages[t["thing_uid"]].add(uid)
            self.assertEqual(dict(on_pages), tagged)

    def test_hiding_a_tag_drops_the_item_from_every_output(self):
        from m2db import compare
        for rel, family in (("found_in", "found"), ("used_in", "used")):
            # A category with more than one item, so it stays when one leaves.
            row = server.q1(f"""SELECT id, uid, target_uid FROM tags WHERE rel=? AND target_uid IN
                                (SELECT target_uid FROM tags WHERE rel=? GROUP BY target_uid HAVING count(*) > 3)
                                ORDER BY id""", rel, rel)
            q = hiding(row["id"])
            cats = categories.build(q)
            cat = next(c for c in cats["categories"] if c["family"] == family and c["thing"]["uid"] == row["target_uid"])
            self.assertNotIn(row["uid"], [i["uid"] for i in cat["items"]])
            item_tags = categories.of_items(cats)
            self.assertNotIn((family, row["target_uid"]),
                             {(t["family"], t["thing_uid"]) for t in item_tags.get(row["uid"], [])})
            groups, _ = compare.relation_groups(q, item_tags, server.api_item_guide, server.api_item_uses,
                                                categories.main_kinds(cats))
            group = next(g for g in groups if g["family"] == family and g["thing"]["uid"] == row["target_uid"])
            self.assertNotIn(row["uid"], [r["thing"]["uid"] for r in group["rows"]])
            whole = next(g for g in self.groups if g["family"] == family and g["thing"]["uid"] == row["target_uid"])
            self.assertIn(row["uid"], [r["thing"]["uid"] for r in whole["rows"]])
            self.assertEqual(group["count"], whole["count"] - 1)

    def test_columns_and_sections_follow_the_definition(self):
        for g in self.groups:
            d = views.FOUND_IN if g["family"] == "found" else views.USED_IN
            keys = [c["key"] for c in d["columns"]]
            self.assertEqual([c["key"] for c in g["columns"]], [k for k in keys if k in {c["key"] for c in g["columns"]}])
            for c in g["columns"]:
                self.assertEqual(c["default"], next(x for x in d["columns"] if x["key"] == c["key"]).get("default", True))
            allowed = set(d["sections"]["families"]) | {d["sections"]["other"]["key"], d["sections"]["unsourced"]["key"]}
            self.assertLessEqual({s["key"] for s in g["sections"]}, allowed)


if __name__ == "__main__":
    unittest.main()
