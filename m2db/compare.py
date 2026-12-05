"""Comparison tables: one row per thing, one column per figure its data states.

A group is the equipment of one slot, the weapons of one weapon type, every monster, or every
food. Its columns are the combat stats (and the other figures) that at least one thing in the
group states. A cell holds the figure exactly as the thing's own stat block shows it; a stat
the thing does not state is left out of its row, never filled with 0. Derived ratings
(accuracy, max hit, chance to hit) are game code, not data, and are not here.

The items that boost one skill are a group too: their columns are the kinds of bonus they give
that skill, each figure as the item's bonus sentence writes it (boost_groups).

So are the items of one Found in or Used in category (relation_groups): what each sells for,
and the level, sources, uses and chances of the skill or system that gives it or uses it up,
read from the item's own page, with a line for each of those sources or uses (the first few,
then how many more). Their rows come in sections by kind of item (kind_sections), and a Found in
comparison can list the same rows by where they come from (by_source).

`build(q, item_tags)` takes the database helper from m2db.server and, optionally, the item
categories from categories.of_items (for the recipe-category pick list).
"""
from __future__ import annotations

import copy
import json
import re

from . import boosts, categories, combat, labels, tables, views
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


# The stat families' definitions: which tags pick each comparison's rows and its figures (m2db.views).
EQUIPMENT_BY_SLOT = views.COMPARE_SLOTS
WEAPONS_BY_TYPE = views.COMPARE_WEAPONS


class Figures:
    """Each thing's figure tags (m2db.figures: stat, power_rating, protection_rating, enemy_level,
    heals), read once through query.select, in the order they were written."""

    def __init__(self, q):
        from . import query
        self.by_uid = {}
        for r in query.select(q, rel=list(views.STAT_FIGURES), columns=("uid", "rel", "target_uid", "target_text", "value")):
            self.by_uid.setdefault(r["uid"], []).append(r)
        self.refs = {}

    def of(self, uid, *rels):
        return [r for r in self.by_uid.get(uid, []) if r["rel"] in rels]

    def ref(self, q, uid):
        if uid not in self.refs:
            self.refs[uid] = (q("SELECT ref FROM objects WHERE uid=?", uid) or [{"ref": None}])[0]["ref"]
        return self.refs[uid]


def summary(q, uid):
    """A thing's summary row (combat.SUMMARY), by uid."""
    r = q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid=?", uid)
    return r[0] if r else None


