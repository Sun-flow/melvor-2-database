"""The game's own goal sentences: a goal's or goal condition's template from the game's text catalog
(game_text, m2db.gametext), chosen and filled.

Which template the game shows for a goal is decided in its code, which the explorer does not have.
The explorer matches a goal type to a template class by name (GOAL_TEMPLATES, CONDITION_TEMPLATES:
CombatKillEnemy -> ActiveKillEnemyGoal) and picks the class's template whose placeholders are
exactly the ones the goal's data fills (VARIANT_BASIS). Where no template fits, or more than one
does, the goal keeps the explorer's sentence and the data says why.

Each definition: cls, the class; fields {Data field: placeholder} for a thing the field names
(the placeholder is its name, "{RecipeName}"); numbers {Data field: placeholder}; sub {Data field:
(placeholder, msgid)} a thing named through another template of the class ("{0} Combat Style");
markers [(literal, Data field or None)] words a template has where the flag is set (None: never
set by the data); notes {Data field: explorer words} a flag no template has a place for, said as
the explorer's own sentence; uncovered (Data fields) a flag no template says and the explorer's
sentence does not say either; amount, whether the template carries the goal's amount ("{Current}
/ {Max}"); entity "suffix" (a template may end "in {EntityName}", the goal's skill), "subject"
(the template names the skill: "{EntityName} Level {Level}") or None; whose, whether the template
says whose condition it is ("Enemy has", "You are using"); path, the folder of the class's source
file where classes of one name sit in several (ItemSpentStatistic in Components/Actions and in
Entities/Shop/Statistics); entity_id, the skill or system a template's {EntityName} names where the
goal's data has no Component.

A statistic goal (ItemStatistic, SlayerMasterStatistic, ...; STATISTIC_GOALS) counts the statistic
its Data.Statistic names. The game's class for a statistic is found by name (statistic_class:
MelvorBase:FiremakingItemGained -> ItemGainedStatistic, "Gain {Current} / {Max} {ItemName} from
{EntityName}"), and the skill its {EntityName} names is the entity the statistic's id begins with
(Firemaking). Both are the explorer's matching (STATISTIC_BASIS).

sentence(...) returns the chosen template filled into parts:
    {"t": text}                     plain text
    {"t": text, "em": true}         text the game emphasises ([b] or [color])
    {"t": name, "uid": n}           a thing, linked (an item's link shows its picture)
    {"t": name, "entity": id}       a skill or system, linked
    {"t": "1,000", "n": 1000}       a number, formatted as the site formats numbers
    {"t": "82.41 s", "ms": 82410}   a time
The progress part ("{Current:N0} / {Max:N0}") becomes the goal's amount; pictures ([img]) are left
out, as a link to an item shows the item's picture.
"""
from __future__ import annotations

import json
import re

from .gametext import PLACEHOLDER_RE

ORIGIN = "explorer"
VARIANT_BASIS = ("matched by class name and by which fields the goal has; the game's own choice is in its code")
JOIN_BASIS = ("the goal's sentence and its conditions joined by the game's ActiveGoal template "
              "(\"{0} while {1:list:0|, |, and }\"); not used for a guild task's page: the game's Mastery Guild screen "
              "lists the conditions under \"Progress Conditions:\" (owner's screenshot, 5 December 2026)")
ENTITY_BASIS = ("of a class's templates with and without \"in {EntityName}\" (the goal's skill), the one without is "
                "taken: a guild task's page names its skill, a quest's goal pill its skill's picture; the one with "
                "only where the class has no other")
JOIN_CLASS = "ActiveGoal"
# The heading the game's Mastery Guild task view puts over a task's conditions (the owner's
# screenshot of the Prayer Mastery Guild, 5 December 2026, shows it with a bullet per condition and
# no "while" joining).
CONDITIONS_HEADING = ("mastery_guild_task_view", "Progress Conditions:")
HEADING_BASIS = ("the game's text catalog, Components/MasteryGuild/mastery_guild_task_view.tscn; its place over the "
                 "conditions, a bullet each, is from the owner's screenshot of the game's Mastery Guild screen, "
                 "5 December 2026")
HEADING_OWNER_BASIS = "owner's screenshot of the game's Mastery Guild screen, 5 December 2026"


def conditions_heading(q):
    """The game's heading over a guild task's conditions: {"text", "origin", "basis", "template"?}."""
    cls, msgid = CONDITIONS_HEADING
    try:
        row = q("SELECT id, class, source_path, msgid, msgstr FROM game_text WHERE class=? AND msgid=? ORDER BY id", cls, msgid)
    except Exception:
        row = []
    if row:
        r = row[0]
        return {"text": r["msgstr"], "origin": "game", "basis": HEADING_BASIS,
                "template": {"id": r["id"], "class": r["class"], "source_path": r["source_path"], "msgid": r["msgid"]}}
    return {"text": msgid, "origin": "owner", "basis": HEADING_OWNER_BASIS}
