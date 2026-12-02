"""Local read-only web server for the Melvor Idle 2 Explorer.

Usage:  python -m m2db.server [--db data/melvor2.db] [--port 8765]
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sqlite3
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from . import labels
from . import boosts
from . import combat
from . import details
from . import categories
from . import areas
from . import reverse
from . import shop
from . import guild
from . import skilling
from . import derived
from . import overviews

WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
# `registered` in API summaries means "in the game": named by a list, or referred to by
# something that is. `registered_directly` is the raw EntityConfig membership flag.
SUMMARY = ("o.uid, o.type, o.id, o.name, o.entity, o.in_game AS registered, "
           "o.registered AS registered_directly, "
           "(SELECT en.name FROM entities en WHERE en.id=o.entity) AS entity_name")
_local = threading.local()
combat.SUMMARY = SUMMARY
DB_PATH = None


def db():
    if not hasattr(_local, "db"):
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        _local.db = con
    return _local.db


def q(sql, *args):
    return [dict(r) for r in db().execute(sql, args).fetchall()]


def q1(sql, *args):
    r = db().execute(sql, args).fetchone()
    return dict(r) if r else None


def summary(uid):
    if uid is None:
        return None
    return q1(f"SELECT {SUMMARY} FROM objects o WHERE o.uid=?", uid)


def entity_name(eid):
    if not eid:
        return None
    r = q1("SELECT name FROM entities WHERE id=?", eid)
    return r["name"] if r else eid.split(":")[-1]


# Requirement lines. Keyed by the requirement's Statistic, a Statistic suffix, or its Type.
# {target} is the object the row names, {entity} its skill or system, {n} "N times" or "once",
# {count} "N tasks", {level} the level; any other {Name} is that field of the row's data.
# A phrase is used only when every placeholder in it can be filled.
STATISTIC_PHRASES = {
    "CombatEnemyKilled": "Kill {target} {n}",
    "CombatDungeonCompleted": "Complete {target} {n}",
    "AgilityCourseCompleted": "Complete {target} {n}",
    "SlayerMasterTasksCompleted": "Complete {count} for {target}",
    "EnemyTasksCompleted": "Complete {count} of {target}",
    "AstrologyTimesEventObserved": "Observe {target} {n}",
    "FarmingRecipeHarvested": "Harvest {target} {n}",
    "HuntingAnimalSpeciesTrapped": "Trap the species {target} {n}",
    "BankItemFound": "Find {target} {n}",
}
STATISTIC_SUFFIX_PHRASES = {
    "ItemGained": "Gain {target} {n}",
    "ItemSpent": "Spend {target} {n}",
}
TYPE_PHRASES = {
    "QuestComplete": "Complete the quest {target}",
    "QuestStepActive": "Active quest step: {target}",
    "QuestTaskGoalActive": "Active quest goal: {target}",
    "ShopPurchase": "Buy {target} in the shop",
    "MasteryGuildRank": "Reach the {entity} Mastery Guild rank {target}",
    "AstrologyMajorNodeUnlocked": "Unlock the Astrology node {target}",
    "ToolbeltItemEquipped": "Have {target} in the {entity} toolbelt",
    "EquipmentItemEquipped": "Have {target} equipped",
    "AgilityTechniqueLevel": "{target} technique level {level}",
    "AgilityNumTechniquesLevel": "{NumTechniques} techniques at level {level}",
    "HuntingAnimalSpecies": "Trap the species {target}",
    "CharacterUsingStance": "Use the stance {target}",
    "CharacterUsingCombatStyle": "Use the combat style {target}",
    "ActionIsActive": "{entity} action active",
    "FightingSlayerTask": "On a Slayer task",
}


def times(v):
    if v is None:
        return ""
    n = int(v) if float(v).is_integer() else v
    return "once" if n == 1 else f"{n:,} times" if isinstance(n, int) else f"{n} times"


def part_obj(o):
    """A sentence part that links to an object page."""
    return {"t": o["name"], "uid": o["uid"], "type": o["type"], "id": o["id"]}


def part_ent(eid):
    """A sentence part that links to a skill/entity page (plain text if it is not an entity)."""
    known = q1("SELECT name FROM entities WHERE id=?", eid) if eid else None
    if known:
        return {"t": known["name"], "entity": eid}
    return {"t": (eid or "").split(":")[-1]}


def parts_text(parts):
    return "".join(p["t"] for p in parts)


def tidy(parts):
    """Drop empty parts and merge neighbouring plain text."""
    out = []
    for part in parts:
        if not part or not part.get("t"):
            continue
        if len(part) == 1 and out and len(out[-1]) == 1:
            out[-1] = {"t": out[-1]["t"] + part["t"]}
        else:
            out.append(part)
    return out


def split_id(ref):
    """'MelvorBase:IridanMajor2' -> 'Iridan Major 2': a readable form of an id that names no known object."""
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z])", " ", ref.split(":")[-1])


def req_parts(r):
    """A plain line, as linkable parts, built only from the requirement row's own fields."""
    tgt = summary(r["target_uid"])
    ent = r["entity"]
    if r["type"] == "Level" and ent:
        return tidy([part_ent(ent), {"t": f" level {r['level']}"}])
    data = json.loads(r["data"]) if isinstance(r["data"], str) else (r["data"] or {})
    stat = (data.get("Statistic") or "").split(":")[-1]
    value = r["value"]
    # the object the row names: a link when it is known, else its id made readable
    if tgt:
        target = part_obj(tgt)
    else:
        raw = next((v for k, v in data.items() if isinstance(v, str) and k not in ("Statistic",)
                    and re.match(r"^MelvorBase:\w+$", v)), None)
        target = {"t": split_id(raw)} if raw else None

    def fill(name):
        if name == "target":
            return target
        if name == "entity":
            return part_ent(ent) if ent else None
        if name == "n":
            return {"t": times(value)} if value is not None else None
        if name == "count":
            if value is None:
                return None
            return {"t": f"{int(value):,} task" + ("" if value == 1 else "s")}
        if name == "level":
            return {"t": str(r["level"])} if r["level"] is not None else None
        v = data.get(name)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return {"t": f"{int(v):,}" if float(v).is_integer() else f"{v:g}"}
        return None

    candidates = [STATISTIC_PHRASES.get(stat)]
    candidates += [p for suffix, p in STATISTIC_SUFFIX_PHRASES.items() if stat.endswith(suffix)]
    candidates.append(TYPE_PHRASES.get(r["type"]))
    for tpl in candidates:
        if not tpl:
            continue
        parts, ok = [], True
        for chunk in re.split(r"(\{\w+\})", tpl):
            if chunk.startswith("{"):
                got = fill(chunk[1:-1])
                if got is None:
                    ok = False
                    break
                parts.append(got)
            else:
                parts.append({"t": chunk})
        if not ok:
            continue
        if r["type"] == "ShopPurchase" and value and value > 1:
            parts.append({"t": f" {times(value)}"})
        return tidy(parts)
    # No phrase for this kind of requirement: its own name in words, then what it names.
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stat or r["type"]).lower().capitalize()
    parts = [{"t": words + (": " if (target or ent) else "")}]
    if target:
        parts.append(target)
    elif ent:
        parts.append(part_ent(ent))
    if r["level"] is not None:
        parts.append({"t": f" level {r['level']}"})
    if value is not None and value != 1:
        parts.append({"t": f" × {int(value):,}" if float(value).is_integer() else f" × {value}"})
    return tidy(parts)


