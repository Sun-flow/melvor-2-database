"""Combat areas, dungeons and Slayer masters: what each one holds, as its page shows it.

A combat area lists its monsters, a dungeon lists its waves, and a Slayer master lists the
areas it assigns from. Every figure is the one in the data: a monster's levels from its own
Levels list, a wave's Count, a slot's unlock requirements. The only worked-out figure is a
monster's share of its wave's weights, and it is marked as worked out. The data does not say
how the game uses those weights.

The functions take `q`, the database helper from m2db.server, so this module has no
database connection of its own.
"""
from __future__ import annotations

import json
import re

from . import combat

TYPES = ("CombatArea", "Dungeon", "SlayerMaster", "Enemy")
BLOCK_SLOT_FIELD = "BlockSlots.UnlockRequirements"
DISPLAY_FIELD = "DisplayRequirements"


def monster_row(q, ref):
    """One monster a list names, with the levels its data states. Unmatched: the bare id as a name."""
    monster = combat.named(q, ref, "Enemy")
    levels = {}
    if monster and monster.get("uid") is not None:
        row = q("SELECT levels FROM monsters WHERE object_uid=?", monster["uid"])
        if row and row[0]["levels"]:
            levels = json.loads(row[0]["levels"])
    return {"monster": monster, "levels": levels}


def level_names(rows):
    """The level names the rows state, in the order they first appear."""
    out = []
    for r in rows:
        for name in r["levels"]:
            if name not in out:
                out.append(name)
    return out


def wave_shares(waves):
    """Waves as written, each monster with its weight and, where a wave offers several, its share.

    The share is the monster's weight over the wave's total weight: the explorer's arithmetic.
    A wave with one monster, or no usable weights, has no share.
    """
    out = []
    for n, wave in enumerate(waves or [], 1):
        if not isinstance(wave, dict):
            continue
        options = [e for e in wave.get("Enemies") or [] if isinstance(e, dict)]
        weights = [e.get("Weight") for e in options]
        numeric = all(isinstance(w, (int, float)) and not isinstance(w, bool) and w >= 0 for w in weights)
        total = sum(weights) if numeric else 0
        several = len(options) > 1 and total > 0
        out.append({
            "n": n, "count": wave.get("Count"), "several": several,
            "options": [{"ref": e.get("Enemy"), "weight": e.get("Weight"),
                         "share": e["Weight"] / total if several else None} for e in options],
        })
    return out


def dungeon_waves(q, raw, path):
    waves = []
    for w in wave_shares(raw.get("Enemies")):
        monsters = []
        for i, opt in enumerate(w["options"]):
            row = monster_row(q, opt["ref"])
            row.update(weight=opt["weight"], share=opt["share"],
                       json_path=f"{path}.Enemies[{w['n'] - 1}].Enemies[{i}]")
            monsters.append(row)
        waves.append({"n": w["n"], "count": w["count"], "several": w["several"], "monsters": monsters,
                      "json_path": f"{path}.Enemies[{w['n'] - 1}]"})
    return waves


def area_monsters(q, raw, path):
    out = []
    for i, ref in enumerate(raw.get("Enemies") or []):
        if isinstance(ref, str):
            row = monster_row(q, ref)
            row["json_path"] = f"{path}.Enemies[{i}]"
            out.append(row)
    return out


def masters_for_areas(q, area_uids):
    """Slayer masters whose Areas list names any of these areas, each with the areas it names."""
    if not area_uids:
        return []
    marks = ",".join("?" * len(area_uids))
    rows = q(f"""SELECT {combat.SUMMARY}, e.dst_uid AS area_uid FROM edges e JOIN objects o ON o.uid=e.src_uid
                 WHERE e.rel='Areas' AND o.type='SlayerMaster' AND e.dst_uid IN ({marks})
                 ORDER BY e.src_uid, e.id""", *area_uids)
    masters = {}
    for r in rows:
        area_uid = r.pop("area_uid")
        m = masters.setdefault(r["uid"], {"master": r, "via": []})
        if area_uid not in m["via"]:
            m["via"].append(area_uid)
    return list(masters.values())


def summaries(q, uids):
    if not uids:
        return []
    marks = ",".join("?" * len(uids))
    by = {r["uid"]: r for r in q(f"SELECT {combat.SUMMARY} FROM objects o WHERE o.uid IN ({marks})", *uids)}
    return [by[u] for u in uids if u in by]


