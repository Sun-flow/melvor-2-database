"""Requirements as data, read from the tags table and its relation metadata.

Every row of the requirements table has one tag (m2db.tags: rel unlocked_by.*, shown_when.* or
feature_needs.*, src_table "requirements", src_id the row's id). This module reads a requirement
from that tag, its tag_details, its relation's row in relations, the vocab and facts tables and the
tags of the things it names (constellation, level_cap), and gives it as data:

    {"tag_id", "rel", "kind", "mode", "type", "field", "json_path", "list_no", "is_or",
     "entity", "entity_name", "level", "value", "target", "text",
     and where they apply: "statistic", "verb", "step", "count", "constellation", "level_cap"}

`kind` is the relation's second word (level, statistic, quest_step, ...), `mode` its first word's
drawing mode (unlock, shown, feature: relations.display). `level` is the value of a level relation,
`value` the value of a count or quantity relation, `step` a quest step counted from 1 (the game's
Step counts from 0), `count` the techniques an AgilityNumTechniquesLevel requirement asks for,
`level_cap` the cap a level is drawn against: the skill level cap fact for a skill, the
technique's own level_cap tag for a technique. `text` is the requirement in words, one sentence.

or_group() gives the "or" run a requirement is in. The game's lists carry only IsOr, which joins a
row to the one before it; a run is a row and the rows flagged "or" straight after it.

Everything is loaded once per database (load()), so a page can ask for thousands of requirements.
"""
from __future__ import annotations

import json
import os
import re
import threading

# Requirement lines. Keyed by the requirement's Statistic, a Statistic suffix, or its Type.
# {target} is the thing the row names, {entity} its skill or system, {n} "N times" or "once",
# {count} "N tasks", {level} the level, {amount} the value as a quantity, {NumTechniques} the
# number of techniques. A phrase is used only when every placeholder in it can be filled.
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
    # Each of the techniques at the level or higher: the owner's reading (4 December 2026).
    "AgilityNumTechniquesLevel": "{NumTechniques} {entity} techniques at level {level} or higher",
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
MODES = {"unlocked_by": "unlock", "shown_when": "shown", "feature_needs": "feature"}
# A run's grouping: key -> (origin, basis). The game's data gives each row only IsOr, with no
# nesting or operator.
GROUPINGS = {
    "whole_list": ("game", "every row of the list is in the run: any one of them"),
    "all_then_one": ("owner", "the rows before the run are all needed, then any one of the run: the owner's reading "
                              "on 4 December 2026; the game's data carries only an or flag per row"),
    "not_stated": ("explorer", "the list has other rows joined by \"and\" after the run; the data does not say whether "
                               "the \"or\" binds only the rows of the run or the rows after them too"),
    "no_partner": ("game", "flagged or in the data, with no other requirement in its list"),
}


_lock = threading.Lock()
_loaded = {}


def _srv():
    from . import server
    return server


def _int(v):
    """A whole number stored as REAL, as an int."""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def times(v):
    if v is None:
        return ""
    n = int(v) if float(v).is_integer() else v
    return "once" if n == 1 else f"{n:,} times" if isinstance(n, int) else f"{n} times"


def split_id(ref):
    """'MelvorBase:IridanMajor2' -> 'Iridan Major 2': a readable form of an id that names no known object."""
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z])", " ", ref.split(":")[-1])


