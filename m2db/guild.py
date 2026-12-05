"""The Mastery Guild and pets, per skill and per page.

- `skill_guild(eid)`: for a skill's page, its guild ranks in order with what each gives and
  unlocks, its tasks counted by difficulty and listed, and its pets.
- `page_extras(o)`: for a task's page, its difficulty and the chain its LinkedTask links make;
  for a pet's page, the skill its trigger names; for a guild bonus's page, whether the game's
  data gives a reward yet.

How a task or pet is tied to a skill comes from the data only: first the skill's own
EntityConfig list that names it, then the skill its goal or trigger names. A task tied by
neither is not tied to a skill; the build's guess from the start of a task's id is not used.
How base points become a task's points, what a rank's percentage is a percentage of, and how
a pet's scale factor becomes a chance are in the game's code, not its data, so none is stated.
"""
from __future__ import annotations

import json
import re

from . import details

TASK, RANK, BONUS, CATEGORY, PET = ("MasteryGuildTask", "MasteryGuildRank", "MasteryGuildBonus",
                                    "MasteryGuildCategory", "Pet")
GOAL_KEYS = ("Goal", "ConditionGoal", "TriggerGoal")
TIE_LISTED = "listed"   # the skill's EntityConfig list names it
TIE_GOAL = "goal"       # worked out: its goal (a task) or trigger (a pet) names the skill
TIE_TEXT = {
    TIE_LISTED: "The skill's own list in the game's data names it.",
    TIE_GOAL: "Worked out: no skill's list names it, but its goal names this skill.",
}
PET_TIE_TEXT = {
    TIE_LISTED: "The skill's own list in the game's data names it.",
    TIE_GOAL: "Worked out: no skill's list names it, but its trigger names this skill's experience.",
}
NO_REWARD = "The game's data gives no reward for this rank yet."
# The note under a skill's ranks, where they have points (rank_points, the owner's reading).
RANK_POINTS_NOTE = ("Each rank needs a share of all the points the skill's tasks in the game give, as the owner reads the "
                    "game. The total adds up each task's base points; a rank's points are its share of the total, "
                    "rounded up. Checked against the game's Mastery Guild screen for Firemaking, Woodcutting and "
                    "Fishing on 4 December 2026 and Prayer on 5 December 2026, from the owner's screenshots; not read from the "
                    "game's files.")
# The game's own placeholder for a reward still to come, in any case, with or without words after it.
SOON = re.compile(r"^\W*coming soon\W*|\(\s*coming soon\s*\)\W*|^another bonus coming soon\W*$", re.I)
IMAGE_TAG = re.compile(r"\[img[^\]]*\].*?\[/img\]", re.I | re.S)

_cache: dict = {}


def _srv():
    from . import server
    return server


def _loaded(name, build):
    key = (_srv().DB_PATH, name)
    if key not in _cache:
        _cache[key] = build()
    return _cache[key]


def _brief(row):
    """The fields a link to a thing needs."""
    return {"uid": row["uid"], "name": row["name"], "type": row["type"], "id": row["id"],
            "registered": row["in_game"]}


# ---------------------------------------------------------------- lookups, built once

def _entity_names():
    return {r["id"]: r["name"] for r in _srv().q("SELECT id, name, is_skill FROM entities")}


def _listed():
    """{uid: skill} for guild ranks, bonuses, tasks and pets named by exactly one skill's EntityConfig list."""
    rows = _srv().q(f"""SELECT m.object_uid, m.entity FROM entity_members m JOIN objects o ON o.uid=m.object_uid
                        WHERE o.type IN ('{TASK}','{RANK}','{BONUS}','{PET}')""")
    found = {}
    for r in rows:
        found.setdefault(r["object_uid"], set()).add(r["entity"])
    return {uid: next(iter(e)) for uid, e in found.items() if len(e) == 1}


def _named_entity(nodes):
    """The one skill the {Data: {Component: {Entity}}} nodes name, or None if none or several."""
    found = set()
    for node in nodes:
        data = node.get("Data") if isinstance(node, dict) and isinstance(node.get("Data"), dict) else {}
        comp = data.get("Component") if isinstance(data.get("Component"), dict) else {}
        if isinstance(comp.get("Entity"), str):
            found.add(comp["Entity"])
    return next(iter(found)) if len(found) == 1 else None


