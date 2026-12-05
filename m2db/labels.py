"""Plain-language names for the game's internal terms.

Everything here is *our wording*, written by reading the structure of the game's data
file. It adds no facts about the game: each label only renames a type, field or loader
category that already exists in the database. The glossary says so entry by entry
(`basis`), so a reader can tell our interpretation from the game's own text.
"""
from __future__ import annotations

import re

METHODS = {
    "craft": "Made with a recipe",
    "upgrade": "Upgraded from another item",
    "skill_action": "Given by a skill action",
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
        "label": "Level requirements", "label_one": "level requirement",
        "out": "Things elsewhere that need a level in this skill.",
        "in": "Things in this skill that need a level in another skill."},
    "object_requirement": {
        "label": "Other requirements", "label_one": "other requirement",
        "out": "Things elsewhere that need something from this skill (a course completed, a rank reached…).",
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

OURS = "the explorer's wording, from the structure of the game's data file"

GLOSSARY = [
    {"term": "Skill", "data_name": "entity (is_skill)",
     "text": "A trainable activity, such as Mining or Agility. Other parts of the game, such as the Shop, the "
             "Bank, Combat and Quests, are systems and not skills.", "basis": OURS},
    {"term": "Monster", "data_name": "Enemy",
     "text": "Something you fight. Its page shows its levels and, where the data gives them, its drops.", "basis": OURS},
    {"term": "Recipe", "data_name": "ArtisanRecipe, CookingRecipe, HerbloreRecipe, MiningRecipe …",
     "text": "One action a skill can perform. Some recipes use up ingredients (smithing a sword); others just "
             "take time (mining a rock, cutting a tree). The explorer files the first kind under Recipes or Farming and the "
             "second kind under Gathering, Thieving or Ranching.", "basis": OURS},
    {"term": "Shop purchase", "data_name": "ShopPurchase",
     "text": "One entry in the shop. It can give items, a bonus, or both, and can cost currency, "
             "items, or both.", "basis": OURS},
    {"term": "Item upgrade", "data_name": "ItemUpgrade",
     "text": "A way to turn one item into another by paying a cost.", "basis": OURS},
    {"term": "Container", "data_name": "Item with the Openable capability",
     "text": "An item that can be opened for other items, such as a chest or a geode.", "basis": OURS},
    {"term": "Drop list", "data_name": "drop_tables",
     "text": "A list of possible rewards. A weighted list gives one entry per roll, and an entry's weight "
             "divided by the total weight is its share of the list. Some lists also have a roll chance: the "
             "chance that the list is rolled at all.", "basis": OURS},
    {"term": "Chance per action", "data_name": "item_sources.chance_estimate",
     "text": "The explorer's estimate of how likely one kill, one catch or one action is to give the item. It multiplies "
             "the pieces the game file gives (entry chance, share of the list, the list's roll chance) and "
             "ignores any bonuses you may have. Where a piece is missing the explorer shows the pieces it has "
             "instead of a single figure.", "basis": "calculated by this explorer from values in the game's data file"},
    {"term": "Requirement", "data_name": "requirements",
     "text": "Something you need before a thing unlocks: usually a skill level, sometimes a quest, a shop "
             "purchase or a number of kills.", "basis": OURS},
    {"term": "Bonus", "data_name": "modifiers",
     "text": "A numeric effect granted by an item, pet, purchase, rank or similar. The sentence shown for a "
             "bonus is filled in from the game's own description templates.",
     "basis": "sentence text comes from the game's template strings; the word 'bonus' is the explorer's"},
    {"term": "Toolbelt", "data_name": "Toolbelt capability, ToolbeltSlot",
     "text": "Slots that hold items. An item with a Toolbelt capability fits one type of slot.", "basis": OURS},
    {"term": "Mastery Guild", "data_name": "MasteryGuildTask, MasteryGuildRank, MasteryGuildBonus",
     "text": "Mastery Guild tasks, ranks and rank bonuses, listed per skill.",
     "basis": OURS},
    {"term": "Currency", "data_name": "Currency",
     "text": "Something you spend that is not an item, such as Gold Pieces or Slayer Coins.", "basis": OURS},
    {"term": "Unknown", "data_name": "no rows in item_sources",
     "text": "The game's data file contains nothing that produces this item. It may be unfinished content, "
             "or given by game code rather than data. The explorer does not guess.", "basis": OURS},
    {"term": "Not listed in the game", "data_name": "objects.in_game = 0",
     "text": "It exists in the game's data, but none of the game's lists name it and nothing that is in "
             "the game refers to it, so it may be unused or unfinished.", "basis": OURS},
    {"term": "Part of", "data_name": "objects.entity, objects.entity_basis",
     "text": "The skill or system a thing is part of. Usually the game lists it there directly; when the "
             "explorer worked it out from references instead, Data view says so.", "basis": OURS},
    {"term": "Found at", "data_name": "json_path",
     "text": "Where in the game's data file a fact was read from. Shown in Data view so that anything on a "
             "page can be checked against the game.", "basis": OURS},
]


def split_words(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)


def bonus_label(stat_name: str, combat_stat: str | None = None) -> str:
    """A reader's name for a bonus stat. The explorer's wording, built from the data's stat name.

    "FlatStealth" is "Stealth", "PercentMaxHit" is "Max hit %". A bonus to a named combat stat
    takes that stat's own name from the game ("Lifesteal"), since the data's stat name there
    ("FlatCombatStatValue") covers every combat stat at once.
    """
    percent = False
    name = stat_name
    for prefix in ("Global", ""):
        if name.startswith(prefix + "Flat"):
            name = prefix + name[len(prefix) + 4:]
        elif name.startswith(prefix + "Percent"):
            name, percent = prefix + name[len(prefix) + 7:], True
    if combat_stat:
        text = combat_stat
    else:
        words = split_words(name).split(" ")
        text = " ".join([words[0]] + [w if w.isupper() else w.lower() for w in words[1:]])
    return text + (" %" if percent else "")


# Columns run from what is needed to what is gained: who or what, the skill and other needs,
# the cost, then the chance and amount.
# Where a player gets an item, as categories. Each category has its own row shape
# (`columns`), because a recipe, a monster and a shop entry need different facts shown.
def col(key, label):
    return {"key": key, "label": label}


CATEGORIES = [
    {"key": "crafting", "label": "Recipes", "source_label": "Recipe",
     "blurb": "Recipes that turn other items into this one.",
     "columns": [col("source", "Recipe"), col("skill_level", "Skill"), col("ingredients", "Ingredients"),
                 col("amount", "Makes"), col("xp", "XP"), col("time", "Time")]},
    {"key": "upgrading", "label": "Upgrading", "source_label": "Upgrade",
     "blurb": "Upgrades that turn another item into this one.",
     "columns": [col("source", "Upgrade"), col("requirements", "Needs"), col("ingredients", "Materials"),
                 col("amount", "Makes")]},
    {"key": "farming", "label": "Farming", "source_label": "Crop",
     "blurb": "Crops that grow into this item. Planting has a cost, and the crop then grows on its own.",
     "columns": [col("source", "Crop"), col("skill_level", "Skill"), col("ingredients", "Planting cost"),
                 col("amount", "Harvest"), col("xp", "XP")]},
    {"key": "ranching", "label": "Ranching", "source_label": "Animal",
     "blurb": "Ranch animals that produce this item over time.",
     "columns": [col("source", "Animal"), col("skill_level", "Skill"), col("chance", "Chance per action"),
                 col("amount", "Amount")]},
    {"key": "gathering", "label": "Gathering", "source_label": "Source",
     "blurb": "Skill actions that give this item without using up other items.",
     "columns": [col("source", "Source"), col("skill_level", "Skill"), col("list", "Given as"),
                 col("chance", "Chance per action"), col("amount", "Amount")]},
    {"key": "thieving", "label": "Thieving", "source_label": "Target",
     "blurb": "Targets this item can be stolen from.",
     "columns": [col("source", "Target"), col("skill_level", "Skill"), col("list", "Given as"),
                 col("chance", "Chance per action"), col("amount", "Amount")]},
    {"key": "combat", "label": "Combat", "source_label": "Monster",
     "blurb": "Monsters that drop this item, and where each is found.",
     "columns": [col("source", "Monster"), col("zone", "Area"), col("chance", "Chance per kill"),
                 col("amount", "Amount")]},
    {"key": "dungeon", "label": "Dungeon rewards", "source_label": "Dungeon", "parent": "combat",
     "blurb": "Dungeons that give this item for completing them.",
     "columns": [col("source", "Dungeon"), col("requirements", "Needs"), col("chance", "Chance per completion"),
                 col("amount", "Amount")]},
    {"key": "shop", "label": "Shop", "source_label": "Purchase",
     "blurb": "Shop purchases that include this item.",
     "columns": [col("source", "Purchase"), col("requirements", "Needs"), col("cost", "Cost"),
                 col("amount", "Amount"), col("description", "Description"), col("limit", "Buy limit")]},
    {"key": "container", "label": "Containers", "source_label": "Container",
     "blurb": "Items that can be opened and may contain this one.",
     "columns": [col("source", "Container"), col("chance", "Chance per open"), col("amount", "Amount"),
                 col("origin", "Comes from")]},
    {"key": "quest", "label": "Quest rewards", "source_label": "Quest",
     "blurb": "Quests that reward this item.",
     "columns": [col("source", "Quest"), col("act", "Quest category"), col("amount", "Amount")]},
    {"key": "event", "label": "Random events", "source_label": "Event",
     "blurb": "Events that can happen while training a skill and hand out this item.",
     "columns": [col("source", "Event"), col("skill", "Skill"), col("requirements", "Needs"),
                 col("chance", "Chance per action"), col("amount", "Amount")]},
    {"key": "reward_mode", "label": "Skill reward modes", "source_label": "Mode",
     "blurb": "Reward modes of a skill that can pay out this item.",
     "columns": [col("source", "Mode"), col("skill", "Skill"), col("requirements", "Needs"),
                 col("chance", "Chance per action"), col("amount", "Amount")]},
]
CATEGORY_BY_KEY = {c["key"]: c for c in CATEGORIES}


def category_of(method: str, source_type: str) -> str:
    """Acquisition category for one item source, from the loader's method and the source's type."""
    if method == "craft":
        return "farming" if source_type == "FarmingRecipe" else "crafting"
    if method == "upgrade":
        return "upgrading"
    if method == "skill_action":
        if source_type == "ThievingRecipe":
            return "thieving"
        if source_type == "RanchingAnimal":
            return "ranching"
        return "gathering"
    return {"monster_drop": "combat", "dungeon_reward": "dungeon", "shop": "shop",
            "open_container": "container", "quest_reward": "quest", "event": "event",
            "reward_mode": "reward_mode"}.get(method, "gathering")


# The list inside a source that an item sits in, in plain words (first segment of item_sources.detail).
LIST_NAMES = {
    "Product": "Main product", "Products": "Product",
    "CommonDropTable": "Common loot", "RareDropTable": "Rare loot", "CompletionDropTable": "Completion loot",
    "RandomProducts": "Catch", "SpecialProducts": "Special catch", "JunkItem": "Junk catch",
    "RandomProductsPerHit": "Bonus per hit", "RandomProductsPerCut": "Bonus per cut",
    "SurveyingProducts": "Surveying find", "ExtraProducts": "Species extra",
    "RandomObstacleProducts": "Random obstacle reward", "CompletionRewards": "Completion reward",
    "TimedCompletionRewards": "Timed completion reward",
}


def list_name(detail: str) -> str:
    first = re.split(r"[.\[]", detail or "", maxsplit=1)[0]
    return LIST_NAMES.get(first, split_words(first))


# Costs that are not the price of the thing itself, by the field they sit in (first segment of
# item_uses.detail or currency_amounts.detail), in plain words. Any other cost field is the thing's
# own cost (Costs, Ingredients, Cost, EntryCost, RuneCosts, PurchaseCosts, quest Steps), which
# a page shows first and without a heading.
COST_GROUPS = {
    "AutomationCosts": "To automate",
    "Eats": "Eats",
    "Treats": "Treats",
    "RerollCost": "To reroll",
    "BlockCost": "To block",
}


def cost_field(detail: str) -> str:
    """The field a cost row comes from: 'AutomationCosts[].Item' -> 'AutomationCosts'."""
    return re.split(r"[.\[]", detail or "", maxsplit=1)[0]


def cost_group(detail: str):
    """The heading for a cost row's group, or None for the thing's own cost."""
    return COST_GROUPS.get(cost_field(detail))


# The game's formatting marks in its text boxes. [img]...[/img] holds a picture's path, so the
# whole tag goes; the others only wrap words, so the words stay.
IMAGE_MARK = re.compile(r"\[img(?:[ =][^\]]*)?\].*?\[/img\]", re.I | re.S)
FORMAT_MARK = re.compile(r"\[/?(?:b|i|u|s|color|url|center|font|font_size|outline_color|outline_size)"
                         r"(?:=[^\]]*)?\]", re.I)


def strip_marks(text: str) -> str:
    """Text without the game's formatting marks. Name placeholders ([Companion Name]) stay as written."""
    if not isinstance(text, str):
        return text
    return re.sub(r"[ \t]{2,}", " ", FORMAT_MARK.sub("", IMAGE_MARK.sub("", text)))


def plain_text(text):
    """strip_marks, then trimmed. None stays None."""
    return strip_marks(text).strip() if isinstance(text, str) else text


# What an item is used for: the mirror of the acquisition categories.
USE_CATEGORIES = [
    {"key": "crafting", "label": "Crafting ingredient", "blurb": "Recipes that use this item up."},
    {"key": "farming", "label": "Farming cost", "blurb": "Crops that need this item to plant or automate."},
    {"key": "upgrading", "label": "Upgrade material", "blurb": "Upgrades that use this item up."},
    {"key": "shop", "label": "Shop cost", "blurb": "Shop purchases paid for with this item."},
    {"key": "quest", "label": "Quest hand-in", "blurb": "Quests that take this item from you."},
    {"key": "spell", "label": "Spell cost", "blurb": "Spells and imbuements that spend this item."},
    {"key": "bait", "label": "Bait", "blurb": "The skill this item is bait for, and animals that prefer it as bait."},
    {"key": "trap", "label": "Trap", "blurb": "The trap type this item is."},
    {"key": "compost", "label": "Compost", "blurb": "The skill this item is compost for."},
    {"key": "toolbelt", "label": "Toolbelt slot", "blurb": "The toolbelt slot this item fits in."},
    {"key": "feed", "label": "Animal feed", "blurb": "Ranch animals that eat this item."},
    {"key": "build", "label": "Building cost", "blurb": "Enclosures and upgrades built with this item."},
    {"key": "entry", "label": "Entry cost", "blurb": "Courses and shortcuts that charge this item."},
    {"key": "other_cost", "label": "Other cost", "blurb": "Other things that use this item up."},
    {"key": "unlock_skill", "label": "Skill or page unlock",
     "blurb": "Skills and game pages that need this item before they open."},
    {"key": "unlock", "label": "Unlock requirement", "blurb": "Other things that require having or having used this item."},
    {"key": "set", "label": "Equipment set", "blurb": "Set bonuses this item counts towards."},
    {"key": "goal", "label": "Task or quest goal", "blurb": "Tasks and quests whose goal involves this item."},
    {"key": "chain", "label": "Upgrade chain", "blurb": "Upgrades that start from this item."},
    {"key": "mention", "label": "Other mentions", "blurb": "Anything else whose data names this item."},
]


# Uses of an item read from its own capabilities (server.capability_uses): capability -> use
# category. A Toolbelt or HuntingTrap capability names the slot or trap type (an edge); a FishingBait
# or Compost one names the skill its bonuses are for (their LocalContext's Entity).
CAPABILITY_USES = {"MelvorBase:Toolbelt": "toolbelt", "MelvorBase:HuntingTrap": "trap", "MelvorBase:FishingBait": "bait",
                   "MelvorBase:Compost": "compost"}
# References that are uses: item_uses detail -> use category (an animal's PreferredBait).
USE_REFERENCES = {"PreferredBait": "bait"}


def use_category(role: str, object_type: str, detail: str) -> str:
    """Use category for one item_uses row."""
    d = detail or ""
    if role == "use" or (role == "reference" and d in USE_REFERENCES):
        return USE_REFERENCES.get(d) or next((k for cap, k in CAPABILITY_USES.items() if cap in d), "mention")
    if role == "requirement":
        return "unlock_skill" if object_type.endswith("NavigationOption") else "unlock"
    if role == "consume":
        if object_type == "FarmingRecipe":
            return "farming"
        if object_type.endswith("Recipe"):
            return "crafting"
        if object_type == "ItemUpgrade":
            return "upgrading"
        if object_type == "ShopPurchase":
            return "shop"
        if object_type == "Quest":
            return "quest"
        if "RuneCosts" in d:
            return "spell"
        if d.startswith(("Eats", "Treats")):
            return "feed"
        if object_type.startswith("RanchingEnclosure"):
            return "build"
        if object_type.startswith("Agility"):
            return "entry"
        return "other_cost"
    if object_type == "EquipmentSetBonus":
        return "set"
    if "Goal" in d:
        return "goal"
    if object_type == "ItemUpgrade":
        return "chain"
    return "mention"


# Requirements grouped by what the player has to go and do.
REQUIREMENT_GROUPS = [
    {"key": "level", "label": "Skill levels"},
    {"key": "quest", "label": "Quests"},
    {"key": "shop", "label": "Shop purchases"},
    {"key": "kills", "label": "Totals and counts"},
    {"key": "guild", "label": "Mastery Guild rank"},
    {"key": "gear", "label": "Equipment and toolbelt"},
    {"key": "astrology", "label": "Astrology"},
    {"key": "other", "label": "Other"},
]


def requirement_group(req_type: str) -> str:
    if req_type == "Level" or req_type.endswith("TechniqueLevel") or req_type.endswith("TechniquesLevel"):
        return "level"
    if req_type.startswith("Quest"):
        return "quest"
    if req_type == "ShopPurchase":
        return "shop"
    if req_type in ("EnemyStatistic", "DungeonStatistic", "SlayerMasterStatistic", "AgilityCourseStatistic",
                    "HuntingAnimalStatistic", "HuntingAnimalSpecies", "FarmingRecipe", "ItemStatistic",
                    "CurrencyStatistic"):
        return "kills"
    if req_type == "MasteryGuildRank":
        return "guild"
    if req_type in ("EquipmentItemEquipped", "ToolbeltItemEquipped"):
        return "gear"
    if req_type.startswith("Astrology"):
        return "astrology"
    return "other"


# Older name kept so existing callers keep working: one entry per category.
WAYS = [{"key": c["key"], "label": c["label"], "verb": c["label"], "blurb": c["blurb"], "methods": []}
        for c in CATEGORIES]


# Short names for Mastery Guild tasks, which have no name in the game's file.
# Key: the goal's Type, or "Type/Statistic" when the goal is a statistic threshold.
# {Field} is replaced by that field of the goal's data (an object's name, or a number);
# {A|B|words} takes the first field present, else the literal words; {n} is the amount
# (MaxProgress, Value or Count); {Field:s} shows milliseconds as seconds; {skill} is the
# skill the goal's component names. A [bracketed part] is dropped when a field in it is
# missing, and {Flag?} is empty text that counts as present only when the flag is true.
TASK_PHRASES = {
    # Pattern A, a counted action:  Verb object × n   (× 1 is left out)
    # Pattern B, a running total:   Noun phrase: n
    # Pattern C, a state to reach:  no count
    # --- Goal: progress made while the task is active ---
    "CombatKillEnemy": "Kill {Enemy|monsters}[ with {PlayerCombatStyle}] × {n}",
    "CombatKillEnemyTime": "Kill {Enemy|monsters} within {TimeMS:s} × {n}",
    "CombatDamageEnemy": "Damage dealt: {n}",
    "CombatSingleHitDamage": "Hits of {MinDamage}+ damage: {n}",
    "CombatEvadeAttacks": "Attacks evaded: {n}",
    "CombatHealFromAutoEat": "Healed by auto eat: {n}",
    "CombatStealHitpoints": "Hitpoints stolen: {n}",
    "CombatDamageDealtByEffect": "Damage from {CombatEffect|effects}: {n}",
    "CombatApplyEffect": "Apply {Effect|effects} × {n}",
    "CombatDamageNegatedByWard": "Damage negated by ward: {n}",
    "SpendPrayerCurrency": "{Currency|Currency} spent: {n}",
    "ArtisanCreateRecipe": "Create {Recipe|Subcategory|Category|recipes} × {n}",
    "ArtisanCreateRecipeGoalCategory": "Create {GoalCategory} × {n}",
    "ArtisanCompleteStep": "Complete steps[ in {Subcategory}] × {n}",
    "ArtisanSkipStep": "Steps skipped: {n}",
    "ArtisanPreserveItem": "Preserve {Item|items} × {n}",
    "PreserveHerbloreItem": "Preserve {Item|items} × {n}",
    "PreserveCookingItem": "Cooking items preserved: {n}",
    "HerbloreBrewPotionGroup": "Brew {PotionGroup|potions}[ {Potency}] × {n}",
    "HerbloreBrewPotionCategory": "Brew {Category|potions}[ {Potency}] × {n}",
    "CookRecipe": "Cook {Recipe|Subcategory|recipes} × {n}",
    "ActionGainItem": "Gain {Item|items} × {n}",
    "ActionGainItemValue": "Item value gained: {n}[ {Currency}]",
    "MiningMineRock": "Mine {Recipe|rocks} × {n}",
    "MiningEarlyBreak": "Early rock breaks: {n}",
    "FishingFishRecipe": "Fish {Recipe|spots} × {n}",
    "WoodcuttingCutTree": "Cut {Recipe|trees} × {n}",
    "WoodcuttingDamageTree": "Tree damage dealt: {n}",
    "WoodcuttingInstantCut": "Instant cuts: {n}",
    "FiremakingBurnRecipe": "Burn {Recipe|logs} × {n}",
    "FarmingHarvestRecipe": "Harvest {Recipe|crops} × {n}",
    "ThievingPickpocketTargetType": "Pickpocket {TargetType|targets}[ in {Location}] × {n}",
    "HuntingTrapAnimal": "Trap {Animal|animals}[{UsingBait?} with bait][{WithoutFail?} without failing] × {n}",
    "HuntingTrapAnimalLocation": "Trap animals in {Location} × {n}",
    "RanchingPetAnimal": "Pet animals × {n}",
    # --- ConditionGoal: a total or state that has to be reached ---
    "Level": "{skill} level {Level}",
    "ItemStatistic": "{Item} gained: {n}",
    "RanchingAnimalStatistic/RanchingAnimalTimeSpentAliveStatistic": "{Animal} time alive: {n}",
    "SlayerMasterStatistic/SlayerMasterTasksCompleted": "{Master} tasks completed: {n}",
    "AgilityCourseStatistic/AgilityCourseCompleted": "Complete {Course} × {n}",
    "AstrologyEventStatistic/AstrologyTimesEventObserved": "Observe {Event} × {n}",
    "HuntingAnimalSpecies/HuntingAnimalSpeciesTrapped": "Trap species {Species} × {n}",
    "ValueStatistic/AstrologyTotalMajorNodesUnlocked": "Major nodes unlocked: {n}",
    "ValueStatistic/AstrologyTotalMinorNodesUnlocked": "Minor nodes unlocked: {n}",
    "AstrologyMajorNodeUnlockCount": "{Constellation} major nodes: {n}",
    "AstrologyMinorNodeUnlockCount": "{Constellation} minor nodes: {n}",
    "PetUnlocked": "Unlock pet {Pet}",
    "AgilityTechniqueLevel": "{Technique} technique level {Level}",
    # Each of the techniques at the level or higher: the owner's reading (4 December 2026).
    "AgilityNumTechniquesLevel": "{NumTechniques} techniques at level {Level} or higher",
    "AgilityShortcutsCreated": "Shortcuts created: {n}",
    "HuntingMaxLevelAnimals": "{Count} animals at level {Level} or higher",
    "HuntingUniqueRareSpeciesFound": "Rare species found: {n}",
    "HuntingUniqueCollectablesFound": "Collectables found: {n}",
    # --- TriggerGoal: a state that has to hold ---
    "EquipmentItemEquipped": "{Item} equipped",
    "ToolbeltItemEquipped": "{Item} in toolbelt",
    "RanchingSameAnimalCount": "{Animal} × {MinimumCount}[{SameEnclosure?} in one enclosure]",
}
TASK_SLOTS = ("Goal", "ConditionGoal", "TriggerGoal")
TASK_JOIN = " · "


def task_phrase_key(goal_type: str, statistic: str | None) -> str | None:
    """The TASK_PHRASES key for a goal, or None when there is no phrase for it."""
    t = goal_type.split(":")[-1]
    s = (statistic or "").split(":")[-1]
    if s and f"{t}/{s}" in TASK_PHRASES:
        return f"{t}/{s}"
    return t if t in TASK_PHRASES else None


def render_task_phrase(template: str, data: dict, name_of, skill: str | None) -> str | None:
    """Fill a TASK_PHRASES template from a goal's data. `name_of(key, value)` names a reference."""
    def value(field):
        fmt = None
        if ":" in field:
            field, fmt = field.split(":", 1)
        if field.endswith("?"):
            return "" if data.get(field[:-1]) else None
        if field == "skill":
            return skill
        if field == "n":
            v = next((data.get(k) for k in ("MaxProgress", "Value", "Count")
                      if isinstance(data.get(k), (int, float)) and not isinstance(data.get(k), bool)), None)
        else:
            v = data.get(field)
        if v is None or isinstance(v, bool):
            return None
        if isinstance(v, (int, float)):
            if fmt == "s":
                return f"{v / 1000:g} s"
            return f"{int(v):,}" if float(v).is_integer() else f"{v:g}"
        if isinstance(v, str):
            return name_of(field, v)
        return None

    def fill(text, required):
        ok = True

        def sub(m):
            nonlocal ok
            for alt in m.group(1).split("|"):
                if alt[:1].islower() and alt not in ("n", "skill") and not alt.endswith("?"):
                    return alt                      # literal fallback words
                got = value(alt)
                if got is not None:
                    return got
            ok = False
            return ""
        out = re.sub(r"\{([^{}]+)\}", sub, text)
        return out if ok else (None if required else "")

    # optional [parts] first, then the rest
    body = re.sub(r"\[([^\[\]]*)\]", lambda m: fill(m.group(1), required=False), template)
    done = fill(body, required=True)
    return re.sub(r" × 1$", "", done) if done else done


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
        "categories": CATEGORIES,
        "use_categories": USE_CATEGORIES,
        "requirement_groups": REQUIREMENT_GROUPS,
        "list_names": LIST_NAMES,
        "link_kinds": LINK_KINDS,
        "glossary": GLOSSARY,
        "note": "Labels and glossary text are the explorer's own wording. They rename things that exist in "
                "the game's data file and add no outside facts about the game.",
    }
