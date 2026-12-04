"""Write docs/term-map.md: every native term the explorer replaces, and what players see instead.

Usage:  python -m m2db.termmap [--db data/melvor2.db] [--out docs/term-map.md]

The category trees, type names, link kinds and requirement sentences are read from the code
that does the replacing (labels.py, server.py), so the document cannot drift from them.
The native-side descriptions and the page wording lists below are written by hand and have
to be kept in step with labels.category_of / use_category and with web/app.js.
"""
from __future__ import annotations

import argparse
import os
import sqlite3

from . import labels, reqs, server

# What the data looks like for each acquisition category (mirrors labels.category_of).
NATIVE_ACQUISITION = {
    "crafting": "method = craft: a *Recipe with Ingredients.Items (except FarmingRecipe)",
    "upgrading": "method = upgrade: ItemUpgrade.UpgradedItem",
    "farming": "method = craft on a FarmingRecipe",
    "ranching": "method = skill_action on a RanchingAnimal",
    "gathering": "method = skill_action: Woodcutting/Mining/Fishing recipes, HuntingAnimal, Agility courses",
    "thieving": "method = skill_action on a ThievingRecipe",
    "combat": "method = monster_drop: Enemy.Drops",
    "dungeon": "method = dungeon_reward: Dungeon.Rewards",
    "shop": "method = shop: ShopPurchase.Provides.Items",
    "container": "method = open_container: Item with the Openable capability",
    "quest": "method = quest_reward: Quest.Rewards.Items",
    "event": "method = event: AstrologyItemEvent, FiremakingEvent",
    "reward_mode": "method = reward_mode: SacrificialAnvilRewardMode, AstralOfferingsRewardMode",
}

# What the data looks like for each use category (mirrors labels.use_category).
NATIVE_USE = {
    "crafting": "role = consume on a *Recipe (Ingredients)",
    "farming": "role = consume on a FarmingRecipe (Ingredients, AutomationCosts)",
    "upgrading": "role = consume on an ItemUpgrade (Costs)",
    "shop": "role = consume on a ShopPurchase (Costs)",
    "quest": "role = consume on a Quest (Steps[].TasksInOrder[].Costs)",
    "spell": "role = consume under RuneCosts (MagicSpell, Imbuement)",
    "feed": "role = consume under Eats / Treats (RanchingAnimal)",
    "build": "role = consume on a RanchingEnclosure or its upgrade (Costs)",
    "entry": "role = consume on an Agility object (EntryCost, ShortcutCosts)",
    "other_cost": "role = consume anywhere else",
    "unlock_skill": "role = requirement on a *NavigationOption (a skill or page)",
    "unlock": "role = requirement on anything else (under any *Requirements)",
    "set": "role = reference on an EquipmentSetBonus (Items)",
    "goal": "role = reference under a Goal (MasteryGuildTask, Quest)",
    "chain": "role = reference on an ItemUpgrade (RootItems)",
    "mention": "role = reference anywhere else (bonus context, preferred bait …)",
}

NATIVE_REQUIREMENT_GROUP = {
    "level": "Level, AgilityTechniqueLevel, AgilityNumTechniquesLevel",
    "quest": "QuestComplete, QuestStepActive, QuestTaskGoalActive",
    "shop": "ShopPurchase",
    "kills": "EnemyStatistic, DungeonStatistic, SlayerMasterStatistic, AgilityCourseStatistic, "
             "HuntingAnimalStatistic, HuntingAnimalSpecies, FarmingRecipe, ItemStatistic, CurrencyStatistic",
    "guild": "MasteryGuildRank",
    "gear": "EquipmentItemEquipped, ToolbeltItemEquipped",
    "astrology": "AstrologyMajorNodeUnlocked, AstrologyEventStatistic, Astrology*",
    "other": "every other requirement type",
}

