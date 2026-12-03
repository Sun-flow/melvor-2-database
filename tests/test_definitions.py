"""The skill tables and the quest table are definitions (m2db/views.py): rows from the tags,
columns from shared builders. A new table for a kind of thing is a definition and nothing else."""
import json
import os
import unittest

from m2db import overviews, quests, server, tables, views

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")

# A table the site does not have, written only as a definition, to show that one needs no code:
# its rows are the tags' (type, owned_by), its columns existing builders.
AGILITY_TECHNIQUES = {
    "key": "agility-techniques", "type": "AgilityTechnique", "owner": "MelvorBase:Agility", "basis": "criteria",
    "rows": {"rel": "type", "target_text": "AgilityTechnique", "in_game": 1,
             "and": [{"rel": "owned_by", "target_entity": "MelvorBase:Agility"}]},
    "columns": [
        {"key": "criteria", "label": "Unlock criteria", "builder": "criteria"},
        {"key": "cap", "label": "Level cap", "builder": "fact", "args": {"key": "LevelCap"}},
        {"key": "bonuses", "label": "Bonuses", "builder": "bonuses"},
    ],
}


def hiding(tag_id):
    """server.q, less one tag row."""
    def q(sql, *args):
        if "FROM tags" not in sql:
            return server.q(sql, *args)
        rows = server.q(sql.replace("SELECT uid,", "SELECT id, uid,", 1), *args)
        return [r for r in rows if r["id"] != tag_id]
    return q


def tagged(cond, in_game=1):
    """The uids with a tag row matching one condition of a definition's rows."""
    where = " AND ".join(f"{k}=?" for k in cond if k in ("rel",) + views.TARGETS)
    args = [cond[k] for k in cond if k in ("rel",) + views.TARGETS]
    return {r["uid"] for r in server.q(f"SELECT uid FROM tags WHERE {where} AND in_game=?", *args, in_game)}


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first")
class TableDefinitionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.DB_PATH = DB.replace(os.sep, "/")
        cls.built = tables.build(server.q, server.api_object, server.summary, server.entity_name)
        cls.by_type = {t["type"]: t for t in cls.built}

    def test_every_definition_is_plain_data_naming_known_builders(self):
        data = views.as_data()
        self.assertEqual(len(data["definitions"]), len(views.DEFINITIONS))
        for d in views.DEFINITIONS:
            self.assertEqual(json.loads(json.dumps(d)), d, d["key"])
            for c in d.get("columns", []) + d.get("compare", {}).get("columns", []):
                self.assertIn(c["builder"], views.BUILDERS, d["key"])
        for d in views.TABLES + [views.QUESTS]:
            self.assertIn(d["type"], overviews.TYPE_LISTS)
            self.assertIn(d["basis"], ("level", "criteria", "quests"))
        self.assertTrue(all(data["builders"].values()), "every builder says what it gives")

    def test_each_table_holds_exactly_the_things_its_tags_pick(self):
        for d in views.TABLES + [views.QUESTS]:
            want = tagged(d["rows"])
            for cond in d["rows"].get("and") or []:
                want &= tagged(cond)
            got = [r["thing"]["uid"] for r in self.by_type[d["type"]]["rows"]]
            self.assertEqual(set(got), want, d["key"])
            if not d.get("sort"):   # no sort: the tags' own order
                self.assertEqual(got, views.rows(server.q, d), d["key"])

    def test_the_quest_table_is_in_the_quests_systems_order(self):
        self.assertEqual([r["thing"]["uid"] for r in self.by_type["Quest"]["rows"]], quests.order(server.q))
        self.assertEqual(quests.table(), self.by_type["Quest"])

    def test_columns_are_the_definitions_in_its_order(self):
        for d in views.TABLES + [views.QUESTS]:
            t = self.by_type[d["type"]]
            keys = [c["key"] for c in d["columns"]]
            self.assertEqual([c["key"] for c in t["columns"]], [k for k in keys if k in {c["key"] for c in t["columns"]}])
            for r in t["rows"]:
                self.assertLessEqual(set(r["cells"]), set(keys))

    def test_hiding_a_tag_drops_the_thing_from_the_table_its_skill_page_and_its_list_page(self):
        guard = server.q1("SELECT uid FROM objects WHERE name='Guard' AND type='Prayer' AND in_game=1")["uid"]
        row = server.q1("SELECT id FROM tags WHERE uid=? AND rel='type'", guard)
        built = tables.build(hiding(row["id"]), server.api_object, server.summary, server.entity_name)
        prayers = next(t for t in built if t["type"] == "Prayer")   # the list page's table
        self.assertNotIn(guard, [r["thing"]["uid"] for r in prayers["rows"]])
        on_skill = next(t for t in tables.of_skill(built, "MelvorBase:Prayer") if t["type"] == "Prayer")
        self.assertNotIn(guard, [r["thing"]["uid"] for r in on_skill["rows"]])
        self.assertEqual(prayers["count"], self.by_type["Prayer"]["count"] - 1)
        self.assertIn(guard, [r["thing"]["uid"] for r in self.by_type["Prayer"]["rows"]])
        # The owner condition counts too: without its Prayer level tag, Guard is not a Prayer table row.
        level = server.q1("SELECT id FROM tags WHERE uid=? AND rel='unlocked_by.level' AND target_entity='MelvorBase:Prayer'", guard)
        ctx = views.Context(hiding(level["id"]), summary=server.summary, entity_name=server.entity_name,
                            api_object=server.api_object)
        self.assertNotIn(guard, views.rows(ctx.q, views.PRAYERS))

    def test_hiding_a_quests_list_tag_drops_it_from_the_quest_table(self):
        row = server.q1("SELECT id, uid FROM tags WHERE rel='listed_by' AND target_entity=? AND qualifier='Quests' AND in_game=1 ORDER BY list_no",
                        quests.ENTITY)
        built = tables.build(hiding(row["id"]), server.api_object, server.summary, server.entity_name)
        quest_table = next(t for t in built if t["type"] == "Quest")
        self.assertNotIn(row["uid"], [r["thing"]["uid"] for r in quest_table["rows"]])
        self.assertEqual(quest_table["count"], self.by_type["Quest"]["count"] - 1)

    def test_a_new_table_is_a_definition_and_nothing_else(self):
        self.assertEqual(json.loads(json.dumps(AGILITY_TECHNIQUES)), AGILITY_TECHNIQUES)
        ctx = views.Context(server.q, summary=server.summary, entity_name=server.entity_name, api_object=server.api_object)
        t = tables.render(ctx, AGILITY_TECHNIQUES)
        self.assertEqual(t["key"], "agility-techniques")
        self.assertEqual(t["count"], len(tagged(AGILITY_TECHNIQUES["rows"])))
        self.assertEqual([c["key"] for c in t["columns"]], ["criteria", "cap", "bonuses"])
        for r in t["rows"]:
            self.assertEqual(r["entity"], "MelvorBase:Agility")
            self.assertIn("criteria", r["cells"])


if __name__ == "__main__":
    unittest.main()
