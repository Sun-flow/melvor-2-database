"""Items whose bonus names a skill or system: the one rule behind every view of them.

An item's bonus names the skill or system it applies to (modifiers.target_entity). The skill
page's "Items that boost" table (tables.item_boosts), the Boosts item categories
(categories.build) and the comparisons by skill boosted (compare.boost_groups) all read the
rows from by_entity(), so the three always hold the same items. Combat bonuses also count for
the combat skill they name (names_of, below).

`kind` names a kind of bonus the way the Bonuses pages do (server.api_bonuses uses it too).
"""
from __future__ import annotations

import json

from . import labels


# --- Combat and the combat skills ---------------------------------------------------------------
# The game aims every combat bonus at Combat. A bonus counts for one combat skill too where the
# bonus's own data names that skill or its combat style (names_of). Combat holds every bonus
# aimed at it or at a combat skill; a combat skill holds the bonuses that name it. The Prayer
# Point cost bonuses name no entity at all (target_entity NULL, stats_type Prayer): they count as
# Combat bonuses that name Prayer.
COMBAT = "MelvorBase:Combat"
COMBAT_SKILLS = tuple("MelvorBase:" + s for s in ("Attack", "Strength", "Defence", "Hitpoints", "Ranged", "Magic", "Prayer"))
# The data's Melee style names no one skill: its bonuses count for both of these.
STYLE_SKILLS = {"MelvorBase:Melee": ("MelvorBase:Attack", "MelvorBase:Strength")}
# A combat stat whose own id names a style: MagicDamageBonus, RangedStrengthBonus.
STAT_STYLES = ("Ranged", "Magic")
# The part of Combat a bonus applies to (context.Component.Component), and its stats_type.
COMPONENT_SKILLS = {"MagicSpells": "MelvorBase:Magic", "Prayer": "MelvorBase:Prayer"}
STATS_TYPE_SKILLS = {"MagicSpell": "MelvorBase:Magic", "Prayer": "MelvorBase:Prayer"}
GENERIC = "Generic combat boosts"


def parent_of(eid):
    """The skill or system whose boosts hold every boost of eid's: Combat for a combat skill,
    else None. The Boosts categories and comparisons show a combat skill's under Combat's."""
    return COMBAT if eid in COMBAT_SKILLS else None


def child_rank(eid):
    """Where a combat skill's boosts sit under Combat's: COMBAT_SKILLS order, as the Boosts
    column of Combat's table lists them."""
    return COMBAT_SKILLS.index(eid) if eid in COMBAT_SKILLS else len(COMBAT_SKILLS)


def names_of(row, context=None):
    """The combat skills a Combat bonus names, in COMBAT_SKILLS order; () for a generic one.

    Read from the bonus's own data only: the level it raises (CombatLevel), the style it is
    for (CombatStyle), a combat stat whose id names a style (CombatStat), the part of Combat it
    applies to (Component) and its stats_type.
    """
    context = context_of(row) if context is None else context
    found = set()
    level = context.get("CombatLevel")
    if level in COMBAT_SKILLS:
        found.add(level)
    style = context.get("CombatStyle")
    if isinstance(style, str):
        found.update(STYLE_SKILLS.get(style) or ([style] if style in COMBAT_SKILLS else []))
    stat = context.get("CombatStat")
    if isinstance(stat, str):
        found.update("MelvorBase:" + s for s in STAT_STYLES if s in stat.split(":")[-1])
    component = context.get("Component")
    if isinstance(component, dict) and component.get("Component") in COMPONENT_SKILLS:
        found.add(COMPONENT_SKILLS[component["Component"]])
    if row.get("stats_type") in STATS_TYPE_SKILLS:
        found.add(STATS_TYPE_SKILLS[row["stats_type"]])
    return tuple(s for s in COMBAT_SKILLS if s in found)


def groups_of(item):
    """The combat skills an item's Combat bonuses name, then None if any of them names none."""
    named = {s for m in item["rows"] for s in m.get("names", ())}
    return [s for s in COMBAT_SKILLS if s in named] + ([None] if any(not m.get("names") for m in item["rows"]) else [])


def by_entity(q):
    """{skill or system id: {item uid: {"name", "raw", "rows"}}}, items by name, bonuses in data order.

    raw is the item's own data (a JSON string); rows are its modifier rows that name the skill.
    A row under Combat carries "names": the combat skills it names (names_of), the same row
    under each of those skills.
    """
    found = {}

    def put(entity, m, raw):
        item = found.setdefault(entity, {}).setdefault(m["uid"], {"name": m["name"], "raw": raw, "rows": []})
        item["rows"].append(m)

    for m in q("""SELECT m.id, m.object_uid AS uid, m.target_entity AS entity, m.stats_type, m.stat_name, m.value,
                         m.context, m.description, m.description_parts, m.json_path, o.name, o.json
                  FROM modifiers m JOIN objects o ON o.uid=m.object_uid
                  WHERE o.type='Item' AND o.in_game=1
                    AND (m.target_entity IS NOT NULL OR m.stats_type='Prayer')
                  ORDER BY o.name, m.id"""):
        raw = m.pop("json")
        if m["entity"] is None or m["entity"] == COMBAT or m["entity"] in COMBAT_SKILLS:
            names = names_of(m)
            if m["entity"] in COMBAT_SKILLS and m["entity"] not in names:
                names = tuple(s for s in COMBAT_SKILLS if s in names or s == m["entity"])
            m["names"] = names
            put(COMBAT, m, raw)
            for skill in names:
                put(skill, m, raw)
        else:
            put(m["entity"], m, raw)
    return found


def combat_stats(q):
    """{CombatStat ref: its name}, for bonuses aimed at one combat stat."""
    return {r["ref"]: r["name"] for r in q("SELECT ref, name FROM objects WHERE type='CombatStat'")}


def kind(stat_name, context, stats):
    """(key, label, combat stat ref or None) of a bonus: what the Bonuses pages group it under.

    A bonus to a named combat stat is its own kind ("Lifesteal"), since the data's stat name
    there covers every combat stat at once.
    """
    stat_ref = context.get("CombatStat") if isinstance(context, dict) else None
    if stat_ref not in stats:
        stat_ref = None
    key = stat_name + ("." + stat_ref.split(":")[-1] if stat_ref else "")
    return key, labels.bonus_label(stat_name, stats.get(stat_ref)), stat_ref


def context_of(row):
    """A modifier row's context as a dict, or {}."""
    context = json.loads(row.get("context") or "{}")
    return context if isinstance(context, dict) else {}
