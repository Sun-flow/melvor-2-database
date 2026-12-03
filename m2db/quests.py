"""Quests: the table of the game's quests, and what each quest gates.

- `order(q)`: the quests in the game, in the order the Quests system lists them
  (EntityConfig['MelvorBase:Quests'].Quests).
- `gates(uid)`: the in-game things whose conditions name the quest, split by kind of condition:
  a quest step being active (QuestStepActive, QuestTaskGoalActive: the game hides or locks the
  thing until that step) or the quest being complete (QuestComplete).
- `page_lists(uid)`: the same, as the lists a quest's page shows (Contains.astro), one per step
  and one for after the quest.
- `table()`: one row per quest, for the Quests system page and the quests list page. It has the
  shape of a skill table (m2db/tables.py), so GroupTable.astro draws it.
"""
from __future__ import annotations

import json
import re

from . import details, labels

ENTITY = "MelvorBase:Quests"
STEP_TYPES = ("QuestStepActive", "QuestTaskGoalActive")
FIELDS = ("Requirements", "UnlockRequirements", "AccessRequirements", "DisplayRequirements")
# A gate cell names its things when it has at most this many; past that it gives the count,
# linking to the lists on the quest's page.
SHORT = 3
# Dialogue speakers that are not characters: the narration and the player.
NOT_CHARACTERS = ("System", "Player")
# What the table's columns mean, shown above it wherever it is drawn.
LEAD = ("In the order the game lists them. During the quest: things the game shows or unlocks only while "
        "one of its steps is active. After the quest: things that need the quest complete. "
        "Characters: who speaks in its dialogue.")
COLUMNS = [("category", "Category", "fact"), ("criteria", "Unlock criteria", "criteria"),
           ("rewards", "Rewards", "lines"), ("during", "During the quest", "lines"),
           ("after", "After the quest", "lines"), ("characters", "Characters", "lines")]


def _srv():
    from . import server
    return server


def order(q):
    """The in-game quests' uids, in the order of the Quests system's own list."""
    rows = q("""SELECT m.object_uid, m.json_path FROM entity_members m JOIN objects o ON o.uid=m.object_uid
                WHERE m.entity=? AND m.list_key='Quests' AND o.type='Quest' AND o.in_game=1""", ENTITY)
    index = lambda r: int(re.search(r"\[(\d+)\]$", r["json_path"]).group(1))
    return [r["object_uid"] for r in sorted(rows, key=index)]


def _steps(uid):
    row = _srv().q1("SELECT json FROM objects WHERE uid=?", uid)
    return (json.loads(row["json"]).get("Steps") or []) if row else []


def gates(uid):
    """{"during": [{"n", "description", "things"}], "after": [things]}: the in-game things whose
    conditions name this quest. A step is counted from 1, as the quest's page counts them."""
    srv = _srv()
    rows = srv.q(f"""SELECT r.object_uid, r.type, r.data FROM requirements r JOIN objects o ON o.uid=r.object_uid
                     WHERE r.target_uid=? AND r.object_uid<>? AND o.in_game=1
                     AND r.field IN {FIELDS} AND r.type IN {STEP_TYPES + ('QuestComplete',)}
                     ORDER BY r.id""", uid, uid)
    by_step, after = {}, []
    for r in rows:
        if r["type"] == "QuestComplete":
            bucket = after
        else:
            step = (json.loads(r["data"]) or {}).get("Step")
            bucket = by_step.setdefault(step if isinstance(step, int) else None, [])
        if r["object_uid"] not in bucket:
            bucket.append(r["object_uid"])
    steps = _steps(uid)

    def things(uids):
        out = [srv.summary(u) for u in uids]
        return sorted(out, key=lambda o: (o["type"], o["name"].lower()))
    during = []
    for step in sorted(by_step, key=lambda s: (s is None, s or 0)):
        desc = details.plain_text((steps[step] or {}).get("Description")) if step is not None and step < len(steps) else None
        during.append({"n": step + 1 if step is not None else None, "description": desc or None,
                       "things": things(by_step[step])})
    return {"during": during, "after": things(after)}


def step_key(n):
    """The key of a step's list on the quest's page; its section's id is "gates-" + this."""
    return "step-%s" % (n or "unknown")


def page_lists(uid):
    """What the quest gates, as the lists its page shows: one per step, then after the quest.
    Each thing carries its unlock criteria, worded as on the skill pages (server.unlock_criteria)."""
    srv = _srv()
    g = gates(uid)

    def rows(things):
        out = []
        for t in things:
            lines = srv.unlock_criteria(t["uid"], t["entity"])["lines"]
            out.append(dict(t, needs=[], cost=[], cost_more=0, requires_more=0,
                            requires=[{"parts": line, "text": srv.parts_text(line), "is_or": 0} for line in lines]))
        return out

    def entry(key, heading, things, note=None):
        e = {"key": key, "heading": heading, "total": len(things), "rows": rows(things),
             "member_types": sorted({t["type"] for t in things}), "rel": None, "paths": [], "direction": "in",
             "requires_label": "Unlock criteria"}
        if note:
            e["note"] = note
        return e
    out = [entry(step_key(s["n"]),
                 "Shown during step %d" % s["n"] if s["n"] else "Shown during the quest",
                 s["things"], '"%s"' % s["description"] if s["description"] else None)
           for s in g["during"]]
    if g["after"]:
        out.append(entry("after", "After the quest", g["after"]))
    return out