def _categories():
    """{ref: {uid, name, type, id, base_points}} for the guild's difficulties."""
    out = {}
    for r in _srv().q(f"SELECT uid, ref, id, name, type, in_game, json FROM objects WHERE type='{CATEGORY}'"):
        raw = json.loads(r["json"])
        out[r["ref"]] = dict(_brief(r), base_points=raw.get("BasePoints"))
    return out


def _tasks():
    """Every task with its difficulty, its tie to a skill, and the links of its chain."""
    srv = _srv()
    listed = _loaded("listed", _listed)
    skills = _loaded("entities", _entity_names)
    cats = _loaded("categories", _categories)
    rows = srv.q(f"SELECT uid, ref, id, name, type, in_game, json FROM objects WHERE type='{TASK}' ORDER BY uid")
    by_uid, uid_of = {}, {}
    for r in rows:
        raw = json.loads(r["json"])
        t = _brief(r)
        t["difficulty"] = cats.get(raw.get("Category"))
        t["linked_ref"] = raw.get("LinkedTask") if isinstance(raw.get("LinkedTask"), str) else None
        skill, tie = listed.get(r["uid"]), TIE_LISTED
        if not skill:
            named = _named_entity([raw.get(k) for k in GOAL_KEYS])
            skill, tie = (named, TIE_GOAL) if named in skills else (None, None)
        t["skill"], t["tie"] = skill, tie
        by_uid[r["uid"]] = t
        uid_of[r["ref"]] = r["uid"]
    nxt = {}
    for t in by_uid.values():
        t["prev"] = uid_of.get(t["linked_ref"]) if t["linked_ref"] else None
        if t["prev"]:
            nxt.setdefault(t["prev"], []).append(t["uid"])
    for t in by_uid.values():
        t["next"] = sorted(nxt.get(t["uid"], []))
    return by_uid


def chain_of(uid):
    """The tasks a task's chain holds, first to last: each names the one before it as its LinkedTask.
    A task that names no other and is named by none is a chain of one. Branches keep the lowest uid."""
    tasks = _loaded("tasks", _tasks)
    if uid not in tasks:
        return []
    head, seen = uid, {uid}
    while tasks[head]["prev"] and tasks[head]["prev"] not in seen:
        head = tasks[head]["prev"]
        seen.add(head)
    chain, seen = [head], {head}
    while tasks[chain[-1]]["next"] and tasks[chain[-1]]["next"][0] not in seen:
        chain.append(tasks[chain[-1]]["next"][0])
        seen.add(chain[-1])
    return chain


# ---------------------------------------------------------------- what a bonus gives

def _modifier_lines(uids):
    """{uid: [{text, parts, stat_name, id}]}: the bonus sentences of each thing."""
    out = {}
    if not uids:
        return out
    marks = ",".join("?" * len(uids))
    for m in _srv().q(f"""SELECT id, object_uid, stat_name, description, description_parts FROM modifiers
                          WHERE object_uid IN ({marks}) AND description IS NOT NULL ORDER BY id""", *uids):
        out.setdefault(m["object_uid"], []).append(
            {"id": m["id"], "stat_name": m["stat_name"], "text": m["description"],
             "parts": json.loads(m["description_parts"]) if m["description_parts"] else None})
    return out


def text_lines(text):
    """The game's description of a reward, split into lines without its formatting marks, as
    (lines the game states, lines it marks as coming soon, whether a bare placeholder is there)."""
    stated, soon, placeholder = [], [], False
    for line in IMAGE_TAG.sub("", text or "").split("\n"):
        line = re.sub(r"\s{2,}", " ", details.plain_text(line)).strip()
        if not line:
            continue
        if SOON.search(line):
            rest = SOON.sub("", line).strip(" -:")
            if rest:
                soon.append(rest[:1].upper() + rest[1:])
            else:
                placeholder = True
        else:
            stated.append(line)
    return stated, soon, placeholder


def reward(bonus_row, gives):
    """What a guild bonus gives, as the data has it, and a plain note when it gives nothing yet."""
    raw = json.loads(bonus_row["json"]) if isinstance(bonus_row.get("json"), str) else bonus_row.get("json") or {}
    stated, soon, placeholder = text_lines(raw.get("CustomDescription"))
    out = {"gives": gives, "game_text": stated, "coming_soon": soon}
    if not gives and not stated:
        out["note"] = NO_REWARD + (" Its text marks one as coming soon." if soon else "")
    elif soon or placeholder:
        out["note"] = "The game's text marks more as coming soon."
    return out


