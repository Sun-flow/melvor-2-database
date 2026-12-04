"""Tables of a skill's own things: its prayers, its spells, its Thieving distractions, ...

Each table is a definition in m2db/views.py (views.TABLES; the quest table is views.QUESTS):
which tags pick its rows, and which shared builders (views.BUILDERS) fill its columns. render()
draws one. The skill page shows the table under "Skill unlocks", and the group's list page
(overviews.TYPE_LISTS) shows the same table, so each figure is worked out in one place.
item_boosts, at the end, gives each skill the table of items with a bonus to it. Every figure of
a skill table is read from the thing's own page data (server.api_object), by cell() below.

A table's basis says how it is tied to its skill and what its first column is:
    level     each thing needs a level in the skill that owns the table (an unlocked_by.level
              tag on the owner). The game's data files a prayer under Combat; its Prayer level
              requirement is what ties it to Prayer. The table opens on that level, then every
              other requirement.
    criteria  the things are filed under the skill in the game's data (an owned_by tag), and the
              table opens on their unlock criteria, worded as on the skill's by-level table
              (server.unlock_criteria). With "owner": None the group spans several skills
              (toolbelt slots): each skill's page shows its own rows, and the list page all of
              them with a Skill column.

The builders a skill table's columns name, each a kind of cell() (the column's kind):
    level     the level it needs in the skill that owns the table
    needs     every other requirement, a line each
    criteria  its unlock criteria, a line each
    cost      the currencies it uses up
    uses      the items it uses up
    fact      one of the thing's facts (args: key), as the thing's own page words it
    stat      one of its combat stats (args: name), by the stat's name
    bonuses   the bonuses it gives, a line each
    effects   the effects it applies: the effect, its chance, its trigger and what it sets
    locations the Thieving locations that list it
    heists    the Thieving targets that list it as a heist bonus
    fits      how many items fit its slot type, linking to the slot type's list of them
    skill     the skill it is filed under (only in a table that spans several skills)
"""
import json
import re

from . import boosts, overviews, quests, reverse, views

# The skill tables are definitions (views.TABLES): rows from the tags, columns from shared builders.
TABLES = views.TABLES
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


def _srv():
    from . import server
    return server


def cell(kind, page, owner, summary):
    reqs = page.get("requirements") or []
    o = page["object"]
    if kind == "criteria":
        crit = _srv().unlock_criteria(o["uid"], owner or o["entity"])
        return {"lines": crit["lines"], "blocks": crit["blocks"]}
    if kind == "skill":
        return {"lines": [[{"t": o["entity_name"], "entity": o["entity"]}]]} if o["entity"] else None
    if kind == "locations":
        lines = [[_srv().part_obj(l)] for l in page.get("locations") or [] if l["type"] == "ThievingLocation"]
        return {"lines": lines} if lines else None
    if kind == "heists":
        lines = [[_srv().part_obj(t)] for t in _srv().q(f"""SELECT {_srv().SUMMARY} FROM edges e JOIN objects o ON o.uid=e.src_uid
                     WHERE e.dst_uid=? AND e.rel='HeistBonuses' AND o.type='ThievingRecipe' AND o.in_game=1
                     GROUP BY o.uid ORDER BY min(e.id)""", o["uid"])]
        return {"lines": lines} if lines else None
    if kind == "fits":
        slot_type = next((r for r in page.get("refs_out") or [] if r["rel"] == "FitsType"), None)
        items = next((l for l in reverse.contains(slot_type["uid"], "ToolbeltSlotType") if l["key"] == "items"), None) if slot_type else None
        if not items:
            return None
        return {"lines": [[{"t": f"{items['total']:,} item" + ("" if items["total"] == 1 else "s"),
                            "uid": slot_type["uid"], "hash": "contains-items"}]]}
    own = [r for r in reqs if r["type"] == "Level" and r["entity"] == owner]
    if kind == "level":
        if not own:
            return None
        # The figure, and the requirement it comes from (reqs.of), for a page that draws it.
        top = max(own, key=lambda r: r["level"])
        return {"v": top["level"], "req": top["req"]}
    if kind == "needs":
        rest = [r for r in reqs if r not in own]
        lines = [([{"t": "or "}] if i and r.get("is_or") else []) + (r.get("parts") or [{"t": r["text"]}])
                 for i, r in enumerate(rest)]
        # The same requirements as data (reqs.of), for a page that draws them its own way.
        return {"lines": lines, "reqs": [r["req"] for r in rest]} if lines else None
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
    """Every table, then the quest table, each drawn from its definition (views.TABLES,
    views.QUESTS)."""
    ctx = views.Context(q, summary=summary, entity_name=entity_name, api_object=api_object)
    return [render(ctx, d) for d in views.TABLES + [views.QUESTS]]


def sort_key(row, path, missing):
    """The value at a dotted path of a row ("cells.level.v"), or `missing` where there is none."""
    node = row
    for step in path.split("."):
        node = node.get(step) if isinstance(node, dict) else None
        if node is None:
            return missing
    return node


