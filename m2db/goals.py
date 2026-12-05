"""Quest and Mastery Guild goals as tags, and as data read back from them.

A goal is an entry of a quest task's Goals or ConditionGoals list, or a Mastery Guild task's
Goal, ConditionGoal or TriggerGoal: {Type, Data}. Each goal has one tag (m2db.tags writes them
with tag_goals()):

    goal.<kind>          Goals / Goal: progress made while the step or task is active
    goal_while.<kind>    ConditionGoals / ConditionGoal: a total or state that has to hold
    goal_trigger.<kind>  TriggerGoal: a state that sets the task off
    goal_condition.<kind> one entry of a goal's Data.Conditions (an enemy's combat level, a
                         combat style in use, ...); its tag_details "goal_tag" names the goal's tag

The subject (uid) is the quest or the task. A quest's steps are entries of the quest's own
Steps list, with no id of their own in the objects table, and the requirements that name a step
(QuestStepActive) name the quest and a Step number: so a goal's step and task are tag_details of
the quest's tag ("step" and "task", counted from 1), not a thing of their own. list_no numbers the
lists of goals within the subject (one per step, task and field for a quest; one per field for a
guild task), qualifier is the field (Goals, ConditionGoals, Goal, ConditionGoal, TriggerGoal),
is_or the goal's IsOr where it has one.

The target is the thing the goal's data names in its first present target field (GOAL_KINDS),
read from the edges table by its json_path, and target_entity the skill or system its
Data.Component names. target_uid is NULL where the goal names no thing (any monster, any recipe)
or names an id that matches no thing (tag_details "target_ref"). value is the goal's amount:
MaxProgress, Value, Count or MinimumCount, or Level for a level goal.

of_quest(uid) and of_task(uid) read the goals back as data in the shape of reqs.of, with the
goal's words (details.goal_line) as `text`.
"""
from __future__ import annotations

import json
import re

# The fields each list of goals sits in: field -> relation prefix.
PREFIX_OF_FIELD = {"Goals": "goal", "Goal": "goal", "ConditionGoals": "goal_while", "ConditionGoal": "goal_while",
                   "TriggerGoal": "goal_trigger"}
PREFIXES = {
    "goal": ("Goal", "Goal of", "a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the "
             "step or task is active"),
    "goal_while": ("While", "Held while doing", "a quest task's ConditionGoals entry or a Mastery Guild task's "
                   "ConditionGoal: a total or state that has to hold"),
    "goal_trigger": ("Trigger", "Triggers", "a Mastery Guild task's TriggerGoal"),
    "goal_condition": ("Goal condition", "Condition of goals", "an entry of a goal's Data.Conditions; tag_details "
                       "goal_tag is the goal's tag"),
}
# The mode each prefix draws in (relations.display.mode).
MODES = {"goal": "goal", "goal_while": "while", "goal_trigger": "trigger", "goal_condition": "condition"}
AMOUNT_FIELDS = ("MaxProgress", "Value", "Count", "MinimumCount")

# Goal type -> kind, the fields that name its target (the first present one is the target), the
# relation's words, what its value measures, other fields that name a thing (tag_details
# "named.<Field>"), number fields (tag_details key) and flags (tag_details key, set where true).
# A kind a requirement has too keeps the requirement's name (m2db.tags.REQUIREMENT_KINDS).
def _k(kind, targets=(), words=None, unit="count", named=(), numbers=None, flags=None):
    return {"kind": kind, "targets": tuple(targets), "words": words or kind.replace("_", " "), "unit": unit,
            "named": tuple(named), "numbers": numbers or {}, "flags": flags or {}}