# ---------------------------------------------------------------- a skill's page

def _ranks(eid):
    srv = _srv()
    from . import reverse
    listed = _loaded("listed", _listed)
    rows = [r for r in srv.q(f"SELECT uid, id, ref, name, type, in_game, json FROM objects WHERE type='{RANK}' ORDER BY uid")
            if listed.get(r["uid"]) == eid]
    if not rows:
        return []
    ranks = []
    for r in rows:
        raw = json.loads(r["json"])
        pct = raw.get("PointPercentRequired")
        ranks.append({"rank": _brief(r), "percent": pct,
                      "percent_text": details.percent(pct) if isinstance(pct, (int, float)) else None,
                      "bonus": None, "gives": [], "game_text": [], "coming_soon": [], "unlocks": [],
                      "points_required": points_required(r["uid"]), "rank_points": rank_points(r["uid"])})
    # A bonus belongs to the rank its requirement names.
    at = {x["rank"]["uid"]: x for x in ranks}
    marks = ",".join("?" * len(at))
    bonuses = srv.q(f"""SELECT r.target_uid, o.uid, o.id, o.name, o.type, o.in_game, o.json FROM requirements r
                        JOIN objects o ON o.uid=r.object_uid WHERE o.type='{BONUS}' AND r.target_uid IN ({marks})
                        ORDER BY o.uid""", *at)
    lines = _modifier_lines([b["uid"] for b in bonuses])
    for b in bonuses:
        x = at[b["target_uid"]]
        x["bonus"] = _brief(b)
        x.update(reward(b, lines.get(b["uid"], [])))
    for x in ranks:
        u = reverse.unlocks(x["rank"]["uid"]) or {"gating": [], "other": []}
        for e in u["gating"]:
            if e["thing"] and e["thing"]["type"] != BONUS:
                x["unlocks"].append({"thing": e["thing"], "label": None})
        for g in u["other"]:
            for e in g["rows"]:
                if e["thing"]:
                    x["unlocks"].append({"thing": e["thing"], "label": g["label"], "field": g["field"]})
    return ranks


def points_required(uid):
    """A rank's points_required tag as data: {tag_id, rel, value, value_kind, entity, entity_name}, or None."""
    t = _srv().q1("SELECT id, value, target_entity FROM tags WHERE uid=? AND rel='points_required'", uid)
    if not t:
        return None
    return {"tag_id": t["id"], "rel": "points_required", "value": t["value"], "value_kind": "share",
            "entity": t["target_entity"], "entity_name": _loaded("entities", _entity_names).get(t["target_entity"])}


def task_goals(uid):
    """A task's goals as data (goals.of_task), read once per task."""
    from . import goals
    return _loaded(("goals", uid), lambda: goals.of_task(uid))


def task_tags(uid):
    """The ids of a task's guild tags: {parent.category, follows_task, guild_skill: tag id}, where it has them."""
    rows = _srv().q("""SELECT rel, id FROM tags WHERE uid=? AND rel IN ('parent.category', 'follows_task', 'guild_skill')
                       ORDER BY id""", uid)
    return {r["rel"]: r["id"] for r in rows}


def _task_rows(eid):
    tasks = _loaded("tasks", _tasks)
    mine = [t for t in tasks.values() if t["skill"] == eid]
    rows = []
    for t in mine:
        chain = chain_of(t["uid"])
        d = t["difficulty"] or {}
        rows.append({"uid": t["uid"], "name": t["name"], "type": t["type"], "registered": t["registered"],
                     "difficulty": {"uid": d.get("uid"), "name": d.get("name"), "type": CATEGORY} if d else None,
                     "base_points": d.get("base_points"), "step": chain.index(t["uid"]) + 1, "steps": len(chain),
                     "tie": t["tie"], "goals": task_goals(t["uid"]), "tags": task_tags(t["uid"])})
    rows.sort(key=lambda r: (r["base_points"] if r["base_points"] is not None else 99, r["name"].lower(), r["uid"]))
    return rows


