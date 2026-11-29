"""Write docs/term-map.md: every native term the explorer replaces, and what players see instead.

Usage:  python -m m2db.termmap [--db data/melvor2.db] [--out docs/term-map.md]

The type, method, way, link and requirement mappings are read from the code that does the
replacing (labels.py, server.py), so the document cannot drift from them. The page wording
list below mirrors the headings written in web/app.js and has to be kept in step by hand.
"""
from __future__ import annotations

import argparse
import os
import sqlite3

from . import labels, server

# (native view, player view) for wording that lives in the web pages.
PAGE_WORDING = [
    ("Any page", [
        ("objects.type (e.g. ArtisanRecipe)", "plain kind (e.g. Smithing recipe)"),
        ("objects.ref / id (MelvorBase:RuneSword)", "hidden; the name only (Rune Sword)"),
        ("objects.entity (\"Owner entity\")", "Belongs to"),
        ("objects.about_entity", "Is about"),
        ("objects.in_game = 0", "Not listed in the game"),
        ("json_path (\"src\")", "Found at (Data view only)"),
        ("entity_basis / in_game_basis", "How that was decided (Data view only)"),
        ("graph neighbourhood (\"Show in graph\")", "Show connections"),
        ("refs_out / refs_in, raw JSON, EntityConfig memberships", "hidden behind \"Show technical details\""),
        ("requirements", "What you need"),
        ("item_sources rows of this object (\"produces\")", "What it gives"),
        ("item_uses role = consume + currency_amounts (\"consumes\")", "What it costs"),
        ("modifiers", "Bonuses it gives"),
        ("modifiers.target_entity", "Applies to"),
        ("modifier with no template sentence (stats_type.stat_name = value)", "<Stat name>: <value> (the game's data has no sentence for this one)"),
        ("locations (objects that list this one)", "Where it is found"),
    ]),
    ("Item page", [
        ("item_sources (acquisition tree)", "How to get it"),
        ("item_sources.method grouped", "Make it / Gather it / Fight for it / Buy it / Open it from a container / Earn it as a reward"),
        ("no rows in item_sources", "Unknown: nothing in the game's data produces this item"),
        ("items.sells_for_quantity + sells_for_currency (SellsFor)", "Sells for"),
        ("items.capabilities (Equipment, Weapon, Toolbelt ...)", "Item features"),
        ("item_uses (\"Used in\")", "What it is used for"),
        ("item_uses.role = consume", "Ingredient or cost for"),
        ("item_uses.role = requirement", "Required by"),
        ("item_uses.role = reference", "Mentioned by"),
        ("inputs of a source (Ingredients.Items)", "Uses"),
        ("other_requirements of a source", "Also needs"),
        ("qty_min / qty_max", "Amount (\"3 at a time\", \"25-100\")"),
        ("locations of a monster source", "Where"),
    ]),
    ("Chances", [
        ("item_sources.chance_estimate", "a percentage, plus \"about 1 in N\" below 10%"),
        ("chance_estimate = 1", "Always"),
        ("chance_estimate IS NULL", "No single figure (with the reason from chance_basis)"),
        ("chance_basis", "How is this worked out?"),
        ("item_sources.chance (entry Chance)", "Chance given for this entry"),
        ("item_sources.weight_share", "Share of its drop list"),
        ("drop_tables.roll_chance", "Chance the list is rolled"),
        ("method = monster_drop", "per kill"),
        ("method = dungeon_reward", "per completion"),
        ("method = open_container", "per container opened"),
        ("method = shop", "per purchase"),
        ("any other method", "each time"),
    ]),
    ("Monster page", [
        ("Enemy", "Monster"),
        ("monsters.levels", "Levels"),
        ("locations (CombatArea, Dungeon, SlayerMaster)", "Where to find it"),
        ("item_sources of the monster", "Drops"),
        ("Drops.FixedItems (no chance, no weight)", "Dropped without a roll"),
        ("currency_amounts role = produce", "Currency dropped"),
        ("drop_tables (weighted)", "Drop list"),
        ("drop_tables.roll_chance", "This list is rolled N% of the time"),
    ]),
    ("Skill page", [
        ("entity (is_skill = 1)", "Skill"),
        ("entity (is_skill = 0)", "Other parts of the game"),
        ("requirements on the skill's navigation option", "How to unlock this skill (\"You need ...\")"),
        ("/progression here (objects with a Level requirement in their own skill)", "What you can do here, by level"),
        ("/progression elsewhere", "What levels in this skill unlock elsewhere"),
        ("elsewhere rows with no owner entity", "Items and other things"),
        ("skill_links from this entity (\"enables\")", "Helps"),
        ("skill_links to this entity (\"enabled_by\")", "Is helped by"),
        ("recipes.base_experience", "XP"),
        ("recipes.base_interval (milliseconds)", "seconds"),
        ("requirements.level", "Lv N"),
        ("entity_members / owned types", "Everything in <skill>"),
    ]),
    ("Data quality page", [
        ("items with no item_sources", "Items with no known source"),
        ("unresolved_refs", "References that could not be matched"),
        ("unclassified_item_paths", "Item mentions that were not classified"),
        ("modifiers with description IS NULL", "Bonuses without a sentence"),
    ]),
]


