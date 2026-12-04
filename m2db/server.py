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
from . import quests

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
    "HuntingAnimalTrapped": "Trap {target} {n}",
    "BankItemFound": "Find {target} {n}",
    "BankCurrencyFromSale": "Get {amount} {target} from bank sales",
}
STATISTIC_SUFFIX_PHRASES = {
    "ItemGained": "Gain {target} {n}",
    "ItemSpent": "Spend {target} {n}",
}
# A tuple holds phrases to try in order: the first whose placeholders can all be filled is used.
# {step} is the quest step the row names, with its journal description; {constellation} the
# constellation whose major nodes list the node the row names.
TYPE_PHRASES = {
    "QuestComplete": "Complete the quest {target}",
    "QuestStepActive": ("During {target}{step}", "During the quest {target}"),
    "QuestTaskGoalActive": ("During {target}{step}", "During the quest {target}"),
    "ShopPurchase": "Buy {target} in the shop",
    "MasteryGuildRank": "Reach the {entity} Mastery Guild rank {target}",
    "AstrologyMajorNodeUnlocked": ("Unlock the Astrology node {target} of {constellation}",
                                   "Unlock the Astrology node {target}"),
    "ToolbeltItemEquipped": "Have {target} in the {entity} toolbelt",
    "EquipmentItemEquipped": "Have {target} equipped",
    "AgilityTechniqueLevel": "{entity} technique {target} at level {level}",
    "AgilityNumTechniquesLevel": "{NumTechniques} {entity} techniques at level {level}",
    # The row names the prayer; where it names none, any prayer.
    "PrayerActive": ("Have the prayer {target} active", "Have a prayer active"),
    # The row's type is all it states: its component (the Completion Log) is not what it is about.
    "DemoLocked": "Locked in the demo",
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
        if name == "amount":
            return {"t": fmt_qty(value)} if value is not None else None
        if name == "step":
            return quest_step_parts(r["target_uid"], data.get("Step"))
        if name == "constellation":
            c = constellation_of(r["target_uid"])
            return part_obj(c) if c else None
        v = data.get(name)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return {"t": f"{int(v):,}" if float(v).is_integer() else f"{v:g}"}
        return None

    candidates = [STATISTIC_PHRASES.get(stat)]
    candidates += [p for suffix, p in STATISTIC_SUFFIX_PHRASES.items() if stat.endswith(suffix)]
    by_type = TYPE_PHRASES.get(r["type"])
    candidates += list(by_type) if isinstance(by_type, tuple) else [by_type]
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
                parts += got if isinstance(got, list) else [got]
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


def quest_step_parts(quest_uid, step):
    """', step 2: "<the step's journal description>"' for a quest's step, counted from 1 as the
    quest's page counts them. None if the row names no step or the quest has no such step."""
    if quest_uid is None or not isinstance(step, int):
        return None
    row = q1("SELECT json FROM objects WHERE uid=?", quest_uid)
    steps = (json.loads(row["json"]).get("Steps") or []) if row else []
    if not 0 <= step < len(steps):
        return None
    desc = details.plain_text((steps[step] or {}).get("Description"))
    return [{"t": f", step {step + 1}" + (f': "{desc}"' if desc else "")}]


# --- Unlock criteria ----------------------------------------------------------------------------
# What it takes to unlock a thing, as the lines of one cell: one function, read by every page
# that shows them (the skill pages' tables, through api_skill_progression).
#   1. Its own gating conditions, a line per requirement list, joined by "and" / "or" as the data
#      flags each entry. The skill's own level comes first, at the front of its list's line.
#   2. A one-time payment to unlock it, for the types whose cost is that (UNLOCK_PAYMENT_TYPES).
#   3. "Through <parent>: ..." for each parent's conditions, which apply to the thing too.
#   4. "Shown during <quest>, step N: ..." for the display requirements: the game hides the thing
#      until then.
# Conditions on a feature of the thing (block slots, trapless hunting, automation, ...) are not
# conditions to unlock it and are left out.
GATING_ORDER = ("Requirements", "UnlockRequirements", "AccessRequirements")
DISPLAY_FIELD = "DisplayRequirements"
QUEST_STEP_TYPES = ("QuestStepActive", "QuestTaskGoalActive")
# The field of a thing that names the place or group it belongs to, whose conditions apply to it.
PARENT_FIELDS = {
    "FarmingPlot": ("Category",), "FarmingRecipe": ("Category",), "ThievingRecipe": ("Category",),
    "HuntingAnimal": ("Location",), "AgilityCourse": ("Location",), "FishingRecipe": ("Location",),
    "ArtisanRecipe": ("Category",), "CookingRecipe": ("Category",), "FiremakingRecipe": ("Category",),
    "MiningRecipe": ("Category",), "WoodcuttingRecipe": ("Category",),
    "HerbloreRecipe": ("PotionGroup", "Category"), "HerblorePotionGroup": ("Category",),
}
# Types whose cost (currency_amounts, consume) is a one-time payment to unlock the thing. The
# owner confirmed this from the game for Farming plots; other types' costs are left out.
UNLOCK_PAYMENT_TYPES = ("FarmingPlot",)
NO_REQUIREMENT = "No requirement"


def _lower_first(parts):
    """A requirement line continued mid-sentence: its opening word in lower case, unless it opens on a name."""
    if parts and set(parts[0]) == {"t"} and parts[0]["t"][:1].isupper():
        return [{"t": parts[0]["t"][:1].lower() + parts[0]["t"][1:]}] + parts[1:]
    return parts


def constellation_of(node_uid):
    """The Astrology constellation a major node belongs to."""
    if not node_uid:
        return None
    return q1(f"""SELECT {SUMMARY} FROM edges e JOIN objects o ON o.uid=e.src_uid
                  WHERE e.dst_uid=? AND e.rel='MajorNodes' AND o.type='AstrologyConstellation'
                  ORDER BY o.in_game DESC LIMIT 1""", node_uid)


def req_data(r):
    """A requirement row as data, for a page that draws requirements its own way (the site's
    requirement pills). Every field is read from the row or from the thing it names; `words` is
    the same requirement in words (req_parts), for a reader or a kind with no drawing yet."""
    data = json.loads(r["data"]) if isinstance(r["data"], str) else (r["data"] or {})
    stat = (data.get("Statistic") or "").split(":")[-1] or None
    out = {"type": r["type"], "kind": labels.requirement_group(r["type"]), "is_or": bool(r["is_or"]),
           "entity": r["entity"], "entity_name": entity_name(r["entity"]), "level": r["level"],
           "value": r["value"], "target": summary(r["target_uid"]),
           "statistic": stat, "statistic_verb": labels.STATISTIC_VERBS.get(stat) if stat else None,
           "words": req_parts(r)}
    if r["type"] == "Level" and q1("SELECT 1 FROM entities WHERE id=? AND is_skill=1", r["entity"]):
        out["level_cap"] = labels.SKILL_LEVEL_CAP
    elif r["type"] == "AgilityTechniqueLevel" and r["target_uid"]:
        raw = q1("SELECT json FROM objects WHERE uid=?", r["target_uid"])
        cap = (json.loads(raw["json"]) if raw and raw["json"] else {}).get("LevelCap")
        out["level_cap"] = cap if _number(cap) else None
    elif r["type"] == "AgilityNumTechniquesLevel":
        out["count"] = data.get("NumTechniques")
    elif r["type"] == "AstrologyMajorNodeUnlocked":
        out["constellation"] = constellation_of(r["target_uid"])
    elif r["type"] in QUEST_STEP_TYPES and isinstance(data.get("Step"), int):
        out["step"] = data["Step"] + 1
    return out


def _distinct(rows):
    """Requirement rows less any worded the same as an earlier one."""
    out, seen = [], set()
    for r in rows:
        text = req_text(r)
        if text not in seen:
            seen.add(text)
            out.append(r)
    return out


def _joined_reqs(reqs):
    """Requirements (req_data) as one line, each after the first joined by "or" where the data flags it, else "and"."""
    parts = []
    for i, x in enumerate(reqs):
        parts += ([{"t": " or " if x["is_or"] else " and "}] + _lower_first(x["words"])) if i else x["words"]
    return tidy(parts)


def criteria_words(block):
    """One block of unlock criteria (unlock_criteria) as a line of linkable parts."""
    kind = block["kind"]
    if kind == "own":
        return _joined_reqs(block["reqs"])
    if kind == "via":
        return tidy([{"t": "Through "}, part_obj(block["via"]), {"t": ": "}] + _joined_reqs(block["reqs"]))
    if kind == "pay":
        c = block["cost"]
        amount = fmt_qty(c["qty_min"]) + (f" to {fmt_qty(c['qty_max'])}" if c["qty_max"] not in (None, c["qty_min"]) else "")
        return [{"t": f"Pay {amount} "}, {"t": c["currency"]["name"], "uid": c["currency"]["uid"], "type": "Currency"}]
    if kind == "shown":
        return tidy([{"t": "Shown "}] + _lower_first(block["reqs"][0]["words"]))
    if kind == "shown_after":
        return tidy([{"t": "Shown after: "}] + block["reqs"][0]["words"])
    if kind == "quest_content":
        return [{"t": "Everything in it is quest content"}]
    if kind == "none":
        return [{"t": NO_REQUIREMENT}]
    raise ValueError(kind)

def _gating_rows(uid):
    rows = q(f"SELECT * FROM requirements WHERE object_uid=? AND field IN {GATING_ORDER} ORDER BY id", uid)
    lists = {}
    for r in rows:
        lists.setdefault(r["field"], []).append(r)
    return list(lists.values())


def _parents(uid, typ):
    """The thing's parents, nearest first, then theirs, each once."""
    out, seen, todo = [], {uid}, [(uid, typ)]
    while todo:
        cur, cur_type = todo.pop(0)
        for rel in PARENT_FIELDS.get(cur_type, ()):
            for p in q(f"""SELECT {SUMMARY} FROM edges e JOIN objects o ON o.uid=e.dst_uid
                           WHERE e.src_uid=? AND e.rel=? AND e.path=? ORDER BY e.id""", cur, rel, "." + rel):
                if p["uid"] not in seen:
                    seen.add(p["uid"])
                    out.append(p)
                    todo.append((p["uid"], p["type"]))
    return out


def _quest_step_key(r):
    data = json.loads(r["data"]) if isinstance(r["data"], str) else (r["data"] or {})
    return (r["target_uid"], data.get("Step"))


def _has_quest_step(uid):
    return bool(q(f"""SELECT 1 FROM requirements WHERE object_uid=? AND type IN {QUEST_STEP_TYPES}
                      AND field IN {GATING_ORDER + (DISPLAY_FIELD,)} LIMIT 1""", uid))


def _only_quest_content(uid):
    """True when a place or group holds things and every one in the game is shown only during a quest step."""
    pairs = [(child, rel) for child, rels in PARENT_FIELDS.items() for rel in rels]
    match = " OR ".join("(o.type=? AND e.rel=?)" for _ in pairs)
    kids = q(f"""SELECT DISTINCT o.uid FROM edges e JOIN objects o ON o.uid=e.src_uid
                 WHERE e.dst_uid=? AND e.path='.'||e.rel AND o.in_game=1 AND ({match})""",
             uid, *[x for pair in pairs for x in pair])
    return bool(kids) and all(_has_quest_step(k["uid"]) for k in kids)


def unlock_criteria(uid, entity):
    """What it takes to unlock a thing, for the skill (or system) `entity` whose table lists it:
    {level, blocks, lines, quest}. `level` is its highest level requirement in that skill (None if
    it has none); `quest` whether it is shown only during a quest step (its own, or a parent's).
    `blocks` are the conditions as data, one block per line of the cell: {"kind": "own" | "via" |
    "pay" | "shown" | "shown_after" | "quest_content" | "none", ...}, the requirement blocks with
    their requirements as req_data and a "via" block naming the parent. `lines` are the same blocks
    in words (criteria_words), one line each."""
    o = summary(uid)
    blocks, shown, quest = [], set(), False
    own_rows = [r for rows in _gating_rows(uid) for r in rows]
    own_level = [r for r in own_rows if r["type"] == "Level" and r["entity"] == entity]
    level = max((r["level"] for r in own_level), default=None)
    steps_gated = {_quest_step_key(r) for r in own_rows if r["type"] in QUEST_STEP_TYPES}
    quest = bool(steps_gated)
    # 1. Its own conditions: a block per list, the list holding the skill's level first, with the level at its front.
    lists = _gating_rows(uid)
    lists.sort(key=lambda rows: not any(r in own_level for r in rows))
    for rows in lists:
        rows = _distinct([r for r in rows if r in own_level] + [r for r in rows if r not in own_level])
        if rows:
            blocks.append({"kind": "own", "reqs": [req_data(r) for r in rows]})
        if not any(r["is_or"] for r in rows):
            shown |= {req_text(r) for r in rows}
    # 2. A one-time payment to unlock it.
    if o and o["type"] in UNLOCK_PAYMENT_TYPES:
        for c in price_of(uid):
            blocks.append({"kind": "pay", "cost": {"currency": {"uid": c["currency_uid"], "name": c["currency"], "type": "Currency"},
                                                   "qty_min": c["qty_min"], "qty_max": c["qty_max"]}})
    # 3. Each parent's conditions. In a list with no "or", a condition already in the cell is not
    # repeated, nor a level in this skill no higher than the thing's own.
    display_rows = q(f"SELECT * FROM requirements WHERE object_uid=? AND field=? ORDER BY id", uid, DISPLAY_FIELD)
    for p in (_parents(uid, o["type"]) if o else []):
        for rows in _gating_rows(p["uid"]):
            if any(r["type"] in QUEST_STEP_TYPES for r in rows):
                quest = True
            if not any(r["is_or"] for r in rows):
                rows = [r for r in rows if req_text(r) not in shown and not (
                    r["type"] == "Level" and r["entity"] == entity and level is not None and r["level"] <= level)]
                shown |= {req_text(r) for r in rows}
            rows = _distinct(rows)
            if rows:
                blocks.append({"kind": "via", "via": p, "reqs": [req_data(r) for r in rows]})
        display_rows += q(f"SELECT * FROM requirements WHERE object_uid=? AND field=? ORDER BY id", p["uid"], DISPLAY_FIELD)
    # 4. When it is shown: a quest step's line names the quest and the step; a step the thing's own
    # conditions already name is not repeated.
    said = set()
    for r in display_rows:
        if r["type"] in QUEST_STEP_TYPES:
            quest = True
            if _quest_step_key(r) in steps_gated:
                continue
            block = {"kind": "shown", "reqs": [req_data(r)]}
        else:
            block = {"kind": "shown_after", "reqs": [req_data(r)]}
        text = parts_text(criteria_words(block))
        if text not in said:
            said.add(text)
            blocks.append(block)
    if not blocks:
        blocks.append({"kind": "none"})
    # A place or group whose every thing is shown only during a quest step is quest content too.
    if not quest and _only_quest_content(uid):
        quest = True
        blocks.append({"kind": "quest_content"})
    return {"level": level, "blocks": blocks, "lines": [criteria_words(b) for b in blocks], "quest": quest}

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
        r["req"] = req_data(r)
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
    if o["type"] == "Quest":
        # What the quest gates, by step and after it: these replace the generic Unlocks list.
        out.pop("unlocks", None)
        gated = quests.page_lists(uid)
        if gated:
            out["quest_gates"] = gated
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
    rows = q("""SELECT e.id, e.name, e.is_skill,
                  (SELECT count(*) FROM objects o WHERE o.entity=e.id) AS object_count
                  FROM entities e ORDER BY e.is_skill DESC, e.name""")
    for r in rows:
        r["level_cap"] = labels.SKILL_LEVEL_CAP if r["is_skill"] else None
    return {"entities": rows}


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
                                    "group": r["group"], "json_path": r["json_path"], "req": r["req"]} for r in reqs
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
    # none (a skill's first plots, a rune pack gated by guild rank only). Each row is in one group:
    # "quest" (shown only during a quest step), else "level" (by its level), else "no_level".
    # Things not in the game are left out.
    rows = q(f"""SELECT o.uid, max(r.level) AS level, rec.base_experience, rec.base_interval, o.json
                 FROM objects o LEFT JOIN {level_req}
                 LEFT JOIN recipes rec ON rec.object_uid=o.uid
                 WHERE o.entity=? AND o.in_game=1
                   AND o.type IN (SELECT DISTINCT o.type FROM objects o JOIN {level_req} WHERE o.entity=?)
                 GROUP BY o.uid ORDER BY level IS NULL, level, o.name""", eid, eid)
    here = []
    for r in rows:
        prods = q(f"""SELECT {SUMMARY} FROM item_sources s JOIN objects o ON o.uid=s.item_uid
                      WHERE s.source_uid=? GROUP BY o.uid ORDER BY min(s.id)""", r["uid"])
        raw = json.loads(r["json"]) if r["json"] else {}
        crit = unlock_criteria(r["uid"], eid)
        row = {"level": r["level"], "object": summary(r["uid"]), "criteria": crit["lines"],
               "criteria_blocks": crit["blocks"],
               "group": "quest" if crit["quest"] else "level" if r["level"] is not None else "no_level",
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