RECIPE = ("Recipe", "Subcategory", "Category")
GOAL_KINDS = {
    # Goals: progress made while the task is active
    "ActionGainItem": _k("gain_item", ["Item"], "items gained"),
    "ActionGainItemValue": _k("gain_item_value", ["Item"], "item value gained", "quantity", named=["Currency"]),
    "AgilityCompleteCourse": _k("complete_course", ["Course"], "courses completed"),
    "ArtisanCreateRecipe": _k("make", RECIPE, "recipes made", flags={"UseOutputQuantity": "use_output_quantity"}),
    "ArtisanCreateRecipeGoalCategory": _k("make", ["GoalCategory"], "recipes made"),
    "ArtisanCompleteStep": _k("complete_step", RECIPE, "recipe steps completed"),
    "ArtisanSkipStep": _k("skip_step", ["Recipe"], "recipe steps skipped"),
    "ArtisanPreserveItem": _k("preserve", ["Item"], "items preserved"),
    "PreserveHerbloreItem": _k("preserve", ["Item"], "items preserved"),
    "PreserveCookingItem": _k("preserve", ["Item"], "items preserved"),
    "AstrologyObserveEvent": _k("observe", ["Event"], "events observed"),
    "CombatKillEnemy": _k("kill", ["Enemy"], "monsters killed", named=["PlayerCombatStyle", "PlayerStance"]),
    "CombatKillEnemyTime": _k("kill_in_time", ["Enemy"], "monsters killed within a time", numbers={"TimeMS": "time_ms"}),
    "CompleteDungeon": _k("clear", ["Dungeon"], "dungeons cleared"),
    "CombatDamageEnemy": _k("damage_dealt", [], "damage dealt"),
    "CombatSingleHitDamage": _k("big_hits", [], "hits of at least a damage", numbers={"MinDamage": "min_damage"}),
    "CombatEvadeAttacks": _k("evade", [], "attacks evaded"),
    "CombatHealFromAutoEat": _k("auto_eat_healing", [], "healing by auto eat"),
    "CombatStealHitpoints": _k("hitpoints_stolen", [], "hitpoints stolen"),
    "CombatDamageDealtByEffect": _k("effect_damage", ["CombatEffect"], "damage from an effect"),
    "CombatApplyEffect": _k("apply_effect", ["Effect"], "effects applied"),
    "CombatDamageNegatedByWard": _k("ward_negated", [], "damage negated by ward"),
    "SpendPrayerCurrency": _k("spend", ["Currency"], "prayer currency spent", "quantity",
                              flags={"UseBaseCost": "use_base_cost"}),
    "CookRecipe": _k("cook", RECIPE, "recipes cooked"),
    "MiningMineRock": _k("mine", ["Recipe", "Category"], "rocks mined"),
    "MiningEarlyBreak": _k("early_break", ["Recipe"], "early rock breaks"),
    "FishingFishRecipe": _k("fish", ["Recipe"], "spots fished"),
    "WoodcuttingCutTree": _k("cut", ["Recipe"], "trees cut"),
    "WoodcuttingDamageTree": _k("tree_damage", ["Recipe"], "tree damage dealt"),
    "WoodcuttingInstantCut": _k("instant_cut", ["Recipe"], "instant cuts"),
    "FiremakingBurnRecipe": _k("burn", ["Recipe"], "logs burned"),
    "FarmingHarvestRecipe": _k("harvest", RECIPE, "crops harvested"),
    "FarmingPlantRecipe": _k("plant", ["Recipe"], "crops planted"),
    "ThievingPickpocketTarget": _k("pickpocket", ["Target"], "targets pickpocketed"),
    "ThievingPickpocketTargetType": _k("pickpocket_type", ["TargetType"], "targets of a type pickpocketed",
                                       named=["Location"]),
    "HerbloreBrewPotionGroup": _k("brew", ["PotionGroup"], "potions brewed", named=["Potency"]),
    "HerbloreBrewPotionCategory": _k("brew", ["Category"], "potions brewed", named=["Potency"]),
    "HuntingTrapAnimal": _k("trap", ["Animal", "Species"], "animals trapped",
                            flags={"UsingBait": "using_bait", "WithoutFail": "without_fail"}),
    "HuntingTrapAnimalLocation": _k("trap_in", ["Location"], "animals trapped in a location"),
    "RanchingPetAnimal": _k("pet_animal", ["Animal", "Variant"], "animals petted"),
    # ConditionGoals: a total or state to reach
    "Level": _k("level", [], "level in", "level"),
    "ItemStatistic": _k("statistic", ["Item"], "statistic"),
    "AgilityCourseStatistic": _k("statistic", ["Course"], "statistic"),
    "AstrologyEventStatistic": _k("statistic", ["Event"], "statistic"),
    "SlayerMasterStatistic": _k("statistic", ["Master"], "statistic"),
    "RanchingAnimalStatistic": _k("statistic", ["Animal"], "statistic"),
    "ValueStatistic": _k("statistic", [], "statistic"),
    "HuntingAnimalSpecies": _k("species", ["Species"], "species trapped"),
    "AgilityTechniqueLevel": _k("technique", ["Technique"], "technique level", "level"),
    "AgilityNumTechniquesLevel": _k("technique_count", [], "techniques at a level in", "level",
                                    numbers={"NumTechniques": "techniques"}),
    "AstrologyMajorNodeUnlockCount": _k("major_nodes", ["Constellation"], "major nodes unlocked"),
    "AstrologyMinorNodeUnlockCount": _k("minor_nodes", ["Constellation"], "minor nodes unlocked"),
    "PetUnlocked": _k("pet_unlocked", ["Pet"], "pet unlocked", None),
    "AgilityShortcutsCreated": _k("shortcuts", [], "shortcuts created"),
    "HuntingMaxLevelAnimals": _k("animals_at_level", [], "animals at a level", numbers={"Level": "level"}),
    "HuntingUniqueRareSpeciesFound": _k("rare_species", [], "rare species found"),
    "HuntingUniqueCollectablesFound": _k("collectables", [], "collectables found"),
    # TriggerGoal: a state that sets the task off
    "EquipmentItemEquipped": _k("equipped", ["Item"], "item equipped", None, numbers={"Chance": "chance"}),
    "ToolbeltItemEquipped": _k("toolbelt", ["Item"], "item in the toolbelt", None, named=["SlotCategory"],
                               numbers={"Chance": "chance"}),
    "RanchingSameAnimalCount": _k("same_animal", ["Animal"], "animals of one kind", flags={"SameEnclosure": "same_enclosure"},
                                  numbers={"Chance": "chance"}),
}
# Every flag a goal kind can set (tag_details key).
FLAG_KEYS = tuple(sorted({key for k in GOAL_KINDS.values() for key in k["flags"].values()}))
# Data.Conditions entry type -> kind, target field, words, value fields (value, value_max).
CONDITION_KINDS = {
    "EnemyCombatLevelCondition": ("combat_level", None, "combat level", ("MinCombatLevel", "MaxCombatLevel")),
    "CharacterUsingCombatStyle": ("combat_style", "Style", "combat style in use", ()),
    "CharacterUsingStance": ("stance", "Stance", "stance in use", ()),
    "CharacterHasArmour": ("armour", None, "armour", ("MinArmour", "MaxArmour")),
    "CharacterHasWard": ("ward", None, "ward", ("MinWard", "MaxWard")),
    "FightingSlayerTask": ("slayer_task", None, "on a Slayer task", ()),
    "TotalPrayerCostActive": ("prayer_cost", "PrayerCurrency", "base cost of the active prayers", ("MinBaseTotalCost",)),
}