def line(native, shown):
    return f"[ {native} -> {shown} ]"


def block(pairs):
    return "```\n" + "\n".join(line(a, b) for a, b in pairs) + "\n```\n"


def render(type_names):
    out = ["# Term map: native view to player view\n",
           "Every internal term the explorer replaces with plainer wording, in the form\n"
           "`[ native view -> player view ]`. The native view is what the game's data file or the\n"
           "database calls a thing, and is what Data view still shows. The player view is the\n"
           "explorer's own wording.\n",
           "This file is generated. Regenerate it with `python -m m2db.termmap` after changing\n"
           "`m2db/labels.py`, the requirement phrases in `m2db/server.py`, or the page wording\n"
           "list in `m2db/termmap.py`.\n"]

    out.append("## Ways to get an item\n\nThe loader's source category (`item_sources.method`) and the "
               "group and label players see.\n")
    pairs = []
    for w in labels.WAYS:
        for m in w["methods"]:
            pairs.append((m, f"{w['label']}: {labels.METHODS[m]}"))
    out.append(block(pairs))
    out.append("The same groups as one-word verbs, used in answer lines and in the `how_to_get` view:\n")
    out.append(block([(", ".join(w["methods"]), w["verb"]) for w in labels.WAYS]))

    out.append("## Connections between skills\n\n`skill_links.kind` and its label.\n")
    out.append(block([(k, f"{v['label']} (one: {v['label_one']})") for k, v in labels.LINK_KINDS.items()]))

    out.append("## Requirement sentences\n\nA requirement is stored as a type plus data. `{target}` is the "
               "object it names, `{entity}` the skill, `{n}` a count such as \"5 times\".\n")
    pairs = [("Level", "{entity} level {level}")]
    pairs += [(t, p) for t, p in server.TYPE_PHRASES.items()]
    pairs += [(f"*Statistic with Statistic = {s}", p) for s, p in server.STATISTIC_PHRASES.items()]
    pairs.append(("any other type (e.g. ItemStatistic, QuestStepActive)",
                  "<type or statistic name split into words>: {target} x {value}"))
    out.append(block(pairs))

    for title, pairs in PAGE_WORDING:
        out.append(f"## {title}\n")
        out.append(block(pairs))

    out.append("## Glossary terms\n\nThe name a concept has in the data, and the word the glossary page uses.\n")
    out.append(block([(g["data_name"], g["term"]) for g in labels.GLOSSARY]))

    special = sorted(t for t in type_names if t in labels.TYPE_OVERRIDES)
    plain = sorted(t for t in type_names if t not in labels.TYPE_OVERRIDES)
    out.append("## Kinds of thing (object types)\n\nRenamed by hand because splitting the name into words "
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
