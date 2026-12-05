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
says whose condition it is ("Enemy has", "You are using").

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
              "(\"{0} while {1:list:0|, |, and }\"); that the game joins a goal's conditions so is the explorer's reading")
ENTITY_BASIS = ("of a class's templates with and without \"in {EntityName}\" (the goal's skill), the one without is "
                "taken: a guild task's page names its skill, a quest's goal pill its skill's picture; the one with "
                "only where the class has no other")
JOIN_CLASS = "ActiveGoal"
IGNORED = ("Id", "Component", "Conditions", "IsOr")
AMOUNTS = ("MaxProgress", "Value", "Count", "MinimumCount")
RECIPE = {"Recipe": "RecipeName", "Category": "CategoryName", "Subcategory": "SubcategoryName"}


def _d(cls, fields=None, numbers=None, sub=None, markers=(), notes=None, uncovered=(), amount=True, entity="suffix",
       whose=False):
    return {"cls": cls, "fields": fields or {}, "numbers": numbers or {}, "sub": sub or {}, "markers": list(markers),
            "notes": notes or {}, "uncovered": list(uncovered), "amount": amount, "entity": entity, "whose": whose}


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
    "ThievingPickpocketTarget": _d("ActivePickpocketTargetGoal", {"Target": "TargetName"}),
    "ThievingPickpocketTargetType": _d("ActivePickpocketTargetTypeGoal", {"TargetType": "TargetTypeName",
                                                                          "Location": "LocationName"}),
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
    "ItemStatistic": None, "AgilityCourseStatistic": None, "AstrologyEventStatistic": None, "SlayerMasterStatistic": None,
    "RanchingAnimalStatistic": None, "ValueStatistic": None, "HuntingAnimalSpecies": None,
    # TriggerGoal: a state that sets the task off
    "EquipmentItemEquipped": _d("ItemEquippedCondition", {"Item": "ItemName"}, amount=False, entity=None),
    "ToolbeltItemEquipped": None,
    "RanchingSameAnimalCount": None,
}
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
IMG_RE = re.compile(r"\[img[^\]]*\].*?\[/img\]", re.S)
TOKEN_RE = re.compile(r"(\[/?b\]|\[color(?:=[^\]]*)?\]|\[/color\]|\{[^{}]*\})")
SKIP = {"ProgressColor", "Color"}


def shape(msgstr):
    """(placeholder names a goal must fill, whether it carries the amount, plain words) of a template:
    pictures left out, the progress pair as the amount."""
    body = PROGRESS_RE.sub("{__amount}", IMG_RE.sub("", msgstr))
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
        if (r["class"], r["msgstr"]) in seen:
            continue
        seen.add((r["class"], r["msgstr"]))
        out.setdefault(r["class"], []).append(r)
    return out


def _present(v):
    return v is not None and v is not False and v != "" and v != []


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def choose(defn, rows, data, whose=None):
    """(template row, None) for the one template of the definition's class that fits the data, or
    (None, reason)."""
    if defn is None:
        return None, "no class in the game's text catalog matches this type by name"
    rows = [r for r in rows.get(defn["cls"], []) if not re.search(r"\{\d", r["msgstr"])]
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
    has_amount = any(_number(data.get(f)) for f in AMOUNTS if f not in defn["numbers"])
    if defn["amount"]:
        used |= set(AMOUNTS)
    left = sorted(k for k, v in data.items() if k not in used and _present(v))
    if left:
        return None, f"the templates of {defn['cls']} have no place for {', '.join(left)}"
    if defn["entity"] == "subject":
        want.add("EntityName")
    fits = {False: [], True: []}
    for r in rows:
        names, amount, plain = shape(r["msgstr"])
        if amount != (defn["amount"] and has_amount):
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
    if not got:
        return None, (f"no template of {defn['cls']} has exactly the places this goal fills ("
                      + (", ".join(sorted(want)) or "none") + ")")
    return None, f"{len(got)} templates of {defn['cls']} fit equally: " + " | ".join(shape(r["msgstr"])[2] for r in got)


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
    body = PROGRESS_RE.sub("{__amount}", IMG_RE.sub("", msgstr))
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

    def entity(self, eid):
        row = self.q("SELECT name FROM entities WHERE id=?", eid) if eid else []
        return {"t": row[0]["name"], "entity": eid} if row and row[0]["name"] else None


def sentence(defn, rows, data, at, resolver, whose=None, words=None):
    """The game's sentence for a goal or condition (its Data, at its json_path): {"origin": "game",
    "parts", "text", "template": {id, class, source_path, msgid}, "variant_basis", "notes",
    "uncovered"} or {"origin": "explorer", "reason"}."""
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
    ent = resolver.entity(comp.get("Entity"))
    if ent:
        values["EntityName"] = ent
    try:
        parts = fill(row["msgstr"], values)
    except KeyError as exc:
        return {"origin": "explorer", "reason": f"the template's {exc.args[0]} has no value in the goal's data"}
    out = {"origin": "game", "parts": parts, "text": text_of(parts),
           "template": {"id": row["id"], "class": row["class"], "source_path": row["source_path"], "msgid": row["msgid"]},
           "variant_basis": VARIANT_BASIS}
    notes = [(words or {}).get(key, key.split(":", 1)[-1]) for f, key in defn["notes"].items() if data.get(f) is True]
    if notes:
        out["notes"] = [{"origin": "explorer", "text": n[:1].upper() + n[1:]} for n in notes]
    uncovered = [f for f in defn["uncovered"] if data.get(f) is True]
    if uncovered:
        out["uncovered"] = uncovered
    return out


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
    con.executemany("INSERT INTO goal_templates VALUES (?,?,?,?,?,?,?)", rows)