# Facts of a goal tag its columns do not hold (tag_details), key -> basis.
DETAIL_KEYS = {
    "step": "the quest step the goal is in, counted from 1 as the quest's page counts them",
    "task": "the task within the quest step, counted from 1",
    "named.<Field>": "another thing the goal's data names in that field (PlayerCombatStyle, Potency, Location, "
                     "Currency, SlotCategory): value is its uid, value_text the game's id where it matches no thing",
    "time_ms": "a CombatKillEnemyTime goal's TimeMS, in milliseconds",
    "min_damage": "a CombatSingleHitDamage goal's MinDamage",
    "level": "a HuntingMaxLevelAnimals goal's Level",
    "chance": "a trigger goal's Chance, where the data gives one",
    "using_bait": "set to 1 where a HuntingTrapAnimal goal's UsingBait is true",
    "without_fail": "set to 1 where a HuntingTrapAnimal goal's WithoutFail is true",
    "same_enclosure": "set to 1 where a RanchingSameAnimalCount goal's SameEnclosure is true",
    "use_output_quantity": "set to 1 where an ArtisanCreateRecipe goal's UseOutputQuantity is true",
    "use_base_cost": "set to 1 where a SpendPrayerCurrency goal's UseBaseCost is true",
    "goal_tag": "a goal condition's goal: the id of the goal's tag",
    "unit": "the unit of a statistic goal's value where the owner gave one (facts statistic_unit, origin owner)",
    "game_text": "the game_text row (the game's own template) the explorer chose for the goal's or condition's "
                 "sentence (m2db.goaltext: matched by class name and by which fields the goal has; the game's own "
                 "choice is in its code)",
    "game_text_reason": "why the goal or condition keeps the explorer's sentence: no template class, none fits, or "
                        "more than one fits",
}

# --- Drawing a goal -------------------------------------------------------------------------------
# As m2db.tags.DISPLAY draws requirements, with more chip and value forms:
#   chips: {"named": Field, "word": w} a chip of the thing tag_details named.<Field> names, drawn
#     where set, with the word w before its name ("with" Melee: the player's style).
#   chips: {"of": "target", "or_text": w} the target's chip, or the plain chip w where the goal names
#     no thing ("monsters" for a kill of any monster).
#   extras: [{"flag": key, "text": words}] a plain chip with the words where the flag detail is set.
#   value {"show": "label", "template": "{value} major nodes"}: {value} is the goal's value.
#   value {"show": "range", "word_from": "range_word"}: a condition's value to value_max after the
#     word ("level 1–9"), or from value up where it has no value_max.
#   value {"show": "amount"}: the value after the counted chip's name, with no "×" (an amount of a
#     currency: [ spend : Prayer Points 3,000 ]).
#   chips: {"text": w} a plain chip of the word w, always drawn.
#   chips: {"template": t} a plain chip of the goal's fields: {value}, {min_damage}; {time_ms:secs}
#     a time in milliseconds as seconds ("82.41 s").
#   chips: "count": true on a chip puts the "× N" or the amount on that chip rather than the
#     target's ([ trap : animals × 20  in Bushlands ]).
#   chips: {"conditions": [kinds]} the goal's conditions of those kinds, here, in that order;
#     {"conditions": "rest"} the others, in condition_order. Conditions no chip places come last.
#   chips: "name": "said" on a thing's chip: its picture stands for it, the name said, not shown
#     (shown where it has no picture): [ create : 150,000 (Gold Pieces)  worth of items ].
#   chips: "pictures": {"condition": kind, "whose": w} on a chip: the pictures of the targets of the
#     goal's conditions of that kind and subject, before the chip's name, each said as its own
#     words ("enemy uses Ranged"): [ kill : 100 (Ranged) monsters ].
#   value {"show": "times", "place": "before"}: the count before the counted chip's name, with no
#     "×" ([ kill : 100 monsters ]).
#   conditions "inline": the goal's conditions are chips of its pill, each its own drawing's lead
#     word then its chips ([ kill : monsters × 100  with Melee  level 1–9  enemy uses Ranged ]).
_TIMES = {"show": "times", "above": 1}


def _word(key):
    from . import tags
    return tags.DISPLAY_WORDS[key]


# The order a goal's conditions are drawn in, where its chips do not place them: the enemy's
# level, armour and ward, then a combat style, a stance, a Slayer task and the prayers' cost.
CONDITION_ORDER = ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"]


def _pill(word, chips=("target",), value=_TIMES, lead_picture=None, needs=("target",), extras=None):
    d = {"shape": "pill", "lead": {"word": word}, "chips": list(chips), "value": value, "lead_picture": lead_picture,
         "needs": list(needs), "conditions": "inline", "condition_order": CONDITION_ORDER}
    if extras:
        d["extras"] = extras
    return d


def _any(key):
    """The target's chip, or where the goal names no thing, the plain chip of a display word."""
    return {"of": "target", "or_text": _word(key)}


