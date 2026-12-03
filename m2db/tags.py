"""The tags table: one row per thing, relation and target, so a page can say which rows it shows.

Usage:  python -m m2db.tags [--db data/melvor2.db] [--doc docs/tags.md]

m2db.build runs build() at its end, so every database has the two tables:

    relations  one row per relation: its label as players see it ("Found in"), the label read
               the other way ("Items found in it"), what kind of target it has, the unit of its
               value, its origin and its basis (where its rows come from, in words).
    tags       one row per thing (uid), relation (rel) and target. The target is a thing
               (target_uid), a skill or system (target_entity) or a word (target_text), as the
               relation's target_kind says; found_in and used_in name the bank tag's thing and,
               where a skill or system has the tag's id, that entity too (target_kind
               "thing+entity"). value and value_max hold a figure where the relation has one
               (a level, a chance, a quantity), qualifier a word that narrows it (the
               requirement list's field, a bonus's skill, a category's family). list_no and
               is_or let requirement lists be put back together: the rows of one list share
               uid, rel prefix and list_no. in_game is the subject's, target_in_game the target
               thing's. src_table, src_id and json_path say which row of which table it was read
               from (objects and items by uid, entity_members by rowid, the rest by id).

Origin "game": the row is a field of the game's data, copied from a table m2db.build filled.
Origin "explorer": the row is a grouping of ours, made by the rule the relation's basis names.
Those rules stay where they are written (boosts.by_entity, categories.build); this module only
calls them. Every thing is tagged, in the game or not: a page that wants only things in the game
asks for in_game = 1.

Combat `stat` tags and recipe experience and time are not tagged yet.
"""
from __future__ import annotations

import argparse
import os
import re
import sqlite3

SCHEMA = """
DROP TABLE IF EXISTS tags;
DROP TABLE IF EXISTS relations;
CREATE TABLE relations (
  rel TEXT PRIMARY KEY, label TEXT, reverse_label TEXT, target_kind TEXT, unit TEXT, origin TEXT, basis TEXT);
CREATE TABLE tags (
  id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, rel TEXT NOT NULL REFERENCES relations(rel),
  target_uid INTEGER, target_entity TEXT, target_text TEXT, value REAL, value_max REAL, qualifier TEXT,
  list_no INTEGER, is_or INTEGER, in_game INTEGER NOT NULL, target_in_game INTEGER,
  src_table TEXT NOT NULL, src_id INTEGER, json_path TEXT);
"""
INDEXES = """
CREATE INDEX tags_rel_target_uid ON tags(rel, target_uid);
CREATE INDEX tags_rel_target_entity ON tags(rel, target_entity, value);
CREATE INDEX tags_rel_target_text ON tags(rel, target_text);
CREATE INDEX tags_uid_rel ON tags(uid, rel);
"""
TARGET_COLUMNS = {"thing": "target_uid", "entity": "target_entity", "text": "target_text"}
# The key column of each source table, for a tag's src_id.
SRC_KEYS = {"objects": "uid", "items": "object_uid", "entity_members": "rowid"}

# --- Requirements --------------------------------------------------------------------------------
# The field a requirement list sits in decides the relation's first word; its type the second.
GATING_FIELDS = ("Requirements", "UnlockRequirements", "AccessRequirements")
DISPLAY_FIELDS = ("DisplayRequirements",)
REQUIREMENT_PREFIX = {"unlocked_by": ("Unlocked by", "Unlocks", "a field that gates the thing: " + ", ".join(GATING_FIELDS)),
                      "shown_when": ("Shown after", "Shows", "DisplayRequirements: when the thing is shown"),
                      "feature_needs": ("Feature needs", "Needed for a feature of",
                                        "any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, "
                                        "TraplessRequirements, SecondaryRequirements, HighlightRequirements, "
                                        "BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs")}
