"""The tags table: one row per thing, relation and target, so a page can say which rows it shows.

Usage:  python -m m2db.tags [--db data/melvor2.db] [--verbs-doc] [--apply-verbs]

m2db.build runs build() at its end, so every database has these tables:

    relations  one row per relation: its label as players see it ("Found in"), the label read
               the other way ("Items found in it"), what kind of target it has, its family
               (requirement, membership, ...), what its value measures (value_kind), its origin
               and its basis (where its rows come from, in words). A requirement relation also
               has display: how a page draws one of its tags as a pill, as JSON (DISPLAY below),
               with display_origin "explorer", since the drawing rule is ours.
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
    tag_details  facts of a tag that its columns do not hold: (tag_id, key, value, value_text).
               A requirement's game type, the statistic it counts, the number of techniques it
               asks for, and the id it names where that id matches no thing (DETAIL_KEYS).
    vocab      the explorer's words for the game's ids: (kind, key, word, origin, basis). Kind
               "statistic_verb" is the verb that leads a statistic requirement's pill, "goal_lead"
               the word that leads a goal's pill (keyed by the goal relation's kind).
    facts      figures the game's data does not hold: (key, subject, value, value_text, origin,
               basis), such as the skill level cap the owner gave.

Origin "game": the row is a field of the game's data, copied from a table m2db.build filled.
Origin "explorer": the row is a grouping of ours, made by the rule the relation's basis names.
Origin "owner": a figure the owner gave, with the date in its basis.
Those rules stay where they are written (boosts.by_entity, categories.build); this module only
calls them. Every thing is tagged, in the game or not: a page that wants only things in the game
asks for in_game = 1.

Quest and Mastery Guild goals are tagged by m2db.goals, the guild's ranks, difficulties and task
chains by m2db.guild (tag_guild), combat stats, monster levels, healing, experience and time by
m2db.figures; each module holds its relations' rules, and their tags come after the ones above,
so those keep their ids. m2db.reqs reads a requirement as data from its tag, tag_details and
relation, m2db.goals a goal.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3

# The owner's edits to the explorer's words, read back from docs/verbs-to-review.md by
# `python -m m2db.tags --apply-verbs` (m2db.verbsdoc): {kind: {key: word}}. A word here replaces the
# one written below; the next build writes it to the vocab table and the relations' displays.
EDITS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vocab_edits.json")


def _read_edits():
    try:
        with open(EDITS_PATH, encoding="utf8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


EDITS = _read_edits()


def edited(kind, words):
    """`words` ({key: word}) with the owner's edits of that kind applied."""
    mine = EDITS.get(kind) or {}
    return {k: mine.get(k, v) for k, v in words.items()}


def with_edited_words(display):
    """A drawing with the owner's edits applied to its lead word (kind lead_word, keyed by the word
    as written) and its chips' words (kind chip_word)."""
    if not display:
        return display
    d = json.loads(json.dumps(display))
    leads, chips = EDITS.get("lead_word") or {}, EDITS.get("chip_word") or {}
    if (d.get("lead") or {}).get("word") in leads:
        d["lead"]["word"] = leads[d["lead"]["word"]]
    for c in d.get("chips") or []:
        if isinstance(c, dict):
            for k in ("word", "or_text", "text"):
                if c.get(k) in chips:
                    c[k] = chips[c[k]]
    for x in d.get("extras") or []:
        if x.get("text") in chips:
            x["text"] = chips[x["text"]]
    return d

SCHEMA = """
DROP TABLE IF EXISTS tag_details;
DROP TABLE IF EXISTS tags;
DROP TABLE IF EXISTS relations;
DROP TABLE IF EXISTS vocab;
DROP TABLE IF EXISTS facts;
CREATE TABLE relations (
  rel TEXT PRIMARY KEY, label TEXT, reverse_label TEXT, target_kind TEXT, family TEXT, value_kind TEXT,
  origin TEXT, basis TEXT, display TEXT, display_origin TEXT);
CREATE TABLE tags (
  id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, rel TEXT NOT NULL REFERENCES relations(rel),
  target_uid INTEGER, target_entity TEXT, target_text TEXT, value REAL, value_max REAL, qualifier TEXT,
  list_no INTEGER, is_or INTEGER, in_game INTEGER NOT NULL, target_in_game INTEGER,
  src_table TEXT NOT NULL, src_id INTEGER, json_path TEXT);
CREATE TABLE tag_details (
  tag_id INTEGER NOT NULL REFERENCES tags(id), key TEXT NOT NULL, value REAL, value_text TEXT);
CREATE TABLE vocab (kind TEXT NOT NULL, key TEXT NOT NULL, word TEXT NOT NULL, origin TEXT NOT NULL, basis TEXT NOT NULL,
  PRIMARY KEY (kind, key));
CREATE TABLE facts (key TEXT NOT NULL, subject TEXT, value REAL, value_text TEXT, origin TEXT NOT NULL, basis TEXT NOT NULL);
"""
INDEXES = """
CREATE INDEX tags_rel_target_uid ON tags(rel, target_uid);
CREATE INDEX tags_rel_target_entity ON tags(rel, target_entity, value);
CREATE INDEX tags_rel_target_text ON tags(rel, target_text);
CREATE INDEX tags_uid_rel ON tags(uid, rel);
CREATE INDEX tags_src ON tags(src_table, src_id);
CREATE INDEX tag_details_tag ON tag_details(tag_id, key);
"""
TARGET_COLUMNS = {"thing": "target_uid", "entity": "target_entity", "text": "target_text"}
# target_kind "none": the row has no target, only a value (level_cap).
# The key column of each source table, for a tag's src_id.
SRC_KEYS = {"objects": "uid", "items": "object_uid", "entity_members": "rowid", "monsters": "object_uid"}