def _difficulties(rows):
    cats = sorted(_loaded("categories", _categories).values(),
                  key=lambda c: (c["base_points"] if c["base_points"] is not None else 99, c["uid"]))
    out = []
    for c in cats:
        here = [r for r in rows if r["difficulty"] and r["difficulty"]["uid"] == c["uid"]]
        out.append({"category": {k: c[k] for k in ("uid", "name", "type", "id")}, "base_points": c["base_points"],
                    "count": sum(1 for r in here if r["registered"]),
                    "not_in_game": sum(1 for r in here if not r["registered"])})
    return out


def _pets(eid):
    srv = _srv()
    listed = _loaded("listed", _listed)
    tasks = _loaded("tasks", _tasks)
    names = _loaded("entities", _entity_names)
    out = []
    for r in srv.q(f"SELECT uid, id, name, type, in_game, json FROM objects WHERE type='{PET}' ORDER BY uid"):
        raw = json.loads(r["json"])
        trig = pet_trigger(raw, names)
        skill, tie = listed.get(r["uid"]), TIE_LISTED
        if not skill and trig and trig["skill"]:
            skill, tie = trig["skill"], TIE_GOAL
        if skill != eid:
            continue
        named = srv.q(f"""SELECT DISTINCT e.src_uid FROM edges e JOIN objects s ON s.uid=e.src_uid
                          WHERE e.dst_uid=? AND s.type='{TASK}' ORDER BY e.src_uid""", r["uid"])
        out.append({"pet": _brief(r), "tie": tie, "tie_text": PET_TIE_TEXT[tie], "trigger": trig,
                    "description": details.plain_text(raw.get("Description")) or None,
                    "tasks": [{k: tasks[n["src_uid"]][k] for k in ("uid", "name", "type", "registered")}
                              for n in named if n["src_uid"] in tasks]})
    lines = _modifier_lines([p["pet"]["uid"] for p in out])
    for p in out:
        p["gives"] = lines.get(p["pet"]["uid"], [])
    out.sort(key=lambda p: (-p["pet"]["registered"], p["pet"]["uid"]))
    return out


def pet_trigger(raw, names=None):
    """A pet's trigger as the data states it: its kind in words, the skill it names, its scale factor."""
    names = names if names is not None else _loaded("entities", _entity_names)
    trig = raw.get("Trigger") if isinstance(raw.get("Trigger"), dict) else None
    if not trig or not trig.get("Type"):
        return None
    data = trig.get("Data") if isinstance(trig.get("Data"), dict) else {}
    skill = _named_entity([trig])
    factor = data.get("ScaleFactor")
    return {"type": trig["Type"], "text": details.words(trig["Type"]),
            "skill": skill if skill in names else None, "skill_name": names.get(skill),
            "scale_factor": factor if isinstance(factor, (int, float)) and not isinstance(factor, bool) else None,
            "chance": data.get("Chance") if isinstance(data.get("Chance"), (int, float)) else None}


def skill_guild(eid):
    """A skill's guild ranks, tasks and pets, or None if it has none of them."""
    ranks = _ranks(eid)
    rows = _task_rows(eid)
    pets = _pets(eid)
    if not (ranks or rows or pets):
        return None
    return {"ranks": ranks, "difficulties": _difficulties(rows) if rows else [], "tasks": rows,
            "points_note": RANK_POINTS_NOTE if any(x["rank_points"] for x in ranks) else None,
            "task_total": len(rows), "task_in_game": sum(1 for r in rows if r["registered"]),
            "tie_text": TIE_TEXT, "pets": pets}


# ---------------------------------------------------------------- one thing's page

def task_detail(uid):
    tasks = _loaded("tasks", _tasks)
    t = tasks.get(uid)
    if not t:
        return None
    names = _loaded("entities", _entity_names)
    d = t["difficulty"]
    chain = [{"uid": c, "name": tasks[c]["name"], "type": TASK, "registered": tasks[c]["registered"],
              "difficulty": tasks[c]["difficulty"]["name"] if tasks[c]["difficulty"] else None,
              "base_points": tasks[c]["difficulty"]["base_points"] if tasks[c]["difficulty"] else None,
              "current": c == uid} for c in chain_of(uid)]
    return {"difficulty": {k: d[k] for k in ("uid", "name", "type", "id")} if d else None,
            "base_points": d["base_points"] if d else None,
            "chain": chain if len(chain) > 1 else [],
            "skill": t["skill"], "skill_name": names.get(t["skill"]), "tie": t["tie"],
            "tie_text": TIE_TEXT.get(t["tie"]) if t["tie"] else "No skill's list names this task and its goal names no one skill, so it is not tied to a skill.",
            "goals": task_goals(uid), "tags": task_tags(uid)}


