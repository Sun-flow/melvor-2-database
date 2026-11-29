"""Plain-language names for the game's internal terms.

Everything here is *our wording*, written by reading the structure of the game's data
file. It adds no facts about the game: each label only renames a type, field or loader
category that already exists in the database. The glossary says so entry by entry
(`basis`), so a reader can tell our interpretation from the game's own text.
"""
from __future__ import annotations

import re

# How a player gets hold of something, grouped by what they have to go and do.
WAYS = [
    {"key": "make", "label": "Make it", "verb": "Make",
     "blurb": "Recipes and upgrades that turn other items into this one.",
     "methods": ["craft", "upgrade"]},
    {"key": "gather", "label": "Gather it", "verb": "Gather",
     "blurb": "Skill actions that give this item without needing other items first.",
     "methods": ["skill_action"]},
    {"key": "fight", "label": "Fight for it", "verb": "Fight",
     "blurb": "Monsters that drop it and dungeons that reward it.",
     "methods": ["monster_drop", "dungeon_reward"]},
    {"key": "buy", "label": "Buy it", "verb": "Buy",
     "blurb": "Shop purchases that include this item.",
     "methods": ["shop"]},
    {"key": "open", "label": "Open it from a container", "verb": "Open",
     "blurb": "Other items that can be opened and may contain this one.",
     "methods": ["open_container"]},
    {"key": "reward", "label": "Earn it as a reward", "verb": "Earn",
     "blurb": "Quests, events and reward modes that hand it out.",
     "methods": ["quest_reward", "event", "reward_mode"]},
]
WAY_OF_METHOD = {m: w["key"] for w in WAYS for m in w["methods"]}

METHODS = {
    "craft": "Made with a recipe",
    "upgrade": "Upgraded from another item",
    "skill_action": "Gathered with a skill",
    "monster_drop": "Dropped by a monster",
    "dungeon_reward": "Dungeon completion reward",
    "shop": "Bought in the shop",
    "open_container": "Found inside a container",
    "quest_reward": "Quest reward",
    "event": "Given by a random event",
    "reward_mode": "Given by a skill's reward mode",
}

# Type names that read badly when simply split into words.
TYPE_OVERRIDES = {
    "Enemy": "Monster",
    "ArtisanRecipe": "Recipe",
    "ShopPurchase": "Shop purchase",
    "ItemUpgrade": "Item upgrade",
    "NPC": "Character",
    "CustomNPCIcon": "Character icon",
    "MagicSpell": "Spell",
    "SpellBook": "Spellbook",
    "EntityPage": "Game page",
    "MasteryGuildTask": "Mastery Guild task",
    "MasteryGuildRank": "Mastery Guild rank",
    "MasteryGuildBonus": "Mastery Guild bonus",
    "MasteryGuildCategory": "Mastery Guild difficulty",
    "RecipeCategory": "Recipe category",
    "RecipeSubcategory": "Recipe subcategory",
    "HuntingAnimal": "Huntable animal",
    "RanchingAnimal": "Ranch animal",
    "RanchingAnimalVariant": "Ranch animal variant",
    "AgilityCoursePath": "Agility course path",
    "ToolbeltSlotType": "Toolbelt slot type",
    "CombatPassive": "Monster passive",
    "Attack": "Special attack",
}

LINK_KINDS = {
    "level_requirement": {
        "label": "Level gates", "label_one": "level gate",
        "out": "Things elsewhere that need a level in this skill.",
        "in": "Things in this skill that need a level in another skill."},
    "object_requirement": {
        "label": "Other gates", "label_one": "other gate",
        "out": "Things elsewhere that need something from this skill (a course completed, a rank reached...).",
        "in": "Things in this skill that need something from another skill."},
    "modifier": {
        "label": "Bonuses", "label_one": "bonus",
        "out": "Bonuses granted by this skill's content that apply to another skill.",
        "in": "Bonuses from elsewhere that apply to this skill."},
    "item_flow": {
        "label": "Items supplied", "label_one": "item supplied",
        "out": "Items this skill produces that are spent elsewhere.",
        "in": "Items produced elsewhere that this skill spends."},
}

OURS = "our wording, from the structure of the game's data file"