# --- Requirements --------------------------------------------------------------------------------
# The field a requirement list sits in decides the relation's first word; its type the second.
GATING_FIELDS = ("Requirements", "UnlockRequirements", "AccessRequirements")
DISPLAY_FIELDS = ("DisplayRequirements",)
REQUIREMENT_PREFIX = {"unlocked_by": ("Unlocked by", "Unlocks", "a field that gates the thing: " + ", ".join(GATING_FIELDS)),
                      "shown_when": ("Shown when", "Shows", "DisplayRequirements: when the thing is shown"),
                      "feature_needs": ("Feature needs", "Needed for a feature of",
                                        "any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, "
                                        "TraplessRequirements, SecondaryRequirements, HighlightRequirements, "
                                        "BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs")}
# requirement type -> (kind, target kind, words, value kind). "thing+entity": the target is a thing,
# and target_entity is the skill or system the row's Component names, where it names one.
REQUIREMENT_KINDS = {
    "Level": ("level", "entity", "level in", "level"),
    "AgilityNumTechniquesLevel": ("technique_count", "entity", "techniques at a level in", "level"),
    "AgilityTechniqueLevel": ("technique", "thing+entity", "technique level", "level"),
    "MasteryGuildRank": ("guild_rank", "thing+entity", "Mastery Guild rank", None),
    "ShopPurchase": ("shop_purchase", "thing+entity", "shop purchase", "quantity"),
    "QuestStepActive": ("quest_step", "thing+entity", "quest step", "step"),
    "QuestTaskGoalActive": ("quest_step", "thing+entity", "quest step", "step"),
    "QuestComplete": ("quest_complete", "thing+entity", "quest completed", None),
    "AstrologyMajorNodeUnlocked": ("astrology_node", "thing+entity", "Astrology node", None),
    "ItemStatistic": ("statistic", "thing", "statistic", "count"),
    "DungeonStatistic": ("statistic", "thing", "statistic", "count"),
    "EnemyStatistic": ("statistic", "thing", "statistic", "count"),
    "SlayerMasterStatistic": ("statistic", "thing", "statistic", "count"),
    "AstrologyEventStatistic": ("statistic", "thing", "statistic", "count"),
    "HuntingAnimalStatistic": ("statistic", "thing", "statistic", "count"),
    "CurrencyStatistic": ("statistic", "thing", "statistic", "count"),
    "AgilityCourseStatistic": ("statistic", "thing", "statistic", "count"),
    "ToolbeltItemEquipped": ("toolbelt", "thing+entity", "item in the toolbelt", "quantity"),
    "EquipmentItemEquipped": ("equipped", "thing+entity", "item equipped", "quantity"),
    "HuntingAnimalSpecies": ("species", "thing", "species trapped", "count"),
    "CharacterUsingCombatStyle": ("combat_style", "thing+entity", "combat style in use", None),
    "FarmingRecipe": ("farming_recipe", "thing", "crop harvested", "count"),
    "CharacterUsingStance": ("stance", "thing+entity", "stance in use", None),
    "PrayerActive": ("prayer_active", "entity", "a prayer active", None),
    "ActionIsActive": ("action_active", "entity", "an action active in", None),
    "FightingSlayerTask": ("slayer_task", "entity", "on a task of", None),
    "DemoLocked": ("demo", "entity", "locked in the demo, by", None),
}
LIST_INDEX = re.compile(r"\[\d+\]$")

# Facts of a requirement tag that its columns do not hold, in tag_details: key -> basis.
DETAIL_KEYS = {
    "type": "the requirement's Type in the game's data (requirements.type), such as ItemStatistic",
    "statistic": "the statistic a statistic requirement counts: its Statistic field, the game's id",
    "techniques": "how many techniques an AgilityNumTechniquesLevel requirement asks for: its NumTechniques field",
    "target_ref": "the id the requirement names where that id matches no thing in the data",
    "quest_task": "a quest step requirement's Task field, as the data writes it (its count's base is not stated). "
                  "The owner's reading, probable and not settled (5 December 2026): Task is the questline",
    "goal_id": "a QuestTaskGoalActive requirement's GoalId field, as the data writes it. The owner's reading, "
               "probable and not settled (5 December 2026): GoalId is the step within the questline",
    "field": "a produces tag's list on the source that names the item (item_sources.detail's first part: Product, "
             "Products, RandomProductsPerHit, ...)",
}