IGNORED = ("Id", "Component", "Conditions", "IsOr", "Statistic")
AMOUNTS = ("MaxProgress", "Value", "Count", "MinimumCount")
RECIPE = {"Recipe": "RecipeName", "Category": "CategoryName", "Subcategory": "SubcategoryName"}


def _d(cls, fields=None, numbers=None, sub=None, markers=(), notes=None, uncovered=(), amount=True, entity="suffix",
       whose=False, path=None, entity_id=None):
    d = {"cls": cls, "fields": fields or {}, "numbers": numbers or {}, "sub": sub or {}, "markers": list(markers),
         "notes": notes or {}, "uncovered": list(uncovered), "amount": amount, "entity": entity, "whose": whose}
    if path:
        d["path"] = path
    if entity_id:
        d["entity_id"] = entity_id
    return d


def _stat(field):
    """A statistic goal: its template is the class of the statistic its Data.Statistic names
    (statistic_definition); field is the Data field that names the counted thing (None: a total)."""
    return {"cls": None, "statistic": True, "field": field}


_ENEMY = {"Enemy": "EnemyName"}
# Goal type -> template definition; None where no class of the catalog matches the type by name.
GOAL_TEMPLATES = {
    # Goals: progress made while the step or task is active
    "CombatKillEnemy": _d("ActiveKillEnemyGoal", _ENEMY, sub={"PlayerCombatStyle": ("PlayerCombatStyleOrStance", "{0} Combat Style"),
                                                             "PlayerStance": ("PlayerCombatStyleOrStance", "{0} Stance")}),
    "CombatKillEnemyTime": _d("ActiveKillEnemyTimeGoal", _ENEMY, numbers={"TimeMS": "TimeMS"}),
    "CombatDamageEnemy": _d("ActiveDamageEnemyGoal", _ENEMY),
    "CombatSingleHitDamage": _d("ActiveSingleHitDamageGoal", _ENEMY, numbers={"MinDamage": "MinDamage"}),
    "CombatEvadeAttacks": _d("ActiveEvadeAttacksGoal", _ENEMY),
    "CombatHealFromAutoEat": _d("ActiveHealFromAutoEatGoal"),
    "CombatStealHitpoints": _d("ActiveStealHitpointsGoal", _ENEMY),
    "CombatDamageDealtByEffect": _d("ActiveDamageDealtByEffectGoal", {"CombatEffect": "EffectName"}),
    "CombatApplyEffect": _d("ActiveApplyEffectGoal", {"Effect": "EffectName"}),
    "CombatDamageNegatedByWard": _d("ActiveDamageNegatedByWardGoal"),
    "CompleteDungeon": _d("ActiveCompleteDungeonGoal", {"Dungeon": "DungeonName"}),
    "SpendPrayerCurrency": _d("ActiveSpendPrayerCurrencyGoal", {"Currency": "CurrencyName"},
                              notes={"UseBaseCost": "chip_word:at base cost"}),
    "ArtisanCreateRecipe": _d("ActiveCreateRecipeGoal", RECIPE, uncovered=("UseOutputQuantity",)),
    "ArtisanCreateRecipeGoalCategory": _d("ActiveCreateRecipeGoalCategoryGoal", {"GoalCategory": "CategoryName"}),
    "ArtisanCompleteStep": _d("ActiveCompleteStepGoal", RECIPE),
    "ArtisanSkipStep": _d("ActiveSkipStepGoal", {"Recipe": "RecipeName"}),
    "ArtisanPreserveItem": _d("ActivePreserveItemGoal", {"Item": "ItemName"}),
    "PreserveHerbloreItem": _d("ActivePreserveHerbloreItemGoal", {"Item": "ItemName"}),
    "PreserveCookingItem": _d("ActivePreserveCookingItemGoal", {"Item": "ItemName"}),
    "AstrologyObserveEvent": _d("ActiveObserveEventGoal", {"Event": "EventName"}),
    "CookRecipe": _d("ActiveCookRecipeGoal", RECIPE, uncovered=("UseOutputQuantity",)),
    "MiningMineRock": _d("ActiveMineRockGoal", {"Recipe": "RecipeName", "Category": "CategoryName"}),
    "MiningEarlyBreak": _d("ActiveEarlyBreakGoal", {"Recipe": "RecipeName"}),
    "FishingFishRecipe": _d("ActiveFishRecipeGoal", {"Recipe": "RecipeName"}),
    "WoodcuttingCutTree": _d("ActiveCutTreeGoal", {"Recipe": "TreeName"}),
    "WoodcuttingDamageTree": _d("ActiveDamageTreeGoal", {"Recipe": "TreeName"}),
    "WoodcuttingInstantCut": None,
    "FiremakingBurnRecipe": _d("ActiveBurnRecipeGoal", {"Recipe": "RecipeName"}),
    "FarmingHarvestRecipe": _d("ActiveHarvestRecipeGoal", RECIPE),
    "FarmingPlantRecipe": _d("ActivePlantRecipeGoal", {"Recipe": "RecipeName"}),
    # "Successfully complete" for a Heist, "Successfully pickpocket" or "steal from" for the rest
    # (HEIST_BASIS): the marker __heist is set from the target's RecipeType or the goal's TargetType.
    "ThievingPickpocketTarget": _d("ActivePickpocketTargetGoal", {"Target": "TargetName"},
                                   markers=[("Successfully complete", "__heist")]),
    "ThievingPickpocketTargetType": _d("ActivePickpocketTargetTypeGoal", {"TargetType": "TargetTypeName",
                                                                          "Location": "LocationName"},
                                       markers=[("Successfully complete", "__heist")]),
    "HerbloreBrewPotionGroup": _d("ActiveBrewPotionGroupGoal", {"PotionGroup": "PotionGroupName", "Potency": "PotencyName"}),
    "HerbloreBrewPotionCategory": _d("ActiveBrewPotionCategoryGoal", {"Category": "CategoryName", "Potency": "PotencyName"}),
    "HuntingTrapAnimal": _d("ActiveTrapAnimalGoal", {"Animal": "AnimalName"},
                            markers=[("without failing", "WithoutFail"), ("while using Bait", "UsingBait"),
                                     ("(Rare Species)", None)]),
    "HuntingTrapAnimalLocation": _d("ActiveTrapAnimalLocationGoal", {"Location": "LocationName"}),
    "RanchingPetAnimal": _d("ActivePetAnimalGoal", {"Animal": "AnimalName"}),
    "AgilityCompleteCourse": _d("ActiveAgilityCompleteCourseGoal", {"Course": "CourseName"}),
    "ActionGainItem": _d("ActiveGainItemGoal", {"Item": "ItemName"}),
    "ActionGainItemValue": _d("ActiveGainItemValueGoal", {"Currency": "CurrencyName", "Item": "ItemName"}),
    # ConditionGoals: a total or state to reach
    "Level": _d("LevelCondition", numbers={"Level": "Level"}, amount=False, entity="subject"),
    "AstrologyMajorNodeUnlockCount": _d("MajorNodeUnlockCountCondition", {"Constellation": "ConstellationName"},
                                        numbers={"Count": "NodeCount"}, amount=False, entity="subject"),
    "AstrologyMinorNodeUnlockCount": _d("MinorNodeUnlockCountCondition", {"Constellation": "ConstellationName"},
                                        numbers={"Count": "NodeCount"}, amount=False, entity="subject"),
    "AgilityTechniqueLevel": _d("AgilityTechniqueLevelCondition", {"Technique": "TechniqueName"},
                                numbers={"Level": "Level"}, amount=False, entity=None),
    "AgilityNumTechniquesLevel": _d("AgilityNumTechniquesLevelCondition", numbers={"Level": "Level", "NumTechniques": "Count"},
                                    amount=False, entity=None),
    "AgilityShortcutsCreated": _d("AgilityShortcutsCreatedCondition", entity=None),
    "PetUnlocked": _d("PetUnlockedCondition", {"Pet": "PetName"}, amount=False, entity=None),
    "HuntingMaxLevelAnimals": _d("HuntingMaxLevelAnimalsCondition", numbers={"Level": "Level", "Count": "Count"},
                                 amount=False, entity=None),
    "HuntingUniqueRareSpeciesFound": _d("HuntingUniqueRareSpeciesFoundCondition", entity=None),
    "HuntingUniqueCollectablesFound": _d("HuntingUniqueCollectablesFoundCondition", entity=None),
    "ItemStatistic": _stat("Item"), "AgilityCourseStatistic": _stat("Course"), "AstrologyEventStatistic": _stat("Event"),
    "SlayerMasterStatistic": _stat("Master"), "RanchingAnimalStatistic": _stat("Animal"), "ValueStatistic": _stat(None),
    "HuntingAnimalSpecies": _stat("Species"),
    # TriggerGoal: a state that sets the task off
    "EquipmentItemEquipped": _d("ItemEquippedCondition", {"Item": "ItemName"}, amount=False, entity=None),
    "ToolbeltItemEquipped": None,
    "RanchingSameAnimalCount": None,
}
# The statistic requirements' types (no goal has them): type -> the Data field naming the counted
# thing. Their statistics are mapped as the goals' are, for the words to review.
STATISTIC_REQUIREMENTS = {"CurrencyStatistic": "Currency", "DungeonStatistic": "Dungeon", "EnemyStatistic": "Enemy",
                          "HuntingAnimalStatistic": "Animal", "FarmingRecipe": "Recipe"}