def req_text(r):
    return parts_text(req_parts(r))


def requirements_for(uid, fields=None):
    rows = q("SELECT * FROM requirements WHERE object_uid=? ORDER BY id", uid)
    out = []
    for r in rows:
        if fields and r["field"] not in fields:
            continue
        r["parts"] = req_parts(r)
        r["text"] = parts_text(r["parts"])
        r["group"] = labels.requirement_group(r["type"])
        r["target"] = summary(r["target_uid"])
        r["entity_name"] = entity_name(r["entity"])
        r["data"] = json.loads(r["data"])
        out.append(r)
    return out


GATING_FIELDS = {"Requirements", "UnlockRequirements", "AccessRequirements"}


def source_rows(item_uid):
    return q("""SELECT s.*, t.roll_chance, t.roll_chance_field, t.kind AS table_kind, t.label AS table_label
                FROM item_sources s LEFT JOIN drop_tables t ON t.id=s.drop_table_id
                WHERE s.item_uid=? ORDER BY s.method, s.id""", item_uid)


# Where a thing is found: (type of the place, field of the place that lists the thing). Other
# edges from a place name its requirements, rewards, costs or effects, not what is found there.
# A Slayer master's Areas are where it assigns tasks, not where the area is; the area's page
# lists its masters separately (m2db.areas).
LOCATION_RELATIONS = (("CombatArea", "Enemies"), ("Dungeon", "Enemy"),
                      ("ThievingLocation", "AvailableDistractions"), ("AgilityCourse", "Paths"))


def locations_for(uid):
    """Places that list this thing as found there: a monster's combat areas and dungeons,
    a distraction's thieving locations, a path's agility courses."""
    match = " OR ".join("(o.type=? AND e.rel=?)" for _ in LOCATION_RELATIONS)
    return q(f"""SELECT DISTINCT {SUMMARY}, e.rel FROM edges e JOIN objects o ON o.uid=e.src_uid
                 WHERE e.dst_uid=? AND ({match}) ORDER BY o.type, o.name""",
             uid, *[x for pair in LOCATION_RELATIONS for x in pair])


def item_tree(item_uid, depth, path=(), max_sources=8):
    node = {"item": summary(item_uid)}
    rows = source_rows(item_uid)
    node["source_count"] = len(rows)
    node["unknown"] = len(rows) == 0
    if item_uid in path:
        node["cycle"] = True
        return node
    if depth <= 0:
        node["truncated"] = len(rows) > 0
        return node
    node["sources"] = []
    limit = max_sources if path else 500
    for s in rows[:limit]:
        src = summary(s["source_uid"])
        s["source"] = src
        s["source_entity_name"] = entity_name(src["entity"]) if src else None
        s["requirements"] = [{"text": r["text"], "parts": r["parts"], "field": r["field"], "is_or": r["is_or"]}
                             for r in requirements_for(s["source_uid"], GATING_FIELDS)]
        s["locations"] = locations_for(s["source_uid"]) if src and src["type"] == "Enemy" else []
        inputs = q("""SELECT item_uid, quantity, detail, json_path FROM item_uses
                      WHERE object_uid=? AND role='consume' ORDER BY id""", s["source_uid"])
        s["inputs"] = [{"quantity": i["quantity"], "detail": i["detail"], "json_path": i["json_path"],
                        "node": item_tree(i["item_uid"], depth - 1, path + (item_uid,), max_sources)}
                       for i in inputs]
        s["currencies"] = q("""SELECT o.name AS currency, c.currency_uid, c.qty_min, c.qty_max, c.role, c.detail, c.json_path
                               FROM currency_amounts c JOIN objects o ON o.uid=c.currency_uid
                               WHERE c.object_uid=? AND c.role='consume'""", s["source_uid"])
        node["sources"].append(s)
    if len(rows) > limit:
        node["more_sources"] = len(rows) - limit
    return node


def api_meta(_):
    return {
        "meta": {r["key"]: r["value"] for r in q("SELECT * FROM meta")},
        "source_files": q("SELECT * FROM source_files"),
        "types": q("SELECT type, count(*) AS n FROM objects GROUP BY type ORDER BY n DESC"),
        "tables": {t: q1(f"SELECT count(*) AS n FROM {t}")["n"] for t in
                   ("objects", "items", "monsters", "recipes", "shop_purchases", "drop_tables",
                    "item_sources", "item_uses", "requirements", "modifiers", "edges", "skill_links",
                    "unresolved_refs")},
    }