# requirement type -> (kind, target kind, words, unit of value)
REQUIREMENT_KINDS = {
    "Level": ("level", "entity", "level in", "level"),
    "AgilityNumTechniquesLevel": ("technique_count", "entity", "techniques at a level in", "level"),
    "AgilityTechniqueLevel": ("technique", "thing", "technique level", "level"),
    "MasteryGuildRank": ("guild_rank", "thing", "Mastery Guild rank", None),
    "ShopPurchase": ("shop_purchase", "thing", "shop purchase", "quantity"),
    "QuestStepActive": ("quest_step", "thing", "quest step", "step"),
    "QuestTaskGoalActive": ("quest_step", "thing", "quest step", "step"),
    "QuestComplete": ("quest_complete", "thing", "quest completed", None),
    "AstrologyMajorNodeUnlocked": ("astrology_node", "thing", "Astrology node", None),
    "ItemStatistic": ("statistic", "thing", "statistic", "count"),
    "DungeonStatistic": ("statistic", "thing", "statistic", "count"),
    "EnemyStatistic": ("statistic", "thing", "statistic", "count"),
    "SlayerMasterStatistic": ("statistic", "thing", "statistic", "count"),
    "AstrologyEventStatistic": ("statistic", "thing", "statistic", "count"),
    "HuntingAnimalStatistic": ("statistic", "thing", "statistic", "count"),
    "CurrencyStatistic": ("statistic", "thing", "statistic", "count"),
    "AgilityCourseStatistic": ("statistic", "thing", "statistic", "count"),
    "ToolbeltItemEquipped": ("toolbelt", "thing", "item in the toolbelt", "quantity"),
    "EquipmentItemEquipped": ("equipped", "thing", "item equipped", "quantity"),
    "HuntingAnimalSpecies": ("species", "thing", "species trapped", "count"),
    "CharacterUsingCombatStyle": ("combat_style", "thing", "combat style in use", None),
    "FarmingRecipe": ("farming_recipe", "thing", "crop harvested", "count"),
    "CharacterUsingStance": ("stance", "thing", "stance in use", None),
    "PrayerActive": ("prayer_active", "entity", "a prayer active", None),
    "ActionIsActive": ("action_active", "entity", "an action active in", None),
    "FightingSlayerTask": ("slayer_task", "entity", "on a task of", None),
    "DemoLocked": ("demo", "entity", "locked in the demo, by", None),
}
LIST_INDEX = re.compile(r"\[\d+\]$")

# --- Edges ---------------------------------------------------------------------------------------
# The parent relations: the field of a thing naming the group or place it is in, as
# server.PARENT_FIELDS (whose conditions apply to it) and reverse.CONTAINS (the lists a group's
# page shows) use it. Only edges written straight at that field ('.Category') count; a bonus's
# context naming a category is not membership.
PARENT_RELS = {"Category": "parent.category", "Subcategory": "parent.subcategory", "Location": "parent.location",
               "PotionGroup": "parent.potion_group", "Book": "parent.book"}
# Other edges, each a relation: (rel, edge rel, edge paths, target types, subject side).
# Subject side "src": the thing whose data names the target; "dst": the thing named (the place
# lists it), so the row reads from the thing to the place.
EDGE_RELATIONS = [
    ("element", "Element", (".Element",), ("Element",), "src"),
    ("element", "Elements", (".Capabilities.<cap>.Elements[]",), ("Element",), "src"),
    ("equipment_slot", "Type", (".Capabilities.<cap>.Type",), ("EquipmentType",), "src"),
    ("weapon_type", "Type", (".Capabilities.<cap>.Type",), ("WeaponType",), "src"),
    ("also_fills", "OccupiesSlots", (".Capabilities.<cap>.OccupiesSlots[]",), ("EquipmentSlot",), "src"),
    ("fits_in_slot", "FitsInSlot", (".Capabilities.<cap>.FitsInSlot", ".FitsInSlot"), None, "src"),
    ("slot_type", "FitsType", (".FitsType",), None, "src"),
    ("ammo_type", "AmmoType", (".Capabilities.<cap>.AmmoType",), ("AmmoType",), "src"),
    ("uses_ammo", "RequiredAmmoType", (".Capabilities.<cap>.RequiredAmmoType",), ("AmmoType",), "src"),
    ("heist_bonus_of", "HeistBonuses", (".HeistBonuses[]",), None, "dst"),
]