class Catalogue:
    """The requirement tags of one database and what they name, loaded at once."""

    def __init__(self):
        srv = _srv()
        q = srv.q
        self.rels = {}
        for r in q("SELECT * FROM relations WHERE family='requirement'"):
            r["display"] = json.loads(r["display"]) if r["display"] else None
            self.rels[r["rel"]] = r
        self.tags = {t["id"]: t for t in q("""SELECT id, uid, rel, target_uid, target_entity, value, qualifier,
                                                     list_no, is_or, src_id, json_path FROM tags
                                              WHERE src_table='requirements' ORDER BY id""")}
        self.by_src = {t["src_id"]: t for t in self.tags.values()}
        self.details = {}
        for d in q("""SELECT d.tag_id, d.key, d.value, d.value_text FROM tag_details d
                      JOIN tags t ON t.id=d.tag_id WHERE t.src_table='requirements'"""):
            self.details.setdefault(d["tag_id"], {})[d["key"]] = d["value_text"] if d["value"] is None else _int(d["value"])
        self.verbs = {r["key"]: r["word"] for r in q("SELECT key, word FROM vocab WHERE kind='statistic_verb'")}
        self.facts = {r["key"]: _int(r["value"]) for r in q("SELECT key, value FROM facts WHERE subject IS NULL")}
        self.summaries = {r["uid"]: r for r in q(f"SELECT {srv.SUMMARY} FROM objects o")}
        self.entities = {r["id"]: r for r in q("SELECT id, name, is_skill FROM entities")}
        self.constellations = {}
        for r in q("SELECT uid, target_uid FROM tags WHERE rel='constellation' ORDER BY target_in_game DESC, id"):
            self.constellations.setdefault(r["uid"], r["target_uid"])
        self.level_caps = {r["uid"]: _int(r["value"]) for r in q("SELECT uid, value FROM tags WHERE rel='level_cap'")}
        self.lists = {}
        for t in self.tags.values():
            self.lists.setdefault((t["uid"], t["list_no"]), []).append(t)
        self._steps, self._reqs, self._words, self._groups, self._runs = {}, {}, {}, None, None

    # --- What a tag names -------------------------------------------------------------------------
    def summary(self, uid):
        return self.summaries.get(uid) if uid is not None else None

    def entity_name(self, eid):
        if not eid:
            return None
        e = self.entities.get(eid)
        return e["name"] if e else eid.split(":")[-1]

    def part_ent(self, eid):
        e = self.entities.get(eid) if eid else None
        return {"t": e["name"], "entity": eid} if e else {"t": (eid or "").split(":")[-1]}

    def quest_step_parts(self, quest_uid, step):
        """', step 2: "<the step's journal description>"' for a quest's step, counted from 1 as the
        quest's page counts them. None if the row names no step or the quest has no such step."""
        if quest_uid is None or not isinstance(step, int):
            return None
        if quest_uid not in self._steps:
            row = _srv().q1("SELECT json FROM objects WHERE uid=?", quest_uid)
            self._steps[quest_uid] = (json.loads(row["json"]).get("Steps") or []) if row else []
        steps = self._steps[quest_uid]
        if not 0 <= step < len(steps):
            return None
        from . import details
        desc = details.plain_text((steps[step] or {}).get("Description"))
        return [{"t": f", step {step + 1}" + (f': "{desc}"' if desc else "")}]

    # --- A requirement ----------------------------------------------------------------------------
    def fact(self, tag):
        """The fields a requirement's words and data are made from, read from its tag."""
        rel = self.rels[tag["rel"]]
        det = self.details.get(tag["id"], {})
        vk, v = rel["value_kind"], tag["value"]
        kind = tag["rel"].split(".", 1)[1]
        return {"type": det.get("type"), "entity": tag["target_entity"], "target_uid": tag["target_uid"],
                "target": self.summary(tag["target_uid"]), "target_ref": det.get("target_ref"),
                "level": _int(v) if vk == "level" else None,
                "value": v if vk in ("count", "quantity") else None,
                "step": _int(v) if vk == "step" else None,
                "statistic": det.get("statistic"), "techniques": det.get("techniques"),
                "constellation": self.summary(self.constellations.get(tag["target_uid"]))
                if kind == "astrology_node" else None}

    def words_of_tag(self, tag_id):
        if tag_id not in self._words:
            self._words[tag_id] = phrase(self.fact(self.tags[tag_id]), self)
        return self._words[tag_id]

    def req_of_tag(self, tag_id):
        if tag_id in self._reqs:
            return self._reqs[tag_id]
        tag = self.tags[tag_id]
        f = self.fact(tag)
        prefix, kind = tag["rel"].split(".", 1)
        out = {"tag_id": tag_id, "rel": tag["rel"], "kind": kind, "mode": MODES[prefix], "type": f["type"],
               "field": tag["qualifier"], "json_path": tag["json_path"], "list_no": tag["list_no"],
               "is_or": bool(tag["is_or"]),
               "entity": f["entity"], "entity_name": self.entity_name(f["entity"]), "level": f["level"],
               "value": f["value"], "target": f["target"],
               "text": _srv().parts_text(self.words_of_tag(tag_id))}
        if f["statistic"]:
            out["statistic"] = f["statistic"]
            out["verb"] = self.verbs.get(f["statistic"])
        if f["step"] is not None:
            out["step"] = f["step"] + 1
        det = self.details.get(tag_id, {})
        for key in ("quest_task", "goal_id"):
            if det.get(key) is not None:
                out[key] = det[key]
        if f["techniques"] is not None:
            out["count"] = f["techniques"]
        if f["constellation"]:
            out["constellation"] = f["constellation"]
        if kind == "level" and (self.entities.get(f["entity"]) or {}).get("is_skill"):
            out["level_cap"] = self.facts.get("skill_level_cap")
        elif kind == "technique" and f["target_uid"] is not None:
            out["level_cap"] = self.level_caps.get(f["target_uid"])
        out["group_key"] = self.group_key(tag_id)
        same_as, rows = self.same_words(tag_id)
        if same_as is not None:
            out["same_as"] = same_as
        elif rows > 1:
            out["rows"] = rows
        self._reqs[tag_id] = out
        return out

    # --- Or runs ----------------------------------------------------------------------------------
    def run_of_tag(self, tag_id):
        """The run a tag is in, as (run tags, the list's tags): every tag is in one run, of one tag
        where no "or" joins it to another."""
        if self._runs is None:
            self._runs = {}
            for rows in self.lists.values():
                runs = []
                for i, t in enumerate(rows):
                    if t["is_or"] and runs and i > 0:
                        runs[-1].append(t)
                    else:
                        runs.append([t])
                for run in runs:
                    for t in run:
                        self._runs[t["id"]] = (run, rows)
        return self._runs[tag_id]

    def group_key(self, tag_id):
        """Requirements of one run with the same group_key are alternatives drawn in one pill: the
        run's first tag id, the relation and, where the pill's lead shows the skill, the skill.
        A requirement whose relation draws each alternative on its own has its tag id as its key."""
        tag = self.tags[tag_id]
        d = self.rels[tag["rel"]]["display"] or {}
        run, _ = self.run_of_tag(tag_id)
        if len(run) < 2 or d.get("alternatives") != "one_pill":
            return f"t{tag_id}"
        ent = tag["target_entity"] if d.get("lead_picture") == "entity" and tag["target_entity"] else ""
        return f"r{run[0]['id']}:{tag['rel']}" + (f":{ent}" if ent else "")

    def same_words(self, tag_id):
        """(the tag id of an earlier requirement of its run worded the same, or None; how many rows of
        the run are worded as this one, for the first of them)."""
        run, _ = self.run_of_tag(tag_id)
        text = _srv().parts_text(self.words_of_tag(tag_id))
        same = [t["id"] for t in run if _srv().parts_text(self.words_of_tag(t["id"])) == text]
        return (same[0] if same[0] != tag_id else None), len(same)

    def group_of_tag(self, tag_id):
        if self._groups is None:
            self._groups = {}
        if tag_id not in self._groups:
            run, rows = self.run_of_tag(tag_id)
            g = None
            if len(run) >= 2 or run[0]["is_or"]:
                ids = [t["id"] for t in rows]
                last_of_run = ids.index(run[-1]["id"])
                grouping = ("no_partner" if run[0]["is_or"] else "whole_list" if len(run) == len(rows)
                            else "all_then_one" if last_of_run == len(rows) - 1 else "not_stated")
                g = {"list_no": run[0]["list_no"], "field": run[0]["qualifier"], "grouping": grouping,
                     "list_size": len(rows), "members": [self.req_of_tag(t["id"]) for t in run]}
            for t in run:
                self._groups[t["id"]] = g
        return self._groups.get(tag_id)