def fts_query(text):
    toks = re.findall(r"[\w']+", text)
    return " ".join(f'"{t}"*' for t in toks)


def api_search(p):
    text = p.get("q", "").strip()
    limit = min(int(p.get("limit", 60)), 300)
    typ = p.get("type")
    if not text:
        return {"results": []}
    fq = fts_query(text)
    if not fq:
        return {"results": []}
    sql = f"""SELECT {SUMMARY}, o.description, o.name_is_id FROM objects_fts f JOIN objects o ON o.uid=f.rowid
              WHERE objects_fts MATCH ? {{t}} ORDER BY
              (lower(o.name)=lower(?)) DESC, (o.type='Item') DESC, (o.type='Enemy') DESC,
              o.name_is_id, bm25(objects_fts, 10, 5, 1, 1) LIMIT ?"""
    if typ:
        rows = q(sql.format(t="AND o.type=?"), fq, typ, text, limit)
    else:
        rows = q(sql.format(t=""), fq, text, limit)
    return {"results": rows}


def api_list(p):
    where, args = [], []
    for col in ("type", "entity"):
        if p.get(col):
            where.append(f"o.{col}=?")
            args.append(p[col])
    if p.get("q"):
        where.append("o.name LIKE ?")
        args.append(f"%{p['q']}%")
    w = ("WHERE " + " AND ".join(where)) if where else ""
    total = q1(f"SELECT count(*) AS n FROM objects o {w}", *args)["n"]
    limit = min(int(p.get("limit", 100)), 1000)
    rows = q(f"SELECT {SUMMARY} FROM objects o {w} ORDER BY o.type, o.name LIMIT ? OFFSET ?",
             *args, limit, int(p.get("offset", 0)))
    return {"total": total, "rows": rows}


# Fields every thing of its type states, where 0 is the absence of the thing: a fact card saying
# "Darkness: 0" says nothing. Every CombatArea and Dungeon in the data states Darkness.
ZERO_IS_NONE = {"Darkness"}


def is_placeholder(text):
    """True when a description is only the game's "Coming Soon" placeholder, with nothing else."""
    if not text:
        return False
    stated, soon, placeholder = guild.text_lines(text)
    return placeholder and not stated and not soon


def exact_seconds(ms):
    """A timed reward's limit in seconds to the hundredth, as the course page shows it (m2db.skilling)."""
    if not isinstance(ms, (int, float)) or ms <= 0:
        return None
    return f"{ms / 1000:,.2f}".rstrip("0").rstrip(".") + " s"


def cost_groups(consumes, currencies):
    """A thing's costs grouped by the field they come from: its own cost first, without a label,
    then each other kind under its plain name (labels.COST_GROUPS), in the order the data gives them.
    Only rows the loader classed as used up ("consume") are costs."""
    groups = {}
    rows = [("currency", c) for c in currencies if c["role"] == "consume"]
    rows += [("item", u) for u in consumes if u["role"] == "consume"]
    for kind, r in rows:
        field = labels.cost_field(r["detail"])
        label = labels.cost_group(r["detail"])
        g = groups.setdefault(label, {"label": label, "fields": [], "currencies": [], "items": []})
        if field not in g["fields"]:
            g["fields"].append(field)
        g["currencies" if kind == "currency" else "items"].append(r)
    return sorted(groups.values(), key=lambda g: g["label"] is not None)