# --- Drawing a requirement ------------------------------------------------------------------------
# How a page draws a tag of each requirement kind, in unlock mode, as a pill (docs/display-methods.md).
# shape: "level" (a level pill: picture, a bar to the cap, the level), "pill" ([ lead : chips ]) or
#   "words" (the requirement's text, after the lead where the drawing has one; no drawing yet).
# lead: {"icon": name} a symbol, {"word": w} an action word, or {"word_from": "verb"} the verb of
#   the statistic the requirement counts (vocab kind statistic_verb).
# lead_picture: "entity" the picture of the skill or system the row names; "target" the target's.
# chips: the things named, in order: "target", or "constellation" (the target node's constellation,
#   relation `constellation`) then "target"; {"of": "target", "or_from": "noun"} the target, or where
#   the row names no thing, a plain chip of its field (a statistic's noun, vocab statistic_noun).
# needs: "a|b" is either field.
# value: how the value is shown. {"show": "times", "above": 1} "× N" on the target's chip (the last chip where there is no target), left out
#   at 1 or less; {"show": "label", "template": ...} a plain chip from the requirement's fields
#   ({step}, {count}, {level}); {"show": "text", "text": ...} a word on the target's chip;
#   {"show": "bar", "cap": ...} a bar to the cap: {"fact": key} from facts, {"rel": "level_cap",
#   "of": "target"} the target's level_cap tag.
# needs: fields the requirement must have for the drawing; without one it is drawn as its text.
# alternatives: "one_pill" requirements of the same relation joined by "or" share a pill
#   ([ equip : A or B ]); "separate" each is drawn on its own.
_TIMES = {"show": "times", "above": 1}
DISPLAY = {
    "level": {"shape": "level", "lead_picture": "entity", "chips": [],
              "value": {"show": "bar", "cap": {"fact": "skill_level_cap"}}, "needs": ["entity", "level"],
              "alternatives": "separate"},
    "technique": {"shape": "level", "lead_picture": "target", "chips": [],
                  "value": {"show": "bar", "cap": {"rel": "level_cap", "of": "target"}}, "needs": ["target", "level"],
                  "alternatives": "separate"},
    # [ (Agility) : techniques × 2  at level 10 ]: N techniques, each at the level or higher (the
    # owner's reading, 4 December 2026); the skill's picture leads, with no word.
    "technique_count": {"shape": "pill", "lead": None, "lead_picture": "entity",
                        "chips": [{"template": "techniques × {count}"}, {"template": "at level {level}"}],
                        "needs": ["count", "level", "entity"]},
    "guild_rank": {"shape": "pill", "lead": {"icon": "guild"}, "lead_picture": "entity", "chips": ["target"],
                   "needs": ["target"]},
    "shop_purchase": {"shape": "pill", "lead": {"icon": "shop"}, "chips": ["target"], "value": _TIMES, "needs": ["target"]},
    "quest_step": {"shape": "pill", "lead": {"icon": "quest"}, "chips": ["target"],
                   "value": {"show": "label", "template": "Step {step}"}, "needs": ["target"]},
    "quest_complete": {"shape": "pill", "lead": {"icon": "quest"}, "chips": ["target"],
                       "value": {"show": "text", "text": "completed"}, "needs": ["target"]},
    "astrology_node": {"shape": "pill", "lead": {"icon": "unlock"}, "chips": ["constellation", "target"],
                       "needs": ["target"]},
    "statistic": {"shape": "pill", "lead": {"word_from": "verb"}, "chips": [{"of": "target", "or_from": "noun"}],
                  "value": dict(_TIMES, unit_from="unit"), "needs": ["target|noun", "verb", "value"]},
    "species": {"shape": "pill", "lead": {"word_from": "verb"}, "chips": ["target"], "value": _TIMES,
                "needs": ["target", "verb", "value"]},
    "farming_recipe": {"shape": "pill", "lead": {"word_from": "verb"}, "chips": ["target"], "value": _TIMES,
                       "needs": ["target", "verb", "value"]},
    "toolbelt": {"shape": "pill", "lead": {"word": "equip"}, "lead_picture": "entity", "chips": ["target"],
                 "value": _TIMES, "needs": ["target"]},
    "equipped": {"shape": "pill", "lead": {"word": "equip"}, "chips": ["target"], "value": _TIMES, "needs": ["target"]},
    "combat_style": {"shape": "pill", "lead": {"word": "use"}, "chips": ["target"], "needs": ["target"]},
    "stance": {"shape": "pill", "lead": {"word": "use"}, "chips": ["target"], "needs": ["target"]},
    "prayer_active": {"shape": "words"},
    "action_active": {"shape": "words"},
    "slayer_task": {"shape": "words"},
    "demo": {"shape": "words"},
}
# The mode each prefix draws in: "unlock" and "feature" as DISPLAY says; "shown" (a condition for
# the thing to be shown at all) leads with the "shown" icon, keeps an action word, drops the kind's
# icon, and draws a level as its text after the icon.
DISPLAY_MODES = {"unlocked_by": "unlock", "shown_when": "shown", "feature_needs": "feature"}

