"""Combat stats, monster levels, healing, experience and time as tags.

m2db.tags calls tag_figures() at the end of its build. The figures are the ones the stat blocks
(combat.stat_block), the comparisons (compare.stat_cells, monster levels, food healing) and the
by-level table (server.api_skill_progression: experience and time) show, each a tag:

    stat               a thing's combat stat: target the CombatStat, value its Value
    power_rating       a PowerRatings entry: target the damage type, value its Value
    protection_rating  a ProtectionRatings entry: target the damage type, value its Value
    number_format      a CombatStat's NumberFormat: how the game writes the stat (its unit)
    enemy_level        a monster's level in a combat skill: target_text the skill's name, value the level
    heals              a food item's BaseHealing
    experience         an experience field: qualifier the field, value the figure
    interval           a time field in milliseconds: qualifier the field; a shortest and longest
                       time is one tag, value the shortest and value_max the longest

The game's data states no mastery experience, so none is tagged.
"""
from __future__ import annotations

import json

# A {Stats, PowerRatings, ProtectionRatings} node, where the stat blocks (combat.stat_block) and the
# comparisons (compare.stat_cells) read one: (thing type, path of the node in the thing's data).
STAT_NODES = (("Item", ".Capabilities['MelvorBase:Equipment'].Stats", ("Capabilities", "MelvorBase:Equipment", "Stats")),
              ("Enemy", ".Stats", ("Stats",)), ("MagicSpell", ".Stats", ("Stats",)))
# Experience fields (details.FACTS kind n, label "... XP"): the figure as the data states it.
XP_FIELDS = ("BaseExperience", "BaseTechniqueExperience", "BaseSurveyingExperience", "BaseJournalTrackingExperience",
             "BaseJournalTrappingExperience")
# Time fields (details.FACTS kind ms), one tag each; a shortest and longest time is one tag, value
# the shortest and value_max the longest, qualifier "<shortest field>/<longest field>".
INTERVAL_FIELDS = ("BaseInterval", "BasePreparingInterval", "BaseHeatingInterval", "BaseStirringInterval",
                   "BaseBottlingInterval", "GrownInterval", "RegrowInterval", "BaseVariantInterval", "ProductInterval",
                   "LifespanInterval", "BaseSurveyInterval", "ProcInterval")
INTERVAL_PAIRS = (("BaseMinInterval", "BaseMaxInterval"), ("BaseMinTrackInterval", "BaseMaxTrackInterval"),
                  ("BaseMinTrapInterval", "BaseMaxTrapInterval"))