def api_object(uid):
    o = q1("SELECT * FROM objects WHERE uid=?", uid)
    if not o:
        return None
    o["json"] = json.loads(o["json"])
    o["registered_directly"] = o["registered"]
    o["registered"] = o["in_game"]
    o["entity_name"] = entity_name(o["entity"])
    o["about_entity_name"] = entity_name(o["about_entity"])
    o["description_placeholder"] = is_placeholder(o["description"])
    out = {"object": o, "source_file": q1("SELECT * FROM source_files WHERE id=?", o["source_file_id"])}
    out["facts"] = [f for f in details.facts(q, o["json"], o["type"])
                    if not (f["key"] in ZERO_IS_NONE and o["json"].get(f["key"]) == 0)]
    out["derived"] = derived.detail(q, o)
    if o["type"] == "Quest":
        out["quest"] = details.quest_detail(q, o["json"])
    if o["type"] == "Item":
        out["combat"] = combat.item_combat(q, q1, o)
    elif o["type"] == "Enemy":
        out["combat"] = combat.monster_combat(q, q1, o)
    out["combat"] = combat.more_combat(q, q1, o, out.get("combat"))
    out["memberships"] = q("SELECT entity, list_key, priority, json_path FROM entity_members WHERE object_uid=?", uid)
    out["requirements"] = requirements_for(uid)
    out["other_requirements"] = details.other_requirements(out["requirements"])
    if o["type"] in areas.TYPES:
        out["area"] = areas.detail(q, o, out["requirements"])
    if o["type"] in skilling.TYPES:
        out["skilling"] = skilling.detail(q, o)
    out["modifiers"] = q("SELECT * FROM modifiers WHERE object_uid=? ORDER BY id LIMIT 400", uid)
    for m in out["modifiers"]:
        m["text"] = m["description"]
        m["parts"] = json.loads(m["description_parts"]) if m["description_parts"] else None
        known = q1("SELECT name FROM entities WHERE id=?", m["target_entity"]) if m["target_entity"] else None
        m["target_entity_name"] = known["name"] if known else None
        m["target_entity_known"] = bool(known)
    out["produces"] = q(f"""SELECT {SUMMARY}, s.method, s.detail, s.qty_min, s.qty_max, s.chance, s.weight,
                            s.weight_share, s.chance_estimate, s.chance_basis, s.time_limit_ms,
                            s.drop_table_id, s.json_path, t.roll_chance, t.roll_chance_field,
                            t.kind AS table_kind, t.label AS table_label
                            FROM item_sources s JOIN objects o ON o.uid=s.item_uid
                            LEFT JOIN drop_tables t ON t.id=s.drop_table_id WHERE s.source_uid=? ORDER BY s.id""", uid)
    for p in out["produces"]:
        p["time_limit_text"] = exact_seconds(p["time_limit_ms"])
    out["consumes"] = q(f"""SELECT {SUMMARY}, u.role, u.detail, u.quantity, u.json_path
                            FROM item_uses u JOIN objects o ON o.uid=u.item_uid WHERE u.object_uid=? ORDER BY u.id""", uid)
    out["currencies"] = q("""SELECT o.name AS currency, c.currency_uid, c.role, c.detail, c.qty_min, c.qty_max, c.json_path
                             FROM currency_amounts c JOIN objects o ON o.uid=c.currency_uid WHERE c.object_uid=?""", uid)
    out["cost_groups"] = cost_groups(out["consumes"], out["currencies"])
    out["drop_tables"] = q("SELECT * FROM drop_tables WHERE owner_uid=? ORDER BY id", uid)
    out["locations"] = locations_for(uid)
    if o["type"] == "Item":
        out["item"] = q1("SELECT * FROM items WHERE object_uid=?", uid)
        out["item"]["capabilities"] = json.loads(out["item"]["capabilities"])
        out["source_count"] = q1("SELECT count(*) AS n FROM item_sources WHERE item_uid=?", uid)["n"]
        out["used_in"] = q(f"""SELECT {SUMMARY}, u.role, u.detail, u.quantity, u.json_path
                               FROM item_uses u JOIN objects o ON o.uid=u.object_uid WHERE u.item_uid=?
                               ORDER BY u.role, o.type, o.name LIMIT 400""", uid)
        out["used_in_total"] = q1("SELECT count(*) AS n FROM item_uses WHERE item_uid=?", uid)["n"]
    if o["type"] == "Enemy":
        out["monster"] = q1("SELECT * FROM monsters WHERE object_uid=?", uid)
        out["monster"]["levels"] = json.loads(out["monster"]["levels"])
    out.update(reverse.page_extras(o))
    out.update(guild.page_extras(o))
    out["refs_out"] = q(f"""SELECT {SUMMARY}, e.rel, e.path, e.json_path FROM edges e JOIN objects o ON o.uid=e.dst_uid
                            WHERE e.src_uid=? ORDER BY e.id LIMIT 300""", uid)
    out["refs_in"] = q(f"""SELECT {SUMMARY}, e.rel, e.path, e.json_path FROM edges e JOIN objects o ON o.uid=e.src_uid
                           WHERE e.dst_uid=? ORDER BY o.type, o.name LIMIT 300""", uid)
    out["refs_in_total"] = q1("SELECT count(*) AS n FROM edges WHERE dst_uid=?", uid)["n"]
    out["refs_out_total"] = q1("SELECT count(*) AS n FROM edges WHERE src_uid=?", uid)["n"]
    out["unresolved"] = q("SELECT value, rel, path, candidates, reason, json_path FROM unresolved_refs WHERE src_uid=?", uid)
    return out


def api_skills(_):
    return {"entities": q("""SELECT e.id, e.name, e.is_skill,
                             (SELECT count(*) FROM objects o WHERE o.entity=e.id) AS object_count
                             FROM entities e ORDER BY e.is_skill DESC, e.name""")}


def api_skill(eid):
    e = q1("SELECT * FROM entities WHERE id=?", eid)
    if not e:
        return None
    e["config_keys"] = json.loads(e["config_keys"])
    out = {"entity": e, "source_file": q1("SELECT * FROM source_files WHERE id=?", e["source_file_id"])}
    navs = q(f"SELECT {SUMMARY} FROM objects o WHERE o.about_entity=? ORDER BY o.type DESC", eid)
    out["unlock"] = [{"option": n, "requirements": requirements_for(n["uid"])} for n in navs]
    out["members"] = q("""SELECT m.list_key, o.type, count(*) AS n FROM entity_members m
                          JOIN objects o ON o.uid=m.object_uid WHERE m.entity=? GROUP BY 1,2 ORDER BY n DESC""", eid)
    out["owned_types"] = q("SELECT type, count(*) AS n FROM objects WHERE entity=? GROUP BY 1 ORDER BY n DESC", eid)

    def grouped(mine, other):
        rows = q(f"""SELECT {other} AS entity, kind, count(*) AS n FROM skill_links
                     WHERE {mine}=? AND ({other} IS NULL OR {other}<>?) GROUP BY 1,2""", eid, eid)
        agg = {}
        for r in rows:
            a = agg.setdefault(r["entity"], {"entity": r["entity"], "name": entity_name(r["entity"]) or
                                             "Items and other things", "kinds": {}, "total": 0})
            a["kinds"][r["kind"]] = r["n"]
            a["total"] += r["n"]
        return sorted(agg.values(), key=lambda a: -a["total"])
    out["enables"] = grouped("from_entity", "to_entity")
    out["enabled_by"] = grouped("to_entity", "from_entity")
    out["self_links"] = {r["kind"]: r["n"] for r in
                         q("SELECT kind, count(*) AS n FROM skill_links WHERE from_entity=? AND to_entity=? GROUP BY 1", eid, eid)}
    out["guild"] = guild.skill_guild(eid)
    out["overview"] = overviews.for_skill(q, eid)
    return out


