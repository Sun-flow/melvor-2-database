"""Tables of a skill's own things: its prayers, its spells, ...

One definition per group, in TABLES. The skill page shows the table under "Skill unlocks", and
the group's list page (overviews.TYPE_LISTS) shows the same table, so each figure is worked out
in one place. The Quests system's table of quests (m2db/quests.py) is built here too, in the same
shape. item_boosts, at the end, gives each skill the table of items with a bonus to it. Every figure is read from the thing's own page data (server.api_object).

A group belongs to a skill when each of its things needs a level in that skill. The game's
data files a prayer under Combat; its Prayer level requirement is what ties it to Prayer.

A column is (key, heading, kind):
    level     the level it needs in the skill that owns the table
    needs     every other requirement, a line each
    cost      the currencies it uses up
    uses      the items it uses up
    fact:Key  one of the thing's facts, as the thing's own page words it
    stat:Name one of its combat stats, by the stat's name
    bonuses   the bonuses it gives, a line each
    effects   the effects it applies: the effect, its chance, its trigger and what it sets
"""
import json
import re

from . import boosts, overviews, quests

TABLES = [
    {"type": "Prayer", "owner": "MelvorBase:Prayer",
     "columns": [("level", "Level", "level"), ("needs", "Also needs", "needs"), ("cost", "Cost", "cost"),
                 ("when", "Used up on", "fact:ConsumesOn"), ("bonuses", "Bonuses", "bonuses")]},
    {"type": "MagicSpell", "owner": "MelvorBase:Magic",
     "columns": [("level", "Level", "level"), ("needs", "Also needs", "needs"), ("book", "Spellbook", "fact:Book"),
                 ("element", "Element", "fact:Element"), ("runes", "Runes", "uses"),
                 ("max_hit", "Max hit", "stat:Spell Max Hit"), ("attack", "Attack", "fact:AttackOverride")]},
    {"type": "Imbuement", "owner": "MelvorBase:Magic",
     "columns": [("level", "Level", "level"), ("needs", "Also needs", "needs"), ("element", "Element", "fact:Element"),
                 ("runes", "Runes", "uses"), ("effects", "Effect", "effects")]},
]
NUMBERS = ("level", "stat")


def number(v):
    return int(v) if float(v).is_integer() else v


def effect_line(e, summary):
    """Burn · 4% chance · On first hit · Stacks added 1"""
    notes = [("%g%% chance" % (e["chance"] * 100)) if e.get("chance") is not None else None, e.get("trigger")]
    notes += ["%s %g" % (s["label"], s["value"]) for s in e.get("settings") or []]
    thing = e.get("effect")
    head = {"t": thing["name"], "uid": thing["uid"]} if thing else {"t": "(not found in the game's data)"}
    return [head, {"t": "".join(" · " + n for n in notes if n)}]


def cell(kind, page, owner, summary):
    reqs = page.get("requirements") or []
    own = [r for r in reqs if r["type"] == "Level" and r["entity"] == owner]
    if kind == "level":
        return {"v": max(r["level"] for r in own)} if own else None
    if kind == "needs":
        rest = [r for r in reqs if r not in own]
        lines = [([{"t": "or "}] if i and r.get("is_or") else []) + (r.get("parts") or [{"t": r["text"]}])
                 for i, r in enumerate(rest)]
        return {"lines": lines} if lines else None
    if kind == "cost":
        amounts = [{"quantity": number(c["qty_min"]), "thing": summary(c["currency_uid"])}
                   for c in page.get("currencies") or [] if c["role"] == "consume"]
        return {"amounts": amounts} if amounts else None
    if kind == "bonuses":
        lines = [m.get("parts") or [{"t": m["text"]}] for m in page.get("modifiers") or []]
        return {"lines": lines} if lines else None
    if kind == "uses":
        amounts = [{"quantity": number(c["quantity"]), "thing": summary(c["uid"])}
                   for c in page.get("consumes") or [] if c["role"] == "consume"]
        return {"amounts": amounts} if amounts else None
    if kind == "effects":
        lines = [effect_line(e, summary) for e in (page.get("combat") or {}).get("effects") or []]
        return {"lines": lines} if lines else None
    if kind.startswith("stat:"):
        stats = [s for g in ((page.get("combat") or {}).get("stats") or {}).get("groups") or [] for s in g["stats"]]
        stat = next((s for s in stats if s["name"] == kind[5:] and s["listed"]), None)
        return {"v": stat["value"]} if stat else None
    if kind.startswith("fact:"):
        fact = next((f for f in page.get("facts") or [] if f["key"] == kind[5:]), None)
        if not fact:
            return None
        return {"text": fact["text"], "thing": fact["thing"]} if fact.get("thing") else {"text": fact["text"]}
    raise ValueError("unknown column kind: " + kind)


def build(q, api_object, summary, entity_name):
    """Every table, with its rows in level order, then the quest table. A column no row fills is left out."""
    out = []
    for t in TABLES:
        key, title, noun = overviews.TYPE_LISTS[t["type"]]
        rows = []
        for r in q("SELECT uid FROM objects WHERE type=? AND in_game=1", t["type"]):
            page = api_object(r["uid"])
            cells = {k: cell(kind, page, t["owner"], summary) for k, _, kind in t["columns"]}
            rows.append({"thing": summary(r["uid"]), "cells": {k: v for k, v in cells.items() if v}})
        rows.sort(key=lambda r: ((r["cells"].get("level") or {}).get("v", 0), r["thing"]["name"]))
        out.append({"key": key, "title": title, "noun": noun, "type": t["type"], "owner": t["owner"],
                    "owner_name": entity_name(t["owner"]), "count": len(rows),
                    "columns": [{"key": k, "label": label, "kind": kind.split(":")[0], "num": kind.split(":")[0] in NUMBERS}
                                for k, label, kind in t["columns"] if any(k in r["cells"] for r in rows)],
                    "rows": rows})
    out.append(quests.table())
    return out


