"""Facts about one thing that are simply fields of its own data: a recipe's XP and time, a
crop's regrowth, a quest's steps and dialogue.

Nothing here is computed. Each fact is one field of the thing, shown under a reader's
label; the labels are the explorer's wording. The functions take `q`, the database helper
from m2db.server.
"""
from __future__ import annotations

import math
import re

from . import combat, labels

# Field of a thing's data -> (label, kind). A dotted key is a field inside a field. Kinds:
# n = a number, ms = a time in milliseconds, pct = a share from 0 to 1, yes = true or false,
# ref = names another thing (or is a plain number), text = words as written, cost = a
# {Currency, Quantity}, formula = a {Character, Formula} amount, trigger = a {Type, Data}
# event or a list of them. Order here is the order on the page.
FACTS = {
    "Category": ("Category", "ref"),
    "Subcategory": ("Subcategory", "ref"),
    "RecipeType": ("Type", "ref"),
    "EventType": ("Event type", "ref"),
    "NodeType": ("Node type", "text"),
    "Difficulty": ("Difficulty", "ref"),
    "FitsInSlot": ("Slot type", "ref"),
    "FitsType": ("Fits", "ref"),
    "Book": ("Spellbook", "ref"),
    "Element": ("Element", "ref"),
    "DamageType": ("Damage type", "ref"),
    "AttackOverride": ("Attack", "ref"),
    "CombatStyle": ("Combat style", "ref"),
    "AccuracyStat": ("Accuracy stat", "ref"),
    "EvasionStat": ("Evasion stat", "ref"),
    "PlayerStyle": ("Player style", "ref"),
    "EnemyStyle": ("Enemy style", "ref"),
    "PlayerElement": ("Player element", "ref"),
    "EnemyElement": ("Enemy element", "ref"),
    "IsPositiveForPlayer": ("Positive for the player", "yes"),
    "UsesSpells": ("Uses spells", "yes"),
    "IsAvoidable": ("Can be avoided", "yes"),
    "AppliesToCategory": ("Applies to", "ref"),
    "LinkedTask": ("Linked task", "ref"),
    "LinkedShopPurchase": ("Shop purchase", "ref"),
    "PreviousBonfire": ("Previous bonfire", "ref"),
    "BaseVariant": ("Base variant", "ref"),
    "UpgradesTo": ("Upgrades to", "ref"),
    "BarItem": ("Bar", "ref"),
    "JunkItem": ("Junk item", "ref"),
    "DisplayNameShort": ("Short name", "text"),
    "ResistanceName": ("Resistance", "text"),
    "Subtitle": ("Subtitle", "text"),
    "TrackName": ("Track name", "text"),
    "AuthorName": ("Author", "text"),
    "PotionGroup": ("Potion group", "ref"),
    "PotionClass": ("Potion class", "ref"),
    "Potency": ("Potency", "ref"),
    "Location": ("Location", "ref"),
    "Technique": ("Technique", "ref"),
    "TrapType": ("Trap type", "ref"),
    "Tool": ("Tool", "ref"),
    "PreferredBait": ("Preferred bait", "ref"),
    "Level": ("Level", "n"),
    "BaseExperience": ("XP", "n"),
    "BaseTechniqueExperience": ("Technique XP", "n"),
    "BaseKnowledge": ("Knowledge", "n"),
    "BaseInterval": ("Time", "ms"),
    "BaseMinInterval": ("Shortest time", "ms"),
    "BaseMaxInterval": ("Longest time", "ms"),
    "BasePreparingInterval": ("Preparing time", "ms"),
    "BaseHeatingInterval": ("Heating time", "ms"),
    "BaseStirringInterval": ("Stirring time", "ms"),
    "BaseBottlingInterval": ("Bottling time", "ms"),
    "Steps": ("Steps", "n"),
    "Stages": ("Stages", "n"),
    "Damage": ("Damage", "n"),
    "Perception": ("Perception", "n"),
    "IsTrap": ("Trap", "yes"),
    "BaseMaxHealth": ("Health", "n"),
    "BaseProductChance": ("Product chance", "pct"),
    "FishChance": ("Fish chance", "pct"),
    "BaseCurrencyLootChance": ("Currency loot chance", "pct"),
    "BaseCommonLootChance": ("Common loot chance", "pct"),
    "BaseRareLootChance": ("Rare loot chance", "pct"),
    "GrownInterval": ("Grown time", "ms"),
    "Regrows": ("Regrows", "n"),
    "RegrowInterval": ("Regrow time", "ms"),
    "CanWater": ("Can be watered", "yes"),
    "CanCompost": ("Can be composted", "yes"),
    "AttractsDisease": ("Attracts disease", "yes"),
    "AttractsPests": ("Attracts pests", "yes"),
    "DiseaseValueAdjuster": ("Disease adjuster", "n"),
    "PestValueAdjuster": ("Pest adjuster", "n"),
    "AnimalLimit": ("Animal limit", "n"),
    "BaseVariantInterval": ("Variant time", "ms"),
    "ProductInterval": ("Product time", "ms"),
    "LifespanInterval": ("Lifespan", "ms"),
    "RequiresPets": ("Needs pets", "yes"),
    "AverageSize": ("Average size", "n"),
    "AverageWeight": ("Average weight", "n"),
    "BaseJournalTrackingExperience": ("Journal XP, tracking", "n"),
    "BaseJournalTrappingExperience": ("Journal XP, trapping", "n"),
    "BaseMinTrackingSteps": ("Fewest tracking steps", "n"),
    "BaseMaxTrackingSteps": ("Most tracking steps", "n"),
    "BaseMinTrackInterval": ("Shortest tracking time", "ms"),
    "BaseMaxTrackInterval": ("Longest tracking time", "ms"),
    "BaseMinTrapInterval": ("Shortest trapping time", "ms"),
    "BaseMaxTrapInterval": ("Longest trapping time", "ms"),
    "BaseTrackSuccessChance": ("Tracking success", "pct"),
    "BaseTrapSuccessChance": ("Trapping success", "pct"),
    "BaseRareSpeciesChance": ("Rare species chance", "pct"),
    "EnableTrapless": ("Can be hunted without a trap", "yes"),
    "Darkness": ("Darkness", "n"),
    "DefaultTurns": ("Turns", "n"),
    "MinorNodesPerMajorNode": ("Minor nodes per major node", "n"),
    "BaseSurveyInterval": ("Survey time", "ms"),
    "BaseSurveyingExperience": ("Surveying XP", "n"),
    "BaseInsightsChance": ("Insights chance", "pct"),
    "GivesTechniqueXP": ("Gives technique XP", "yes"),
    "LevelCap": ("Level cap", "n"),
    "UnlockLevel": ("Unlock level", "n"),
    "Tier": ("Tier", "n"),
    # Combat effects
    "IsPositive": ("Positive effect", "yes"),
    "ProcInterval": ("Proc interval", "ms"),
    "ProcCount": ("Procs", "n"),
    "DamagePerProc": ("Damage per proc", "formula"),
    "PercentDamageDealtPerProc": ("Damage dealt per proc", "pct"),
    "DamagePerTurn": ("Damage per turn", "formula"),
    "HealingPerTurn": ("Healing per turn", "formula"),
    "MaxStacks": ("Most stacks", "n"),
    "DefaultMinStacks": ("Fewest stacks", "n"),
    "DefaultMaxStacks": ("Most stacks", "n"),
    "DefaultStacksToAdd": ("Stacks added", "n"),
    "StacksRequired": ("Stacks required", "n"),
    "RemoveOnMiss": ("Removed on a miss", "yes"),
    "DefaultAttacks": ("Attacks", "n"),
    "ShouldInterruptTurn": ("Interrupts the turn", "yes"),
    "RemovalEffect.Data.Effect": ("Effect on removal", "ref"),
    # Events, prayers and pets
    "Chance": ("Chance", "pct"),
    "Charges": ("Charges", "n"),
    "BaseQuantity": ("Base quantity", "n"),
    "LevelScalingQuantity": ("Level scaling quantity", "n"),
    "ConsumesOn": ("Consumed on", "trigger"),
    "Trigger": ("Trigger", "trigger"),
    "Trigger.Data.ScaleFactor": ("Scale factor", "n"),
    # Shop, Slayer and the Mastery Guild
    "DefaultBuyLimit": ("Buy limit", "n"),
    "AllowBulkPurchase": ("Can buy in bulk", "yes"),
    "BaseTaskLength": ("Base task length", "n"),
    "RerollCost": ("Reroll cost", "cost"),
    "BlockCost": ("Block cost", "cost"),
    "RewardCurrency": ("Reward currency", "ref"),
    "BasePoints": ("Base points", "n"),
    "PointPercentRequired": ("Points required", "pct"),
}
# A zero or false in these fields means there is nothing to show.
SKIP_ZERO = {"DefaultBuyLimit", "PointPercentRequired", "Charges", "BaseQuantity", "LevelScalingQuantity",
             "ShouldInterruptTurn", "RemoveOnMiss", "UsesSpells"}