# ---------------------------------------------------------------- tags (m2db.tags)

# The guild's relations: rel -> (label, reverse label, target kind, value kind, origin, basis, display).
# A task's difficulty is its parent.category tag (its Category field); a guild bonus's reward is its
# gives_bonus tags and the rank it needs its unlocked_by.guild_rank tag.
RELATIONS = {
    "points_required": ("Points required", "Ranks of", "entity", "share", "game",
                        "a Mastery Guild rank's PointPercentRequired, a share from 0 to 1; target_entity is the skill "
                        "whose EntityConfig list names the rank. The game's data does not say what the share is of",
                        {"shape": "pill", "lead": {"icon": "guild"}, "lead_picture": "entity", "chips": [],
                         "value": {"show": "percent"}, "needs": ["value"]}),
    "rank_points": ("Points needed", "Ranks needing points", "entity", "points", "owner",
                    "the owner's reading on 4 December 2026 that a rank's PointPercentRequired is a share of the skill's "
                    "total Mastery Guild points; the total is the sum of BasePoints of the difficulty (Category) of every "
                    "task tied to the skill (guild_skill) that is in the game, from the game's data; value is the share "
                    "times the total, rounded up to a whole point. Both the total and the rounding up match the game's Mastery "
                    "Guild screen in the owner's screenshots of 4 December 2026 (build 27079290: Firemaking, Woodcutting and "
                    "Fishing), a source outside the game's files; target_entity "
                    "is the skill, tag_details share and total",
                    {"shape": "pill", "lead": {"icon": "guild"}, "lead_picture": "entity", "chips": [],
                     "value": {"show": "label", "template": "{share:percent} · {value} of {total} points"},
                     "needs": ["value", "total"]}),
    "base_points": ("Base points", "Difficulty with base points", "none", "points", "game",
                    "a Mastery Guild difficulty's (MasteryGuildCategory) BasePoints; how they become a task's points "
                    "is in the game's code, not its data",
                    {"shape": "pill", "lead": {"icon": "guild"}, "chips": [],
                     "value": {"show": "label", "template": "{value} base points"}, "needs": ["value"]}),
    "follows_task": ("Follows", "Followed by", "thing", None, "game",
                     "a Mastery Guild task's LinkedTask: the task before it in its chain",
                     {"shape": "pill", "lead": {"word": "after"}, "chips": ["target"], "needs": ["target"]}),
    "guild_skill": ("Guild task of", "Guild tasks", "entity", None, "explorer",
                    "guild._tasks: the skill whose EntityConfig list names the task (qualifier 'listed'), else the one "
                    "skill its goals' Data.Component names (qualifier 'goal'); a task tied by neither has no row",
                    {"shape": "pill", "lead": {"icon": "guild"}, "lead_picture": "entity", "chips": [], "needs": []}),
}