# The word a page says for each lead icon, where the icon is drawn (read by screen readers, and
# the icon's tooltip). "pay" leads a one-time payment to unlock a thing (server.unlock_criteria).
LEAD_ICONS = edited("icon_word", {
    "unlock": "unlock",
    "quest": "quest",
    "shop": "buy",
    "guild": "Mastery Guild",
    "shown": "shown when",
    "pay": "pay once",
})
# Words a page puts between and around pills, the explorer's (relations.json "words"): "or" between
# alternatives, "through" before the parent a condition comes through, "level" between a skill's
# name and its level for screen readers and before a level range, "of" between a level and its
# cap, "none" for a thing with no requirement (read by screen readers; "none_mark" is what shows),
# the plain chips of a goal that names no thing ("monsters", "items", "animals"), whose condition
# it is ("with" the player's, "enemy uses" the enemy's), the ranges of goal conditions ("armour",
# "ward"), "points" after a guild rank's points, the labels of a quest's goal lines ("do",
# "while"), the note under a table of level bars ("cap_note", {cap} and {origin} filled in), and the
# plain chips and chip words of the goals that name no thing or more than one ("attacks", "steps",
# "by" an effect, "in" a location, "worth of items" after a currency, "on a Slayer task", "base prayer cost"
# before the active prayers' cost).
DISPLAY_WORDS = edited("display_word", {"or": "or", "through": "through", "level": "level", "of": "of", "none": "No requirement",
                 "none_mark": "—", "monsters": "monsters", "items": "items", "animals": "animals", "with": "with",
                 "enemy_uses": "enemy uses", "armour": "armour", "ward": "ward", "points": "points", "do": "Do",
                 "while": "While", "cap_note": "Each level's bar runs from 0 to the level cap, {cap}: {origin}.",
                 "attacks": "attacks", "rocks": "rocks", "trees": "trees", "steps": "steps", "shortcuts": "shortcuts",
                 "rare_species": "rare species", "collectables": "collectables", "by": "by", "in": "in", "worth_of_items": "worth of items", "that_want_pets": "that want pets",
                 "on_slayer_task": "on a Slayer task",
                 "prayer_cost": "base prayer cost", "levels": "levels", "by_enemy_ward": "by an enemy's ward"})
# What a page says about a figure's origin where it shows one (the cap note under a level bar).
ORIGIN_WORDS = {
    "game": "from the game's data",
    "explorer": "the explorer's figure, not read from the game's data",
    "owner": "given by the site's owner, not read from the game's data",
}


def display_of(prefix, kind):
    """The drawing of a requirement relation (DISPLAY) in its prefix's mode, as stored in relations.display."""
    d = dict(DISPLAY[kind], mode=DISPLAY_MODES[prefix])
    d.setdefault("lead_picture", None)
    d.setdefault("value", None)
    d.setdefault("needs", [])
    d.setdefault("alternatives", "one_pill" if d["shape"] == "pill" else "separate")
    if d["mode"] == "shown":
        lead = d.get("lead") or {}
        d["lead"] = {"icon": "shown", **({"word": lead["word"]} if "word" in lead else {}),
                     **({"word_from": lead["word_from"]} if "word_from" in lead else {})}
        if d["shape"] == "level":
            d = {"shape": "words", "mode": "shown", "lead": {"icon": "shown"}, "lead_picture": None, "value": None,
                 "needs": [], "alternatives": "separate"}
    d.setdefault("lead", None)
    d.setdefault("chips", [])
    return d


# The verb that leads a statistic requirement's pill ("[ kill : Wolf × 3 ]"): the explorer's
# instruction for each statistic the game's requirements count (vocab kind statistic_verb).
STATISTIC_VERBS = edited("statistic_verb", {
    "MelvorBase:HerbloreItemGained": "make", "MelvorBase:SmithingItemGained": "make",
    "MelvorBase:CookingItemGained": "cook", "MelvorBase:CraftingItemGained": "make",
    "MelvorBase:WoodcuttingItemGained": "cut", "MelvorBase:FishingItemGained": "catch",
    "MelvorBase:MiningItemGained": "mine", "MelvorBase:FiremakingItemSpent": "burn",
    "MelvorBase:BankItemFound": "find", "MelvorBase:CombatEnemyKilled": "kill",
    "MelvorBase:EnemyTasksCompleted": "task", "MelvorBase:SlayerMasterTasksCompleted": "task",
    "MelvorBase:CombatDungeonCompleted": "clear", "MelvorBase:AstrologyTimesEventObserved": "observe",
    "MelvorBase:HuntingAnimalSpeciesTrapped": "trap", "MelvorBase:HuntingAnimalTrapped": "trap",
    "MelvorBase:AgilityCourseCompleted": "complete", "MelvorBase:BankCurrencyFromSale": "sell for",
    "MelvorBase:FarmingRecipeHarvested": "harvest",
    # Counted only by Mastery Guild goals. Each verb follows what the goals' items are: bows,
    # javelins and runes are made; crops harvested; bones, blessed logs and ashes from combat looted;
    # eggs, wool and hides from animals collected; Agility marks and tokens earned; charcoal, ash,
    # soot and cinder come from burning, so "burn for", read as "sell for" is.
    "MelvorBase:FletchingItemGained": "make", "MelvorBase:RunecraftingItemGained": "make",
    "MelvorBase:FarmingItemGained": "harvest", "MelvorBase:CombatItemGained": "loot",
    "MelvorBase:RanchingItemGained": "collect", "MelvorBase:AgilityItemGained": "earn",
    "MelvorBase:FiremakingItemGained": "burn for",
    # Beastcrafting's rings and amulets are its recipes' products, so made; Thieving's items come
    # from its targets, so stolen.
    "MelvorBase:BeastcraftingItemGained": "make", "MelvorBase:ThievingItemGained": "steal",
    # Totals with no target: the nodes unlocked across every constellation (statistic_noun says
    # what is counted); and the time an animal is kept alive, in hours (the owner's unit).
    "MelvorBase:AstrologyTotalMajorNodesUnlocked": "unlock", "MelvorBase:AstrologyTotalMinorNodesUnlocked": "unlock",
    "MelvorBase:RanchingAnimalTimeSpentAliveStatistic": "keep alive",
})
# What a statistic that names no thing counts: the plain chip in place of the target's (vocab kind
# statistic_noun).
STATISTIC_NOUNS = edited("statistic_noun", {"MelvorBase:AstrologyTotalMajorNodesUnlocked": "major nodes",
                   "MelvorBase:AstrologyTotalMinorNodesUnlocked": "minor nodes"})