# The kinds of thing a reference can name, where the same id is used by more than one kind.
# Keyed by field, then by the owner's type where the field means different things.
REF_TYPES = {
    "Category": {"MasteryGuildTask": ("MasteryGuildCategory",)},
    "PotionGroup": ("HerblorePotionGroup",),
    "Difficulty": ("CombatAreaDifficulty",),
    "FitsInSlot": ("PrayerSlotType",),
    "FitsType": {"EquipmentSlot": ("EquipmentType",), "PrayerSlot": ("PrayerSlotType",),
                 "ToolbeltSlot": ("ToolbeltSlotType",)},
    "Book": ("SpellBook",),
    "Element": ("Element",),
    "DamageType": ("DamageType",),
    "AttackOverride": ("Attack",),
    "CombatStyle": ("CombatStyle",),
    "AccuracyStat": ("CombatStat",),
    "EvasionStat": ("CombatStat",),
    "PlayerStyle": ("CombatStyle",),
    "EnemyStyle": ("CombatStyle",),
    "PlayerElement": ("Element",),
    "EnemyElement": ("Element",),
    "AppliesToCategory": ("WoodcuttingRecipeCategory",),
    "LinkedTask": ("MasteryGuildTask",),
    "LinkedShopPurchase": ("ShopPurchase",),
    "PreviousBonfire": ("FiremakingBonfire",),
    "BaseVariant": ("RanchingAnimalVariant",),
    "UpgradesTo": ("RanchingEnclosure",),
    "BarItem": ("Item",),
    "JunkItem": ("Item",),
    "PreferredBait": ("Item",),
    "RecipeType": ("ThievingRecipeType",),
    "EventType": ("AstrologyEventType",),
    "RewardCurrency": ("Currency",),
    "RemovalEffect.Data.Effect": ("TurnCountingEffect",),
}
# Fields another part of the page already shows for this type of thing.
SHOWN_ELSEWHERE = {"Enemy": {"Element", "DamageType"}}
# Requirements other than the ones to use or unlock a thing, by field, with what they are for.
# The field names say what they gate; Secondary and Priority do not, so they keep their names.
OTHER_REQUIREMENTS = {
    "TraplessRequirements": "To hunt without a trap",
    "AutomationRequirements": "To automate",
    "FreeAutoWateringRequirements": "For free automatic watering",
    "SecondaryRequirements": "Secondary requirements",
    "PriorityRequirements": "Priority requirements",
}
UNITS = {"AverageSize": "SizeUnit", "AverageWeight": "WeightUnit"}
BBCODE = re.compile(r"\[/?(?:i|b|u|color|url|center)(?:=[^\]]*)?\]")