def api_skill_links(eid, p):
    direction = p.get("direction", "out")
    mine, other = ("from_entity", "to_entity") if direction == "out" else ("to_entity", "from_entity")
    where, args = [f"l.{mine}=?"], [eid]
    oth = p.get("other")
    if oth == "none":
        where.append(f"l.{other} IS NULL")
    elif oth:
        where.append(f"l.{other}=?")
        args.append(oth)
    else:
        where.append(f"(l.{other} IS NULL OR l.{other}<>?)")
        args.append(eid)
    if p.get("kind"):
        where.append("l.kind=?")
        args.append(p["kind"])
    limit = min(int(p.get("limit", 400)), 2000)
    w = " AND ".join(where)
    total = q1(f"SELECT count(*) AS n FROM skill_links l WHERE {w}", *args)["n"]
    rows = q(f"""SELECT l.id, l.kind, l.from_entity, l.to_entity, l.detail, l.object_uid, l.via_uid,
                        l.derived_from_table, l.derived_from_id
                 FROM skill_links l WHERE {w} ORDER BY l.kind, l.id LIMIT ?""", *args, limit)
    for r in rows:
        r["object"] = summary(r["object_uid"])
        r["via"] = summary(r["via_uid"])
        r["from_name"] = entity_name(r["from_entity"])
        r["to_name"] = entity_name(r["to_entity"])
        src = q1(f"SELECT * FROM {r['derived_from_table']} WHERE id=?", r["derived_from_id"])
        r["json_path"] = src["json_path"] if src else None
        if r["derived_from_table"] == "requirements" and src:
            r["parts"] = req_parts(src)
            r["text"] = parts_text(r["parts"])
            r["level"] = src["level"]
    return {"total": total, "rows": rows}


def api_graph_skills(_):
    nodes = q("SELECT id, name, is_skill FROM entities ORDER BY name")
    rows = q("""SELECT from_entity, to_entity, kind, count(*) AS n FROM skill_links
                WHERE to_entity IS NOT NULL AND from_entity<>to_entity GROUP BY 1,2,3""")
    edges = {}
    for r in rows:
        e = edges.setdefault((r["from_entity"], r["to_entity"]),
                             {"from": r["from_entity"], "to": r["to_entity"], "kinds": {}, "total": 0})
        e["kinds"][r["kind"]] = r["n"]
        e["total"] += r["n"]
    return {"nodes": nodes, "edges": list(edges.values())}


# References left out of a thing's neighbourhood: a stat list's Stat (items and monsters to
# combat stats, about 9,500) and an item's equipment or weapon Type (about 960). Nearly every
# item and monster has them, so a neighbourhood would fill its node cap with them.
GRAPH_SKIP_RELS = ("Stat", "Type")


def api_graph(p):
    center = int(p.get("uid", 0))
    depth = max(1, min(int(p.get("depth", 1)), 2))
    cap = min(int(p.get("limit", 120)), 400)
    if not summary(center):
        return None
    seen, frontier, edges, truncated = {center}, [center], {}, False
    for _ in range(depth):
        nxt = []
        for uid in frontier:
            skip = ",".join("?" * len(GRAPH_SKIP_RELS))
            rows = q(f"""SELECT src_uid, dst_uid, rel FROM edges WHERE src_uid=? AND rel NOT IN ({skip})
                         UNION SELECT src_uid, dst_uid, rel FROM edges WHERE dst_uid=? AND rel NOT IN ({skip})""",
                     uid, *GRAPH_SKIP_RELS, uid, *GRAPH_SKIP_RELS)
            for r in rows:
                other = r["dst_uid"] if r["src_uid"] == uid else r["src_uid"]
                if other not in seen:
                    if len(seen) >= cap:
                        truncated = True
                        continue
                    seen.add(other)
                    nxt.append(other)
                edges.setdefault((r["src_uid"], r["dst_uid"]), set()).add(r["rel"])
        frontier = nxt
    nodes = [summary(u) for u in seen]
    return {"center": center, "truncated": truncated, "nodes": nodes,
            "edges": [{"src": s, "dst": d, "rels": sorted(rels)} for (s, d), rels in edges.items()
                      if s in seen and d in seen]}


def api_quality(_):
    return {
        "unknown_items": q(f"""SELECT {SUMMARY} FROM items i JOIN objects o ON o.uid=i.object_uid
                               WHERE NOT EXISTS (SELECT 1 FROM item_sources s WHERE s.item_uid=i.object_uid)
                               ORDER BY o.name"""),
        "unresolved": q("""SELECT reason, rel, path, count(*) AS n, min(value) AS example,
                           min(candidates) AS candidates FROM unresolved_refs GROUP BY 1,2,3 ORDER BY n DESC"""),
        "in_game": q("SELECT coalesce(in_game_basis,'not in the game: no list names it and nothing in the game refers to it') AS basis, count(*) AS n FROM objects GROUP BY 1 ORDER BY n DESC"),
        "ownership": q("SELECT coalesce(entity_basis,'no owner entity') AS basis, count(*) AS n FROM objects GROUP BY 1 ORDER BY n DESC"),
        "unregistered": q("SELECT type, count(*) AS n FROM objects WHERE in_game=0 GROUP BY 1 ORDER BY n DESC"),
        "unclassified_item_paths": json.loads(q1("SELECT value FROM meta WHERE key='unclassified_item_paths'")["value"]),
        "modifiers_without_text": q1("SELECT count(*) AS n FROM modifiers WHERE description IS NULL")["n"],
    }