def _value(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def stat_cells(q, figures, uid, stat_cols, add_rating):
    """{column key: cell} from a thing's stat and rating tags. Only stated figures."""
    cells = {}
    by_uid = {c["thing"]["uid"]: c for c in stat_cols.values()}
    for r in figures.of(uid, "stat", "power_rating", "protection_rating"):
        v = _value(r["value"])
        if r["rel"] == "stat":
            col = by_uid.get(r["target_uid"])
            if col:
                cells[col["key"]] = {"v": v, "t": combat.stat_text(v, col["format"])}
        else:
            col = add_rating("power" if r["rel"] == "power_rating" else "protection", figures.ref(q, r["target_uid"]))
            cells[col["key"]] = {"v": v, "t": number_text(v)}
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
    from . import reqs
    for r in q("SELECT id, object_uid, entity, level, is_or FROM requirements WHERE type='Level' AND json_path LIKE ? ORDER BY id",
               f"%{EQUIPMENT_FIELD}%"):
        if r["entity"] is None or r["level"] is None:
            continue
        need = {"key": kebab(r["entity"].split(":")[-1]), "entity": r["entity"],
                "name": names.get(r["entity"]) or r["entity"].split(":")[-1], "level": r["level"], "or": bool(r["is_or"])}
        have = out.setdefault(r["object_uid"], [])
        if need not in [{k: v for k, v in h.items() if k != "req"} for h in have]:
            have.append(dict(need, req=reqs.brief(r["id"])))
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
    figures = Figures(q)
    # Rows: the items with an equipment_slot tag (one group per slot), and of those the ones with a
    # weapon_type tag (one group per weapon type), read through the definitions.
    slot_of = {uid: target for target, items in views.members(q, EQUIPMENT_BY_SLOT).items() for uid in items}
    type_of = {uid: target for target, items in views.members(q, WEAPONS_BY_TYPE).items() for uid in items}
    things = {r["uid"]: r for r in q(f"SELECT {combat.SUMMARY}, o.json FROM objects o WHERE o.type='Item' ORDER BY o.uid")}
    slots, types = {}, {}
    for uid in sorted(slot_of):
        it = dict(things[uid])
        raw = json.loads(it.pop("json"))
        caps = raw.get("Capabilities") if isinstance(raw.get("Capabilities"), dict) else {}
        eq, weapon = caps.get("MelvorBase:Equipment"), caps.get("MelvorBase:Weapon")
        cells = stat_cells(q, figures, uid, stat_cols, add_rating)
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
        wtype = slim(summary(q, type_of[uid])) if uid in type_of else None
        if wtype:
            cells["weapon-type"] = things_cell([wtype])
        row = {"thing": slim(it), "needs": needs, "cells": cells,
               "picks": {"tier": [t["key"] for t in tiers], "needs": [n["key"] for n in needs],
                         "weapon-type": [kebab(wtype["name"])] if wtype else []},
               "pick_labels": {"tier": [t["label"] for t in tiers], "needs": [n["name"] for n in needs],
                               "weapon-type": [wtype["name"]] if wtype else []}}
        slot = slim(summary(q, slot_of[uid]))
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
    figures = Figures(q)
    elements = {r["object_uid"]: r["element"] for r in q("SELECT object_uid, element FROM monsters")}
    for uid in views.rows(q, views.COMPARE_MONSTERS):
        m = q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid=?", uid)[0]
        element_ref = elements.get(uid)
        cells = stat_cells(q, figures, uid, stat_cols, add_rating)
        for lv in figures.of(uid, "enemy_level"):
            name, value = lv["target_text"], _value(lv["value"])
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
    figures = Figures(q)
    # The rows: the items views.COMPARE_FOOD's tags name (a Food capability), in tag order.
    uids = views.rows(q, views.COMPARE_FOOD)
    found = {r["uid"]: r for r in q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid IN ({','.join('?' * len(uids))})",
                                    *uids)} if uids else {}
    for it in (found[u] for u in uids):
        cells = {}
        for h in figures.of(it["uid"], "heals"):
            cells["heals"] = {"v": _value(h["value"]), "t": number_text(_value(h["value"]))}
        lines = [b["text"] for b in combat.bonus_lines(q, it["uid"], "MelvorBase:Food") if b["text"]]
        if lines:
            cells["bonus"] = {"v": " ".join(lines).lower(), "t": "; ".join(lines)}
        g.rows.append({"thing": slim(it), "needs": [], "cells": cells, "picks": {}})
    columns = {"heals": {"key": "heals", "kind": "number", "label": "Heals", "short": "Heals", "group": None, "format": None, "thing": None}}
    text = [{"key": "bonus", "kind": "text", "label": "Bonus", "short": "Bonus", "group": None}]
    return g.finish(columns, [], text, defaults=lambda c: True)


# --- Items by the skill they boost ------------------------------------------------------------
# The members of views.BOOSTS, the same as the skill page's "Items that boost" table. A column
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


def boost_columns(items, stats, words):
    """The bonus-kind columns of one skill's comparison (views.BOOSTS names this builder
    bonus_kinds): ({column key: column}, header groups, {column id: key}, [(uid, row, column id)]).
    A column is one kind of bonus under one condition, named from every row's bonuses at once."""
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
    columns, header = {}, []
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
    return columns, header, col_of, found