# The place a Data field's thing fills in a statistic's template, by the names the game's templates use.
STATISTIC_PLACES = {"Item": ("ItemName", "SingleItemName"), "Animal": ("AnimalName", "SingleAnimalName"),
                    "Course": ("CourseName",), "Event": ("EventName",), "Master": ("MasterName",),
                    "Species": ("SpeciesName",), "Currency": ("CurrencyName",), "Dungeon": ("DungeonName",),
                    "Enemy": ("EnemyName",), "Recipe": ("RecipeName",)}
STATISTIC_BASIS = ("the statistic's class matched by name: the statistic's id with \"Statistic\" added, or the "
                   "part after the skill or system its id begins with (MelvorBase:FiremakingItemGained -> "
                   "ItemGainedStatistic); where classes of one name sit in several folders, the one in the skill's own "
                   "folder, else the shared one (Components/); {EntityName} is the skill or system the id begins with. "
                   "The game's own choice is in its code")
HEIST = "MelvorBase:Heist"
HEIST_BASIS = ("\"Successfully complete\" where the target is a Heist (the goal's TargetType, or the target's "
               "RecipeType), \"Successfully pickpocket\" or \"Successfully steal from\" otherwise: the explorer's "
               "reading, owner agreed, 5 December 2026")
ONCE_BASIS = ("the class's only goal template says \"once\" and has no progress: taken only where the goal's amount is 1")
# Data.Conditions entry type -> template definition.
CONDITION_TEMPLATES = {
    "EnemyCombatLevelCondition": _d("EnemyCombatLevelCondition", numbers={"MinCombatLevel": "MinLevel",
                                                                         "MaxCombatLevel": "MaxLevel"},
                                    amount=False, entity=None, whose=True),
    "CharacterUsingCombatStyle": _d("UsingCombatStyleCondition", {"Style": "StyleName"}, amount=False, entity=None, whose=True),
    "CharacterUsingStance": _d("UsingAttackStanceCondition", {"Stance": "StanceName"}, amount=False, entity=None, whose=True),
    "CharacterHasArmour": _d("HasArmourCondition", numbers={"MinArmour": "MinArmourValue", "MaxArmour": "MaxArmourValue"},
                             amount=False, entity=None, whose=True),
    "CharacterHasWard": _d("HasWardCondition", numbers={"MinWard": "MinWardValue", "MaxWard": "MaxWardValue"},
                           amount=False, entity=None, whose=True),
    "FightingSlayerTask": _d("FightingSlayerTaskCondition", amount=False, entity=None),
    "TotalPrayerCostActive": _d("TotalPrayerCostActiveCondition", {"PrayerCurrency": "CurrencyName"},
                                numbers={"MinBaseTotalCost": "MinCost"}, amount=False, entity=None),
}