def _amount(v):
    return _srv().fmt_qty(v)


def reward_lines(uid):
    """The quest's rewards, a line each: items, then currencies, then the reward text the data gives."""
    srv = _srv()
    lines = []
    for r in srv.q(f"""SELECT {srv.SUMMARY}, s.qty_min, s.qty_max FROM item_sources s JOIN objects o ON o.uid=s.item_uid
                       WHERE s.source_uid=? AND s.method='quest_reward' ORDER BY s.id""", uid):
        qty = _amount(r["qty_min"]) + (f" to {_amount(r['qty_max'])}" if r["qty_max"] not in (None, r["qty_min"]) else "")
        lines.append([{"t": qty + " × "}, srv.part_obj(r)])
    for c in srv.q("""SELECT c.currency_uid, c.qty_min, o.name, o.type, o.id FROM currency_amounts c
                      JOIN objects o ON o.uid=c.currency_uid
                      WHERE c.object_uid=? AND c.role='produce' AND c.detail LIKE 'Rewards.%' ORDER BY c.id""", uid):
        lines.append([{"t": _amount(c["qty_min"]) + " "}, {"t": c["name"], "uid": c["currency_uid"], "type": c["type"], "id": c["id"]}])
    raw = json.loads(srv.q1("SELECT json FROM objects WHERE uid=?", uid)["json"])
    custom = (raw.get("Rewards") or {}).get("CustomRewards")
    if isinstance(custom, str):
        lines += [[{"t": line.strip()}] for line in details.plain_text(custom).split("\n") if line.strip()]
    return lines


def gate_lines(uid, groups, anchor, step_of=None):
    """A gate cell: its things when there are few, else how many, linking to the quest page's list."""
    srv = _srv()
    things = []
    for g in groups:
        for t in g["things"]:
            if t["uid"] not in [x[0]["uid"] for x in things]:
                things.append((t, step_of(g) if step_of else None))
    if not things:
        return None
    if len(things) <= SHORT:
        # Two things of one name (a combat area and its monster) are told apart by their kind.
        names = [t["name"] for t, _ in things]
        kind = lambda t: [{"t": f" ({labels.type_label(t['type']).lower()})"}] if names.count(t["name"]) > 1 else []
        return [[srv.part_obj(t)] + kind(t) + ([{"t": f", step {n}"}] if n else []) for t, n in things]
    return [[{"t": f"{len(things):,} things", "uid": uid, "hash": anchor}]]


def characters(uid):
    """The characters who speak in the quest's dialogue, in the order they first speak."""
    srv = _srv()
    rows = srv.q(f"""SELECT {srv.SUMMARY} FROM edges e JOIN objects o ON o.uid=e.dst_uid
                     WHERE e.src_uid=? AND e.rel='Npc' AND o.type='NPC' AND o.id NOT IN {NOT_CHARACTERS}
                     GROUP BY o.uid ORDER BY min(e.id)""", uid)
    parts = []
    for i, r in enumerate(rows):
        parts += ([{"t": ", "}] if i else []) + [srv.part_obj(r)]
    return [parts] if parts else None


def table():
    """The quest table: a row per in-game quest, in the Quests system's order."""
    srv = _srv()
    rows = []
    for uid in order(srv.q):
        g = gates(uid)
        cat = srv.q1(f"""SELECT {srv.SUMMARY} FROM edges e JOIN objects o ON o.uid=e.dst_uid
                         WHERE e.src_uid=? AND e.rel='Category' AND e.path='.Category'""", uid)
        during = gate_lines(uid, g["during"], "gates-" + step_key(g["during"][0]["n"]) if g["during"] else None,
                            step_of=lambda s: s["n"])
        after = gate_lines(uid, [{"things": g["after"]}], "gates-after")
        rewards, speakers = reward_lines(uid), characters(uid)
        cells = {"category": {"text": cat["name"], "thing": cat} if cat else None,
                 "criteria": {"lines": srv.unlock_criteria(uid, ENTITY)["lines"]},
                 "rewards": {"lines": rewards} if rewards else None,
                 "during": {"lines": during} if during else None,
                 "after": {"lines": after} if after else None,
                 "characters": {"lines": speakers} if speakers else None}
        rows.append({"thing": srv.summary(uid), "cells": {k: v for k, v in cells.items() if v}})
    return {"key": "quests", "title": "Quests", "noun": "Quest", "type": "Quest", "owner": ENTITY,
            "owner_name": srv.entity_name(ENTITY), "count": len(rows), "basis": "quests", "section": True,
            "standalone": True, "lead": LEAD,
            "columns": [{"key": k, "label": label, "kind": kind, "num": False}
                        for k, label, kind in COLUMNS if any(k in r["cells"] for r in rows)],
            "rows": rows}