def boost_groups(q):
    """One comparison per skill or system that items boost: a row per item, a column per kind of
    bonus. The rows and columns are views.BOOSTS's (its "compare" columns), its members read from
    the boosts tags."""
    d = views.BOOSTS
    stats = boosts.combat_stats(q)
    names = {r["id"]: r["name"] for r in q("SELECT id, name FROM entities")}
    words = ContextNames(q)
    summary = lambda uid: q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid=?", uid)[0]
    ctx = views.Context(q, summary=summary)
    out = []
    for eid, items in views.members(q, d).items():
        name = names.get(eid) or eid.split(":")[-1]
        key = "boosts-" + kebab(name)
        g = Group(key, "boosts", "Boosts by skill", "Items that boost " + name,
                  f"Items with a bonus to {name}, one column per kind of bonus they give it.",
                  "the item has a bonus that names this skill or system", category_key=key)
        g.data.update(skill=eid, skill_name=name, note=BOOST_NOTE)
        cols = views.columns_for(d["compare"]["columns"], eid)
        columns, picks, rows = {}, [], {}
        for c in cols:
            if c["builder"] != "bonus_kinds":
                columns[c["key"]] = {"key": c["key"], "kind": "text", "label": c["label"], "short": c["label"], "group": None}
                picks.append((c["key"], c["label"], None))
        for uid, item in items.items():
            row = rows[uid] = {"thing": slim(summary(uid)), "needs": [], "cells": {}, "picks": {}, "pick_labels": {}}
            for c in cols:
                if c["builder"] == "used_as":
                    slot = views.value(c, ctx, eid, uid, item)
                    thing = slim(slot.get("thing"))
                    row["cells"][c["key"]] = things_cell([thing]) if thing else {"v": slot["text"].lower(), "t": slot["text"]}
                    row["picks"][c["key"]], row["pick_labels"][c["key"]] = [kebab(slot["text"])], [slot["text"]]
                elif c["builder"] == "combat_groups":
                    # Which combat skills the item's bonuses name, or none (as Combat's skill page shows it).
                    groups = views.value(c, ctx, eid, uid, item)
                    said = [names.get(s) or s if s else boosts.GENERIC for s in groups]
                    row["cells"][c["key"]] = {"v": ", ".join(said).lower(), "t": ", ".join(said)}
                    row["picks"][c["key"]] = [tables.group_key(s) for s in groups]
                    row["pick_labels"][c["key"]] = said
        bonus_cols, header, col_of, found = boost_columns(items, stats, words)
        columns.update(bonus_cols)
        for uid, m, cid in found:
            text = bonus_text(m["value"], m["description"])
            cell = {"v": m["value"], "t": text if text is not None else number_text(m["value"])}
            have = rows[uid]["cells"].get(col_of[cid])
            if have:   # the same bonus twice: the cell lists both, and sorts by the larger
                cell = {"v": max(have["v"], cell["v"]), "t": have["t"] + ", " + cell["t"]}
            rows[uid]["cells"][col_of[cid]] = cell
        g.rows = list(rows.values())
        out.append(g.finish(columns, header, [], picks=tuple(picks)))
    # A combat skill's comparison is a child of Combat's (boosts.parent_of), which holds all its rows.
    by_skill = {g["skill"]: g for g in out}
    for g in out:
        g["parent"], g["children"] = None, []
    for g in sorted(out, key=lambda g: boosts.child_rank(g["skill"])):
        parent = by_skill.get(boosts.parent_of(g["skill"]))
        if parent:
            g["parent"] = {"key": parent["key"], "path": parent["path"], "label": parent["label"],
                           "skill": parent["skill"], "skill_name": parent["skill_name"], "count": parent["count"]}
            parent["children"].append({"key": g["key"], "path": g["path"], "label": g["label"],
                                       "skill": g["skill"], "skill_name": g["skill_name"], "count": g["count"]})
    return sorted(out, key=lambda g: g["skill_name"].lower())