# --- Templates ------------------------------------------------------------------------------------

PROGRESS_RE = re.compile(r"\{(\w+)(?::[^}]*)?\}\s*/\s*\{(\w+)(?::[^}]*)?\}")
# A total's template names its skill as its third argument: "Unlock {0:F0} / {1:F0} Major Nodes in
# {2.DisplayName}"; read as {EntityName}.
ENTITY_ARG_RE = re.compile(r"\{2(?:\.Entity)?\.DisplayName\}")
IMG_RE = re.compile(r"\[img[^\]]*\].*?\[/img\]", re.S)
TOKEN_RE = re.compile(r"(\[/?b\]|\[color(?:=[^\]]*)?\]|\[/color\]|\{[^{}]*\})")
SKIP = {"ProgressColor", "Color"}


def _body(msgstr):
    """A template with its pictures left out, the progress pair as {__amount} and a total's skill
    argument as {EntityName}."""
    return ENTITY_ARG_RE.sub("{EntityName}", PROGRESS_RE.sub("{__amount}", IMG_RE.sub("", msgstr)))


def numbered(msgstr):
    """Whether a template still has a numbered argument ({0}, {0.DisplayName}) once its progress pair
    and skill argument are read: a name template or a part of another, not a goal's."""
    return bool(re.search(r"\{\d", _body(msgstr)))


def readable(msgstr):
    """A template as words to read: pictures and BBCode left out, the progress pair "{Current} / {Max}",
    each placeholder by its name ("Gain {Current} / {Max} {ItemName} from {EntityName}")."""
    body = re.sub(r"\[[^\]]*\]", "", _body(msgstr).replace("{__amount}", "{Current} / {Max}"))
    body = re.sub(r"\{(\w+)(?::[^}]*)?\}", lambda m: "{" + m.group(1) + "}", body)
    return re.sub(r"\s+", " ", body).strip()


def once(plain):
    return bool(re.search(r"\bonce\b", plain))


def shape(msgstr):
    """(placeholder names a goal must fill, whether it carries the amount, plain words) of a template:
    pictures left out, the progress pair as the amount."""
    body = _body(msgstr)
    names = {m.group(1) for m in PLACEHOLDER_RE.finditer(body)} - SKIP
    plain = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]|\{[^{}]*\}", " ", body)).strip()
    return names - {"__amount"}, "__amount" in names, plain