def task_areas(q, raw):
    """The areas a Slayer master assigns from, in its own order, with each area's monsters."""
    out = []
    for ref in raw.get("Areas") or []:
        area = combat.named(q, ref, "CombatArea")
        monsters, difficulty = [], None
        if area and area.get("uid") is not None:
            full = q("SELECT json FROM objects WHERE uid=?", area["uid"])
            area_raw = json.loads(full[0]["json"]) if full else {}
            monsters = [combat.named(q, x, "Enemy") for x in area_raw.get("Enemies") or [] if isinstance(x, str)]
            if area_raw.get("Difficulty"):
                difficulty = combat.named(q, area_raw["Difficulty"], "CombatAreaDifficulty")
        out.append({"area": area, "difficulty": difficulty, "monsters": monsters})
    return out


def requirement_lines(requirements, field):
    return [{"text": r["text"], "parts": r["parts"], "is_or": r["is_or"], "json_path": r["json_path"]}
            for r in requirements if r["field"] == field]


def block_slots(raw, requirements):
    """A Slayer master's block slots in order, each with the requirements to unlock it."""
    lines = requirement_lines(requirements, BLOCK_SLOT_FIELD)
    out = []
    for i, slot in enumerate(raw.get("BlockSlots") or []):
        if not isinstance(slot, dict):
            continue
        mine = [x for x in lines if re.search(rf"\.BlockSlots\[{i}\]\.", x["json_path"] or "")]
        out.append({"n": i + 1, "id": slot.get("Id"), "requirements": mine})
    return out


def count(n):
    return f"{n:,}"


def detail(q, o, requirements):
    """What a combat area, dungeon, Slayer master or monster page shows from this module."""
    raw = o["json"] if isinstance(o["json"], dict) else {}
    path = o["json_path"]
    out = {"level_names": [], "monsters": [], "waves": [], "masters": [], "task_areas": [],
           "block_slots": [], "display_requirements": []}
    if o["type"] == "CombatArea":
        out["monsters"] = area_monsters(q, raw, path)
        out["level_names"] = level_names(out["monsters"])
        out["masters"] = masters_for_areas(q, [o["uid"]])
    elif o["type"] == "Dungeon":
        out["waves"] = dungeon_waves(q, raw, path)
        out["level_names"] = level_names([m for w in out["waves"] for m in w["monsters"]])
    elif o["type"] == "SlayerMaster":
        out["task_areas"] = task_areas(q, raw)
        out["block_slots"] = block_slots(raw, requirements)
    elif o["type"] == "Enemy":
        areas = [r["src_uid"] for r in q("""SELECT DISTINCT e.src_uid FROM edges e JOIN objects a ON a.uid=e.src_uid
                                            WHERE e.rel='Enemies' AND a.type='CombatArea' AND e.dst_uid=?""", o["uid"])]
        out["masters"] = masters_for_areas(q, areas)
        for m in out["masters"]:
            m["via"] = summaries(q, m["via"])
    if o["type"] in ("CombatArea", "Dungeon"):
        out["display_requirements"] = requirement_lines(requirements, DISPLAY_FIELD)
        for m in out["masters"]:
            m["via"] = []   # on an area's own page, the area is the only one it could name
    out["weighted"] = any(w["several"] for w in out["waves"])
    out["toc"] = [entry for entry in (
        {"part": "where", "id": "slayer-masters", "label": "Slayer masters", "count": count(len(out["masters"]))}
        if out["masters"] else None,
        {"part": "requirements", "id": "display-requirements", "label": "Display requirements",
         "count": count(len(out["display_requirements"]))} if out["display_requirements"] else None,
        {"part": "requirements", "id": "block-slots", "label": "Block slots", "count": count(len(out["block_slots"]))}
        if out["block_slots"] else None,
        {"part": "contents", "id": "monsters", "label": "Monsters", "count": count(len(out["monsters"]))}
        if out["monsters"] else None,
        {"part": "contents", "id": "waves", "label": "Waves", "count": count(len(out["waves"]))}
        if out["waves"] else None,
        {"part": "contents", "id": "task-areas", "label": "Task areas", "count": count(len(out["task_areas"]))}
        if out["task_areas"] else None,
    ) if entry]
    return out if out["toc"] else None