NOUN_BASIS = ("the explorer's word for what a statistic that names no thing counts, the plain chip in place of a "
              "target in its pill")
# Statistics with no verb: their goals name no thing (a total) or count what the data does not
# explain, so their pill falls back to the sentence (DISPLAY "statistic" needs a target and a verb).
STATISTICS_WITHOUT_VERB = {}
VERB_BASIS = ("the explorer's instruction for the statistic, the action word that leads its requirement pill "
              "(docs/display-methods.md, Counted statistic)")

# Figures the game's data does not hold: (key, subject, value, value_text, origin, basis).
# MelvorBase.json has no experience table and no MaxLevel or LevelCap on a skill: its LevelCap
# fields are Agility techniques' (the level_cap relation) and its MaxLevel fields an Astral
# Offerings reward's.
FACTS = [
    ("skill_level_cap", None, 99, None, "owner",
     "the highest level a skill reaches: the owner confirmed 99 for the base game on 4 December 2026; the game's "
     "data file has no level cap on a skill (its LevelCap and MaxLevel fields searched: Agility techniques' and an "
     "Astral Offerings reward's)"),
    ("statistic_unit", "MelvorBase:RanchingAnimalTimeSpentAliveStatistic", None, "hours", "owner",
     "the owner said on 4 December 2026 that the value is in hours; the game's text catalog agrees "
     "(RanchingAnimalTimeSpentAliveStatistic: \"spend a total of {Current} / {Max} hours alive\")"),
]


def statistic_units():
    """{statistic: unit} from FACTS: the unit of a statistic's value where the owner gave one."""
    return {f[1]: f[3] for f in FACTS if f[0] == "statistic_unit"}

# Each relation's family: what kind of fact it records. Requirement and produces relations are
# set by relation_rows().
FAMILIES = {
    "type": "classification", "owned_by": "membership", "about": "membership", "listed_by": "membership",
    "found_in": "membership", "used_in": "membership", "boosts": "effect", "gives_bonus": "effect",
    "uses_up.item": "economy", "references.item": "economy", "requires.item": "economy",
    "costs.currency": "economy", "gives.currency": "economy", "sells_for": "economy",
    "parent.category": "membership", "parent.subcategory": "membership", "parent.location": "membership",
    "parent.potion_group": "membership", "parent.book": "membership", "element": "classification",
    "equipment_slot": "classification", "weapon_type": "classification", "also_fills": "classification",
    "fits_in_slot": "classification", "slot_type": "classification", "ammo_type": "classification",
    "uses_ammo": "classification", "located_in": "membership", "heist_bonus_of": "membership",
    "constellation": "membership", "in_category": "classification", "level_cap": "limit", "member_of": "membership",
    "capability": "classification", "food_bonus": "classification", "special_attack": "classification",
    "in_set": "membership", "potency": "classification",
}
VALUE_KINDS = {"bonus value": "bonus"}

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
    ("constellation", "MajorNodes", (".MajorNodes[]",), None, "dst"),
]
# Edge relations written after every other tag, so those keep their ids (item_facts): the same
# shape, with the source's types last (None for any).
LATE_EDGE_RELATIONS = [
    ("special_attack", "Attack", (".Capabilities.<cap>.Attacks[].Attack",), ("Attack",), "src", None),
    ("in_set", "Items", (".Items[]",), ("Item",), "dst", ("EquipmentSetBonus",)),
    ("potency", "Potency", (".Potency",), ("HerblorePotionPotency",), "src", ("HerbloreRecipe",)),
]