RELATIONS = {
    "stat": ("Combat stat", "Things with this stat", "thing", "stat", "game",
             "a Stats entry {Stat, Value} of an item's Capabilities.Equipment.Stats, a monster's Stats or a spell's "
             "Stats: the target is the CombatStat, value its Value as the data states it; the stat's number_format "
             "tag says how the game writes it"),
    "power_rating": ("Power rating", "Power ratings", "thing", "rating", "game",
                     "a PowerRatings entry {DamageType, Value} of the same node: the target is the damage type"),
    "protection_rating": ("Protection rating", "Protection ratings", "thing", "rating", "game",
                          "a ProtectionRatings entry {DamageType, Value} of the same node: the target is the damage type"),
    "number_format": ("Number format", "Stats written this way", "text", None, "game",
                      "a combat stat's NumberFormat, as the game writes it ({0:N0} a whole number, {0:P0} a percentage, "
                      "{0:intervaltime:} a time)"),
    "enemy_level": ("Level", "Monsters with this level", "text", "level", "game",
                    "monsters.levels: a monster's level in each combat skill; target_text the skill's name as the data "
                    "writes it, value the level"),
    "heals": ("Heals", "Food that heals", "none", "healing", "game", "a food item's Capabilities.Food.BaseHealing"),
    "experience": ("XP", "XP of", "none", "xp", "game",
                   "an experience field of the thing: " + ", ".join(XP_FIELDS) + "; qualifier is the field, value the "
                   "figure. The game's data states no mastery experience"),
    "interval": ("Time", "Time of", "none", "ms", "game",
                 "a time field of the thing in milliseconds: " + ", ".join(INTERVAL_FIELDS) + "; or a shortest and "
                 "longest time (" + ", ".join("/".join(p) for p in INTERVAL_PAIRS) + "), value the shortest and value_max "
                 "the longest; qualifier is the field. A 0 is left out, as the thing's page leaves it out (the game "
                 "writes 0 for a time that does not apply)"),
}
FAMILIES = {"stat": "combat", "power_rating": "combat", "protection_rating": "combat", "number_format": "classification",
            "enemy_level": "combat", "heals": "combat", "experience": "action", "interval": "action"}


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def tag_figures(q, w):
    """Write combat stats, ratings, monster levels, healing, experience and times as tags (Writer w).
    A stat or damage type is read from the edges table by its json_path, as the build resolved it."""
    edges = {r["json_path"]: r["dst_uid"] for r in q("SELECT json_path, dst_uid FROM edges WHERE rel IN "
                                                     "('Stat', 'DamageType') ORDER BY id")}
    stats = {r["uid"] for r in q("SELECT uid FROM objects WHERE type='CombatStat'")}
    for typ, at, keys in STAT_NODES:
        for o in q("SELECT uid, json, json_path FROM objects WHERE type=? ORDER BY uid", typ):
            node = json.loads(o["json"])
            for k in keys:
                node = node.get(k) if isinstance(node, dict) else None
            if not isinstance(node, dict):
                continue
            base = o["json_path"] + at
            for i, x in enumerate(node.get("Stats") or []):
                path = f"{base}.Stats[{i}]"
                stat = edges.get(f"{path}.Stat")
                if isinstance(x, dict) and _is_number(x.get("Value")) and stat in stats:
                    w.add(o["uid"], "stat", "objects", o["uid"], path, target_uid=stat, value=x["Value"])
            for rel, field in (("power_rating", "PowerRatings"), ("protection_rating", "ProtectionRatings")):
                for i, x in enumerate(node.get(field) or []):
                    path = f"{base}.{field}[{i}]"
                    dt = edges.get(f"{path}.DamageType")
                    if isinstance(x, dict) and _is_number(x.get("Value")) and dt is not None:
                        w.add(o["uid"], rel, "objects", o["uid"], path, target_uid=dt, value=x["Value"])
    for o in q("SELECT uid, json, json_path FROM objects WHERE type='CombatStat' ORDER BY uid"):
        fmt = json.loads(o["json"]).get("NumberFormat")
        if isinstance(fmt, str) and fmt:
            w.add(o["uid"], "number_format", "objects", o["uid"], f"{o['json_path']}.NumberFormat", target_text=fmt)
    for m in q("SELECT object_uid, levels, json_path FROM monsters ORDER BY object_uid"):
        for name, v in json.loads(m["levels"] or "{}").items():
            if _is_number(v):
                w.add(m["object_uid"], "enemy_level", "monsters", m["object_uid"], m["json_path"], target_text=name, value=v)
    for o in q("SELECT uid, json, json_path FROM objects WHERE type='Item' AND json LIKE '%MelvorBase:Food%' ORDER BY uid"):
        caps = json.loads(o["json"]).get("Capabilities")
        food = caps.get("MelvorBase:Food") if isinstance(caps, dict) else None
        if isinstance(food, dict) and _is_number(food.get("BaseHealing")):
            w.add(o["uid"], "heals", "objects", o["uid"], f"{o['json_path']}.Capabilities['MelvorBase:Food'].BaseHealing",
                  value=food["BaseHealing"])
    xp, times = [], []
    for o in q("SELECT uid, json, json_path FROM objects WHERE json LIKE '%Experience\"%' OR json LIKE '%Interval\"%' "
               "ORDER BY uid"):
        raw = json.loads(o["json"])
        for f in XP_FIELDS:
            if _is_number(raw.get(f)):
                xp.append(dict(uid=o["uid"], rel="experience", src_table="objects", src_id=o["uid"],
                               json_path=f"{o['json_path']}.{f}", value=raw[f], qualifier=f))
        for f in INTERVAL_FIELDS:
            if _is_number(raw.get(f)) and raw[f] != 0:
                times.append(dict(uid=o["uid"], rel="interval", src_table="objects", src_id=o["uid"],
                                  json_path=f"{o['json_path']}.{f}", value=raw[f], qualifier=f))
        for lo, hi in INTERVAL_PAIRS:
            if _is_number(raw.get(lo)) and _is_number(raw.get(hi)) and (raw[lo], raw[hi]) != (0, 0):
                times.append(dict(uid=o["uid"], rel="interval", src_table="objects", src_id=o["uid"],
                                  json_path=f"{o['json_path']}.{lo}", value=raw[lo], value_max=raw[hi], qualifier=f"{lo}/{hi}"))
    for row in xp + times:
        w.add(**row)
