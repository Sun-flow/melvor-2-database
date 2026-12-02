"""Tables of a skill's own things: its prayers, its spells, ...

One definition per group, in TABLES. The skill page shows the table under "Skill unlocks", and
the group's list page (overviews.TYPE_LISTS) shows the same table, so each figure is worked out
in one place. Every figure is read from the thing's own page data (server.api_object).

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
from . import overviews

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
    """Every table, with its rows in level order. A column no row fills is left out."""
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
    return out


def of_skill(tables, eid):
    return [t for t in tables if t["owner"] == eid]


def without_own(elsewhere, tables):
    """A skill's unlocks elsewhere, less the things its own tables already show."""
    types = {t["type"] for t in tables}
    return [r for r in elsewhere if r["object"]["type"] not in types]