# rel -> (label, reverse label, target kind, value kind, origin, basis). Requirement and produces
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
    "constellation": ("Constellation", "Major nodes", "thing", None, "game",
                      "an Astrology constellation's MajorNodes list names the node; the row reads from the node to "
                      "the constellation"),
    "in_category": ("Item category", "Items", "text", None, "explorer",
                    "categories.build: every item category other than Found in, Used in and Boosts (those are found_in, "
                    "used_in and boosts); target_text is the category's key, qualifier its family, and the rule is the "
                    "category's basis on its page"),
    "member_of": ("Listed in", "Lists", "thing", None, "game",
                  "an edge one of a container's member lists reads (reverse.CONTAINS) where no parent relation holds "
                  "it: the subject is the member, the target the container, one row per edge; qualifier is the list "
                  "(<container type>.<key>)"),
    "level_cap": ("Level cap", "Level cap of", "none", "level", "game",
                  "the thing's LevelCap field (Agility techniques): the highest level it reaches; value is the cap"),
    # Written after every other tag (item_facts), so those keep their ids.
    "capability": ("Can be", "Items that can be", "text", None, "game",
                   "a key of the item's Capabilities, such as MelvorBase:Food; target_text is the key, one row each"),
    "food_bonus": ("Bonus when eaten", "Food with a bonus", "text", None, "game",
                   "the item's Capabilities.Food.Bonuses is not empty; target_text names that field"),
    "special_attack": ("Special attack", "Items with this special attack", "thing", None, "game",
                       "an entry of the item's Capabilities.Equipment.Attacks: the target is its Attack"),
    "in_set": ("In the set", "Items of the set", "thing", None, "game",
               "an equipment set's (EquipmentSetBonus) Items list names the item; the row reads from the item to the set"),
    "potency": ("Potency", "Recipes of this potency", "thing", None, "game", "a Herblore recipe's Potency field"),
}
LATE_RELATIONS = ("capability", "food_bonus", "special_attack", "in_set", "potency")



def relation_rows(con):
    """Every relation, in the order the tags are written: (rel, label, reverse_label, target_kind,
    family, value_kind, origin, basis, display, display_origin)."""
    import json
    from . import labels
    out = []

    def add(rel, label, reverse, target, unit, origin, basis, family=None, display=None):
        out.append((rel, label, reverse, target, family or FAMILIES[rel], VALUE_KINDS.get(unit, unit), origin, basis,
                    json.dumps(with_edited_words(display), ensure_ascii=False, sort_keys=True) if display else None,
                    "explorer" if display else None))
    for rel in ("type", "owned_by", "about", "listed_by", "found_in", "used_in", "boosts", "gives_bonus"):
        add(rel, *RELATIONS[rel])
    for prefix, (label, reverse, basis) in REQUIREMENT_PREFIX.items():
        seen = set()
        for kind, target, words, unit in REQUIREMENT_KINDS.values():
            if kind in seen:
                continue
            seen.add(kind)
            types = ", ".join(t for t, k in REQUIREMENT_KINDS.items() if k[0] == kind)
            value = {"level": "value is the level", "step": "value is the quest step (the game's Step, counted from 0)",
                     "count": "value is the count", "quantity": "value is the quantity"}.get(unit, "no value")
            entity = ("; target_entity is the skill or system the row's Component names" if target == "thing+entity"
                      else "")
            add(f"{prefix}.{kind}", f"{label}: {words}", f"{reverse}: {words}", target, unit, "game",
                f"requirements of type {types} in {basis}; qualifier is the field, list_no the list within the "
                f"thing, is_or the row's IsOr; {value}{entity}; tag_details hold its type"
                + (", statistic" if kind in ("statistic", "species", "farming_recipe") else "")
                + (", techniques" if kind == "technique_count" else ""),
                family="requirement", display=display_of(prefix, kind))
    for method in sorted(labels.METHODS):
        add(f"produces.{method}", labels.METHODS[method], "Gives", "thing", "chance", "game",
            f"item_sources with method {method}: the source gives the item; value is chance_estimate (the "
            "explorer's estimate of the chance per action from the game's chance, weight and roll chance; "
            "NULL where the data gives none), qualifier the quantity ('2' or '1-3')", family="production")
    for rel in ("uses_up.item", "references.item", "requires.item", "costs.currency", "gives.currency", "sells_for",
                *PARENT_RELS.values(), "element", "equipment_slot", "weapon_type", "also_fills", "fits_in_slot",
                "slot_type", "ammo_type", "uses_ammo", "located_in", "heist_bonus_of", "constellation", "in_category",
                "level_cap"):
        add(rel, *RELATIONS[rel])
    # Written after the relations above, so the tags of those keep their ids.
    from . import figures, goals, guild
    for rel, label, reverse, target, unit, origin, basis, family, display in goals.relation_rows():
        add(rel, label, reverse, target, unit, origin, basis, family=family, display=display)
    for rel, (label, reverse, target, unit, origin, basis, display) in guild.RELATIONS.items():
        add(rel, label, reverse, target, unit, origin, basis, family="guild", display=dict(display, mode="guild"))
    for rel, row in figures.RELATIONS.items():
        add(rel, *row, family=figures.FAMILIES[rel])
    add("member_of", *RELATIONS["member_of"])
    for rel in LATE_RELATIONS:
        add(rel, *RELATIONS[rel])
    return out


# reverse.CONTAINS lists whose edges an edge relation above already holds, member to container.
CONTAINS_RELS = {"AmmoType.ammo": "ammo_type", "AmmoType.weapons": "uses_ammo", "EquipmentType.items": "equipment_slot",
                 "WeaponType.weapons": "weapon_type", "EquipmentType.slots": "slot_type", "ToolbeltSlotType.slots": "slot_type",
                 "PrayerSlotType.slots": "slot_type", "ToolbeltSlotType.items": "fits_in_slot",
                 "PrayerSlotType.prayers": "fits_in_slot"}