# --- Items by the skill or system they are found in or used in --------------------------------
# The items of one Found in or Used in category (the game's bank tags): the members of
# views.FOUND_IN or views.USED_IN, read from the found_in and used_in tags, as the category and
# the item pages read them. The figures come from the item's own page, through the definition's
# builders: its sources (server.api_item_guide) or what uses it (server.api_item_uses), keeping
# those that belong to the tag's skill or system (views.tag_sources, views.tag_uses). A source or use
# belongs to it when the thing's owner (its entity) is that skill or system. The Upgrade tag
# names no entity, and upgrades have no owner, so an upgrade belongs to it.
NO_OWNER = {"MelvorBase:Upgrade": "ItemUpgrade"}   # tag -> the type of thing that belongs to it
CHANCE_WAYS = {c["key"] for c in labels.CATEGORIES if any(col["key"] == "chance" for col in c["columns"])}


# Things that belong to a tag by their type, whoever owns them: a monster or a dungeon is fought in
# Combat, also where Slayer, Quests or the Shop lists it (the Glowing Eel, a Slayer monster).
BY_TYPE = {"MelvorBase:Combat": ("Enemy", "Dungeon")}


def belongs(tag, thing, owner):
    """Whether a source or use (its summary, and the entity that owns it) belongs to a bank tag."""
    if thing.get("type") in BY_TYPE.get(tag, ()):
        return True
    return owner == tag if tag not in NO_OWNER else thing["type"] == NO_OWNER[tag]


def chance_text(p):
    """A chance as the item page's Chance cell writes it: "Always", or a percent."""
    from .server import fmt_pct
    return "Always" if p >= 0.9995 else fmt_pct(p)


def slim_parts(parts):
    """Only what a line's link needs: its words, and the thing or skill it links to."""
    return [{k: p[k] for k in ("t", "uid", "entity") if p.get(k) is not None} for p in parts]


def source_lines(opts):
    """A line per source, worded as the item page's headline words a source
    (server.headline_parts), in the item page's order: by way, then listed first, best chance
    first, lowest level first. A source listed under more than one way is named once."""
    from .server import headline_parts
    seen, out = set(), []
    for grp, o in opts:
        if o["source"]["uid"] in seen:
            continue
        seen.add(o["source"]["uid"])
        out.append(slim_parts(headline_parts(grp["key"], o)))
    return out


def use_lines(rows, entity, own_level):
    """A line per thing that uses the item up, in the item page's order: "Runecrafting level 5:
    Air Rune", as a recipe's source line opens, or the thing alone where it needs no level."""
    from .server import part_ent
    seen, out = set(), []
    for _, r in rows:
        if r["uid"] in seen:
            continue
        seen.add(r["uid"])
        lv = own_level(r["uid"], entity)
        thing = {"t": r["name"], "uid": r["uid"]}
        out.append(slim_parts([part_ent(entity), {"t": f" level {lv}: "}, thing] if lv is not None else [thing]))
    return out


def lines_cell(lines, limit=tables.SOURCE_LINES):
    """A list cell: the first `limit` lines, how many more there are (linked to the item's page),
    every line's words for the filter, and the number of lines to sort by."""
    more = len(lines) - limit
    return {"v": len(lines), "t": "; ".join("".join(p["t"] for p in line) for line in lines),
            "lines": lines[:limit], **({"more": more} if more > 0 else {})}


def tail_parts(parts, uids):
    """What a source line says after the source (and the place it names): "8.1% per kill"."""
    at = max((i for i, p in enumerate(parts) if p.get("uid") in uids), default=-1)
    rest = [dict(p) for p in parts[at + 1:]]
    if rest and rest[0].get("uid") is None:
        rest[0]["t"] = rest[0]["t"].lstrip(", ")
    return [p for p in rest if p["t"]]


OTHER_KIND = views.FOUND_IN["sections"]["other"]["key"]
UNSOURCED = views.FOUND_IN["sections"]["unsourced"]["key"]