def number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return f"{int(v):,}" if float(v).is_integer() else f"{v:,.4f}".rstrip("0").rstrip(".")


def duration(ms):
    """Milliseconds as a reader's time: "2 s", "1 m 30 s", "4 h 30 m"."""
    seconds = ms / 1000
    if seconds < 60:
        return f"{seconds:.2f}".rstrip("0").rstrip(".") + " s"
    minutes, s = divmod(round(seconds), 60)
    hours, m = divmod(minutes, 60)
    parts = ([f"{hours:,} h"] if hours else []) + ([f"{m} m"] if m else []) + ([f"{s} s"] if s and not hours else [])
    return " ".join(parts)


def percent(v):
    """A share as a percentage. Below 1% it keeps two significant figures, so it never reads as 0."""
    p = v * 100
    if 0 < abs(p) < 1:
        places = 1 - math.floor(math.log10(abs(p)))
        return f"{p:.{places}f}".rstrip("0").rstrip(".") + "%"
    return (f"{p:.2f}".rstrip("0").rstrip(".") if p < 10 else f"{p:.1f}".rstrip("0").rstrip(".")) + "%"


def field(raw, key):
    """The value at a dotted key such as "Trigger.Data.ScaleFactor", or None."""
    for part in key.split("."):
        if not isinstance(raw, dict):
            return None
        raw = raw.get(part)
    return raw


def words(ref):
    """A data name in sentence case: "MelvorBase:MaxHit" is "Max hit"."""
    w = labels.split_words(str(ref).split(":")[-1]).lower()
    return w[:1].upper() + w[1:]