def load():
    """The catalogue of the database server.DB_PATH names, loaded on first use and again when the file changes."""
    path = _srv().DB_PATH
    key = (path, os.path.getmtime(path) if path and os.path.isfile(path) else None)
    c = _loaded.get(key)
    if c is None:
        with _lock:
            c = _loaded.get(key)
            if c is None:
                _loaded.clear()
                c = _loaded[key] = Catalogue()
    return c


def of(requirement_id):
    """The requirement (a row of the requirements table, by id) as data."""
    c = load()
    return c.req_of_tag(c.by_src[requirement_id]["id"])


# The fields a pill is drawn from (site/src/lib/req-shape.ts drawingOf), for a requirement shown
# alone in a table cell: no list place, field or json_path.
BRIEF_KEYS = ("tag_id", "rel", "entity", "entity_name", "level", "level_cap", "value", "target", "text", "verb", "step",
              "count", "constellation")


# The fields a list of pills reads (site/src/lib/req-shape.ts arrange, ReqList): the drawing's,
# the run's and Data view's.
DRAWN_KEYS = BRIEF_KEYS + ("is_or", "group_key", "same_as", "rows", "field", "json_path")


def drawn(req):
    """A requirement (of()) with only the fields a list of pills reads (DRAWN_KEYS)."""
    return {k: req[k] for k in DRAWN_KEYS if req.get(k) is not None}