def api_bonuses(_):
    """Every bonus in the data, grouped by what it changes, with the things that give it."""
    rows = q(f"""SELECT {SUMMARY}, m.id AS modifier_id, m.stat_name, m.stats_type, m.scope, m.value,
                        m.description AS text, m.description_parts, m.target_entity, m.context, m.json_path
                 FROM modifiers m JOIN objects o ON o.uid = m.object_uid ORDER BY m.id""")
    combat_stats = boosts.combat_stats(q)
    groups = {}
    for r in rows:
        key, label, stat_ref = boosts.kind(r["stat_name"], boosts.context_of(r), combat_stats)
        r.pop("context")
        r["parts"] = json.loads(r.pop("description_parts")) if r["description_parts"] else None
        r["target_entity_name"] = entity_name(r["target_entity"]) if r["target_entity"] else None
        g = groups.setdefault(key, {
            "key": key, "stat": r["stat_name"], "combat_stat": stat_ref, "label": label, "rows": []})
        g["rows"].append(r)
    out = []
    for g in groups.values():
        g["rows"].sort(key=lambda r: (-(r["value"] if r["value"] is not None else float("-inf")), r["name"]))
        g["count"] = len(g["rows"])
        g["item_count"] = sum(1 for r in g["rows"] if r["type"] == "Item")
        g["applies_to"] = sorted({r["target_entity_name"] for r in g["rows"] if r["target_entity_name"]})
        g["example"] = next((r["text"] for r in g["rows"] if r["text"]), None)
        out.append(g)
    out.sort(key=lambda g: g["label"].lower())
    return {"bonuses": out, "total": len(rows),
            "note": "Bonus names are the explorer's wording. Each sentence is rendered from the game's own template."}


def api_categories(_):
    """Groups of items, each with its items."""
    return categories.build(q)


def api_shop(_):
    """Every shop purchase under its subcategory and category, in the game's order."""
    return shop.catalogue()


def api_labels(_):
    return labels.all_labels([r["type"] for r in q("SELECT DISTINCT type FROM objects ORDER BY type")])


def fmt_qty(v):
    if v is None:
        return ""
    return f"{int(v):,}" if float(v).is_integer() else f"{v:g}"


def fmt_pct(p):
    if p is None:
        return None
    # One rule, shared with the pages (pct in web/app.js): two significant figures,
    # "always" from 99.95%, and never a rounded-up 100%.
    if p >= 0.9995:
        return "always"
    x = p * 100
    if x >= 99.5:
        return "99%"
    if x >= 10:
        return f"{x:.0f}%"
    text = f"{x:.2g}"
    if "e" in text:
        text = f"{x:.10f}".rstrip("0").rstrip(".")
    return text + "%"


def own_level(uid, entity):
    if not entity:
        return None
    r = q1("""SELECT max(level) AS lv FROM requirements WHERE object_uid=? AND type='Level' AND entity=?
              AND field IN ('Requirements','UnlockRequirements','AccessRequirements')""", uid, entity)
    return r["lv"] if r else None


def inputs_of(uid, automation=False):
    """Items a source uses up. Automation costs (paid only to automate a crop) are a separate list."""
    op = "LIKE" if automation else "NOT LIKE"
    rows = q(f"""SELECT u.item_uid, u.quantity, u.json_path FROM item_uses u
                 WHERE u.object_uid=? AND u.role='consume' AND u.detail {op} 'AutomationCosts%'
                 ORDER BY u.id""", uid)
    return [{"item": summary(r["item_uid"]), "quantity": r["quantity"], "json_path": r["json_path"]} for r in rows]


def price_of(uid):
    return q("""SELECT o.name AS currency, c.currency_uid, c.qty_min, c.qty_max, c.json_path
                FROM currency_amounts c JOIN objects o ON o.uid=c.currency_uid
                WHERE c.object_uid=? AND c.role='consume'""", uid)


def headline_parts(way, opt):
    """One plain sentence for the best option of a way, as linkable parts."""
    src = part_obj(opt["source"])
    lvl = opt["level"]
    ent = opt["source"]["entity"]
    who = []
    if opt["skill"]:
        who = [part_ent(ent)] + ([{"t": f" level {lvl}"}] if lvl else [])
    cost = []
    for c in opt["price"]:
        cost += [{"t": ", " if cost else ""}, {"t": f"{fmt_qty(c['qty_min'])} "},
                 {"t": c["currency"], "uid": c["currency_uid"], "type": "Currency"}]
    if cost and opt["inputs"]:
        cost.append({"t": " and "})
    for n, i in enumerate(opt["inputs"][:4]):
        cost += [{"t": ", " if n else ""}, {"t": f"{fmt_qty(i['quantity'])} × "}, part_obj(i["item"])]
    if len(opt["inputs"]) > 4:
        cost.append({"t": f" and {len(opt['inputs']) - 4} more"})
    pct = fmt_pct(opt["chance_estimate"])
    rare = pct not in (None, "always")
    T = lambda text: {"t": text}
    if way in ("crafting", "upgrading", "farming"):
        if opt["method"] == "upgrade":
            parts = [T("Upgrade from ")] + cost if cost else [T("Upgrade ("), src, T(")")]
        else:
            parts = who + [T(": "), src] + ([T(" from ")] + cost if cost else [])
    elif way in ("gathering", "thieving", "ranching") and opt.get("time_limit_text"):
        parts = (who + [T(": ")] if who else []) + [src] + (
            [T(f", {pct} when finished within {opt['time_limit_text']}")] if rare
            else [T(f", when finished within {opt['time_limit_text']}")])
    elif way in ("gathering", "thieving", "ranching"):
        parts = (who + [T(": ")] if who else []) + [src] + ([T(f", {pct} per action")] if rare else [])
    elif way in ("combat", "dungeon"):
        if opt["method"] == "dungeon_reward":
            parts = [T("Complete "), src] + ([T(f", {pct} per completion")] if rare else [])
        else:
            where = [T(" in "), part_obj(opt["locations"][0])] if opt["locations"] else []
            odds = ", every kill" if pct == "always" else (f", {pct} per kill" if pct else "")
            parts = [src] + where + [T(odds)]
    elif way == "shop":
        parts = [src] + ([T(" for ")] + cost if cost else [])
    elif way == "container":
        parts = [src] + ([T(f", {pct} per open")] if rare else [])
    else:
        parts = [src] + ([T(f", {pct} per action")] if rare else [])
        if opt["skill"] and way != "quest":
            parts += [T(" ("), part_ent(ent), T(")")]
    return tidy(parts)