def formula_text(node):
    """A {Character, Formula: {Type, Data}} amount as stated: "Max hit 4% (source)"."""
    formula = node.get("Formula") if isinstance(node.get("Formula"), dict) else {}
    if not formula.get("Type"):
        return None
    data = formula.get("Data") if isinstance(formula.get("Data"), dict) else {}
    figures = []
    for k, v in data.items():
        if k == "Percent" and number(v):
            figures.append(percent(v))
        elif number(v):
            figures.append(number(v) if k == "Damage" else f"{words(k).lower()} {number(v)}")
    text = " ".join([words(formula["Type"])] + figures)
    who = node.get("Character")
    return text + (f" ({who.lower()})" if isinstance(who, str) and who else "")


def trigger_text(q, node):
    """A {Type, Data} event as stated, with whose event it is: "Attack turn (enemy)"."""
    if isinstance(node, list):
        parts = [trigger_text(q, n) for n in node]
        return ", ".join(p for p in parts if p) or None
    if not isinstance(node, dict) or not node.get("Type"):
        return None
    data = node.get("Data") if isinstance(node.get("Data"), dict) else {}
    owner = data.get("Character") or data.get("Component")
    whose = None
    if isinstance(owner, dict):
        # In combat the component names the side (player or enemy); elsewhere the skill names it.
        if owner.get("Entity") == "MelvorBase:Combat" and owner.get("Component") in ("Player", "Enemy"):
            whose = owner["Component"].lower()
        elif owner.get("Entity"):
            rows = q("SELECT name FROM entities WHERE id=?", owner["Entity"])
            whose = rows[0]["name"] if rows else None
    return words(node["Type"]) + (f" ({whose})" if whose else "")


def ref_types(key, owner_type):
    hint = REF_TYPES.get(key, ())
    return hint.get(owner_type, ()) if isinstance(hint, dict) else hint


def facts(q, raw, owner_type=None):
    """The plain fields of a thing as [{key, label, text, thing?, amount?}], in FACTS order."""
    if not isinstance(raw, dict):
        return []
    out = []
    skip = SHOWN_ELSEWHERE.get(owner_type, set())
    for key, (label, kind) in FACTS.items():
        v = field(raw, key)
        if v is None or key in skip or (key in SKIP_ZERO and v == 0):
            continue
        entry = {"key": key, "label": label}
        if kind == "formula":
            entry["text"] = formula_text(v) if isinstance(v, dict) else None
        elif kind == "trigger":
            entry["text"] = trigger_text(q, v)
        elif kind == "cost":
            if not isinstance(v, dict) or number(v.get("Quantity")) is None:
                continue
            entry["thing"] = combat.named(q, v.get("Currency"), "Currency")
            entry["amount"] = number(v["Quantity"])
            entry["text"] = f"{entry['amount']} {entry['thing']['name']}" if entry["thing"] else None
        elif isinstance(v, (dict, list)):
            continue
        elif isinstance(v, str):
            if kind == "text":
                entry["text"] = plain_text(v)
            elif kind == "ref" and ":" in v:
                entry["thing"] = combat.named(q, v, *ref_types(key, owner_type))
                entry["text"] = entry["thing"]["name"]
            else:
                continue
        elif kind == "yes":
            entry["text"] = "Yes" if v else "No"
        elif kind == "ms":
            if v == 0:
                continue   # the game writes 0 for a time that does not apply
            entry["text"] = duration(v)
        elif kind == "pct":
            entry["text"] = percent(v)
        else:
            entry["text"] = number(v)
            unit = raw.get(UNITS.get(key, ""))
            if isinstance(unit, str) and unit:
                entry["text"] += " " + unit
        if entry.get("text"):
            out.append(entry)
    return out


def requirement_line(r):
    """A requirement of a thing's page (server.requirements_for) as a line: its words, its data
    (reqs.of) and, where it is in an "or" run, the run (reqs.or_group, made slim by the caller
    against its list with reqs.slim_lines)."""
    line = {"text": r["text"], "parts": r["parts"], "is_or": r["is_or"], "json_path": r["json_path"], "req": r.get("req")}
    if r.get("or_group"):
        line["or_group"] = r["or_group"]
    return line


def other_requirements(requirements):
    """Requirements for something besides using the thing, grouped as [{field, label, rows}]."""
    out = []
    for key, label in OTHER_REQUIREMENTS.items():
        from . import reqs
        rows = reqs.slim_lines([requirement_line(r) for r in requirements if r["field"] == key])
        if rows:
            out.append({"field": key, "label": label, "rows": rows})
    return out