def brief_of_tag(tag_id):
    """A requirement as the fields its pill is drawn from (BRIEF_KEYS), by its tag id."""
    full = load().req_of_tag(tag_id)
    return {k: full[k] for k in BRIEF_KEYS if full.get(k) is not None}


def brief(requirement_id):
    """brief_of_tag() by the requirements row's id."""
    c = load()
    return brief_of_tag(c.by_src[requirement_id]["id"])


def words(requirement_id):
    """The requirement in words, as linkable parts."""
    c = load()
    return c.words_of_tag(c.by_src[requirement_id]["id"])


def words_of_tag(tag_id):
    return load().words_of_tag(tag_id)


def or_group(requirement_id):
    """The "or" run the requirement is in: {list_no, field, grouping, list_size, members}, members as
    data in list order; grouping is a key of GROUPINGS. None if no row of its run is flagged "or"."""
    c = load()
    return c.group_of_tag(c.by_src[requirement_id]["id"])


def slim_group(group, present):
    """An or_group as exported: members as tag ids, in list order, and the full requirement (of())
    of each member whose tag id is not in `present` (the requirements the same list carries) as
    partners. A list that carries every member has no partners."""
    out = {k: v for k, v in group.items() if k != "members"}
    out["members"] = [m["tag_id"] for m in group["members"]]
    partners = [m for m in group["members"] if m["tag_id"] not in present]
    if partners:
        out["partners"] = partners
    return out


def slim_lines(lines):
    """Lines that each carry "req" (of()) and, in a run, the full "or_group": each group made
    slim_group against the lines of the same list. Returns the lines."""
    present = {line["req"]["tag_id"] for line in lines if line.get("req")}
    for line in lines:
        if line.get("or_group"):
            line["or_group"] = slim_group(line["or_group"], present)
    return lines


def fact_of_row(r):
    """The fields of phrase() read straight from a requirements row, for checking the tags against."""
    from . import tags
    c = load()
    data = json.loads(r["data"]) if isinstance(r["data"], str) else (r["data"] or {})
    stat = data.get("Statistic") if isinstance(data.get("Statistic"), str) else None
    return {"type": r["type"], "entity": r["entity"], "target_uid": r["target_uid"], "target": c.summary(r["target_uid"]),
            "target_ref": tags.unresolved_ref(data) if r["target_uid"] is None else None,
            "level": r["level"], "value": r["value"], "step": data.get("Step") if r["type"] in TYPE_STEPS else None,
            "statistic": stat, "techniques": data.get("NumTechniques") if r["type"] == "AgilityNumTechniquesLevel" else None,
            "constellation": c.summary(c.constellations.get(r["target_uid"]))
            if r["type"] == "AstrologyMajorNodeUnlocked" else None}