def kind_sections(rows, kinds, sections, name):
    """The sections of a Found in or Used in comparison, in page order: a section per family of
    kinds (the definition's sections.families, in the Item categories page's order) holding a
    group per kind of item (categories.main_kinds), then the items in none of them (sections.other),
    then the items tagged with no source (or use) there (sections.unsourced). Each row names its
    section, and its kind where it has one."""
    other, unsourced = sections["other"], sections["unsourced"]
    families, order = {}, {}
    for r in rows:
        if r["section"] in (other["key"], unsourced["key"]):
            continue
        k = kinds[r["thing"]["uid"]]
        fam = families.setdefault(k["family"], {"key": k["family"], "label": k["family_label"], "groups": {}})
        grp = fam["groups"].setdefault(k["key"], {"key": k["key"], "label": k["label"], "path": k["path"], "count": 0})
        grp["count"] += 1
        order[k["key"]] = k["order"]
        order[k["family"]] = min(order.get(k["family"], k["order"]), k["order"])
    out = []
    for fam in sorted(families.values(), key=lambda f: order[f["key"]]):
        fam["groups"] = sorted(fam["groups"].values(), key=lambda g: order[g["key"]])
        out.append(fam)
    out.append({"key": other["key"], "label": other["label"], "groups": []})
    out.append({"key": unsourced["key"], "groups": [], "short": unsourced["short"].format(name=name),
                "label": unsourced["label"].format(name=name)})
    for s in out:
        s["count"] = sum(1 for r in rows if r["section"] == s["key"])
        s.setdefault("short", s["label"])   # the section's name in the contents list
    return [s for s in out if s["count"]]


def by_source(pairs):
    """The same rows by where they come from: each source with the items it gives, under the
    places it is in (a combat area or dungeon) where the sources have places; a source with no
    place of its own (a dungeon's completion reward) is its own place. None where most sources
    give one item each, since that view would repeat the comparison.

    pairs: [(item summary, way key, option)], one per item and source.
    """
    from .server import headline_parts
    per_source = {}
    for item, way, o in pairs:
        per_source.setdefault(o["source"]["uid"], []).append((item, way, o))
    if not per_source or sum(1 for v in per_source.values() if len(v) > 1) * 2 < len(per_source):
        return None
    places = any(o["locations"] for _, _, o in pairs)
    place_of = {}   # place uid -> {thing, sources: {source uid: entry}}
    loose = {}      # where no source has a place: source uid -> entry

    def entry(o):
        return {"thing": slim(o["source"]), "level": o["level"], "rows": []}

    for uid, got in per_source.items():
        o = got[0][2]
        homes = [slim(l) for l in o["locations"]] if places else []
        if places and not homes:
            homes = [slim(o["source"])]   # a dungeon's own reward: the dungeon is the place, with its monsters
        for item, way, opt in got:
            parts = headline_parts(way, opt)
            tail = slim_parts(tail_parts(parts, {opt["source"]["uid"]} | {l["uid"] for l in opt["locations"]}))
            row = {"thing": slim(item), "parts": tail, "v": opt["chance_estimate"]}
            for home in homes or [None]:
                box = place_of.setdefault(home["uid"], {"thing": home, "sources": {}})["sources"] if home else loose
                box.setdefault(uid, entry(opt))["rows"].append(dict(row))
    by_name = lambda t: (t["name"].lower(), t["uid"])

    def finish(src):   # best chance first, as the item page orders sources
        src["rows"].sort(key=lambda r: (-(r["v"] or 0), r["thing"]["name"].lower()))
        return src

    sections = []
    for p in sorted(place_of.values(), key=lambda p: by_name(p["thing"])):
        own = p["thing"]["uid"]
        srcs = sorted(p["sources"].values(), key=lambda s: (s["thing"]["uid"] != own, by_name(s["thing"])))
        sections.append({"key": f"place-{own}", "thing": p["thing"], "sources": [finish(s) for s in srcs]})
    for s in sorted(loose.values(), key=lambda s: by_name(s["thing"])):
        sections.append({"key": f"source-{s['thing']['uid']}", "thing": s["thing"], "sources": [finish(s)]})
    return {"places": places, "sections": sections,
            "sources": len(per_source), "rows": sum(len(s["rows"]) for x in sections for s in x["sources"])}