def contains_rel(spec):
    """The relation whose tags hold a reverse.CONTAINS list: the parent relation where the list is
    a member's own parent field, an edge relation that holds the same edges (CONTAINS_RELS), else
    member_of (qualifier the list's key, contains_key(spec))."""
    if contains_key(spec) in CONTAINS_RELS:
        return CONTAINS_RELS[contains_key(spec)]
    if not spec.get("out") and spec["rel"] in PARENT_RELS and spec["paths"] == ("." + spec["rel"],):
        return PARENT_RELS[spec["rel"]]
    return "member_of"


def contains_key(spec):
    return f"{spec['container']}.{spec['key']}"


def tag_member_of(w, edges, contains):
    """A member_of tag for each edge a reverse.CONTAINS list reads that no parent relation holds:
    the subject is the member, the target the container, one tag per edge. Written last, so every
    other tag keeps its id."""
    for spec in contains:
        if contains_rel(spec) != "member_of":
            continue
        members = set(spec["members"]) if spec["members"] else None
        for e in edges:
            if e["rel"] != spec["rel"] or e["path"] not in spec["paths"]:
                continue
            container, member = ((e["src_uid"], e["dst_uid"], ) if spec.get("out") else (e["dst_uid"], e["src_uid"]))
            ctype, mtype = (e["src_type"], e["dst_type"]) if spec.get("out") else (e["dst_type"], e["src_type"])
            if ctype != spec["container"] or (members is not None and mtype not in members):
                continue
            w.add(member, "member_of", "edges", e["id"], e["json_path"], target_uid=container, qualifier=contains_key(spec))


def unresolved_ref(data):
    """The game id a requirement's data names besides its statistic, for a row whose target matched no thing."""
    return next((v for k, v in data.items() if isinstance(v, str) and k != "Statistic"
                 and re.match(r"^MelvorBase:\w+$", v)), None)


def number(v):
    return "%g" % v


def list_field(detail):
    """The list a source names the item in, from item_sources.detail ("Products[].Item" -> "Products")."""
    return (detail or "").split(".")[0].replace("[]", "") or None


def item_facts(q, edges):
    """The rows of LATE_RELATIONS, as Writer.add's keywords, in their order: each item's
    capabilities and whether its food gives a bonus (from the item's own data), then the edges of
    LATE_EDGE_RELATIONS."""
    import json
    caps, bonus = [], []
    for o in q("SELECT uid, json, json_path FROM objects WHERE type='Item' ORDER BY uid"):
        raw = json.loads(o["json"]).get("Capabilities")
        for key, cap in (raw.items() if isinstance(raw, dict) else ()):
            at = f"{o['json_path']}.Capabilities['{key}']"
            caps.append(dict(uid=o["uid"], rel="capability", src_table="objects", src_id=o["uid"], json_path=at,
                             target_text=key))
            if key == "MelvorBase:Food" and isinstance(cap, dict) and cap.get("Bonuses"):
                bonus.append(dict(uid=o["uid"], rel="food_bonus", src_table="objects", src_id=o["uid"],
                                  json_path=at + ".Bonuses", target_text="Capabilities.Food.Bonuses"))
    out = caps + bonus
    for name, rel, paths, types, side, src_types in LATE_EDGE_RELATIONS:
        for e in edges:
            if (e["rel"] == rel and e["path"] in paths and (types is None or e["dst_type"] in types)
                    and (src_types is None or e["src_type"] in src_types)):
                subject, target = (e["src_uid"], e["dst_uid"]) if side == "src" else (e["dst_uid"], e["src_uid"])
                out.append(dict(uid=subject, rel=name, src_table="edges", src_id=e["id"], json_path=e["json_path"],
                                target_uid=target))
    return out


def quantity_text(lo, hi):
    if lo is None:
        return None
    return number(lo) if hi is None or hi == lo else f"{number(lo)}-{number(hi)}"