TYPE_STEPS = ("QuestStepActive", "QuestTaskGoalActive")


def phrase(f, c):
    """A requirement (fact()) as a plain line of linkable parts."""
    srv = _srv()
    tidy, part_obj = srv.tidy, srv.part_obj
    tgt, ent = f["target"], f["entity"]
    if f["type"] == "Level" and ent:
        return tidy([c.part_ent(ent), {"t": f" level {f['level']}"}])
    stat = (f["statistic"] or "").split(":")[-1]
    value = f["value"]
    # the thing the row names: a link when it is known, else its id made readable
    target = part_obj(tgt) if tgt else ({"t": split_id(f["target_ref"])} if f["target_ref"] else None)

    def fill(name):
        if name == "target":
            return target
        if name == "entity":
            return c.part_ent(ent) if ent else None
        if name == "n":
            return {"t": times(value)} if value is not None else None
        if name == "count":
            return None if value is None else {"t": f"{int(value):,} task" + ("" if value == 1 else "s")}
        if name == "level":
            return {"t": str(f["level"])} if f["level"] is not None else None
        if name == "amount":
            return {"t": srv.fmt_qty(value)} if value is not None else None
        if name == "step":
            return c.quest_step_parts(f["target_uid"], f["step"])
        if name == "constellation":
            return part_obj(f["constellation"]) if f["constellation"] else None
        if name == "NumTechniques":
            v = f["techniques"]
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return {"t": f"{int(v):,}" if float(v).is_integer() else f"{v:g}"}
        return None

    candidates = [STATISTIC_PHRASES.get(stat)]
    candidates += [p for suffix, p in STATISTIC_SUFFIX_PHRASES.items() if stat.endswith(suffix)]
    by_type = TYPE_PHRASES.get(f["type"])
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
        if f["type"] == "ShopPurchase" and value and value > 1:
            parts.append({"t": f" {times(value)}"})
        return tidy(parts)
    # No phrase for this kind of requirement: its own name in words, then what it names.
    said = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", stat or f["type"]).lower().capitalize()
    parts = [{"t": said + (": " if (target or ent) else "")}]
    if target:
        parts.append(target)
    elif ent:
        parts.append(c.part_ent(ent))
    if f["level"] is not None:
        parts.append({"t": f" level {f['level']}"})
    if value is not None and value != 1:
        parts.append({"t": f" × {int(value):,}" if float(value).is_integer() else f" × {value}"})
    return tidy(parts)


def catalogue():
    """relations.json: every relation with its metadata, the vocabulary and the facts, for the site to draw from."""
    srv = _srv()
    rels = srv.q("SELECT * FROM relations ORDER BY rowid")
    for r in rels:
        r["display"] = json.loads(r["display"]) if r["display"] else None
    from . import tags
    return {"relations": rels,
            "icons": [{"key": k, "word": w} for k, w in tags.LEAD_ICONS.items()],
            "words": tags.DISPLAY_WORDS,
            "origins": tags.ORIGIN_WORDS,
            "vocab": srv.q("SELECT * FROM vocab ORDER BY kind, key"),
            "statistics_without_verb": [{"key": k, "basis": v} for k, v in sorted(_no_verb().items())],
            "facts": srv.q("SELECT * FROM facts ORDER BY key, subject"),
            "detail_keys": [{"key": k, "basis": v} for k, v in _detail_keys().items()],
            "groupings": [{"key": k, "origin": o, "basis": b} for k, (o, b) in GROUPINGS.items()],
            "category_rules": [{"key": k, "family": f, "origin": o, "basis": b}
                               for k, (f, o, b) in _category_rules().items()]}


def _category_rules():
    from . import categories
    return categories.EXPLORER_RULES


def _no_verb():
    from . import tags
    return tags.STATISTICS_WITHOUT_VERB


def _detail_keys():
    """The tag_details keys of requirement tags (m2db.tags) and of goal tags (m2db.goals)."""
    from . import goals, tags
    return {**tags.DETAIL_KEYS, **{k: v for k, v in goals.DETAIL_KEYS.items() if k not in tags.DETAIL_KEYS}}