def _text(key, count=False):
    """A plain chip of a display word, always drawn; with count, the chip the "× N" goes on."""
    return {"text": _word(key), **({"count": True} if count else {})}


GOAL_DISPLAY = {
    "gain_item": _pill("gain", lead_picture="entity"),
    "complete_course": _pill("complete"),
    "make": _pill("make", lead_picture="entity"),
    "preserve": _pill("preserve", chips=(_any("items"),), lead_picture="entity", needs=()),
    "observe": _pill("observe"),
    # The owner's order (4 December 2026): count, the enemy's style as a picture, the target, the
    # enemy's levels and armour, then the player's style and stance ([ kill : 100 (Ranged) monsters
    # levels 1–9 with Melee ]).
    "kill": _pill("kill", chips=(dict(_any("monsters"), count=True, pictures={"condition": "combat_style", "whose": "Enemy"}),
                                 {"conditions": ["combat_level", "armour", "ward"]},
                                 {"named": "PlayerCombatStyle", "word": _word("with")}, {"conditions": ["combat_style"]},
                                 {"named": "PlayerStance", "word": _word("with")}, {"conditions": ["stance"]},
                                 {"conditions": "rest"}),
                  value={"show": "times", "above": 1, "place": "before"}, needs=()),
    "clear": _pill("clear"),
    "apply_effect": _pill("apply"),
    "cook": _pill("cook"),
    "mine": _pill("mine"),
    "fish": _pill("fish"),
    "cut": _pill("cut"),
    "burn": _pill("burn"),
    "harvest": _pill("harvest"),
    "plant": _pill("plant"),
    "pickpocket": _pill("pickpocket"),
    "pickpocket_type": _pill("pickpocket", chips=("target", {"named": "Location"})),
    "brew": _pill("brew", chips=("target", {"named": "Potency"})),
    "trap": _pill("trap", extras=[{"flag": "using_bait", "text": "with bait"},
                                  {"flag": "without_fail", "text": "without failing"}]),
    # The owner's words (5 December 2026), as the game's own text has them ("Pet N animals that want
    # pets"): [ pet : animals × 10  that want pets ].
    "pet_animal": _pill("pet", chips=(_any("animals"), _text("that_want_pets")), needs=()),
    "major_nodes": _pill("unlock", value={"show": "label", "template": "{value} major nodes"}),
    "minor_nodes": _pill("unlock", value={"show": "label", "template": "{value} minor nodes"}),
    "pet_unlocked": _pill("unlock", value=None),
    # Totals with no target: each type's own measure (the damage, the attacks, the hitpoints) is the
    # plain chip, after the explorer's action word (4 December 2026, Proposed).
    "damage_dealt": _pill("deal", chips=({"template": "{value} damage"},), value=None, needs=("value",)),
    "evade": _pill("evade", chips=(_any("attacks"),), needs=()),
    "big_hits": _pill("hit", chips=({"template": "{min_damage}+ damage", "count": True},), needs=("min_damage",)),
    "auto_eat_healing": _pill("heal", chips=({"template": "{value} by auto eat"},), value=None, needs=("value",)),
    "hitpoints_stolen": _pill("steal", chips=({"template": "{value} hitpoints"},), value=None, needs=("value",)),
    # The effect its CombatEffect names; Bleed matches two things of one name, so its chip has no link.
    "effect_damage": _pill("deal", chips=({"template": "{value} damage"}, {"of": "target", "word": _word("by")}),
                           value=None, needs=("target", "value")),
    "kill_in_time": _pill("kill", chips=("target", {"template": "within {time_ms:secs}"}), needs=("target", "time_ms")),
    "spend": _pill("spend", value={"show": "amount"}, extras=[{"flag": "use_base_cost", "text": "at base cost"}],
                   needs=("target", "value")),
    # The owner's drawing (5 December 2026): the amount, the currency as its picture, then "worth of
    # items" ([ create : 150,000 (Gold Pieces) worth of items ]); the game's own text says "Create N
    # Gold Pieces worth of products".
    "gain_item_value": _pill("create", chips=({"named": "Currency", "count": True, "name": "said"},
                                               _text("worth_of_items")),
                             value={"show": "times", "above": 0, "place": "before"}, lead_picture="entity",
                             needs=("value", "named")),
    "complete_step": _pill("complete", chips=("target", _text("steps", count=True)), lead_picture="entity", needs=()),
    # The owner's word is "skip step", so the chips do not say "steps" again: [ skip step : × 250 ].
    "skip_step": _pill("skip", chips=("target", {"template": "× {value}"}), value=None, lead_picture="entity",
                       needs=("value",)),
    "trap_in": _pill("trap", chips=(_text("animals", count=True), {"of": "target", "word": _word("in")})),
    "early_break": _pill("break early", chips=(_any("rocks"),), lead_picture="entity", needs=()),
    "instant_cut": _pill("cut instantly", chips=(_any("trees"),), lead_picture="entity", needs=()),
    "tree_damage": _pill("deal", chips=("target", {"template": "{value} damage"}), value=None, lead_picture="entity",
                         needs=("value",)),
    "same_animal": _pill("have", extras=[{"flag": "same_enclosure", "text": "in one enclosure"}]),
    "shortcuts": _pill("create", chips=(_any("shortcuts"),), lead_picture="entity", needs=()),
    "rare_species": _pill("find", chips=(_any("rare_species"),), lead_picture="entity", needs=()),
    "collectables": _pill("find", chips=(_any("collectables"),), lead_picture="entity", needs=()),
}
# Damage negated by ward: the data's only condition is the enemy's ward; whose ward negates the
# damage is from the game's own goal text (game_text, ActiveDamageNegatedByWardGoal: "Have N damage be
# negated by an Enemy's Ward"). The explorer's action word ([ have negated : 40,000 damage  by an
# enemy's ward  ward 1–10 ]), 4 December 2026, Unsure.
GOAL_DISPLAY["ward_negated"] = _pill("have negated", chips=({"template": "{value} damage"}, _text("by_enemy_ward")),
                                     value=None, needs=("value",))