# (native view, player view) for wording that lives in the web pages.
PAGE_WORDING = [
    ("Any page", [
        ("objects.type (e.g. ArtisanRecipe)", "Type, in plain words (e.g. Smithing recipe)"),
        ("objects.ref / id (MelvorBase:RuneSword)", "hidden; the name only (Rune Sword)"),
        ("objects.name_is_id = 1 (the id stands in for a name)", "no display name in the game data"),
        ("objects.name_is_id = 2 (Mastery Guild tasks, item upgrades)", "name written by the explorer"),
        ("objects.entity (\"Owner entity\") on an object page", "Part of"),
        ("objects.entity in a Uses table", "Used in"),
        ("objects.entity in an Acquisition table", "Skill"),
        ("objects.type as a table column or filter", "Type"),
        ("objects.type in a Uses table",
         "dropped; shown as a small note only where one skill or system has sources of different types"),
        ("objects.about_entity", "Is about"),
        ("objects.in_game = 0", "Not listed in the game"),
        ("json_path", "Found at (Data view only)"),
        ("entity_basis / in_game_basis", "How that was decided (Data view only)"),
        ("graph neighbourhood of one object", "Connections (\"Show connections\")"),
        ("refs_out / refs_in, raw JSON, EntityConfig memberships", "hidden behind \"Show technical details\""),
        ("requirements", "Requirements"),
        ("requirements.field = Requirements / UnlockRequirements / AccessRequirements",
         "General / To unlock / To access (headings shown only where several fields exist)"),
        ("item_sources rows of this object (\"produces\")", "Output"),
        ("item_uses role = consume + currency_amounts (\"consumes\")", "Costs"),
        ("item_uses role = requirement", "Item costs"),
        ("item_uses with any other role", "Item mentions"),
        ("modifiers", "Bonuses"),
        ("modifiers.target_entity", "Applies to"),
        ("modifier with no template sentence (stats_type.stat_name = value)",
         "<Stat name>: <value> (the game's data has no sentence for this one)"),
        ("locations (objects that list this one)", "Locations"),
    ]),
    ("Item page", [
        ("item_sources", "Acquisition"),
        ("item_uses", "Uses"),
        ("no rows in item_sources", "Unknown: nothing in the game's data produces this item"),
        ("items.sells_for_quantity + sells_for_currency (SellsFor)", "Sells for"),
        ("items.capabilities (Equipment, Weapon, Toolbelt …)", "Item features"),
        ("qty_min / qty_max", "Amount (\"3\", \"25–100\")"),
        ("item_uses.quantity next to a name", "N × Name (\"2 × Runite Bar\")"),
    ]),
    ("Chances", [
        ("item_sources.chance_estimate", "a percentage (\"15%\", \"0.75%\"), plus \"1 in N\" below 10%"),
        ("chance_estimate >= 0.9995", "Always"),
        ("chance_estimate IS NULL", "No single figure (with the reason in plain words)"),
        ("chance_basis", "How is this worked out? (plain words; the chance_basis text itself is Data view only)"),
        ("item_sources.chance (entry Chance)", "Chance given in the game's data"),
        ("item_sources.weight_share", "Share of its drop list"),
        ("drop_tables.roll_chance", "Chance the list is rolled"),
    ]),
    ("Monster page", [
        ("Enemy", "Monster"),
        ("monsters.levels", "Levels"),
        ("locations (CombatArea, Dungeon, SlayerMaster)", "Locations"),
        ("item_sources of the monster", "Drops"),
        ("Drops.FixedItems (no chance, no weight)", "Dropped without a roll"),
        ("currency_amounts role = produce", "Currency dropped"),
        ("drop_tables (weighted)", "Drop list"),
        ("drop_tables.roll_chance", "This list is rolled N% of the time"),
    ]),
    ("Skill page", [
        ("entity (is_skill = 1)", "Skill"),
        ("entity (is_skill = 0)", "System (listed under \"Other systems\")"),
        ("requirements on the skill's navigation option", "Unlock (\"You need …\")"),
        ("/progression here (objects with a Level requirement in their own skill)", "Skill unlocks"),
        ("/progression elsewhere", "Global unlocks"),
        ("elsewhere rows with no owner entity", "Items and other things"),
        ("skill_links of this entity", "Connections"),
        ("skill_links from this entity (\"enables\")", "Supports"),
        ("skill_links to this entity (\"enabled_by\")", "Relies on"),
        ("recipes.base_experience", "XP"),
        ("recipes.base_interval (milliseconds)", "seconds (\"2 s\")"),
        ("requirements.level", "Level N"),
        ("entity_members / owned types", "Everything in <skill>"),
    ]),
    ("Data quality page", [
        ("items with no item_sources", "Items with no known source"),
        ("unresolved_refs", "References that could not be matched"),
        ("objects.entity_basis, counted", "How \"Part of\" was decided"),
        ("objects.in_game = 0, counted by type", "Not listed in the game"),
        ("unclassified_item_paths", "Item mentions that were not classified"),
        ("modifiers with description IS NULL", "Bonuses without a sentence"),
    ]),
]


def line(native, shown):
    return f"[ {native} -> {shown} ]"


def block(pairs):
    return "```\n" + "\n".join(line(a, b) for a, b in pairs) + "\n```\n"


def tree(root_native, root_label, children):
    """children: (indent, native, label, row_shape or None)"""
    out = [f"* **{root_label}** `{line(root_native, root_label)}`"]
    for indent, native, label, row in children:
        pad = "   " * indent
        out.append(f"{pad}* **{label}** `{line(native, label)}`")
        if row:
            out.append(f"{pad}   * row: {row}")
    return "\n".join(out) + "\n"