# rel -> (label, reverse label, target kind, unit, origin, basis). Requirement and produces
# relations are added by relation_rows().
RELATIONS = {
    "type": ("Type", "Things of this type", "text", None, "game", "objects.type: the kind of thing it is in the game's data"),
    "owned_by": ("Part of", "Holds", "entity", None, "game",
                 "objects.entity: the skill or system the thing is filed under; qualifier is objects.entity_basis, "
                 "which says when the build derived it (Data view shows the same)"),
    "about": ("Is about", "Things about it", "entity", None, "game", "objects.about_entity"),
    "listed_by": ("Listed by", "Lists", "entity", "priority", "game",
                  "entity_members: the skill or system's EntityConfig list names the thing; qualifier is the list "
                  "(list_key), list_no its place in the list, value its priority"),
    "found_in": ("Found in", "Items found in it", "thing+entity", None, "game",
                 "the item's BankTags entry with IsProduct set; the target is the BankTagCategory, and the skill or "
                 "system of the same id where there is one"),
    "used_in": ("Used in", "Items used in it", "thing+entity", None, "game",
                "the item's BankTags entry with IsIngredient set; the target is the BankTagCategory, and the skill or "
                "system of the same id where there is one"),
    "boosts": ("Boosts", "Items that boost", "entity", None, "explorer",
               "boosts.by_entity: an item in the game with a bonus whose target_entity is the skill or system; a "
               "Combat bonus also counts for each combat skill its own data names (boosts.names_of), and the Prayer "
               "Point cost bonuses (no target_entity, stats_type Prayer) count for Combat and Prayer. On Combat's rows "
               "the qualifier lists the combat skills the item's bonuses name, 'generic' for a bonus naming none"),
    "gives_bonus": ("Bonuses", "Given by", "text", "bonus value", "game",
                    "modifiers: the bonus's stat_name, its value, and in the qualifier the skill or system it names "
                    "(target_entity)"),
    "uses_up.item": ("Uses up", "Used up by", "thing", "quantity", "game",
                     "item_uses with role consume; qualifier is the field (detail)"),
    "references.item": ("Mentions", "Mentioned by", "thing", "quantity", "game",
                        "item_uses with role reference; qualifier is the field (detail)"),
    "requires.item": ("Needs the item", "Needed by", "thing", "quantity", "game",
                      "item_uses with role requirement; qualifier is the field (detail)"),
    "costs.currency": ("Costs", "Spent on", "thing", "quantity", "game",
                       "currency_amounts with role consume: value qty_min, value_max qty_max; qualifier is the field"),
    "gives.currency": ("Gives", "Given by", "thing", "quantity", "game",
                       "currency_amounts with role produce: value qty_min, value_max qty_max; qualifier is the field"),
    "sells_for": ("Sells for", "Items that sell for it", "thing", "quantity", "game",
                  "items.sells_for_currency and sells_for_quantity"),
    "parent.category": ("Category", "In this category", "thing", None, "game",
                        "the thing's Category field, where server.PARENT_FIELDS or reverse.CONTAINS reads it"),
    "parent.subcategory": ("Subcategory", "In this subcategory", "thing", None, "game",
                           "the thing's Subcategory field, where reverse.CONTAINS reads it"),
    "parent.location": ("Location", "Here", "thing", None, "game",
                        "the thing's Location field, where server.PARENT_FIELDS or reverse.CONTAINS reads it"),
    "parent.potion_group": ("Potion group", "Potions", "thing", None, "game", "a Herblore recipe's PotionGroup field"),
    "parent.book": ("Spellbook", "Spells", "thing", None, "game", "a spell's Book field"),
    "element": ("Element", "Things of this element", "thing", None, "game",
                "the thing's Element field, or a weapon's Capabilities.Weapon.Elements"),
    "equipment_slot": ("Slot", "Items worn here", "thing", None, "game", "Capabilities.Equipment.Type"),
    "weapon_type": ("Weapon type", "Weapons", "thing", None, "game", "Capabilities.Weapon.Type"),
    "also_fills": ("Also fills", "Also filled by", "thing", None, "game", "Capabilities.Equipment.OccupiesSlots"),
    "fits_in_slot": ("Fits in", "Things that fit", "thing", None, "game",
                     "Capabilities.Toolbelt.FitsInSlot of an item, or a prayer's FitsInSlot"),
    "slot_type": ("Slot type", "Slots", "thing", None, "game", "a slot's FitsType"),
    "ammo_type": ("Ammo type", "Ammo of this type", "thing", None, "game", "Capabilities.Equipment.AmmoType"),
    "uses_ammo": ("Uses ammo", "Weapons that use it", "thing", None, "game", "Capabilities.Weapon.RequiredAmmoType"),
    "located_in": ("Found at", "Found here", "thing", None, "game",
                   "a place's list that names the thing, as server.LOCATION_RELATIONS reads it: a combat area's "
                   "Enemies, a dungeon's Enemy, a Thieving location's AvailableDistractions, an Agility course's Paths"),
    "heist_bonus_of": ("Heist bonus of", "Heist bonuses", "thing", None, "game", "a Thieving target's HeistBonuses"),
    "in_category": ("Item category", "Items", "text", None, "explorer",
                    "categories.build: every item category other than Found in, Used in and Boosts (those are found_in, "
                    "used_in and boosts); target_text is the category's key, qualifier its family, and the rule is the "
                    "category's basis on its page"),
}


