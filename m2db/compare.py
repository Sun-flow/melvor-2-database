"""Comparison tables: one row per thing, one column per figure its data states.

A group is the equipment of one slot, the weapons of one weapon type, every monster, or every
food. Its columns are the combat stats (and the other figures) that at least one thing in the
group states. A cell holds the figure exactly as the thing's own stat block shows it; a stat
the thing does not state is left out of its row, never filled with 0. Derived ratings
(accuracy, max hit, chance to hit) are game code, not data, and are not here.

The items that boost one skill are a group too: their columns are the kinds of bonus they give
that skill, each figure as the item's bonus sentence writes it (boost_groups).

`build(q, item_tags)` takes the database helper from m2db.server and, optionally, the item
categories from categories.of_items (for the recipe-category pick list).
"""
from __future__ import annotations

import copy
import json
import re

from . import boosts, combat, labels, tables
from .categories import USES, kebab

# A group's columns shown before the reader picks others: those at least half its rows state,
# no more than DEFAULT_MOST, and no fewer than DEFAULT_FEWEST where the group has that many.
DEFAULT_MOST = 10
DEFAULT_FEWEST = 3
EQUIPMENT_FIELD = "['MelvorBase:Equipment'].Requirements"
NOTE = ("Every figure is the one in the game's data, as the thing's own stat block shows it. "
        "A blank cell is a stat the data does not state.")