def render(type_names):
    out = ["# Term map: native view to player view\n",
           "Every internal term the explorer replaces with plainer wording, in the form\n"
           "`[ native view -> player view ]`. The native view is what the game's data file or the\n"
           "database calls a thing, and is what Data view still shows. The player view is the\n"
           "explorer's own wording. Trees show how a page section is laid out: each branch is a\n"
           "sub-section, and `row:` lists the columns of its table.\n",
           "This file is generated. Regenerate it with `python -m m2db.termmap` after changing\n"
           "`m2db/labels.py`, the requirement phrases in `m2db/server.py`, or the hand-written\n"
           "lists in `m2db/termmap.py`.\n"]

    out.append("## Acquisition: where an item comes from\n\n`item_sources.method` is the loader's "
               "category; the explorer splits it further by the type of the source.\n")
    kids = []
    for c in labels.CATEGORIES:
        row = " | ".join(col["label"] for col in c["columns"])
        kids.append((2 if c.get("parent") else 1, NATIVE_ACQUISITION[c["key"]], c["label"], row))
    out.append(tree("item_sources", "Acquisition", kids))
    out.append("Names for the list an item sits in inside its source (first part of `item_sources.detail`), "
               "shown in the \"Given as\" column:\n")
    out.append(block(sorted(labels.LIST_NAMES.items())))

    out.append("## Uses: what an item is for\n\n`item_uses.role` plus the type of the object using the item.\n")
    out.append(tree("item_uses", "Uses",
                    [(1, NATIVE_USE[c["key"]], c["label"], None) for c in labels.USE_CATEGORIES]))

    out.append("## Requirements: what you need first\n\n`requirements.type`, grouped by what the player has "
               "to go and do.\n")
    out.append(tree("requirements", "Requirements",
                    [(1, NATIVE_REQUIREMENT_GROUP[g["key"]], g["label"], None) for g in labels.REQUIREMENT_GROUPS]))
    out.append("Sentences. `{target}` is the object the requirement names, `{entity}` the skill, `{n}` a count "
               "such as \"5 times\". Every name in a sentence is a link.\n")
    pairs = [("Level", "{entity} level {level}")]
    # A tuple is phrases tried in order; the first that can be filled is used.
    pairs += [(k, " | else: ".join(v) if isinstance(v, tuple) else v) for k, v in reqs.TYPE_PHRASES.items()]
    pairs += [(f"*Statistic with Statistic = {s}", p) for s, p in reqs.STATISTIC_PHRASES.items()]
    pairs.append(("any other type or statistic with no phrase",
                  "<type or statistic name split into words>: {target} × {value}"))
    out.append(block(pairs))

    out.append("## Mastery Guild task names\n\nA task has no name in the game's file, only goals. Each goal "
               "becomes a short phrase, and a task with more than one goal joins them with \" · \". `{Field}` is "
               "a field of the goal's data (an object's name or a number), `{A|B|words}` the first field present "
               "or else the words, `{n}` the amount, and a `[bracketed part]` is dropped when its field is "
               "missing. The native side is the goal's `Type`, or `Type/Statistic` for a statistic threshold.\n")
    out.append(block(list(labels.TASK_PHRASES.items())))
    out.append("A goal type with no phrase is shown as its own name split into words.\n")

    out.append("## Connections between skills\n\n`skill_links.kind` and its label.\n")
    out.append(block([(k, f"{v['label']} (one: {v['label_one']})") for k, v in labels.LINK_KINDS.items()]))

    for title, pairs in PAGE_WORDING:
        out.append(f"## {title}\n")
        out.append(block(pairs))

    out.append("## Glossary terms\n\nThe name a concept has in the data, and the word the glossary page uses.\n")
    out.append(block([(g["data_name"], g["term"]) for g in labels.GLOSSARY]))

    special = sorted(t for t in type_names if t in labels.TYPE_OVERRIDES)
    plain = sorted(t for t in type_names if t not in labels.TYPE_OVERRIDES)
    out.append("## Types\n\nThe game's object types. Renamed by hand because splitting the name into words "
               "reads badly:\n")
    out.append(block([(t, labels.type_label(t)) for t in special]))
    out.append("An `ArtisanRecipe` also takes its skill's name, so it shows as \"Smithing recipe\", "
               "\"Crafting recipe\" and so on.\n")
    out.append("All other types are split into words:\n")
    out.append(block([(t, labels.type_label(t)) for t in plain]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    ap.add_argument("--out", default=os.path.join("docs", "term-map.md"))
    args = ap.parse_args(argv)
    con = sqlite3.connect(f"file:{os.path.abspath(args.db).replace(os.sep, '/')}?mode=ro", uri=True)
    types = [r[0] for r in con.execute("SELECT DISTINCT type FROM objects ORDER BY type")]
    con.close()
    text = render(types)
    with open(args.out, "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    print(f"wrote {args.out}: {text.count('[ ')} mappings")


if __name__ == "__main__":
    main()