def relation_rows(con):
    """Every relation, in the order the tags are written."""
    from . import labels
    out = []
    for rel in ("type", "owned_by", "about", "listed_by", "found_in", "used_in", "boosts", "gives_bonus"):
        out.append((rel,) + RELATIONS[rel])
    for prefix, (label, reverse, basis) in REQUIREMENT_PREFIX.items():
        seen = set()
        for kind, target, words, unit in REQUIREMENT_KINDS.values():
            if kind in seen:
                continue
            seen.add(kind)
            types = ", ".join(t for t, k in REQUIREMENT_KINDS.items() if k[0] == kind)
            value = {"level": "value is the level", "step": "value is the quest step", "count": "value is the count",
                     "quantity": "value is the quantity"}.get(unit, "no value")
            out.append((f"{prefix}.{kind}", f"{label}: {words}", f"{reverse}: {words}", target, unit, "game",
                        f"requirements of type {types} in {basis}; qualifier is the field, list_no the list within the "
                        f"thing, is_or the row's IsOr; {value}"))
    for method in sorted(labels.METHODS):
        out.append((f"produces.{method}", labels.METHODS[method], "Gives", "thing", "chance", "game",
                    f"item_sources with method {method}: the source gives the item; value is chance_estimate (the "
                    "explorer's estimate of the chance per action from the game's chance, weight and roll chance; "
                    "NULL where the data gives none), qualifier the quantity ('2' or '1-3')"))
    for rel in ("uses_up.item", "references.item", "requires.item", "costs.currency", "gives.currency", "sells_for",
                *PARENT_RELS.values(), "element", "equipment_slot", "weapon_type", "also_fills", "fits_in_slot",
                "slot_type", "ammo_type", "uses_ammo", "located_in", "heist_bonus_of", "in_category"):
        out.append((rel,) + RELATIONS[rel])
    return out


def number(v):
    return "%g" % v


def quantity_text(lo, hi):
    if lo is None:
        return None
    return number(lo) if hi is None or hi == lo else f"{number(lo)}-{number(hi)}"


class Writer:
    def __init__(self, con):
        self.rows = []
        self.in_game = dict(con.execute("SELECT uid, in_game FROM objects"))

    def add(self, uid, rel, src_table, src_id, json_path=None, target_uid=None, target_entity=None, target_text=None,
            value=None, value_max=None, qualifier=None, list_no=None, is_or=None):
        self.rows.append((uid, rel, target_uid, target_entity, target_text, value, value_max, qualifier, list_no,
                          is_or, self.in_game[uid], self.in_game.get(target_uid) if target_uid is not None else None,
                          src_table, src_id, json_path))