WARD_BASIS = ("the game's own goal text, Melvor2.exe's catalog Locale/en_GB.po, ActiveDamageNegatedByWardGoal "
              "(Entities/Combat/Goals/ActiveDamageNegatedByWardGoal.cs): \"Have {Current:N0} / {Max:N0} damage be "
              "negated by an Enemy's Ward\"")
# Animals at a level (HuntingMaxLevelAnimals: Level, Count): that many animals, each at the level or
# above (the owner, 5 December 2026; the game's text "Reach Level N for M Animals" agrees). Drawn as
# the Agility techniques at a level are: [ Hunting picture : animals × 5  at level 10 ].
GOAL_DISPLAY["animals_at_level"] = {"shape": "pill", "lead": None, "lead_picture": "entity",
                                    "chips": [{"template": "animals × {value}"}, {"template": "at level {level}"}],
                                    "value": None, "needs": ["value", "level", "entity"], "conditions": "inline",
                                    "condition_order": CONDITION_ORDER}
# Goal kinds left as their words, and why. None now.
WORDS_ONLY = ()
# Goal condition kinds drawn as one plain chip: a Slayer task.
CONDITION_TEXT = {"slayer_task": "on_slayer_task"}
# Condition kinds whose subject (the condition's qualifier, its Component's own Component: Enemy,
# Player) leads their pill, as the word for whose it is: "enemy uses" Ranged, "with" Melee (the
# player's). A subject not named here has no word, and the condition is drawn as its words.
CONDITION_SUBJECT_KINDS = ("combat_style", "stance")
CONDITION_WHOSE = {"Enemy": "enemy_uses", "Player": "with"}
# Condition kinds drawn as a range after a word, by whose condition it is: the enemy's combat level
# ("level 1–9"), armour and ward. Another subject has no word, and the condition is its words.
CONDITION_RANGES = {("combat_level", "Enemy"): "level", ("armour", "Enemy"): "armour", ("ward", "Enemy"): "ward",
                    ("prayer_cost", "Prayer"): "prayer_cost"}
_RANGE = {"shape": "pill", "chips": [], "value": {"show": "range", "word_from": "range_word"},
          "needs": ["range_word", "value"]}
# Kinds a requirement has too are drawn as the requirement is (m2db.tags.DISPLAY).
SHARED_KINDS = ("level", "technique", "technique_count", "statistic", "species", "equipped", "toolbelt",
                "combat_style", "stance")


def display_of(prefix, kind):
    """The drawing of a goal relation, as stored in relations.display."""
    from . import tags
    if prefix == "goal_condition" and kind in {k for k, _ in CONDITION_RANGES}:
        d = dict(_RANGE)
    elif prefix == "goal_condition" and kind in CONDITION_TEXT:
        d = {"shape": "pill", "chips": [{"text": _word(CONDITION_TEXT[kind])}], "needs": []}
    elif kind in SHARED_KINDS:
        d = dict(tags.DISPLAY[kind])
    else:
        d = dict(GOAL_DISPLAY.get(kind) or {"shape": "words"})
    d["mode"] = MODES[prefix]
    if prefix == "goal_condition" and kind in CONDITION_SUBJECT_KINDS:
        # A condition can be the enemy's: its lead says whose it is ("enemy uses"), from its verb.
        d["lead"] = {"word_from": "verb"}
        d["needs"] = ["target", "verb"]
    d.setdefault("lead", None)
    d.setdefault("lead_picture", None)
    d.setdefault("chips", [])
    d.setdefault("value", None)
    d.setdefault("needs", [])
    d.setdefault("alternatives", "separate")
    return d


LEAD_BASIS = ("the explorer's action word that leads a goal's pill (docs/display-methods.md, Goals); key is the "
              "goal relation's kind")


# A lead word whose reading rests on more than the goal's data: kind -> basis.
LEAD_BASES = {"ward_negated": LEAD_BASIS + "; whose ward: " + WARD_BASIS}


def lead_words():
    """[(kind, word)]: the word that leads each goal kind's pill, with the owner's edits (vocab kind goal_lead)."""
    from . import tags
    out = []
    for kind, d in GOAL_DISPLAY.items():
        if (d.get("lead") or {}).get("word"):
            out.append((kind, tags.with_edited_words(d)["lead"]["word"]))
    return sorted(out)