class Writer:
    def __init__(self, con):
        self.rows = []
        self.details = []
        self.in_game = dict(con.execute("SELECT uid, in_game FROM objects"))

    def add(self, uid, rel, src_table, src_id, json_path=None, target_uid=None, target_entity=None, target_text=None,
            value=None, value_max=None, qualifier=None, list_no=None, is_or=None, details=None):
        """Add a tag; its id is its place in the order tags are added, from 1. `details` are its
        tag_details, {key: number or text}."""
        tag_id = len(self.rows) + 1
        self.rows.append((tag_id, uid, rel, target_uid, target_entity, target_text, value, value_max, qualifier, list_no,
                          is_or, self.in_game[uid], self.in_game.get(target_uid) if target_uid is not None else None,
                          src_table, src_id, json_path))
        for key, v in (details or {}).items():
            if v is not None:
                number = isinstance(v, (int, float)) and not isinstance(v, bool)
                self.details.append((tag_id, key, v if number else None, None if number else str(v)))
        return tag_id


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
        aim = ({"target_entity": r["entity"]} if target == "entity" else
               {"target_uid": r["target_uid"], "target_entity": r["entity"] if target == "thing+entity" else None})
        details = {"type": r["type"], "statistic": data.get("Statistic") if isinstance(data.get("Statistic"), str) else None,
                   "techniques": data.get("NumTechniques") if r["type"] == "AgilityNumTechniquesLevel" else None,
                   "target_ref": unresolved_ref(data) if r["target_uid"] is None else None,
                   "quest_task": data.get("Task") if r["type"] in ("QuestStepActive", "QuestTaskGoalActive")
                   and isinstance(data.get("Task"), int) and not isinstance(data.get("Task"), bool) else None,
                   "goal_id": data.get("GoalId") if isinstance(data.get("GoalId"), str) else None}
        by_prefix[prefix].append(dict(uid=r["object_uid"], rel=f"{prefix}.{kind}", src_table="requirements",
                                      src_id=r["id"], json_path=r["json_path"], value=value, qualifier=r["field"],
                                      list_no=list_no, is_or=r["is_or"], details=details, **aim))
    for prefix in REQUIREMENT_PREFIX:
        for row in by_prefix[prefix]:
            w.add(**row)

    for s in q("SELECT * FROM item_sources ORDER BY method, id"):
        w.add(s["source_uid"], "produces." + s["method"], "item_sources", s["id"], s["json_path"], target_uid=s["item_uid"],
              value=s["chance_estimate"], qualifier=quantity_text(s["qty_min"], s["qty_max"]),
              details={"field": list_field(s["detail"])})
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

    # The explorer's item categories, other than the three families above. Some families read the
    # edge tags written above (views.ITEM_TAG_FAMILIES), so those are in the table while they are built.
    # The member_of tags and the item facts (item_facts) are in the table too while they are built
    # (a trap's type is a member_of tag); both are written last, so every other tag keeps its id.
    facts = item_facts(q, edges)
    temp = Writer(con)
    temp.rows, temp.details = list(w.rows), list(w.details)
    tag_member_of(temp, edges, reverse.CONTAINS)
    for row in facts:
        temp.add(**row)
    con.executemany("INSERT INTO tags VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", temp.rows)
    con.executemany("INSERT INTO tag_details VALUES (?,?,?,?)", temp.details)
    built = categories.build(q)["categories"]
    con.execute("DELETE FROM tags")
    con.execute("DELETE FROM tag_details")
    for c in built:
        if c["family"] in ("found", "used", "boosts"):
            continue
        for it in c["items"]:
            w.add(it["uid"], "in_category", "objects", it["uid"], target_text=c["key"], qualifier=c["family"])

    # A thing's own level cap (Agility techniques' LevelCap).
    for o in q("SELECT uid, json, json_path FROM objects WHERE json LIKE '%\"LevelCap\"%' ORDER BY uid"):
        cap = json.loads(o["json"]).get("LevelCap")
        if isinstance(cap, (int, float)) and not isinstance(cap, bool):
            w.add(o["uid"], "level_cap", "objects", o["uid"], f"{o['json_path']}.LevelCap", value=cap)

    # Added after every tag above, so those keep their ids.
    from . import figures, goals, goaltext, guild
    goaltext.write_map(con)
    goals.tag_goals(q, w, entities)
    guild.tag_guild(q, w)
    figures.tag_figures(q, w)
    guild.tag_rank_points(q, w)
    tag_member_of(w, edges, reverse.CONTAINS)
    for row in facts:
        w.add(**row)

    counts = {}
    for row in w.rows:
        counts[row[2]] = counts.get(row[2], 0) + 1
    # A relation is registered only where it has rows (a requirement type appears in some fields only).
    con.executemany("INSERT INTO relations VALUES (?,?,?,?,?,?,?,?,?,?)", [r for r in relation_rows(con) if r[0] in counts])
    con.executemany("INSERT INTO tags VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", w.rows)
    con.executemany("INSERT INTO tag_details VALUES (?,?,?,?)", w.details)
    con.executemany("INSERT INTO vocab VALUES (?,?,?,?,?)",
                    [("statistic_verb", k, v, "explorer", VERB_BASIS) for k, v in sorted(STATISTIC_VERBS.items())]
                    + [("statistic_noun", k, v, "explorer", NOUN_BASIS) for k, v in sorted(STATISTIC_NOUNS.items())]
                    + [("goal_lead", k, v, "explorer", goals.LEAD_BASES.get(k, goals.LEAD_BASIS))
                       for k, v in goals.lead_words()])
    con.executemany("INSERT INTO facts VALUES (?,?,?,?,?,?)", FACTS)
    con.executescript(INDEXES)
    con.row_factory = old_factory
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    ap.add_argument("--verbs-doc", action="store_true", help="write docs/verbs-to-review.md from the database's words")
    ap.add_argument("--apply-verbs", action="store_true", help="copy the words changed in docs/verbs-to-review.md "
                    "into m2db/vocab_edits.json (then run python -m m2db.build)")
    args = ap.parse_args(argv)
    if args.verbs_doc or args.apply_verbs:
        from . import verbsdoc
        if args.apply_verbs:
            changed = verbsdoc.apply()
            print(f"{sum(len(v) for v in changed.values())} changed words written to {EDITS_PATH}")
        if args.verbs_doc:
            con = sqlite3.connect(args.db)
            con.row_factory = sqlite3.Row
            print(f"{verbsdoc.write(con)} words in {verbsdoc.PATH}")
        return
    con = sqlite3.connect(args.db)
    counts = build(con)
    con.commit()
    con.close()
    print(f"{sum(counts.values()):,} tags in {len(counts)} relations")


if __name__ == "__main__":
    main()