def build(con):
    """Write relations and tags into an open database the build has filled. Returns {rel: count}."""
    import json
    from . import server   # sets combat.SUMMARY, which the rules' summaries use
    from . import boosts, categories, combat, reverse

    con.executescript(SCHEMA)
    old_factory = con.row_factory
    con.row_factory = sqlite3.Row

    def q(sql, *args):
        return [dict(r) for r in con.execute(sql, args).fetchall()]

    w = Writer(con)
    entities = {r["id"] for r in q("SELECT id FROM entities")}

    for o in q("SELECT uid, type, entity, entity_basis, about_entity, json_path FROM objects ORDER BY uid"):
        w.add(o["uid"], "type", "objects", o["uid"], o["json_path"], target_text=o["type"])
    for o in q("SELECT uid, entity, entity_basis, json_path FROM objects WHERE entity IS NOT NULL ORDER BY uid"):
        w.add(o["uid"], "owned_by", "objects", o["uid"], o["json_path"], target_entity=o["entity"], qualifier=o["entity_basis"])
    for o in q("SELECT uid, about_entity, json_path FROM objects WHERE about_entity IS NOT NULL ORDER BY uid"):
        w.add(o["uid"], "about", "objects", o["uid"], o["json_path"], target_entity=o["about_entity"])
    for m in q("SELECT rowid, entity, list_key, object_uid, priority, json_path FROM entity_members ORDER BY rowid"):
        at = LIST_INDEX.search(m["json_path"] or "")
        w.add(m["object_uid"], "listed_by", "entity_members", m["rowid"], m["json_path"], target_entity=m["entity"],
              qualifier=m["list_key"], value=m["priority"], list_no=int(at.group(0)[1:-1]) if at else None)

    # The game's bank tags. The target is found as categories.build finds it (combat.named).
    found, used = [], []
    for it in q("SELECT uid, json, json_path FROM objects WHERE type='Item' ORDER BY uid"):
        seen = set()
        for i, tag in enumerate(json.loads(it["json"]).get("BankTags") or []):
            if not isinstance(tag, dict) or not tag.get("BankTag"):
                continue
            hit = combat.by_ref(q, tag["BankTag"], "BankTagCategory")
            row = dict(uid=it["uid"], src_table="objects", src_id=it["uid"], json_path=f"{it['json_path']}.BankTags[{i}]",
                       target_uid=hit["uid"] if hit else None,
                       target_entity=tag["BankTag"] if tag["BankTag"] in entities else None)
            for flag, rel, out in (("IsProduct", "found_in", found), ("IsIngredient", "used_in", used)):
                if tag.get(flag) and (rel, tag["BankTag"]) not in seen:
                    seen.add((rel, tag["BankTag"]))
                    out.append(dict(row, rel=rel))
    for row in found + used:
        w.add(**row)

    # Boosts: the rule's own rows, in its order (skills in the order it meets them, items by name).
    for eid, items in boosts.by_entity(q).items():
        for uid, item in items.items():
            first = item["rows"][0]
            groups = ",".join(g or "generic" for g in boosts.groups_of(item)) if eid == boosts.COMBAT else None
            w.add(uid, "boosts", "modifiers", first["id"], first["json_path"], target_entity=eid, qualifier=groups)

    for m in q("SELECT id, object_uid, stat_name, value, target_entity, json_path FROM modifiers ORDER BY id"):
        w.add(m["object_uid"], "gives_bonus", "modifiers", m["id"], m["json_path"], target_text=m["stat_name"],
              value=m["value"], qualifier=m["target_entity"])

    # Requirements: a list is the rows of one field at one place in the thing's data.
    lists = {}
    by_prefix = {p: [] for p in REQUIREMENT_PREFIX}
    for r in q("SELECT * FROM requirements ORDER BY id"):
        kind, target, _, unit = REQUIREMENT_KINDS[r["type"]]
        prefix = ("unlocked_by" if r["field"] in GATING_FIELDS else "shown_when" if r["field"] in DISPLAY_FIELDS
                  else "feature_needs")
        place = (r["object_uid"], LIST_INDEX.sub("", r["json_path"] or ""))
        mine = lists.setdefault(r["object_uid"], {})
        list_no = mine.setdefault(place, len(mine) + 1)
        data = json.loads(r["data"] or "{}")
        value = r["level"] if unit == "level" else data.get("Step") if unit == "step" else r["value"] if unit else None
        aim = {"target_uid": r["target_uid"]} if target == "thing" else {"target_entity": r["entity"]}
        by_prefix[prefix].append(dict(uid=r["object_uid"], rel=f"{prefix}.{kind}", src_table="requirements",
                                      src_id=r["id"], json_path=r["json_path"], value=value, qualifier=r["field"],
                                      list_no=list_no, is_or=r["is_or"], **aim))
    for prefix in REQUIREMENT_PREFIX:
        for row in by_prefix[prefix]:
            w.add(**row)

    for s in q("SELECT * FROM item_sources ORDER BY method, id"):
        w.add(s["source_uid"], "produces." + s["method"], "item_sources", s["id"], s["json_path"], target_uid=s["item_uid"],
              value=s["chance_estimate"], qualifier=quantity_text(s["qty_min"], s["qty_max"]))
    for role, rel in (("consume", "uses_up.item"), ("reference", "references.item"), ("requirement", "requires.item")):
        for u in q("SELECT * FROM item_uses WHERE role=? ORDER BY id", role):
            w.add(u["object_uid"], rel, "item_uses", u["id"], u["json_path"], target_uid=u["item_uid"],
                  value=u["quantity"], qualifier=u["detail"])
    for role, rel in (("consume", "costs.currency"), ("produce", "gives.currency")):
        for c in q("SELECT * FROM currency_amounts WHERE role=? ORDER BY id", role):
            w.add(c["object_uid"], rel, "currency_amounts", c["id"], c["json_path"], target_uid=c["currency_uid"],
                  value=c["qty_min"], value_max=c["qty_max"], qualifier=c["detail"])
    for i in q("""SELECT i.object_uid, i.sells_for_quantity, i.json_path, c.uid AS currency FROM items i
                  JOIN objects c ON c.ref=i.sells_for_currency AND c.type='Currency'
                  WHERE i.sells_for_quantity IS NOT NULL ORDER BY i.object_uid"""):
        w.add(i["object_uid"], "sells_for", "items", i["object_uid"], i["json_path"], target_uid=i["currency"],
              value=i["sells_for_quantity"])

    # Parents: (member type, field, container type or None for any), from both places that read them.
    parent_pairs = {(child, rel, None) for child, rels in server.PARENT_FIELDS.items() for rel in rels if rel in PARENT_RELS}
    for spec in reverse.CONTAINS:
        if not spec.get("out") and spec["rel"] in PARENT_RELS and spec["paths"] == ("." + spec["rel"],):
            for member in spec["members"] or (None,):
                parent_pairs.add((member, spec["rel"], spec["container"]))
    edges = q("""SELECT e.id, e.src_uid, e.dst_uid, e.rel, e.path, e.json_path, s.type AS src_type, d.type AS dst_type
                 FROM edges e JOIN objects s ON s.uid=e.src_uid JOIN objects d ON d.uid=e.dst_uid ORDER BY e.id""")
    for rel, name in PARENT_RELS.items():
        for e in edges:
            if e["rel"] == rel and e["path"] == "." + rel and (
                    (e["src_type"], rel, None) in parent_pairs or (e["src_type"], rel, e["dst_type"]) in parent_pairs
                    or (None, rel, e["dst_type"]) in parent_pairs):
                w.add(e["src_uid"], name, "edges", e["id"], e["json_path"], target_uid=e["dst_uid"])
    done = []
    for name, rel, paths, types, side in EDGE_RELATIONS:
        for e in edges:
            if e["rel"] == rel and e["path"] in paths and (types is None or e["dst_type"] in types):
                subject, target = (e["src_uid"], e["dst_uid"]) if side == "src" else (e["dst_uid"], e["src_uid"])
                done.append((name, dict(uid=subject, rel=name, src_table="edges", src_id=e["id"], json_path=e["json_path"],
                                        target_uid=target)))
    # located_in: every edge server.locations_for reads (it does not look at the edge's path).
    places = set(server.LOCATION_RELATIONS)
    located = [dict(uid=e["dst_uid"], rel="located_in", src_table="edges", src_id=e["id"], json_path=e["json_path"],
                    target_uid=e["src_uid"]) for e in edges if (e["src_type"], e["rel"]) in places]
    order = [r[0] for r in relation_rows(con)]
    for row in sorted([r for _, r in done] + located, key=lambda r: order.index(r["rel"])):
        w.add(**row)

    # The explorer's item categories, other than the three families above.
    for c in categories.build(q)["categories"]:
        if c["family"] in ("found", "used", "boosts"):
            continue
        for it in c["items"]:
            w.add(it["uid"], "in_category", "objects", it["uid"], target_text=c["key"], qualifier=c["family"])

    counts = {}
    for row in w.rows:
        counts[row[1]] = counts.get(row[1], 0) + 1
    # A relation is registered only where it has rows (a requirement type appears in some fields only).
    con.executemany("INSERT INTO relations VALUES (?,?,?,?,?,?,?)", [r for r in relation_rows(con) if r[0] in counts])
    con.executemany("INSERT INTO tags VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", w.rows)
    con.executescript(INDEXES)
    con.row_factory = old_factory
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    args = ap.parse_args(argv)
    con = sqlite3.connect(args.db)
    counts = build(con)
    con.commit()
    con.close()
    print(f"{sum(counts.values()):,} tags in {len(counts)} relations")


if __name__ == "__main__":
    main()