def templates(q):
    """{class: [game_text row]} with each English text once, in the catalog's order. Empty where
    the database has no game_text."""
    try:
        rows = q("SELECT id, source_path, class, msgid, msgstr FROM game_text ORDER BY id")
    except Exception:   # an older database or a fixture without the table
        return {}
    out, seen = {}, set()
    for r in rows:
        key = (r["class"], folder(r["source_path"]), r["msgstr"])
        if key in seen:
            continue
        seen.add(key)
        out.setdefault(r["class"], []).append(r)
    return out


def folder(source_path):
    """The folder of a game_text row's source file (Components/Actions)."""
    return (source_path or "").rsplit("/", 1)[0]


def _present(v):
    return v is not None and v is not False and v != "" and v != []


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def choose(defn, rows, data, whose=None):
    """(template row, None) for the one template of the definition's class that fits the data, or
    (None, reason)."""
    if defn is None:
        return None, "no class in the game's text catalog matches this type by name"
    rows = [r for r in rows.get(defn["cls"], []) if not numbered(r["msgstr"])
            and (not defn.get("path") or folder(r["source_path"]) == defn["path"])]
    if not rows:
        return None, f"the game's text catalog has no template of {defn['cls']}"
    want = set()
    for f, ph in defn["fields"].items():
        if isinstance(data.get(f), str) and data[f]:
            want.add(ph)
    for f, ph in defn["numbers"].items():
        if _number(data.get(f)):
            want.add(ph)
    for f, (ph, _) in defn["sub"].items():
        if isinstance(data.get(f), str) and data[f]:
            want.add(ph)
    used = set(IGNORED) | set(defn["fields"]) | set(defn["numbers"]) | set(defn["sub"]) | set(defn["notes"]) \
        | set(defn["uncovered"]) | {f for _, f in defn["markers"] if f}
    amounts = [data[f] for f in AMOUNTS if f not in defn["numbers"] and _number(data.get(f))]
    has_amount = bool(amounts)
    if defn["amount"]:
        used |= set(AMOUNTS)
    left = sorted(k for k, v in data.items() if k not in used and _present(v))
    if left:
        return None, f"the templates of {defn['cls']} have no place for {', '.join(left)}"
    if defn["entity"] == "subject":
        want.add("EntityName")
    fits, once_only = {False: [], True: []}, []
    for r in rows:
        names, amount, plain = shape(r["msgstr"])
        if not amount and once(plain) and defn["amount"] and has_amount:
            # "Complete {CourseName} once": a goal of one, no other
            if amounts[0] != 1:
                once_only.append(readable(r["msgstr"]))
                continue
        elif amount != (defn["amount"] and has_amount):
            continue
        if any((lit in plain) != bool(f and data.get(f) is True) for lit, f in defn["markers"]):
            continue
        if defn["whose"] and plain.startswith("Enemy") != (whose == "Enemy"):
            continue
        if defn["entity"] == "suffix" and names - {"EntityName"} == want:
            fits["EntityName" in names].append(r)
        elif names == want:
            fits[False].append(r)
    got = fits[False] or fits[True]
    if len(got) == 1:
        return got[0], None
    if not got and once_only:
        return None, (f"the only template of {defn['cls']} that fits says \"once\" (\"{once_only[0]}\"); this goal's "
                      f"amount is {fmt_num(amounts[0])}")
    if not got:
        return None, (f"no template of {defn['cls']} has exactly the places this goal fills ("
                      + (", ".join(sorted(want)) or "none") + ")")
    return None, f"{len(got)} templates of {defn['cls']} fit equally: " + " | ".join(shape(r["msgstr"])[2] for r in got)


# --- Statistics -----------------------------------------------------------------------------------

def _camel(name):
    return re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", name)


def entity_prefix(stat_id, entity_ids):
    """The entity a statistic's id begins with (MelvorBase:FiremakingItemGained -> MelvorBase:Firemaking),
    the longest such; None where it begins with none (EnemyTasksCompleted)."""
    local = (stat_id or "").split(":")[-1]
    best = None
    for eid in entity_ids:
        name = eid.split(":")[-1]
        if local.startswith(name) and len(local) > len(name) and local[len(name)].isupper()                 and (best is None or len(name) > len(best.split(":")[-1])):
            best = eid
    return best


def statistic_class(stat_id, rows, entity_ids):
    """(class, folder, entity id) of the game's class for a statistic, or (None, reason, None): the id
    with "Statistic" added (or the id, where it ends so), else the id with its leading words dropped
    one by one (SlayerMasterTasksCompleted -> TasksCompletedStatistic); of classes of one name in
    several folders, the one in the entity's own folder (Entities/<Entity>/), else the shared one."""
    local = (stat_id or "").split(":")[-1]
    if not local:
        return None, "the goal names no statistic", None
    eid = entity_prefix(stat_id, entity_ids)
    words = _camel(local)
    tries = [local if local.endswith("Statistic") else local + "Statistic"]
    tries += ["".join(words[i:]) + "Statistic" for i in range(1, len(words))]
    for cls in tries:
        found = rows.get(cls)
        if not found:
            continue
        dirs = sorted({folder(r["source_path"]) for r in found})
        if len(dirs) > 1 and eid:
            own = [d for d in dirs if d.startswith(f"Entities/{eid.split(':')[-1]}/")]
            dirs = own or [d for d in dirs if not d.startswith("Entities/")] or dirs
        elif len(dirs) > 1:
            dirs = [d for d in dirs if not d.startswith("Entities/")] or dirs
        if len(dirs) > 1:
            return None, f"classes named {cls} sit in {len(dirs)} folders: " + ", ".join(dirs), None
        return cls, dirs[0], eid
    return None, f"no class in the game's text catalog matches the statistic {local} by name", None


