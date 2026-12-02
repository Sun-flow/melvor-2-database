"""Items whose bonus names a skill or system: the one rule behind every view of them.

An item's bonus names the skill or system it applies to (modifiers.target_entity). The skill
page's "Items that boost" table (tables.item_boosts), the Boosts item categories
(categories.build) and the comparisons by skill boosted (compare.boost_groups) all read the
rows from by_entity(), so the three always hold the same items.

`kind` names a kind of bonus the way the Bonuses pages do (server.api_bonuses uses it too).
"""
from __future__ import annotations

import json

from . import labels


def by_entity(q):
    """{skill or system id: {item uid: {"name", "raw", "rows"}}}, items by name, bonuses in data order.

    raw is the item's own data (a JSON string); rows are its modifier rows that name the skill.
    """
    found = {}
    for m in q("""SELECT m.id, m.object_uid AS uid, m.target_entity AS entity, m.stat_name, m.value, m.context,
                         m.description, m.description_parts, m.json_path, o.name, o.json
                  FROM modifiers m JOIN objects o ON o.uid=m.object_uid
                  WHERE o.type='Item' AND o.in_game=1 AND m.target_entity IS NOT NULL
                  ORDER BY o.name, m.id"""):
        item = found.setdefault(m["entity"], {}).setdefault(m["uid"], {"name": m["name"], "raw": m.pop("json"), "rows": []})
        item["rows"].append(m)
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