def render(ctx, d):
    """One table from its definition: a row per thing views.rows picks, in the order its tags
    give, then by the definition's sort; a cell per column from the column's builder. A column
    no row fills is left out."""
    key, title, noun = overviews.TYPE_LISTS[d["type"]]
    owner = d["owner"]
    rows = []
    for uid in views.rows(ctx.q, d):
        cells = {c["key"]: views.value(c, ctx, owner, uid, {}) for c in d["columns"]}
        row = {"thing": ctx.summary(uid)}
        if d.get("row_entity", True):
            row["entity"] = ctx.entity_of(uid)
        row["cells"] = {k: v for k, v in cells.items() if v}
        rows.append(row)
    if d.get("sort"):
        rows.sort(key=lambda r: tuple(sort_key(r, path, missing) for path, missing in d["sort"]))
    kind = lambda c: c.get("kind") or c["builder"]
    return dict({"key": key, "title": title, "noun": noun, "type": d["type"], "owner": owner,
                 "owner_name": ctx.entity_name(owner), "count": len(rows), "basis": d["basis"]},
                **d.get("table", {}),
                columns=[{"key": c["key"], "label": c["label"], "kind": kind(c), "num": kind(c) in NUMBERS}
                         for c in d["columns"] if any(c["key"] in r["cells"] for r in rows)],
                rows=rows)


def of_skill(tables, eid):
    """The tables a skill's page shows: those it owns, and its own rows of a table that spans
    several skills, without the Skill column."""
    out = []
    for t in tables:
        if t["owner"] == eid:
            out.append(t)
        elif t["owner"] is None:
            rows = [r for r in t["rows"] if r["entity"] == eid]
            if rows:
                columns = [c for c in t["columns"] if c["key"] != "skill" and any(c["key"] in r["cells"] for r in rows)]
                out.append(dict(t, owner=eid, owner_name=rows[0]["thing"]["entity_name"], count=len(rows),
                                columns=columns, rows=rows))
    return out


def without_own(elsewhere, tables):
    """A skill's unlocks elsewhere, less the things its own tables already show: every thing of
    a level table's type, and each row of a criteria table."""
    types = {t["type"] for t in tables if t.get("basis", "level") == "level"}
    uids = {r["thing"]["uid"] for t in tables if t.get("basis", "level") != "level" for r in t["rows"]}
    return [r for r in elsewhere if r["object"]["type"] not in types and r["object"]["uid"] not in uids]


# --- Items that boost a skill ------------------------------------------------------------------
# An item's bonus names the skill or system it applies to (modifiers.target_entity), and sits
# under one of the item's capabilities: a toolbelt slot, an equipment slot, food, a trap...
# Which items those are is the boosts tags (written by boosts.by_entity), read through
# views.BOOSTS, the definition shared with the Boosts categories and comparisons.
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


def source_lines(guide, limit=SOURCE_LINES):
    """How the item is got, a line per way; "Unknown" when the game's data names no way."""
    if not guide or guide.get("unknown"):
        return [[{"t": "Unknown"}]]
    lines = [h.get("parts") or [{"t": h["text"]}] for h in guide["headline"]]
    more = len(lines) - limit
    return lines[:limit] + ([[{"t": "and %d more" % more}]] if more > 0 else [])


def bonus_lines(item):
    """An item's bonus rows (from boosts.by_entity) as lines of sentence parts."""
    return [json.loads(m["description_parts"]) if m["description_parts"] else [{"t": m["description"]}]
            for m in item["rows"]]


def slot_cell(q, summary, item):
    """The "Used as" cell of an item from boosts.by_entity: read from where its first bonus sits."""
    capability = CAPABILITY.search(item["rows"][0]["json_path"])
    return used_as(q, summary, json.loads(item["raw"]), capability.group(1) if capability else "")


def item_boosts(q, summary, entity_name, item_guide):
    """For each skill or system, the table of items with a bonus that applies to it: the rows,
    columns, order and "Show only" list of views.BOOSTS, its members read from the tags."""
    d = views.BOOSTS
    ctx = views.Context(q, summary=summary, entity_name=entity_name, item_guide=item_guide)
    out = {}
    for eid, items in views.members(q, d).items():
        name = entity_name(eid)
        cols = views.columns_for(d["columns"], eid)
        rows = []
        for uid, item in items.items():
            cells = {c["key"]: boost_cell(c, views.value(c, ctx, eid, uid, item), entity_name) for c in cols}
            row = {"thing": summary(uid), "cells": cells}
            if d["pick"]["column"] in cells:
                row["kind"] = [group_key(g) for g in item["groups"]]
            rows.append(row)
        rows.sort(key=lambda r: tuple(r["cells"][k]["text"] if k != "name" else r["thing"]["name"] for k in d["sort"]))
        columns = [{"key": c["key"], "label": c["label"].format(name=name), "kind": c["kind"], "num": False} for c in cols]
        table = {"key": "items", "title": "Items that boost " + name, "noun": "Item", "type": "Item", "owner": eid,
                 "owner_name": name, "count": len(rows), "columns": columns, "rows": rows}
        pick = d["pick"]
        if any(c["key"] == pick["column"] for c in cols):
            # Which combat skill each item's bonuses name, or none: a column, and a "Show only" list.
            counts = {}
            for r in rows:
                for k in r["kind"]:
                    counts[k] = counts.get(k, 0) + 1
            table["pick"] = {"label": pick["label"], "all": pick["all"],
                             "options": [{"value": group_key(g), "label": entity_name(g) if g else boosts.GENERIC,
                                          "count": counts[group_key(g)]}
                                         for g in list(boosts.COMBAT_SKILLS) + [None] if counts.get(group_key(g))]}
        out[eid] = table
    return out


def boost_cell(column, value, entity_name):
    """A builder's value as the skill page's table cell."""
    if column["builder"] == "combat_groups":
        return {"lines": [[{"t": entity_name(g), "entity": g}] if g else [{"t": boosts.GENERIC}] for g in value]}
    if column["kind"] in ("bonuses", "sources"):
        return {"lines": value}
    return value


def group_key(skill):
    """The "Show only" value of a combat skill's group on Combat's table, or of the generic group."""
    return skill.split(":")[-1].lower() if skill else "generic"