def goal_style(rows, cls, path):
    """The templates of a statistic class that a goal can use: those with progress, or "once"; not
    its name ("Times Found") or its other text."""
    out = []
    for r in rows.get(cls, []):
        if folder(r["source_path"]) != path or numbered(r["msgstr"]):
            continue
        _, amount, plain = shape(r["msgstr"])
        if amount or once(plain):
            out.append(r)
    return out


def statistic_definition(stat_id, field, rows, entity_ids):
    """The template definition for a goal (or requirement) counting the statistic stat_id, whose
    Data field `field` names the counted thing: (definition, None) or (None, reason)."""
    cls, where, eid = statistic_class(stat_id, rows, entity_ids)
    if cls is None:
        return None, where
    usable = goal_style(rows, cls, where)
    if not usable:
        names = [readable(r["msgstr"]) for r in rows.get(cls, []) if folder(r["source_path"]) == where]
        return None, (f"the game's class {cls} has a name (" + " | ".join(f'"{n}"' for n in names)
                      + ") and no goal template")
    fields = {}
    if field:
        have = set().union(*(shape(r["msgstr"])[0] for r in usable))
        ph = next((p for p in STATISTIC_PLACES.get(field, ()) if p in have), None)
        if ph is None:
            return None, f"no template of {cls} has a place for the {field}"
        fields[field] = ph
    return _d(cls, fields, path=where, entity_id=eid), None


def entity_ids(q):
    try:
        return [r["id"] for r in q("SELECT id FROM entities")]
    except Exception:
        return []


# --- Filling --------------------------------------------------------------------------------------