GLOSSARY = [
    {"term": "Skill", "data_name": "entity (is_skill)",
     "text": "One of the game's trainable activities, such as Mining or Agility. In the data every skill is an "
             "'entity' with its own lists of recipes, tasks and so on. Some entities are not skills: the Shop, "
             "the Bank, Combat, Quests.", "basis": OURS},
    {"term": "Monster", "data_name": "Enemy",
     "text": "Something you fight. Each has combat levels, stats and a list of drops.", "basis": OURS},
    {"term": "Recipe", "data_name": "ArtisanRecipe, CookingRecipe, HerbloreRecipe, MiningRecipe ...",
     "text": "One action a skill can perform. Some recipes use up ingredients (smithing a sword); others just "
             "take time (mining a rock, cutting a tree). The explorer calls the first kind 'Make' and the "
             "second kind 'Gather'.", "basis": OURS},
    {"term": "Shop purchase", "data_name": "ShopPurchase",
     "text": "One entry in the shop. It can give items, a permanent bonus, or both, and can cost currency, "
             "items, or both.", "basis": OURS},
    {"term": "Item upgrade", "data_name": "ItemUpgrade",
     "text": "A way to turn one item into a better one by paying a cost.", "basis": OURS},
    {"term": "Container", "data_name": "Item with the Openable capability",
     "text": "An item that can be opened for other items, such as a chest or a geode.", "basis": OURS},
    {"term": "Drop list", "data_name": "drop_tables",
     "text": "A list of possible rewards. A weighted list gives one entry per roll, and an entry's weight "
             "divided by the total weight is its share of the list. Some lists also have a roll chance: the "
             "chance that the list is rolled at all.", "basis": OURS},
    {"term": "Chance per action", "data_name": "item_sources.chance_estimate",
     "text": "Our estimate of how likely one kill, one catch or one action is to give the item. It multiplies "
             "the pieces the game file gives (entry chance, share of the list, the list's roll chance) and "
             "ignores any bonuses you may have. Where a piece is missing the explorer shows the pieces it has "
             "instead of a single figure.", "basis": "calculated by this explorer from values in the game's data file"},
    {"term": "Requirement", "data_name": "requirements",
     "text": "Something you need before a thing unlocks: usually a skill level, sometimes a quest, a shop "
             "purchase or a number of kills.", "basis": OURS},
    {"term": "Bonus", "data_name": "modifiers",
     "text": "A numeric effect granted by an item, pet, purchase, rank or similar. The sentence shown for a "
             "bonus is filled in from the game's own description templates.",
     "basis": "sentence text comes from the game's template strings; the word 'bonus' is ours"},
    {"term": "Toolbelt", "data_name": "Toolbelt capability, ToolbeltSlot",
     "text": "Each skill has slots that hold items giving bonuses to that skill. An item with a Toolbelt "
             "capability fits one type of slot.", "basis": OURS},
    {"term": "Mastery Guild", "data_name": "MasteryGuildTask, MasteryGuildRank, MasteryGuildBonus",
     "text": "Each skill has a set of tasks, ranks reached by completing them, and bonuses unlocked by rank.",
     "basis": OURS},
    {"term": "Currency", "data_name": "Currency",
     "text": "Something you spend that is not an item, such as Gold Pieces or Slayer Coins.", "basis": OURS},
    {"term": "Unknown", "data_name": "no rows in item_sources",
     "text": "The game's data file contains nothing that produces this item. It may be unfinished content, "
             "or given by game code rather than data. The explorer does not guess.", "basis": OURS},
    {"term": "Not listed in the game", "data_name": "objects.in_game = 0",
     "text": "The object exists in the data file, but none of the game's lists name it and nothing that is in "
             "the game refers to it, so it may be unused or unfinished.", "basis": OURS},
    {"term": "Belongs to", "data_name": "objects.entity, objects.entity_basis",
     "text": "The skill or system an object is part of. Usually the game lists it there directly; when the "
             "explorer worked it out from references instead, Data view says so.", "basis": OURS},
    {"term": "Found at", "data_name": "json_path",
     "text": "Where in the game's data file a fact was read from. Shown in Data view so that anything on a "
             "page can be checked against the game.", "basis": OURS},
]


def split_words(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)


def type_label(type_name: str) -> str:
    if type_name in TYPE_OVERRIDES:
        return TYPE_OVERRIDES[type_name]
    words = split_words(type_name).split(" ")
    return " ".join([words[0]] + [w if w.isupper() else w.lower() for w in words[1:]])


def all_labels(type_names):
    return {
        "types": {t: type_label(t) for t in type_names},
        "methods": METHODS,
        "ways": WAYS,
        "link_kinds": LINK_KINDS,
        "glossary": GLOSSARY,
        "note": "Labels and glossary text are the explorer's own wording. They rename things that exist in "
                "the game's data file and add no outside facts about the game.",
    }
