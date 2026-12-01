"""Facts about one thing that are simply fields of its own data: a recipe's XP and time, a
crop's regrowth, a quest's steps and dialogue.

Nothing here is computed. Each fact is one field of the thing, shown under a reader's
label; the labels are the explorer's wording. The functions take `q`, the database helper
from m2db.server.
"""
from __future__ import annotations

import re

from . import combat, labels

# Field of a thing's data -> (label, kind). Kinds: n = a number, ms = a time in
# milliseconds, pct = a chance from 0 to 1, yes = true or false, ref = names another thing.
# Order here is the order on the page.
FACTS = {
    "Category": ("Category", "ref"),
    "Subcategory": ("Subcategory", "ref"),
    "PotionGroup": ("Potion group", "ref"),
    "PotionClass": ("Potion class", "ref"),
    "Potency": ("Potency", "ref"),
    "Location": ("Location", "ref"),
    "Technique": ("Technique", "ref"),
    "TrapType": ("Trap type", "ref"),
    "Tool": ("Tool", "ref"),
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
    "Difficulty": ("Difficulty", "n"),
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
    p = v * 100
    return (f"{p:.2f}".rstrip("0").rstrip(".") if p < 10 else f"{p:.1f}".rstrip("0").rstrip(".")) + "%"


def facts(q, raw):
    """The plain fields of a thing as [{key, label, text, thing?}], in FACTS order."""
    if not isinstance(raw, dict):
        return []
    out = []
    for key, (label, kind) in FACTS.items():
        v = raw.get(key)
        if v is None or isinstance(v, (dict, list)):
            continue
        entry = {"key": key, "label": label}
        if isinstance(v, str):
            if kind != "ref" or ":" not in v:
                continue
            entry["thing"] = combat.named(q, v)
            entry["text"] = entry["thing"]["name"]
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


def quest_detail(q, raw):
    """A quest's steps, each with what to do, what to hand over and the dialogue."""
    if not isinstance(raw, dict):
        return None
    steps = []
    for i, s in enumerate(raw.get("Steps") or [], 1):
        tasks = []
        for t in s.get("TasksInOrder") or []:
            tasks.append({
                "goals": [goal_line(q, g) for g in t.get("Goals") or [] if isinstance(g, dict)],
                "conditions": [goal_line(q, g) for g in t.get("ConditionGoals") or [] if isinstance(g, dict)],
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