def origin_of(item_uid):
    """Which acquisition categories an item (e.g. a container) itself comes from."""
    rows = q("""SELECT DISTINCT s.method, o.type FROM item_sources s JOIN objects o ON o.uid=s.source_uid
                WHERE s.item_uid=?""", item_uid)
    keys = {labels.category_of(r["method"], r["type"]) for r in rows}
    return [{"key": c["key"], "label": c["label"]} for c in labels.CATEGORIES if c["key"] in keys]


def api_item_guide(uid):
    item = summary(uid)
    if not item:
        return None
    by_cat = {c["key"]: [] for c in labels.CATEGORIES}
    for s in source_rows(uid):
        src = summary(s["source_uid"])
        full = q1("SELECT description, json FROM objects WHERE uid=?", s["source_uid"])
        raw = json.loads(full["json"])
        reqs = requirements_for(s["source_uid"], GATING_FIELDS)
        level = own_level(s["source_uid"], src["entity"])
        rec = q1("SELECT base_experience, base_interval FROM recipes WHERE object_uid=?", s["source_uid"]) or {}
        cat = labels.category_of(s["method"], src["type"])
        opt = {
            "source": src, "category": cat, "method": s["method"],
            "method_label": labels.METHODS.get(s["method"], s["method"]),
            "skill": src["entity_name"], "skill_entity": src["entity"], "level": level,
            "qty_min": s["qty_min"], "qty_max": s["qty_max"],
            "chance_estimate": s["chance_estimate"], "chance_basis": s["chance_basis"],
            "chance": s["chance"], "weight": s["weight"], "weight_share": s["weight_share"],
            "roll_chance": s["roll_chance"], "roll_chance_field": s["roll_chance_field"],
            "list_label": s["table_label"], "list_name": labels.list_name(s["detail"]),
            "time_limit_ms": s["time_limit_ms"], "time_limit_text": exact_seconds(s["time_limit_ms"]),
            "detail": s["detail"], "json_path": s["json_path"],
            "other_requirements": [{"text": r["text"], "parts": r["parts"], "is_or": r["is_or"],
                                    "group": r["group"], "json_path": r["json_path"]} for r in reqs
                                   if not (r["type"] == "Level" and r["entity"] == src["entity"])],
            "inputs": inputs_of(s["source_uid"]), "price": price_of(s["source_uid"]),
            "automation_inputs": inputs_of(s["source_uid"], automation=True),
            "locations": locations_for(s["source_uid"]) if src["type"] == "Enemy" else [],
            "experience": rec.get("base_experience"), "interval": rec.get("base_interval"),
            "description": full["description"],
            "listed": src["registered"],
        }
        if opt["time_limit_text"]:
            # A timed reward is given only when the action is finished in time: say so where the list is named.
            opt["list_name"] += f", when finished within {opt['time_limit_text']}"
        if cat == "shop":
            opt["buy_limit"] = raw.get("DefaultBuyLimit")
        if cat == "quest":
            m = re.match(r"^MelvorBase:(\w+)$", raw.get("Category") or "")
            act = q1("SELECT uid FROM objects WHERE type='QuestCategory' AND id=?", m.group(1)) if m else None
            opt["act"] = summary(act["uid"]) if act else None
        if cat == "container":
            opt["origin"] = origin_of(s["source_uid"])
        by_cat[cat].append(opt)
    groups, headline = [], []
    for c in labels.CATEGORIES:
        opts = by_cat[c["key"]]
        if not opts:
            continue
        opts.sort(key=lambda o: (-(o["listed"] or 0), -(o["chance_estimate"] or 0), o["level"] or 0, o["source"]["name"]))
        groups.append({"key": c["key"], "label": c["label"], "parent": c.get("parent"), "blurb": c["blurb"],
                       "columns": c["columns"], "count": len(opts), "options": opts})
        hp = headline_parts(c["key"], opts[0])
        headline.append({"way": c["key"], "verb": c["label"], "label": c["label"], "text": parts_text(hp),
                         "parts": hp, "more": len(opts) - 1})
    return {"item": item, "unknown": not groups, "headline": headline, "groups": groups,
            "note": "Sentences and chance estimates are composed by the explorer from values in the game's "
                    "data. Estimates ignore any bonuses."}


def api_item_uses(uid):
    if not summary(uid):
        return None
    rows = q(f"""SELECT {SUMMARY}, u.role, u.detail, u.quantity, u.json_path,
                        coalesce(o.about_entity, o.entity) AS activity
                 FROM item_uses u JOIN objects o ON o.uid=u.object_uid WHERE u.item_uid=?
                 ORDER BY o.name""", uid)
    by = {}
    for r in rows:
        r["activity_name"] = entity_name(r["activity"])
        by.setdefault(labels.use_category(r["role"], r["type"], r["detail"]), []).append(r)
    groups = [{"key": c["key"], "label": c["label"], "blurb": c["blurb"], "count": len(by[c["key"]]),
               "rows": by[c["key"]]} for c in labels.USE_CATEGORIES if c["key"] in by]
    return {"item": summary(uid), "total": len(rows), "groups": groups}


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# A Herblore recipe states one time per phase and no total; the phases keep their own times,
# named as the thing's own page names them (details.FACTS).
PHASES = ("BasePreparingInterval", "BaseHeatingInterval", "BaseStirringInterval", "BaseBottlingInterval")


def _action_time(interval, raw):
    """What one action takes, as the thing's data states it: one time (`interval`), a shortest and
    longest time (`interval` and `interval_max`), or a time per phase (`phases`)."""
    out = {"interval": interval, "interval_max": None, "phases": None}
    if interval is not None:
        return out
    if _number(raw.get("BaseInterval")):
        out["interval"] = raw["BaseInterval"]
    elif _number(raw.get("BaseMinInterval")) and _number(raw.get("BaseMaxInterval")):
        out["interval"], out["interval_max"] = raw["BaseMinInterval"], raw["BaseMaxInterval"]
    elif any(_number(raw.get(k)) for k in PHASES):
        out["phases"] = [{"label": details.FACTS[k][0].removesuffix(" time"), "ms": raw[k]}
                         for k in PHASES if _number(raw.get(k))]
    return out