def snake(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()


def kind_of(goal_type):
    """GOAL_KINDS' entry for a goal type (without its MelvorBase: prefix); a type with none is its own kind."""
    t = (goal_type or "").split(":")[-1]
    return GOAL_KINDS.get(t) or _k(snake(t) or "unknown", [], (snake(t) or "unknown").replace("_", " "))


def relation_rows():
    """The goal relations: (rel, label, reverse, target_kind, unit, origin, basis, family, display),
    every prefix by every kind, in GOAL_KINDS' order; m2db.tags registers those with rows."""
    out, seen = [], set()
    for prefix in ("goal", "goal_while", "goal_trigger"):
        label, reverse, basis = PREFIXES[prefix]
        for t, k in GOAL_KINDS.items():
            rel = f"{prefix}.{k['kind']}"
            if rel in seen:
                continue
            seen.add(rel)
            types = ", ".join(x for x, y in GOAL_KINDS.items() if y["kind"] == k["kind"])
            targets = sorted({f for x in GOAL_KINDS.values() if x["kind"] == k["kind"] for f in x["targets"]})
            value = {"level": "value is the Level", "count": "value is the goal's amount (MaxProgress, Value, Count or "
                     "MinimumCount)", "quantity": "value is the goal's amount (MaxProgress or Value)"}.get(k["unit"], "no value")
            aim = (f"target_uid is the thing its {' or '.join(targets)} field names, NULL where it names none"
                   if targets else "target_uid is NULL: the goal names no thing")
            out.append((rel, f"{label}: {k['words']}", f"{reverse}: {k['words']}", "thing+entity", k["unit"], "game",
                        f"goals of type {types} in {basis}; {aim}; target_entity the skill or system its "
                        f"Data.Component names; qualifier is the field, list_no the list within the thing; {value}; "
                        "tag_details hold its type, step and task (quests) and the other fields it names",
                        "goal", display_of(prefix, k["kind"])))
    label, reverse, basis = PREFIXES["goal_condition"]
    for t, (kind, field, words, values) in CONDITION_KINDS.items():
        value = (f"value is {values[0]}" + (f", value_max {values[1]}" if len(values) > 1 else "")) if values else "no value"
        out.append((f"goal_condition.{kind}", f"{label}: {words}", f"{reverse}: {words}", "thing+entity",
                    "level" if kind == "combat_level" else "count" if values else None, "game",
                    f"Data.Conditions entries of type {t}: {basis}; "
                    + (f"target_uid is the thing its {field} names; " if field else "")
                    + "target_entity the skill or system its Component names, qualifier whose condition it is "
                    f"(the Component's own Component: Enemy, Player, ...); {value}", "goal", display_of("goal_condition", kind)))
    return out


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def goal_lists(raw, path, type_):
    """The lists of goals in a quest's or guild task's data, in the data's order: [(field,
    [(json_path, goal)], step, task)]; step and task count from 1 and are None for a guild task."""
    out = []
    if type_ == "Quest":
        for s, step in enumerate(raw.get("Steps") or [], 1):
            for t, task in enumerate((step or {}).get("TasksInOrder") or [], 1):
                for field in ("Goals", "ConditionGoals"):
                    at = f"{path}.Steps[{s - 1}].TasksInOrder[{t - 1}].{field}"
                    goals = [(f"{at}[{i}]", g) for i, g in enumerate(task.get(field) or []) if isinstance(g, dict)]
                    if goals:
                        out.append((field, goals, s, t))
    else:
        for field in ("Goal", "ConditionGoal", "TriggerGoal"):
            g = raw.get(field)
            if isinstance(g, dict) and g.get("Type"):
                out.append((field, [(f"{path}.{field}", g)], None, None))
    return out


def tag_goals(q, w, entities):
    """Write every goal of every quest and Mastery Guild task, and its conditions, as tags (Writer w)."""
    from . import goaltext, tags
    edges = {r["json_path"]: r["dst_uid"] for r in q("SELECT json_path, dst_uid FROM edges ORDER BY id")}
    units = tags.statistic_units()
    texts, resolver = goaltext.templates(q), goaltext.Resolver(q, edges=edges)

    def game_text(defn, data, at, whose=None):
        """The game_text detail of a goal or condition: the template chosen, or why there is none."""
        got = goaltext.sentence(defn, texts, data, at, resolver, whose)
        return ({"game_text": got["template"]["id"]} if got["origin"] == "game"
                else {"game_text_reason": got["reason"]})
    rows, conditions = [], []
    for o in q("SELECT uid, type, json, json_path FROM objects WHERE type IN ('Quest', 'MasteryGuildTask') ORDER BY uid"):
        raw = json.loads(o["json"])
        for list_no, (field, goals, step, task) in enumerate(goal_lists(raw, o["json_path"], o["type"]), 1):
            prefix = PREFIX_OF_FIELD[field]
            for at, g in goals:
                data = g.get("Data") if isinstance(g.get("Data"), dict) else {}
                k = kind_of(g.get("Type"))
                comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
                ent = comp.get("Entity") if isinstance(comp.get("Entity"), str) else None
                target_field = next((f for f in k["targets"] if isinstance(data.get(f), str)), None)
                target_uid = edges.get(f"{at}.Data.{target_field}") if target_field else None
                if k["unit"] == "level":
                    value = data.get("Level")
                else:
                    value = next((data[f] for f in AMOUNT_FIELDS if _number(data.get(f))), None)
                stat = data.get("Statistic") if isinstance(data.get("Statistic"), str) else None
                details = {"type": g.get("Type", "").split(":")[-1] or None, "statistic": stat,
                           "unit": units.get(stat),
                           "step": step, "task": task,
                           "target_ref": data.get(target_field) if target_field and target_uid is None else None}
                for f in k["named"]:
                    if isinstance(data.get(f), str):
                        hit = edges.get(f"{at}.Data.{f}")
                        details[f"named.{f}"] = hit if hit is not None else data[f]
                for f, key in k["numbers"].items():
                    if _number(data.get(f)):
                        details[key] = data[f]
                for f, key in k["flags"].items():
                    if data.get(f) is True:
                        details[key] = 1
                details.update(game_text(goaltext.GOAL_TEMPLATES.get(details["type"]), data, at))
                row = dict(uid=o["uid"], rel=f"{prefix}.{k['kind']}", src_table="objects", src_id=o["uid"], json_path=at,
                           target_uid=target_uid, target_entity=ent, value=value if _number(value) else None,
                           qualifier=field, list_no=list_no,
                           is_or=int(data["IsOr"]) if isinstance(data.get("IsOr"), bool) else None, details=details)
                rows.append(row)
                for i, c in enumerate(data.get("Conditions") or []):
                    if isinstance(c, dict):
                        conditions.append((len(rows) - 1, f"{at}.Data.Conditions[{i}]", c))
    goal_ids = [w.add(**r) for r in rows]
    for n, at, c in conditions:
        r = rows[n]
        data = c.get("Data") if isinstance(c.get("Data"), dict) else {}
        t = (c.get("Type") or "").split(":")[-1]
        kind, field, _, values = CONDITION_KINDS.get(t, (snake(t), None, None, ()))
        comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
        target_uid = edges.get(f"{at}.Data.{field}") if field else None
        nums = [data.get(f) if _number(data.get(f)) else None for f in values]
        w.add(r["uid"], f"goal_condition.{kind}", "objects", r["uid"], at, target_uid=target_uid,
              target_entity=comp.get("Entity") if isinstance(comp.get("Entity"), str) else None,
              value=nums[0] if nums else None, value_max=nums[1] if len(nums) > 1 else None,
              qualifier=comp.get("Component") if isinstance(comp.get("Component"), str) else None, list_no=r["list_no"],
              is_or=int(data["IsOr"]) if isinstance(data.get("IsOr"), bool) else None,
              details={"type": t, "goal_tag": goal_ids[n],
                       "target_ref": data.get(field) if field and target_uid is None and isinstance(data.get(field), str)
                       else None,
                       **game_text(goaltext.CONDITION_TEMPLATES.get(t), data, at,
                                   comp.get("Component") if isinstance(comp.get("Component"), str) else None)})


# --- Reading goals back ---------------------------------------------------------------------------

def _int(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _range_text(lo, hi):
    if lo is not None and hi is not None:
        return f"{lo:g} to {hi:g}"
    return f"{lo:g} or more" if lo is not None else f"{hi:g} or less" if hi is not None else ""


def condition_text(t, whose, target, lo, hi):
    """A goal condition in words. The explorer's wording over the condition's own fields."""
    who = whose or "Character"
    name = target["name"] if target else None
    if t["rel"] == "goal_condition.combat_level":
        return f"{who} combat level {_range_text(lo, hi)}"
    if t["rel"] == "goal_condition.combat_style":
        return f"{who} uses the combat style {name}" if name else f"{who} uses a combat style"
    if t["rel"] == "goal_condition.stance":
        return f"{who} uses the stance {name}" if name else f"{who} uses a stance"
    if t["rel"] == "goal_condition.armour":
        return f"{who} armour {_range_text(lo, hi)}"
    if t["rel"] == "goal_condition.ward":
        return f"{who} ward {_range_text(lo, hi)}"
    if t["rel"] == "goal_condition.slayer_task":
        return "On a Slayer task"
    if t["rel"] == "goal_condition.prayer_cost":
        return f"Active prayers' base cost {_range_text(lo, None)}" + (f" {name}" if name else "")
    return t["rel"].split(".", 1)[1].replace("_", " ").capitalize()


class Reader:
    """The goal tags of one subject, read back as data."""

    def __init__(self, uid):
        from . import server
        self.srv = server
        q = server.q
        self.tags = q("""SELECT * FROM tags WHERE uid=? AND (rel LIKE 'goal.%' OR rel LIKE 'goal\\_%' ESCAPE '\\')
                         ORDER BY id""", uid)
        ids = [t["id"] for t in self.tags]
        self.details = {}
        if ids:
            for d in q(f"SELECT * FROM tag_details WHERE tag_id IN ({','.join(map(str, ids))})"):
                self.details.setdefault(d["tag_id"], {})[d["key"]] = d["value_text"] if d["value"] is None else _int(d["value"])
        self.verbs = {r["key"]: r["word"] for r in q("SELECT key, word FROM vocab WHERE kind='statistic_verb'")}
        self.nouns = {r["key"]: r["word"] for r in q("SELECT key, word FROM vocab WHERE kind='statistic_noun'")}
        self.raw = None
        row = server.q1("SELECT json FROM objects WHERE uid=?", uid)
        self.raw = json.loads(row["json"]) if row else {}
        self.path = (server.q1("SELECT json_path FROM objects WHERE uid=?", uid) or {}).get("json_path") or ""
        from . import goaltext, tags
        self.gt = goaltext
        self.texts = goaltext.templates(q)
        self.resolver = goaltext.Resolver(q, src_uid=uid)
        self.chip_words = {f"chip_word:{k}": v for k, v in (tags.EDITS.get("chip_word") or {}).items()}

    def sentence(self, defn, json_path, whose=None):
        """The game's sentence for the goal or condition at json_path, or why it keeps the explorer's."""
        raw = self.raw_at(json_path)
        data = raw.get("Data") if isinstance(raw, dict) and isinstance(raw.get("Data"), dict) else {}
        return self.gt.sentence(defn, self.texts, data, json_path, self.resolver, whose, self.chip_words)

    def raw_at(self, json_path):
        node = self.raw
        for part in re.findall(r"\.(\w+)|\[(\d+)\]", json_path[len(self.path):]):
            node = node[int(part[1])] if part[1] else node.get(part[0])
        return node

    def unlinked(self, ref):
        """The thing an id names where it matches more than one thing, all of one name (Bleed: a
        DamageOverTimeEffect and a BleedEffect): that name, with no uid to link to. None otherwise."""
        if not isinstance(ref, str) or ":" not in ref:
            return None
        names = {r["name"] for r in self.srv.q("SELECT name FROM objects WHERE id=?", ref.split(":", 1)[1])}
        return {"uid": None, "name": names.pop()} if len(names) == 1 and None not in names else None

    def condition(self, t):
        det = self.details.get(t["id"], {})
        target = self.srv.summary(t["target_uid"])
        out = {"tag_id": t["id"], "rel": t["rel"], "kind": t["rel"].split(".", 1)[1], "mode": "condition",
               "type": det.get("type"), "whose": t["qualifier"], "entity": t["target_entity"], "target": target,
               "value": _int(t["value"]), "value_max": _int(t["value_max"]),
               "text": condition_text(t, t["qualifier"], target, t["value"], t["value_max"])}
        if det.get("target_ref"):
            out["target_ref"] = det["target_ref"]
        if out["kind"] in CONDITION_SUBJECT_KINDS and t["qualifier"] in CONDITION_WHOSE:
            out["verb"] = _word(CONDITION_WHOSE[t["qualifier"]])
        if (out["kind"], t["qualifier"]) in CONDITION_RANGES:
            out["range_word"] = _word(CONDITION_RANGES[(out["kind"], t["qualifier"])])
            if out["kind"] == "combat_level":
                out["range_word_many"] = _word("levels")   # "levels 1–9", but "level 100+"
        out["sentence"] = self.sentence(self.gt.CONDITION_TEMPLATES.get(det.get("type")), t["json_path"], t["qualifier"])
        return out

    def goal(self, t, conditions):
        from . import details
        det = self.details.get(t["id"], {})
        prefix, kind = t["rel"].split(".", 1)
        unit = kind_of(det.get("type"))["unit"]
        words = details.goal_line(self.srv.q, self.raw_at(t["json_path"]))
        out = {"tag_id": t["id"], "rel": t["rel"], "kind": kind, "mode": MODES[prefix], "type": det.get("type"),
               "field": t["qualifier"], "list_no": t["list_no"], "is_or": bool(t["is_or"]),
               "entity": t["target_entity"], "entity_name": self.srv.entity_name(t["target_entity"]),
               "level": _int(t["value"]) if unit == "level" else det.get("level"),
               "value": None if unit == "level" else _int(t["value"]),
               "target": self.srv.summary(t["target_uid"]) or self.unlinked(det.get("target_ref")), "text": words["text"]}
        if det.get("statistic"):
            out["statistic"] = det["statistic"]
            out["verb"] = self.verbs.get(det["statistic"])
            if det["statistic"] in self.nouns:
                out["noun"] = self.nouns[det["statistic"]]
        if det.get("unit"):
            out["unit"] = det["unit"]
        for key in ("step", "task", "target_ref", "time_ms", "min_damage", "chance"):
            if det.get(key) is not None:
                out[key] = det[key]
        if det.get("techniques") is not None:
            out["count"] = det["techniques"]
        named = {k.split(".", 1)[1]: (self.srv.summary(v) if isinstance(v, int) else {"uid": None, "name": v})
                 for k, v in det.items() if k.startswith("named.")}
        if named:
            out["named"] = named
        flags = sorted(k for k in FLAG_KEYS if det.get(k))
        if flags:
            out["flags"] = flags
        if conditions:
            out["conditions"] = conditions
        # The goal's sentence alone; its conditions are listed under the game's heading, a line each, as
        # the game's Mastery Guild screen shows them (goaltext.CONDITIONS_HEADING).
        out["sentence"] = self.sentence(self.gt.GOAL_TEMPLATES.get(det.get("type")), t["json_path"])
        if conditions:
            out["conditions_heading"] = self.gt.conditions_heading(self.srv.q)
        return out

    def all(self):
        """Every goal of the subject as data, in the data's order, each with its conditions."""
        conds = {}
        for t in self.tags:
            if t["rel"].startswith("goal_condition."):
                conds.setdefault(self.details.get(t["id"], {}).get("goal_tag"), []).append(self.condition(t))
        return [self.goal(t, conds.get(t["id"], [])) for t in self.tags if not t["rel"].startswith("goal_condition.")]


def of_thing(uid):
    """{json_path: goal as data} for a quest's or guild task's goals."""
    return {g["json_path"]: g for g in _with_paths(uid)}


def _with_paths(uid):
    r = Reader(uid)
    goals = r.all()
    paths = {t["id"]: t["json_path"] for t in r.tags}
    for g in goals:
        g["json_path"] = paths[g["tag_id"]]
    return goals


def of_task(uid):
    """A guild task's goals as data, in the order Goal, ConditionGoal, TriggerGoal."""
    return [{k: v for k, v in g.items() if k != "json_path"} for g in _with_paths(uid)]