def fmt_num(v):
    """A number as the site writes it (site/src/lib/format.ts num)."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, int):
        return f"{v:,}"
    return f"{float(f'{v:.4f}'):g}"


def fmt_secs(ms):
    """A time in milliseconds as the site writes it (format.ts secs)."""
    return f"{float(f'{ms / 1000:.2f}'):g} s"


def fill(msgstr, values):
    """The template filled into parts; values {placeholder: part or [parts]}, "__amount" the
    amount. Raises KeyError for a placeholder with no value."""
    body = _body(msgstr)
    parts, em = [], 0
    for tok in TOKEN_RE.split(body):
        if not tok:
            continue
        if tok in ("[b]",) or tok.startswith("[color"):
            em += 1
        elif tok in ("[/b]", "[/color]"):
            em = max(0, em - 1)
        elif tok.startswith("{"):
            name = PLACEHOLDER_RE.match(tok).group(1)
            if name in SKIP:
                continue
            got = values[name]
            for p in (got if isinstance(got, list) else [got]):
                parts.append(dict(p, em=True) if em and "em" not in p else dict(p))
        else:
            parts.append({"t": tok, "em": True} if em else {"t": tok})
    return tidy(parts)


def tidy(parts):
    """Adjacent plain parts of one emphasis joined, runs of spaces made one, the ends trimmed."""
    out = []
    for p in parts:
        p = dict(p)
        p["t"] = re.sub(r"\s+", " ", p["t"])
        if not p.get("em"):
            p.pop("em", None)
        plain = set(p) <= {"t", "em"}
        if out and plain and set(out[-1]) <= {"t", "em"} and out[-1].get("em") == p.get("em"):
            out[-1]["t"] = re.sub(r" +", " ", out[-1]["t"] + p["t"])
        elif p["t"]:
            out.append(p)
    if out:
        out[0]["t"] = out[0]["t"].lstrip()
        out[-1]["t"] = out[-1]["t"].rstrip()
    return [p for p in out if p["t"]]


def text_of(parts):
    return "".join(p["t"] for p in parts)


def join_list(items, fmt):
    """SmartFormat's list: {1:list:0|, |, and } joins the items with ", " and the last with ", and "
    (the last spacer also between two items, as no spacer for two is given)."""
    bits = (fmt.split(":", 2)[2] if fmt.count(":") >= 2 else "").split("|")
    spacer = bits[1] if len(bits) > 1 else ", "
    last = bits[2] if len(bits) > 2 else spacer
    out = []
    for i, it in enumerate(items):
        if i:
            out.append({"t": last if i == len(items) - 1 else spacer})
        out.extend(it)
    return out


class Resolver:
    """Names a goal's things: the thing a Data field names, by the edges table (as the goal's tag
    finds its target), or by id where it matches things of one name only (Bleed)."""

    def __init__(self, q, src_uid=None, edges=None):
        """edges {json_path: uid} where the caller has them; else those of the thing src_uid, or all."""
        self.q = q
        self.src_uid = src_uid
        self.edges = edges

    def thing(self, json_path, value):
        if self.edges is None:
            sql, args = "SELECT json_path, dst_uid FROM edges", ()
            if self.src_uid is not None:
                sql, args = sql + " WHERE src_uid=?", (self.src_uid,)
            self.edges = {r["json_path"]: r["dst_uid"] for r in self.q(sql, *args)}
        uid = self.edges.get(json_path)
        if uid is not None:
            row = self.q("SELECT name FROM objects WHERE uid=?", uid)
            if row and row[0]["name"]:
                return {"t": row[0]["name"], "uid": uid}
        if isinstance(value, str) and ":" in value:
            names = {r["name"] for r in self.q("SELECT name FROM objects WHERE id=?", value.split(":", 1)[1])}
            if len(names) == 1 and None not in names:
                return {"t": names.pop()}
        return None

    def entity_ids(self):
        if getattr(self, "_entity_ids", None) is None:
            self._entity_ids = entity_ids(self.q)
        return self._entity_ids

    def entity(self, eid):
        row = self.q("SELECT name FROM entities WHERE id=?", eid) if eid else []
        return {"t": row[0]["name"], "entity": eid} if row and row[0]["name"] else None


def sentence(defn, rows, data, at, resolver, whose=None, words=None):
    """The game's sentence for a goal or condition (its Data, at its json_path): {"origin": "game",
    "parts", "text", "template": {id, class, source_path, msgid}, "variant_basis", "notes",
    "uncovered"} or {"origin": "explorer", "reason"}."""
    stat = None
    if defn and defn.get("statistic"):
        stat = data.get("Statistic") if isinstance(data.get("Statistic"), str) else None
        defn, reason = statistic_definition(stat, defn["field"], rows, resolver.entity_ids())
        if defn is None:
            return {"origin": "explorer", "reason": reason}
    heist = None
    if defn and any(f == "__heist" for _, f in defn["markers"]):
        heist = is_heist(data, at, resolver)
        data = dict(data, __heist=heist)
    row, reason = choose(defn, rows, data, whose)
    if row is None:
        return {"origin": "explorer", "reason": reason}
    values = {}
    for f, ph in defn["fields"].items():
        if isinstance(data.get(f), str) and data[f]:
            got = resolver.thing(f"{at}.Data.{f}", data[f])
            if got is None:
                return {"origin": "explorer", "reason": f"{f} ({data[f]}) names no thing in the game's data"}
            values[ph] = got
    for f, ph in defn["numbers"].items():
        if _number(data.get(f)):
            values[ph] = {"t": fmt_secs(data[f]), "ms": data[f]} if ph == "TimeMS" else {"t": fmt_num(data[f]), "n": data[f]}
    for f, (ph, msgid) in defn["sub"].items():
        if isinstance(data.get(f), str) and data[f]:
            got = resolver.thing(f"{at}.Data.{f}", data[f])
            inner = next((r for r in rows.get(defn["cls"], []) if r["msgid"] == msgid), None)
            if got is None or inner is None:
                return {"origin": "explorer", "reason": f"{f} could not be named through \"{msgid}\""}
            values[ph] = [dict(p) for p in fill(inner["msgstr"].replace("{0}", "{__0}"), {"__0": got})]
    amount = next((data[f] for f in AMOUNTS if f not in defn["numbers"] and _number(data.get(f))), None)
    if amount is not None:
        values["__amount"] = {"t": fmt_num(amount), "n": amount}
    comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
    ent = resolver.entity(comp.get("Entity") or defn.get("entity_id"))
    if ent:
        values["EntityName"] = ent
    try:
        parts = fill(row["msgstr"], values)
    except KeyError as exc:
        return {"origin": "explorer", "reason": f"the template's {exc.args[0]} has no value in the goal's data"}
    out = {"origin": "game", "parts": parts, "text": text_of(parts),
           "template": {"id": row["id"], "class": row["class"], "source_path": row["source_path"], "msgid": row["msgid"]},
           "variant_basis": VARIANT_BASIS}
    if stat:
        out["statistic_basis"] = STATISTIC_BASIS
    if heist is not None:
        out["variant_basis"] = VARIANT_BASIS + "; " + HEIST_BASIS
    if not shape(row["msgstr"])[1] and once(shape(row["msgstr"])[2]) and defn["amount"]:
        out["variant_basis"] = VARIANT_BASIS + "; " + ONCE_BASIS
    notes = [(words or {}).get(key, key.split(":", 1)[-1]) for f, key in defn["notes"].items() if data.get(f) is True]
    if notes:
        out["notes"] = [{"origin": "explorer", "text": n[:1].upper() + n[1:]} for n in notes]
    uncovered = [f for f in defn["uncovered"] if data.get(f) is True]
    if uncovered:
        out["uncovered"] = uncovered
    return out


def is_heist(data, at, resolver):
    """Whether a pickpocket goal's target is a Heist: its TargetType, or its Target's RecipeType."""
    if data.get("TargetType"):
        return data["TargetType"] == HEIST
    got = resolver.thing(f"{at}.Data.Target", data.get("Target")) if data.get("Target") else None
    if got and got.get("uid") is not None:
        row = resolver.q("SELECT json FROM objects WHERE uid=?", got["uid"])
        return bool(row) and json.loads(row[0]["json"]).get("RecipeType") == HEIST
    return False


def joined(goal_sentence, condition_sentences, rows):
    """The goal's sentence and its conditions' joined by the game's ActiveGoal template, where all
    are the game's; None otherwise."""
    if not condition_sentences or goal_sentence.get("origin") != "game" \
            or any(c.get("origin") != "game" for c in condition_sentences):
        return None
    row = next((r for r in rows.get(JOIN_CLASS, []) if "{0}" in r["msgstr"] and "{1" in r["msgstr"]), None)
    if row is None:
        return None
    parts = []
    for tok in re.split(r"(\{[^{}]*\})", row["msgstr"]):
        if tok == "{0}":
            parts.extend(goal_sentence["parts"])
        elif tok.startswith("{1"):
            parts.extend(join_list([c["parts"] for c in condition_sentences], tok[1:-1]))
        elif tok:
            parts.append({"t": tok})
    parts = tidy(parts)
    return {"parts": parts, "text": text_of(parts),
            "template": {"id": row["id"], "class": row["class"], "source_path": row["source_path"], "msgid": row["msgid"]},
            "join_basis": JOIN_BASIS}