def plain_text(text):
    """Dialogue text without the game's formatting marks. Name placeholders are left as written."""
    return BBCODE.sub("", text or "").strip()


def goal_line(q, goal):
    """One goal as a sentence, with the things it names. Uses the same phrases as guild tasks."""
    data = goal.get("Data") if isinstance(goal.get("Data"), dict) else {}
    comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
    ent = q("SELECT name FROM entities WHERE id=?", comp.get("Entity")) if comp.get("Entity") else []
    skill = ent[0]["name"] if ent else None
    things = []

    def name_of(field, value):
        hit = combat.by_ref(q, value)
        if hit:
            things.append(hit)
            return hit["name"]
        rows = q("SELECT DISTINCT name FROM objects WHERE id=?", value.split(":")[-1]) if ":" in value else []
        return rows[0]["name"] if len(rows) == 1 else None

    stat = data.get("Statistic") if isinstance(data.get("Statistic"), str) else None
    key = labels.task_phrase_key(goal.get("Type", ""), stat)
    text = labels.render_task_phrase(labels.TASK_PHRASES[key], data, name_of, skill) if key else None
    if not text:
        words = labels.split_words((stat or goal.get("Type", "")).split(":")[-1]).lower()
        n = next((number(data.get(k)) for k in ("MaxProgress", "Value", "Count", "Level") if number(data.get(k))), None)
        text = words[:1].upper() + words[1:] + (f": {n}" if n else "")
    return {"text": text, "things": things, "skill": comp.get("Entity"), "skill_name": skill}


def costs(q, node):
    """A {Items, Currencies} node as [{thing, quantity}]."""
    out = []
    if not isinstance(node, dict):
        return out
    for x in node.get("Items") or []:
        out.append({"thing": combat.named(q, x.get("Item"), "Item"), "quantity": x.get("Quantity")})
    for x in (node.get("Currencies") or []) + (node.get("Currency") or []):
        out.append({"thing": combat.named(q, x.get("Currency"), "Currency"), "quantity": x.get("Quantity")})
    return out


def dialogue(q, lines):
    out = []
    for d in lines or []:
        if isinstance(d, dict) and d.get("DialogueText"):
            out.append({"speaker": combat.named(q, d.get("Npc"), "NPC"), "text": plain_text(d["DialogueText"])})
    return out


def quest_detail(q, raw, uid=None, path=None):
    """A quest's steps, each with what to do, what to hand over and the dialogue. Given the quest's
    uid and json_path, each goal line also carries the goal as data (goals.of_thing: its tag)."""
    if not isinstance(raw, dict):
        return None
    from . import goals
    tagged = goals.of_thing(uid) if uid is not None else {}

    def line(g, at):
        out = goal_line(q, g)
        out["json_path"] = at
        if at in tagged:
            out["goal"] = {k: v for k, v in tagged[at].items() if k != "json_path"}
        return out
    steps = []
    for i, s in enumerate(raw.get("Steps") or [], 1):
        tasks = []
        for j, t in enumerate(s.get("TasksInOrder") or []):
            at = f"{path}.Steps[{i - 1}].TasksInOrder[{j}]"
            tasks.append({
                "goals": [line(g, f"{at}.Goals[{k}]") for k, g in enumerate(t.get("Goals") or []) if isinstance(g, dict)],
                "conditions": [line(g, f"{at}.ConditionGoals[{k}]") for k, g in enumerate(t.get("ConditionGoals") or [])
                               if isinstance(g, dict)],
                "hand_over": costs(q, t.get("Costs")),
            })
        steps.append({"n": i, "description": s.get("Description"), "completed": s.get("CompletedDescription"),
                      "tasks": tasks, "dialogue": dialogue(q, s.get("Dialogue"))})
    advice = []
    for key, required in (("VisualOnlyRequiredRequirements", True), ("VisualOnlyRecommendedRequirements", False)):
        node = raw.get(key)
        for text in (node.get("CustomConditions") or []) if isinstance(node, dict) else []:
            advice.append({"text": plain_text(text), "required": required and not node.get("IsRecommendedOnly")})
    rewards = raw.get("Rewards") if isinstance(raw.get("Rewards"), dict) else {}
    return {"steps": steps, "advice": advice, "completion_dialogue": dialogue(q, raw.get("CompletionDialogue")),
            "custom_rewards": rewards.get("CustomRewards") if isinstance(rewards.get("CustomRewards"), str) else None}