def tag_guild(q, w):
    """Write the guild's tags (Writer w): ranks' points, difficulties' base points, tasks' chains and skills."""
    listed = {}
    for r in q(f"""SELECT m.object_uid, m.entity FROM entity_members m JOIN objects o ON o.uid=m.object_uid
                   WHERE o.type IN ('{TASK}','{RANK}') ORDER BY m.rowid"""):
        listed.setdefault(r["object_uid"], set()).add(r["entity"])
    listed = {uid: next(iter(e)) for uid, e in listed.items() if len(e) == 1}
    skills = {r["id"] for r in q("SELECT id FROM entities")}
    for r in q(f"SELECT uid, json, json_path FROM objects WHERE type='{RANK}' ORDER BY uid"):
        pct = json.loads(r["json"]).get("PointPercentRequired")
        if isinstance(pct, (int, float)) and not isinstance(pct, bool) and r["uid"] in listed:
            w.add(r["uid"], "points_required", "objects", r["uid"], f"{r['json_path']}.PointPercentRequired",
                  target_entity=listed[r["uid"]], value=pct)
    for r in q(f"SELECT uid, json, json_path FROM objects WHERE type='{CATEGORY}' ORDER BY uid"):
        pts = json.loads(r["json"]).get("BasePoints")
        if isinstance(pts, (int, float)) and not isinstance(pts, bool):
            w.add(r["uid"], "base_points", "objects", r["uid"], f"{r['json_path']}.BasePoints", value=pts)
    tasks = q(f"SELECT uid, json, json_path FROM objects WHERE type='{TASK}' ORDER BY uid")
    for e in q(f"""SELECT e.id, e.src_uid, e.dst_uid, e.json_path FROM edges e JOIN objects o ON o.uid=e.src_uid
                   WHERE o.type='{TASK}' AND e.path='.LinkedTask' ORDER BY e.id"""):
        w.add(e["src_uid"], "follows_task", "edges", e["id"], e["json_path"], target_uid=e["dst_uid"])
    for r in tasks:
        skill, tie = listed.get(r["uid"]), TIE_LISTED
        if not skill:
            raw = json.loads(r["json"])
            named = _named_entity([raw.get(k) for k in GOAL_KEYS])
            skill, tie = (named, TIE_GOAL) if named in skills else (None, None)
        if skill:
            w.add(r["uid"], "guild_skill", "objects", r["uid"], r["json_path"], target_entity=skill, qualifier=tie)


def rank_point_totals(q, rows):
    """{skill: (total points, tasks counted)}: the BasePoints of each in-game task's difficulty, summed
    over the tasks tied to the skill. `rows` are the tags written so far (Writer.rows), whose
    guild_skill tags tie a task to its skill."""
    base = {r["ref"]: json.loads(r["json"]).get("BasePoints")
            for r in q(f"SELECT ref, json FROM objects WHERE type='{CATEGORY}'")}
    tasks = {r["uid"]: json.loads(r["json"]).get("Category")
             for r in q(f"SELECT uid, json FROM objects WHERE type='{TASK}' AND in_game=1")}
    out = {}
    for row in rows:
        uid, rel, skill = row[1], row[2], row[4]
        if rel != "guild_skill" or uid not in tasks:
            continue
        pts = base.get(tasks[uid])
        if isinstance(pts, (int, float)) and not isinstance(pts, bool):
            total, n = out.get(skill, (0, 0))
            out[skill] = (total + pts, n + 1)
    return out


def tag_rank_points(q, w):
    """Write each rank's rank_points tag (Writer w): its share of the skill's total points, rounded up
    (as the game's Mastery Guild screen shows). Written after every other tag, so those keep their ids."""
    import math
    totals = rank_point_totals(q, w.rows)
    for row in [r for r in w.rows if r[2] == "points_required"]:
        uid, skill, share, path = row[1], row[4], row[6], row[15]
        total = (totals.get(skill) or (None, 0))[0]
        if total:
            w.add(uid, "rank_points", "objects", uid, path, target_entity=skill,
                  value=math.ceil(round(share * total, 9)), details={"share": share, "total": total})


def rank_points(uid):
    """A rank's rank_points tag as data: {tag_id, rel, value, share, total, entity, entity_name}, or None."""
    t = _srv().q1("SELECT id, value, target_entity FROM tags WHERE uid=? AND rel='rank_points'", uid)
    if not t:
        return None
    det = {d["key"]: d["value"] for d in _srv().q("SELECT key, value FROM tag_details WHERE tag_id=?", t["id"])}
    v = t["value"]
    return {"tag_id": t["id"], "rel": "rank_points", "value": int(v) if float(v).is_integer() else v, "share": det.get("share"),
            "total": int(det["total"]) if det.get("total") is not None else None, "entity": t["target_entity"],
            "entity_name": _loaded("entities", _entity_names).get(t["target_entity"])}


def page_extras(o):
    """The guild's part of one thing's page, under the key "guild", only for guild things and pets."""
    if o["type"] == TASK:
        detail = task_detail(o["uid"])
        return {"guild": dict(detail, kind="task")} if detail else {}
    if o["type"] == PET:
        trig = pet_trigger(o["json"])
        return {"guild": {"kind": "pet", "trigger": trig}} if trig else {}
    if o["type"] == BONUS:
        lines = _modifier_lines([o["uid"]]).get(o["uid"], [])
        return {"guild": dict(reward(o, lines), kind="bonus")}
    return {}