# --- The mapping as data --------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE goal_templates (
  kind TEXT NOT NULL, type TEXT NOT NULL, class TEXT, definition TEXT, templates INTEGER, origin TEXT NOT NULL,
  basis TEXT NOT NULL, PRIMARY KEY (kind, type));
"""


def write_map(con):
    """The explorer's mapping of goal and condition types to template classes, as rows of
    goal_templates (origin explorer)."""
    con.executescript(SCHEMA)
    counts = dict(con.execute("SELECT class, count(*) FROM game_text GROUP BY class").fetchall()) \
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='game_text'").fetchone() else {}
    rows = []
    for kind, table in (("goal", GOAL_TEMPLATES), ("condition", CONDITION_TEMPLATES)):
        for t, d in table.items():
            rows.append((kind, t, d["cls"] if d else None, json.dumps(d, sort_keys=True) if d else None,
                         counts.get(d["cls"], 0) if d else 0, ORIGIN,
                         VARIANT_BASIS if d else "no class in the game's text catalog matches this type by name"))
    # Each statistic the game's goals and requirements count, mapped to its class as a goal's is.
    q = lambda sql, *a: [dict(zip([c[0] for c in cur.description], r)) for cur in [con.execute(sql, a)] for r in cur]
    texts, ents = templates(q), entity_ids(q)
    for stat, field in statistics_in_data(q):
        d, why = statistic_definition(stat, field, texts, ents)
        rows.append(("statistic", stat, d["cls"] if d else None, json.dumps(d, sort_keys=True) if d else None,
                     len(goal_style(texts, d["cls"], d["path"])) if d else 0, ORIGIN, STATISTIC_BASIS if d else why))
    con.executemany("INSERT INTO goal_templates VALUES (?,?,?,?,?,?,?)", rows)


def statistics_in_data(q):
    """[(statistic id, the Data field naming its thing)] of every goal and requirement that counts a
    statistic, each once, sorted."""
    types = {**{t: d["field"] for t, d in GOAL_TEMPLATES.items() if d and d.get("statistic")}, **STATISTIC_REQUIREMENTS}
    found = {}
    for o in q("SELECT json FROM objects WHERE json LIKE '%\"Statistic\"%'"):
        for m in re.finditer(r'"Type":\s*"(?:\w+:)?(\w+)",\s*"Data":\s*\{[^{}]*?"Statistic":\s*"([^"]+)"', o["json"]):
            if m.group(1) in types:
                found.setdefault(m.group(2), types[m.group(1)])
    return sorted(found.items())


def statistic_template(q, stat):
    """{class, source_path, templates: [readable]} of the game's goal templates for a statistic, as
    goal_templates maps it; None where it has none."""
    try:
        row = q("SELECT class, definition FROM goal_templates WHERE kind='statistic' AND type=?", stat)
    except Exception:
        return None
    if not row or not row[0]["definition"]:
        return None
    d = json.loads(row[0]["definition"])
    usable = goal_style(templates(q), d["cls"], d["path"])
    return {"class": d["cls"], "source_path": usable[0]["source_path"] if usable else None,
            "templates": [readable(r["msgstr"]) for r in usable]}