def of_skill(tables, eid):
    return [t for t in tables if t["owner"] == eid]


def without_own(elsewhere, tables):
    """A skill's unlocks elsewhere, less the things its own tables already show."""
    types = {t["type"] for t in tables if t.get("basis") != "quests"}
    return [r for r in elsewhere if r["object"]["type"] not in types]


# --- Items that boost a skill ------------------------------------------------------------------
# An item's bonus names the skill or system it applies to (modifiers.target_entity), and sits
# under one of the item's capabilities: a toolbelt slot, an equipment slot, food, a trap...
# Which items those are is boosts.by_entity, shared with the Boosts categories and comparisons.
CAPABILITY = re.compile(r"Capabilities\['MelvorBase:(\w+)'\]")
SLOT_FIELD = {"Toolbelt": "FitsInSlot", "Equipment": "Type"}
CAPABILITY_WORDS = {"Food": "Food", "HuntingTrap": "Hunting trap", "Compost": "Compost", "FishingBait": "Fishing bait"}
SOURCE_LINES = 3


def used_as(q, summary, raw, capability):
    """The slot the item goes in, or, with no slot, the kind of use that carries the bonus."""
    field = SLOT_FIELD.get(capability)
    ref = ((raw.get("Capabilities") or {}).get("MelvorBase:" + capability) or {}).get(field) if field else None
    if isinstance(ref, str):
        slot = q("SELECT uid, name FROM objects WHERE ref=? ORDER BY in_game DESC LIMIT 1", ref)
        if slot:
            return {"text": slot[0]["name"], "thing": summary(slot[0]["uid"])}
    return {"text": CAPABILITY_WORDS.get(capability) or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", capability).capitalize()}


def source_lines(guide):
    """How the item is got, a line per way; "Unknown" when the game's data names no way."""
    if not guide or guide.get("unknown"):
        return [[{"t": "Unknown"}]]
    lines = [h.get("parts") or [{"t": h["text"]}] for h in guide["headline"]]
    more = len(lines) - SOURCE_LINES
    return lines[:SOURCE_LINES] + ([[{"t": "and %d more" % more}]] if more > 0 else [])


def slot_cell(q, summary, item):
    """The "Used as" cell of an item from boosts.by_entity: read from where its first bonus sits."""
    capability = CAPABILITY.search(item["rows"][0]["json_path"])
    return used_as(q, summary, json.loads(item["raw"]), capability.group(1) if capability else "")


def item_boosts(q, summary, entity_name, item_guide):
    """For each skill or system, the table of items with a bonus that applies to it."""
    out = {}
    for eid, items in boosts.by_entity(q).items():
        rows = []
        for uid, item in items.items():
            lines = [json.loads(m["description_parts"]) if m["description_parts"] else [{"t": m["description"]}]
                     for m in item["rows"]]
            cells = {"slot": slot_cell(q, summary, item),
                     "bonuses": {"lines": lines}, "sources": {"lines": source_lines(item_guide(uid))}}
            row = {"thing": summary(uid), "cells": cells}
            if eid == boosts.COMBAT:
                groups = boosts.groups_of(item)
                cells["skills"] = {"lines": [[{"t": entity_name(g), "entity": g}] if g else [{"t": boosts.GENERIC}]
                                             for g in groups]}
                row["kind"] = [group_key(g) for g in groups]
            rows.append(row)
        rows.sort(key=lambda r: (r["cells"]["slot"]["text"], r["thing"]["name"]))
        name = entity_name(eid)
        columns = [{"key": "slot", "label": "Used as", "kind": "fact", "num": False},
                   {"key": "bonuses", "label": "Bonuses to " + name, "kind": "bonuses", "num": False},
                   {"key": "sources", "label": "Sources", "kind": "sources", "num": False}]
        table = {"key": "items", "title": "Items that boost " + name, "noun": "Item", "type": "Item", "owner": eid,
                 "owner_name": name, "count": len(rows), "columns": columns, "rows": rows}
        if eid == boosts.COMBAT:
            # Which combat skill each item's bonuses name, or none: a column, and a "Show only" list.
            columns.insert(1, {"key": "skills", "label": "Boosts", "kind": "fact", "num": False})
            counts = {}
            for r in rows:
                for k in r["kind"]:
                    counts[k] = counts.get(k, 0) + 1
            table["pick"] = {"label": "Show only", "all": "Every item",
                             "options": [{"value": group_key(g), "label": entity_name(g) if g else boosts.GENERIC,
                                          "count": counts[group_key(g)]}
                                         for g in list(boosts.COMBAT_SKILLS) + [None] if counts.get(group_key(g))]}
        out[eid] = table
    return out


def group_key(skill):
    """The "Show only" value of a combat skill's group on Combat's table, or of the generic group."""
    return skill.split(":")[-1].lower() if skill else "generic"