def number_text(v):
    """A plain figure as the pages write one: 1,234 or 0.5."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return f"{v:,}" if isinstance(v, int) else str(round(v, 4))


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def slim(thing):
    """Only what a link needs: uid, name, type and whether it is in the game."""
    if not thing:
        return thing
    return {k: thing[k] for k in ("uid", "name", "type", "registered") if k in thing}


class Lookup:
    """Summaries of referenced things, read once each."""

    def __init__(self, q):
        self.q, self.seen = q, {}

    def __call__(self, ref, *types):
        key = (ref, types)
        if key not in self.seen:
            self.seen[key] = slim(combat.named(self.q, ref, *types))
        return self.seen[key]


def figure_columns(q, look):
    """Every combat stat and rating column, in the game's display order, keyed by column key.

    Returns (columns, groups): columns maps a key to its column; groups are the header groups.
    """
    columns, groups = {}, []
    for g in combat.combat_stat_layout(q):
        groups.append({"key": g["key"], "label": g["label"], "side": g["side"]})
        for st in g["stats"]:
            key = kebab(st["ref"].split(":")[-1])
            columns[key] = {"key": key, "kind": "stat", "ref": st["ref"], "label": st["name"], "short": st["short"],
                            "group": g["key"], "side": g["side"], "format": st["format"],
                            "thing": {"uid": st["uid"], "name": st["name"], "type": "CombatStat"}}
    return columns, groups


def rating_column(look, kind, damage_ref):
    """A Power or Protection Rating column for one damage type."""
    dt = look(damage_ref, "DamageType")
    label = "Power Ratings" if kind == "power" else "Protection Ratings"
    key = f"{kind}-{kebab(str(damage_ref).split(':')[-1])}"
    return {"key": key, "kind": "rating", "ref": damage_ref, "label": f"{label[:-1]}: {dt['name']}", "short": dt["name"],
            "group": kind, "side": "offence" if kind == "power" else "defence", "format": None, "thing": dt}, label


def stat_cells(node, stat_cols, look, add_rating):
    """{column key: cell} for a {Stats, PowerRatings, ProtectionRatings} node. Only stated figures."""
    cells = {}
    if not isinstance(node, dict):
        return cells
    by_ref = {c["ref"]: c for c in stat_cols.values()}
    for x in node.get("Stats") or []:
        col = by_ref.get(x.get("Stat")) if isinstance(x, dict) else None
        if col and is_number(x.get("Value")):
            cells[col["key"]] = {"v": x["Value"], "t": combat.stat_text(x["Value"], col["format"])}
    for kind, field in (("power", "PowerRatings"), ("protection", "ProtectionRatings")):
        for x in node.get(field) or []:
            if isinstance(x, dict) and is_number(x.get("Value")) and x.get("DamageType"):
                col = add_rating(kind, x["DamageType"])
                cells[col["key"]] = {"v": x["Value"], "t": number_text(x["Value"])}
    return cells


def things_cell(things):
    """A cell naming one or more things: sorted and filtered by their names."""
    things = [t for t in things if t]
    if not things:
        return None
    text = ", ".join(t["name"] for t in things)
    return {"v": text.lower(), "t": text, "things": things}


class Group:
    def __init__(self, key, family, family_label, label, description, basis, thing=None, category_key=None):
        # category_key: the item category (m2db.categories) that holds the same items, if one does.
        self.data = {"key": key, "path": "compare/" + key, "family": family, "family_label": family_label,
                     "label": label, "description": description, "basis": basis,
                     "thing": thing if thing and thing.get("uid") else None, "category_key": category_key}
        self.rows = []

    def finish(self, all_columns, header_groups, text_columns, defaults=None, picks=()):
        rows = sorted(self.rows, key=lambda r: (r["thing"]["name"].lower(), r["thing"]["uid"]))
        stated = {}
        for r in rows:
            for k in r["cells"]:
                stated[k] = stated.get(k, 0) + 1
        # A descriptive column with one value in every row says nothing to compare; it is left out.
        for col in text_columns:
            values = {r["cells"][col["key"]]["t"] for r in rows if col["key"] in r["cells"]}
            if stated.get(col["key"]) == len(rows) and len(values) == 1:
                stated.pop(col["key"])
                for r in rows:
                    r["cells"].pop(col["key"], None)
        order = list(all_columns) + [c["key"] for c in text_columns]
        lookup = dict(all_columns, **{c["key"]: c for c in text_columns})
        columns = [dict(lookup[k], count=stated[k]) for k in order if k in stated]
        if defaults is None:
            # Shown at first: the columns at least half the rows state, most often stated first.
            ranked = sorted(columns, key=lambda c: -c["count"])   # stable: ties keep display order
            common = [c for c in ranked if c["count"] * 2 >= len(rows)][:DEFAULT_MOST]
            chosen = {c["key"] for c in (common if len(common) >= DEFAULT_FEWEST else ranked[:DEFAULT_FEWEST])}
        else:
            chosen = {c["key"] for c in columns if defaults(c)}
        for c in columns:
            c["default"] = c["key"] in chosen
        used = {c["group"] for c in columns if c.get("group")}
        needs = {}
        for r in rows:
            for n in r.get("needs") or []:
                needs.setdefault(n["key"], {"key": n["key"], "entity": n["entity"], "name": n["name"]})
        pick_lists = []
        for key, label, none_label in picks:
            counts, labels = {}, {}
            for r in rows:
                values = r["picks"].get(key) or []
                for v in values or ["none"]:
                    counts[v] = counts.get(v, 0) + 1
                for v, text in zip(values, r.get("pick_labels", {}).get(key, [])):
                    labels[v] = text
            options = [{"value": v, "label": labels[v], "count": n} for v, n in sorted(counts.items(), key=lambda x: labels.get(x[0], "").lower()) if v != "none"]
            if "none" in counts and none_label:
                options.append({"value": "none", "label": none_label, "count": counts["none"]})
            if len(options) > 1:
                pick_lists.append({"key": key, "label": label, "options": options})
        for r in rows:
            r.pop("pick_labels", None)
            for key, _, none_label in picks:
                if not r["picks"].get(key) and none_label:
                    r["picks"][key] = ["none"]
        self.data.update(count=len(rows), columns=columns, picks=pick_lists,
                         needs=sorted(needs.values(), key=lambda n: n["name"]),
                         column_groups=[g for g in header_groups if g["key"] in used], rows=rows)
        return self.data


def level_needs(q):
    """{item uid: [skill levels it needs to be worn]}, from the Level requirements of its Equipment."""
    names = {r["id"]: r["name"] for r in q("SELECT id, name FROM entities")}
    out = {}
    for r in q("SELECT object_uid, entity, level, is_or FROM requirements WHERE type='Level' AND json_path LIKE ? ORDER BY id",
               f"%{EQUIPMENT_FIELD}%"):
        if r["entity"] is None or r["level"] is None:
            continue
        need = {"key": kebab(r["entity"].split(":")[-1]), "entity": r["entity"],
                "name": names.get(r["entity"]) or r["entity"].split(":")[-1], "level": r["level"], "or": bool(r["is_or"])}
        have = out.setdefault(r["object_uid"], [])
        if need not in have:
            have.append(need)
    return out


def equipment_groups(q, look, item_tags):
    stat_cols, header = figure_columns(q, look)
    extra_cols, extra_groups = {}, {}

    def add_rating(kind, ref):
        col, label = rating_column(look, kind, ref)
        extra_cols.setdefault(col["key"], col)
        extra_groups.setdefault(kind, {"key": kind, "label": label, "side": col["side"]})
        return col

    text_columns = [
        {"key": "weapon-type", "kind": "text", "label": "Weapon type", "short": "Weapon type", "group": None},
        {"key": "special-attack", "kind": "text", "label": "Special attack", "short": "Special attack", "group": None},
        {"key": "element", "kind": "text", "label": "Element", "short": "Element", "group": None},
        {"key": "uses-ammo", "kind": "text", "label": "Uses ammo", "short": "Uses ammo", "group": None},
        {"key": "ammo-type", "kind": "text", "label": "Ammo type", "short": "Ammo type", "group": None},
        {"key": "also-fills", "kind": "text", "label": "Also fills", "short": "Also fills", "group": None},
    ]
    needs_of = level_needs(q)
    slots, types = {}, {}
    weapon_all = None
    for it in q(f"SELECT {combat.SUMMARY}, o.ref, o.json FROM objects o WHERE o.type='Item'"):
        raw = json.loads(it.pop("json"))
        ref = it.pop("ref")
        caps = raw.get("Capabilities") if isinstance(raw.get("Capabilities"), dict) else {}
        eq, weapon = caps.get("MelvorBase:Equipment"), caps.get("MelvorBase:Weapon")
        if not isinstance(eq, dict) or not eq.get("Type"):
            continue
        cells = stat_cells(eq.get("Stats"), stat_cols, look, add_rating)
        attacks = things_cell([look(a.get("Attack"), "Attack") for a in eq.get("Attacks") or [] if isinstance(a, dict)])
        also = things_cell([look(x, "EquipmentSlot") for x in eq.get("OccupiesSlots") or []])
        ammo = things_cell([look(eq["AmmoType"], "AmmoType")]) if eq.get("AmmoType") else None
        element = uses = None
        if isinstance(weapon, dict):
            element = things_cell([look(x, "Element") for x in weapon.get("Elements") or []])
            uses = things_cell([look(weapon["RequiredAmmoType"], "AmmoType")]) if weapon.get("RequiredAmmoType") else None
        for key, cell in (("special-attack", attacks), ("also-fills", also), ("ammo-type", ammo), ("element", element), ("uses-ammo", uses)):
            if cell:
                cells[key] = cell
        tiers = [g for g in (item_tags or {}).get(it["uid"], []) if g["family"] == "tier"]
        needs = needs_of.get(it["uid"], [])
        wtype = look(weapon["Type"], "WeaponType") if isinstance(weapon, dict) and weapon.get("Type") else None
        if wtype:
            cells["weapon-type"] = things_cell([wtype])
        row = {"thing": slim(it), "needs": needs, "cells": cells,
               "picks": {"tier": [t["key"] for t in tiers], "needs": [n["key"] for n in needs],
                         "weapon-type": [kebab(wtype["name"])] if wtype else []},
               "pick_labels": {"tier": [t["label"] for t in tiers], "needs": [n["name"] for n in needs],
                               "weapon-type": [wtype["name"]] if wtype else []}}
        slot = look(eq["Type"], "EquipmentType")
        key = "slot-" + kebab(slot["name"])
        if key not in slots:
            slots[key] = Group(key, "slot", "Equipment by slot", slot["name"], f"Equipment worn in the {slot['name']} slot.",
                               "Capabilities.Equipment.Type names this slot", slot, category_key=key)
        slots[key].rows.append(copy.deepcopy(row))
        if wtype:
            key = "weapon-" + kebab(wtype["name"])
            if key not in types:
                types[key] = Group(key, "weapon", "Weapons by type", wtype["name"], f"Weapons of the {wtype['name']} type.",
                                   "Capabilities.Weapon.Type names this weapon type", wtype, category_key=key)
            types[key].rows.append(copy.deepcopy(row))
    columns = dict(stat_cols)
    columns.update(extra_cols)
    header += [extra_groups[k] for k in ("power", "protection") if k in extra_groups]
    picks = (("tier", "Recipe category", "None"), ("needs", "Needs a level in", "No level needed"))
    out = []
    for g in sorted(slots.values(), key=lambda g: g.data["label"].lower()):
        weapons = any(r["picks"]["weapon-type"] for r in g.rows)
        out.append(g.finish(columns, header, text_columns, picks=picks + ((("weapon-type", "Weapon type", None),) if weapons else ())))
    for g in sorted(types.values(), key=lambda g: g.data["label"].lower()):
        out.append(g.finish(columns, header, text_columns, picks=picks))
    for r in (r for g in out for r in g["rows"]):
        if not r["picks"]["weapon-type"]:
            del r["picks"]["weapon-type"]
    return out


def monster_group(q, look):
    stat_cols, header = figure_columns(q, look)
    extra_cols, extra_groups = {}, {}

    def add_rating(kind, ref):
        col, label = rating_column(look, kind, ref)
        extra_cols.setdefault(col["key"], col)
        extra_groups.setdefault(kind, {"key": kind, "label": label, "side": col["side"]})
        return col

    areas = {}
    for r in q(f"""SELECT DISTINCT e.dst_uid, {combat.SUMMARY}, json_extract(o.json, '$.Category') AS category
                   FROM edges e JOIN objects o ON o.uid = e.src_uid
                   WHERE (o.type='CombatArea' AND e.rel='Enemies') OR (o.type='Dungeon' AND e.rel='Enemy')
                   ORDER BY o.name"""):
        monster = r.pop("dst_uid")
        category = r.pop("category")
        areas.setdefault(monster, []).append((slim(r), look(category, "CombatAreaCategory") if category else None))
    level_cols, rows = {}, []
    g = Group("monsters", "monster", "Monsters", "Monsters", "Every monster in the game's data.",
              "the thing is a monster (Enemy)")
    for m in q(f"""SELECT {combat.SUMMARY}, o.json, mo.levels, mo.element FROM objects o
                   JOIN monsters mo ON mo.object_uid = o.uid"""):
        raw = json.loads(m.pop("json"))
        levels = json.loads(m.pop("levels") or "{}")
        element_ref = m.pop("element")
        cells = stat_cells(raw.get("Stats"), stat_cols, look, add_rating)
        for name, value in levels.items():
            if not is_number(value):
                continue
            key = "level-" + kebab(name)
            level_cols.setdefault(key, {"key": key, "kind": "level", "ref": name, "label": f"{name} level", "short": name,
                                        "group": "levels", "side": None, "format": None, "thing": None})
            cells[key] = {"v": value, "t": number_text(value)}
        where = areas.get(m["uid"], [])
        place = things_cell([a for a, _ in where])
        if place:
            cells["areas"] = place
        element = look(element_ref, "Element") if element_ref else None
        if element:
            cells["element"] = things_cell([element])
        cats = []
        for _, c in where:
            if c and c not in cats:
                cats.append(c)
        g.rows.append({"thing": slim(m), "needs": [], "cells": cells,
                       "picks": {"area-category": [kebab(c["name"]) for c in cats], "element": [kebab(element["name"])] if element else []},
                       "pick_labels": {"area-category": [c["name"] for c in cats], "element": [element["name"]] if element else []}})
    columns = {"areas": {"key": "areas", "kind": "text", "label": "Areas", "short": "Areas", "group": None}}
    columns.update(level_cols)
    columns.update(stat_cols)
    columns.update(extra_cols)
    header = [{"key": "levels", "label": "Levels", "side": None}] + header
    header += [extra_groups[k] for k in ("power", "protection") if k in extra_groups]
    text = [{"key": "element", "kind": "text", "label": "Element", "short": "Element", "group": None}]
    return g.finish(columns, header, text, defaults=lambda c: c["kind"] in ("level", "text"),
                    picks=(("area-category", "Area category", "In no area"), ("element", "Element", None)))


def food_group(q, look, item_tags):
    label, sentence, basis = USES["food"]
    g = Group("food", "food", "Food", label, sentence, basis, category_key="use-" + kebab(label))
    for it in q(f"SELECT {combat.SUMMARY}, o.json FROM objects o WHERE o.type='Item' AND o.json LIKE '%MelvorBase:Food%'"):
        raw = json.loads(it.pop("json"))
        food = (raw.get("Capabilities") or {}).get("MelvorBase:Food") if isinstance(raw.get("Capabilities"), dict) else None
        if not isinstance(food, dict):
            continue
        cells = {}
        if is_number(food.get("BaseHealing")):
            cells["heals"] = {"v": food["BaseHealing"], "t": number_text(food["BaseHealing"])}
        lines = [b["text"] for b in combat.bonus_lines(q, it["uid"], "MelvorBase:Food") if b["text"]]
        if lines:
            cells["bonus"] = {"v": " ".join(lines).lower(), "t": "; ".join(lines)}
        g.rows.append({"thing": slim(it), "needs": [], "cells": cells, "picks": {}})
    columns = {"heals": {"key": "heals", "kind": "number", "label": "Heals", "short": "Heals", "group": None, "format": None, "thing": None}}
    text = [{"key": "bonus", "kind": "text", "label": "Bonus", "short": "Bonus", "group": None}]
    return g.finish(columns, [], text, defaults=lambda c: True)


# --- Items by the skill they boost ------------------------------------------------------------
# The items of boosts.by_entity, the same as the skill page's "Items that boost" table. A column
# is one kind of bonus, named as the Bonuses pages name it. Where a skill's items give one kind
# of bonus under different conditions (Rock Break chance for Ore Vein, for Gem Vein, or with no
# condition), each condition is its own column under the kind's name, so no figure hides another.
BOOST_NOTE = ("Every figure is the one in the game's data, as the item's bonus sentence shows it. "
              "A blank cell is a bonus the item does not give.")
ANY = "Any"
VALUE_TOKEN = re.compile(r"[+-]?\d[\d,]*(?:\.\d+)?[%s]?")
CARRIER = re.compile(r"Capabilities\['[^']+'\]\.(\w+)")
PLACEHOLDER = "Placeholder:Placeholder"


def bonus_text(value, sentence):
    """The figure as the bonus sentence writes it ("+5%", "-0.1s", "+20"): the first number in
    the sentence that is the value, in percent, in seconds or as it is. None if there is none."""
    if value is None:
        return None
    for token in VALUE_TOKEN.findall(sentence or ""):
        shown = float(token.rstrip("%s").replace(",", ""))
        stated = value * 100 if token.endswith("%") else value / 1000 if token.endswith("s") else value
        if abs(shown - stated) <= 0.0051:
            return token
    return None


class ContextNames:
    """The words for a bonus's condition: the name its sentence gives the thing, else the thing's own name."""

    def __init__(self, q):
        self.q, self.refs = q, {}

    def ref_of(self, uid):
        if uid not in self.refs:
            row = self.q("SELECT ref FROM objects WHERE uid=?", uid)
            self.refs[uid] = row[0]["ref"] if row else None
        return self.refs[uid]

    def __call__(self, field, value, parts):
        if value == PLACEHOLDER:
            # The game fills it in from whatever holds the bonus; the bonus sentences say "its plot".
            return "its " + labels.split_words(field).lower()
        said = next((p["t"] for p in parts if p.get("uid") and self.ref_of(p["uid"]) == value), None)
        if said:
            return said
        thing = combat.named(self.q, value) if isinstance(value, str) else None
        return thing["name"] if thing else str(value)


def boost_groups(q):
    """One comparison per skill or system that items boost: a row per item, a column per kind of bonus."""
    stats = boosts.combat_stats(q)
    names = {r["id"]: r["name"] for r in q("SELECT id, name FROM entities")}
    words = ContextNames(q)
    summary = lambda uid: q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid=?", uid)[0]
    used_col = {"key": "used-as", "kind": "text", "label": "Used as", "short": "Used as", "group": None}
    out = []
    for eid, items in boosts.by_entity(q).items():
        name = names.get(eid) or eid.split(":")[-1]
        key = "boosts-" + kebab(name)
        g = Group(key, "boosts", "Boosts by skill", "Items that boost " + name,
                  f"Items with a bonus to {name}, one column per kind of bonus they give it.",
                  "the item has a bonus that names this skill or system", category_key=key)
        g.data.update(skill=eid, skill_name=name, note=BOOST_NOTE)
        # Each bonus row's column: its kind, its condition and the list it sits in.
        found = []   # (item uid, row, column id)
        kinds, carriers = {}, {}
        for uid, item in items.items():
            for m in item["rows"]:
                context = boosts.context_of(m)
                kind_key, label, stat_ref = boosts.kind(m["stat_name"], context, stats)
                parts = json.loads(m["description_parts"]) if m["description_parts"] else []
                condition = tuple((f, words(f, v, parts)) for f, v in sorted(context.items())
                                  if f != "Component" and not (f == "CombatStat" and v == stat_ref))
                carrier = CARRIER.search(m["json_path"] or "")
                carrier = carrier.group(1) if carrier else ""
                kinds.setdefault(kind_key, {"label": label, "rows": set(), "columns": {}})["rows"].add(uid)
                carriers.setdefault((kind_key, condition), set()).add(carrier)
                found.append((uid, m, (kind_key, condition, carrier)))
        # Name the columns. The list a bonus sits in (a trap's TrapBonuses or FailBonuses) is
        # named only where one kind and condition comes from more than one list.
        columns, header = {"used-as": used_col}, []
        col_of, taken = {}, set()
        for kind_key, k in sorted(kinds.items(), key=lambda x: (-len(x[1]["rows"]), x[1]["label"].lower())):
            ids = sorted({cid for _, _, cid in found if cid[0] == kind_key},
                         key=lambda c: (bool(c[1]), [n for _, n in c[1]], c[2] != "Bonuses", c[2]))
            grouped = len(ids) > 1
            group_key = "bonus-" + kebab(kind_key)
            if grouped:
                header.append({"key": group_key, "label": k["label"], "side": None, "bonus": kind_key})
            for cid in ids:
                qualifier = [n for _, n in cid[1]]
                if len(carriers[(cid[0], cid[1])]) > 1 and cid[2] != "Bonuses":
                    qualifier.append(labels.split_words(cid[2]).capitalize())
                short = ", ".join(qualifier) or ANY
                ckey = "-".join([group_key] + [kebab(f + "-" + n) for f, n in cid[1]]
                                + ([kebab(cid[2])] if len(carriers[(cid[0], cid[1])]) > 1 else []))
                while ckey in taken:
                    ckey += "-2"
                taken.add(ckey)
                col_of[cid] = ckey
                columns[ckey] = {"key": ckey, "kind": "bonus", "ref": kind_key,
                                 "label": k["label"] + (": " + short if grouped or qualifier else ""),
                                 "short": short if grouped else k["label"] + (": " + short if qualifier else ""),
                                 "group": group_key if grouped else None, "side": None, "format": None,
                                 "thing": None, "bonus": kind_key}
        rows = {}
        for uid, item in items.items():
            slot = tables.slot_cell(q, summary, item)
            thing = slim(slot.get("thing"))
            rows[uid] = {"thing": slim(summary(uid)), "needs": [],
                         "cells": {"used-as": things_cell([thing]) if thing else {"v": slot["text"].lower(), "t": slot["text"]}},
                         "picks": {"used-as": [kebab(slot["text"])]}, "pick_labels": {"used-as": [slot["text"]]}}
        for uid, m, cid in found:
            text = bonus_text(m["value"], m["description"])
            cell = {"v": m["value"], "t": text if text is not None else number_text(m["value"])}
            have = rows[uid]["cells"].get(col_of[cid])
            if have:   # the same bonus twice: the cell lists both, and sorts by the larger
                cell = {"v": max(have["v"], cell["v"]), "t": have["t"] + ", " + cell["t"]}
            rows[uid]["cells"][col_of[cid]] = cell
        g.rows = list(rows.values())
        out.append(g.finish(columns, header, [], picks=(("used-as", "Used as", None),)))
    return sorted(out, key=lambda g: g["skill_name"].lower())


FAMILIES = [
    ("slot", "Equipment by slot", "Every piece of equipment worn in one slot. The Weapon slot holds every weapon."),
    ("weapon", "Weapons by type", "The weapons of one weapon type."),
    ("monster", "Monsters", "Every monster, with its levels and stats."),
    ("food", "Food", "Every food, with what it heals."),
    ("boosts", "Boosts by skill", "The items with a bonus to one skill or system, one column per kind of bonus they give it."),
]


def build(q, item_tags=None):
    """{"families": [...], "groups": [...], "note": ...}. Each group: columns, pick lists and rows."""
    look = Lookup(q)
    groups = equipment_groups(q, look, item_tags) + [monster_group(q, look), food_group(q, look, item_tags)]
    groups += boost_groups(q)
    return {"families": [{"key": k, "label": label, "blurb": blurb} for k, label, blurb in FAMILIES],
            "groups": groups, "note": NOTE}