def relation_groups(q, item_tags, guide, uses, kinds):
    """One comparison per Found in and per Used in category: a row per item in it, in sections
    by kind of item (kinds: categories.main_kinds). The rows are the members of views.FOUND_IN and
    views.USED_IN (the found_in and used_in tags), the same as the categories'; item_tags gives
    each category's key and label. The columns, the pick list and the sections are the
    definitions', each cell from the builder its column names.

    Returns (groups, unmatched): unmatched is {category key: [item names]} for the items the game
    tags with a skill or system that none of their sources (or uses) belongs to.
    """
    category_of = {(t["family"], t["thing_uid"]): t for tags in item_tags.values() for t in tags
                   if t["family"] in ("found", "used")}
    items = {r["uid"]: r for r in q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.type='Item'")}
    ctx = views.Context(q, item_guide=guide, item_uses=uses)
    out, unmatched = [], {}
    for d in (views.FOUND_IN, views.USED_IN):
        family, words = d["category"]["family"], d["compare"]
        groups = [(category_of[(family, target)], target, members) for target, members in views.members(q, d).items()
                  if (family, target) in category_of]
        for c, target, members in sorted(groups, key=lambda x: x[0]["label"].lower()):
            g, missing = relation_group(ctx, d, c, target, members, items, kinds)
            unmatched[c["key"]] = missing
            out.append(g)
    return out, unmatched


def relation_group(ctx, d, c, target, members, items, kinds):
    """One Found in or Used in comparison, laid out from its definition (views.FOUND_IN or USED_IN)."""
    key, name, words = c["key"], c["label"], d["compare"]
    sections, pick = d["sections"], d["pick"]
    has_rows = next(col["key"] for col in d["columns"] if col.get("has_rows"))
    g = Group(key, words["family"], words["family_label"], words["label"].format(name=name),
              words["description"].format(name=name), d["category"]["basis"],
              slim(ctx.q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid=?", target)[0]), category_key=key)
    missing, pairs = [], []
    for uid in sorted(members, key=lambda u: (items[u]["name"].lower(), u)):
        cells = {}
        for col in d["columns"]:
            cell = views.value(col, ctx, target, uid, members[uid])
            if cell:
                cells[col["key"]] = cell
        ways = views.value({"builder": pick["builder"]}, ctx, target, uid, members[uid])
        if d.get("by_source"):
            pairs += [(items[uid], way, o) for way, o in views.source_pairs(ctx, target, uid)]
        if has_rows in cells:
            section, kind = (kinds[uid]["family"], kinds[uid]["key"]) if uid in kinds else (sections["other"]["key"], None)
        else:
            missing.append(items[uid]["name"])
            section, kind = sections["unsourced"]["key"], None
        g.rows.append({"thing": slim(items[uid]), "needs": [], "cells": cells, "section": section, "kind": kind,
                       "picks": {pick["key"]: [kebab(w) for w in ways]}, "pick_labels": {pick["key"]: ways}})
    # A figure's column, and what it sells for: in the label where every item sells for one currency.
    currencies = {r["cells"][col["key"]]["cur"] for col in d["columns"] if col.get("currency_in_label")
                  for r in g.rows if col["key"] in r["cells"]}
    one_currency = next(iter(currencies)) if len(currencies) == 1 else None
    columns = {}
    for col in d["columns"]:
        label = col["label"].format(name=name)
        if col.get("currency_in_label"):
            label += f" ({one_currency})" if one_currency else ""
            for r in g.rows:
                cell = r["cells"].get(col["key"])
                if cell:
                    cur = cell.pop("cur")
                    cell["t"] += "" if one_currency else f" {cur or ''}".rstrip()
        short = "Sells for" if col.get("currency_in_label") else label
        columns[col["key"]] = {"key": col["key"], "kind": col["kind"], "label": label, "short": short,
                               "group": None, "format": None, "thing": None}
    # The note names the figures this comparison has and where they are read from.
    figures = [columns[col["key"]]["label"] for col in d["columns"] if not col.get("currency_in_label")
               and any(col["key"] in r["cells"] for r in g.rows)]         or [columns[next(col["key"] for col in d["columns"] if col["kind"] == "lines")]["label"]]
    many = len(figures) > 1
    note = (f"Every figure is the one in the game's data. Sells for is the item's sale value. "
            f"{words_list(figures)} {'are' if many else 'is'} read from {words['read_from'].format(name=name)}, "
            "as the item's own page lists them. A blank cell is a figure the data does not state.")
    kind_note = ("Each item is listed once, under its kind: the first of its item categories in the order of the "
                 f"Item categories page, from {words_list(categories.FAMILY_LABEL[f] for f in sections['families'])}. "
                 "A subgroup counts as its parent. Other items are in none of these.")
    if len(missing) == len(g.rows):   # nothing there gives (or uses) any of them: no figures, no kinds
        g.data["description"] = words["plain_description"].format(name=name)
        note = kind_note = None
    g.data.update(note=note, kind_note=kind_note, unmatched=len(missing), tag_name=name,
                  sections=kind_sections(g.rows, kinds, sections, name))
    if d.get("by_source"):
        g.data["by_source"] = by_source(pairs)
    none_label = pick["none"].format(name=name)
    defaults = {col["key"] for col in d["columns"] if col.get("default", True)}
    return g.finish(columns, [], [], defaults=lambda col: col["key"] in defaults,
                    picks=((pick["key"], pick["label"], none_label),)), missing


def words_list(words):
    """["Level", "Sources", "Best chance"] -> "Level, Sources and Best chance"."""
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


FAMILIES = [
    ("slot", "Equipment by slot", "Every piece of equipment worn in one slot. The Weapon slot holds every weapon."),
    ("weapon", "Weapons by type", "The weapons of one weapon type."),
    ("monster", "Monsters", "Every monster, with its levels and stats."),
    ("food", "Food", "Every food, with what it heals."),
    ("found", "Found in by skill", "The items the game tags as found in one skill or system, with how it gives them and what they sell for."),
    ("used", "Used in by skill", "The items the game tags as used in one skill or system, with how it uses them up and what they sell for."),
    ("boosts", "Boosts by skill", "The items with a bonus to one skill or system, one column per kind of bonus they give it."),
]


def build(q, item_tags=None, guide=None, uses=None, kinds=None):
    """{"families": [...], "groups": [...], "note": ...}. Each group: columns, pick lists and rows.

    guide and uses are server.api_item_guide and server.api_item_uses (the item page's sources
    and uses), and kinds is categories.main_kinds, for the Found in and Used in comparisons;
    they need item_tags too.
    """
    look = Lookup(q)
    groups = equipment_groups(q, look, item_tags) + [monster_group(q, look), food_group(q, look, item_tags)]
    if item_tags is not None:
        if guide is None or uses is None:
            from . import server
            guide, uses = guide or server.api_item_guide, uses or server.api_item_uses
        if kinds is None:
            raise ValueError("the Found in and Used in comparisons need kinds (categories.main_kinds)")
        groups += relation_groups(q, item_tags, guide, uses, kinds)[0]
    groups += boost_groups(q)
    return {"families": [{"key": k, "label": label, "blurb": blurb} for k, label, blurb in FAMILIES],
            "groups": groups, "note": NOTE}