def api_skill_progression(eid):
    e = q1("SELECT id, name FROM entities WHERE id=?", eid)
    if not e:
        return None
    gate = "('Requirements','UnlockRequirements','AccessRequirements')"
    level_req = f"""requirements r ON r.object_uid=o.uid AND r.type='Level'
                    AND r.entity=o.entity AND r.field IN {gate}"""
    # The skill's things with a level requirement in it, and the things of the same kinds with
    # none (a skill's first plots, a rune pack gated by guild rank only); those have no level and
    # sort first. Things not in the game are left out.
    rows = q(f"""SELECT o.uid, max(r.level) AS level, rec.base_experience, rec.base_interval, o.json
                 FROM objects o LEFT JOIN {level_req}
                 LEFT JOIN recipes rec ON rec.object_uid=o.uid
                 WHERE o.entity=? AND o.in_game=1
                   AND o.type IN (SELECT DISTINCT o.type FROM objects o JOIN {level_req} WHERE o.entity=?)
                 GROUP BY o.uid ORDER BY level IS NOT NULL, level, o.name""", eid, eid)
    here = []
    for r in rows:
        prods = q(f"""SELECT {SUMMARY} FROM item_sources s JOIN objects o ON o.uid=s.item_uid
                      WHERE s.source_uid=? GROUP BY o.uid ORDER BY min(s.id)""", r["uid"])
        raw = json.loads(r["json"]) if r["json"] else {}
        row = {"level": r["level"], "object": summary(r["uid"]),
               "experience": r["base_experience"], "products": prods, "inputs": inputs_of(r["uid"])}
        if row["experience"] is None and _number(raw.get("BaseExperience")):
            row["experience"] = raw["BaseExperience"]
        row.update(_action_time(r["base_interval"], raw))
        here.append(row)
    rows = q("""SELECT r.object_uid, r.level, r.field, r.json_path,
                       coalesce(o.about_entity, o.entity) AS belongs
                FROM requirements r JOIN objects o ON o.uid=r.object_uid
                WHERE r.type='Level' AND r.entity=? AND coalesce(o.about_entity, o.entity, '') <> ?
                ORDER BY r.level, o.name""", eid, eid)
    elsewhere = [{"level": r["level"], "object": summary(r["object_uid"]), "field": r["field"],
                  "belongs": r["belongs"], "belongs_name": entity_name(r["belongs"]),
                  "json_path": r["json_path"]} for r in rows]
    return {"entity": e, "here": here, "elsewhere": elsewhere}


ROUTES = [
    (re.compile(r"^/api/labels$"), lambda m, p: api_labels(p)),
    (re.compile(r"^/api/item/(\d+)/guide$"), lambda m, p: api_item_guide(int(m.group(1)))),
    (re.compile(r"^/api/item/(\d+)/uses$"), lambda m, p: api_item_uses(int(m.group(1)))),
    (re.compile(r"^/api/skill/([\w:]+)/progression$"), lambda m, p: api_skill_progression(m.group(1))),
    (re.compile(r"^/api/meta$"), lambda m, p: api_meta(p)),
    (re.compile(r"^/api/search$"), lambda m, p: api_search(p)),
    (re.compile(r"^/api/list$"), lambda m, p: api_list(p)),
    (re.compile(r"^/api/object/(\d+)$"), lambda m, p: api_object(int(m.group(1)))),
    (re.compile(r"^/api/item/(\d+)/tree$"),
     lambda m, p: item_tree(int(m.group(1)), max(1, min(int(p.get("depth", 2)), 4))) if summary(int(m.group(1))) else None),
    (re.compile(r"^/api/skills$"), lambda m, p: api_skills(p)),
    (re.compile(r"^/api/skill/([\w:]+)/links$"), lambda m, p: api_skill_links(m.group(1), p)),
    (re.compile(r"^/api/skill/([\w:]+)$"), lambda m, p: api_skill(m.group(1))),
    (re.compile(r"^/api/graph/skills$"), lambda m, p: api_graph_skills(p)),
    (re.compile(r"^/api/graph$"), lambda m, p: api_graph(p)),
    (re.compile(r"^/api/quality$"), lambda m, p: api_quality(p)),
    (re.compile(r"^/api/bonuses$"), lambda m, p: api_bonuses(p)),
    (re.compile(r"^/api/categories$"), lambda m, p: api_categories(p)),
    (re.compile(r"^/api/shop$"), lambda m, p: api_shop(p)),
]


class Handler(BaseHTTPRequestHandler):
    server_version = "m2db/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        path = unquote(url.path)
        params = {k: v[0] for k, v in parse_qs(url.query).items()}
        if path.startswith("/api/"):
            for rx, fn in ROUTES:
                m = rx.match(path)
                if m:
                    try:
                        res = fn(m, params)
                    except (ValueError, sqlite3.Error) as e:
                        return self._send(400, json.dumps({"error": str(e)}).encode(), "application/json")
                    if res is None:
                        return self._send(404, b'{"error":"not found"}', "application/json")
                    return self._send(200, json.dumps(res).encode(), "application/json")
            return self._send(404, b'{"error":"unknown endpoint"}', "application/json")
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        full = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not full.startswith(WEB_DIR) or not os.path.isfile(full):
            return self._send(404, b"not found", "text/plain")
        with open(full, "rb") as f:
            body = f.read()
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, body, ctype)


def main(argv=None):
    global DB_PATH
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8765)))
    args = ap.parse_args(argv)
    DB_PATH = os.path.abspath(args.db).replace("\\", "/")
    if not os.path.isfile(DB_PATH):
        sys.exit(f"{DB_PATH} not found. Run:  python -m m2db.build")
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Melvor Idle 2 Explorer: http://127.0.0.1:{args.port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
