"""Page definitions: which tags pick a view's rows, and which shared builders fill its columns.

A definition is plain data (it can be written out as JSON):

    rows      the tag predicate. {"rel": ..., "each": "target_entity"} makes one view per target
              of the relation (one per skill or system for "boosts"), each holding the subjects
              tagged with it, in the order the tags were written. "in_game": 1 keeps things in
              the game only (the default; 0 or None would keep every thing).
    detail    the named source of each row's own data, where the tag alone does not carry it.
    columns   in page order: key, label (with {name}, the target's name), kind, the builder
              that fills it (a name in BUILDERS), its args, and "only" where the column belongs
              to one target's view.
    sort      what the rows are ordered by: a column's text, then the thing's name.
    pick      a "Show only" list read from one column.
    compare   the columns of the comparison made from the same rows.
    feeds     the outputs made from this definition.

The builders delegate to the functions that already did the work; a renderer (tables.item_boosts,
compare.boost_groups) asks a builder for a value and lays it out its own way. Where a piece is
not data (the bonus-kind columns of a comparison, named from the bonuses the rows give), it stays
a named builder rather than a set of options. docs/tags.md says how to write one.
"""
from __future__ import annotations

from . import boosts

BOOSTS = {
    "key": "boosts",
    "rows": {"rel": "boosts", "each": "target_entity", "in_game": 1},
    "detail": "boost_rows",
    "columns": [
        {"key": "slot", "label": "Used as", "kind": "fact", "builder": "used_as"},
        {"key": "skills", "label": "Boosts", "kind": "fact", "builder": "combat_groups", "only": boosts.COMBAT},
        {"key": "bonuses", "label": "Bonuses to {name}", "kind": "bonuses", "builder": "bonuses"},
        {"key": "sources", "label": "Sources", "kind": "sources", "builder": "sources", "args": {"lines": 3}},
    ],
    "sort": ["slot", "name"],
    "pick": {"column": "skills", "label": "Show only", "all": "Every item"},
    "compare": {"columns": [
        {"key": "used-as", "label": "Used as", "builder": "used_as"},
        {"key": "skills", "label": "Boosts", "builder": "combat_groups", "only": boosts.COMBAT},
        {"key": "bonus-*", "builder": "bonus_kinds"},
    ]},
    "feeds": ["the skill page's Items that boost table (tables.item_boosts)",
              "the Boosts item categories (categories.build)",
              "the Boosts by skill comparisons (compare.boost_groups)"],
}


# --- Row details ---------------------------------------------------------------------------------
def boost_rows(q):
    """{skill or system: {item uid: {"name", "raw", "rows"}}}: each item's bonus rows that name
    the skill. The tags say which items; the bonus rows themselves stay with the rule."""
    return boosts.by_entity(q)


DETAILS = {"boost_rows": boost_rows}


def members(q, definition):
    """{target: {uid: item}} for an `each` definition, read from the tags in the order they were
    written. An item is its detail row, with "groups" read from the tag's qualifier (a list of
    entity ids, None for "generic"), or None where the tag has none."""
    spec = definition["rows"]
    if spec.get("each") != "target_entity":
        raise ValueError("only definitions with one view per target entity are written so far")
    detail = DETAILS[definition["detail"]](q) if definition.get("detail") else {}
    where = " AND in_game=?" if spec.get("in_game") is not None else ""
    args = (spec["rel"],) + ((spec["in_game"],) if where else ())
    out = {}
    for r in q(f"SELECT uid, target_entity, qualifier FROM tags WHERE rel=?{where} ORDER BY id", *args):
        item = dict(detail[r["target_entity"]][r["uid"]]) if detail else {}
        item["groups"] = ([None if g == "generic" else g for g in r["qualifier"].split(",")]
                          if r["qualifier"] is not None else None)
        out.setdefault(r["target_entity"], {})[r["uid"]] = item
    return out


def columns_for(columns, target):
    """The columns of one target's view: those with no "only", and those whose "only" it is."""
    return [c for c in columns if c.get("only") in (None, target)]


# --- Column builders -----------------------------------------------------------------------------
# Each takes (ctx, target, uid, item, **args). ctx holds q, summary, entity_name and item_guide.
class Context:
    def __init__(self, q, summary=None, entity_name=None, item_guide=None):
        self.q, self.summary, self.entity_name, self.item_guide = q, summary, entity_name, item_guide


def used_as(ctx, target, uid, item):
    """{"text", "thing"?}: the slot the item goes in, or the kind of use that carries the bonus."""
    from . import tables
    return tables.slot_cell(ctx.q, ctx.summary, item)


def bonuses(ctx, target, uid, item):
    """The item's bonus sentences that name the target, a line each."""
    from . import tables
    return tables.bonus_lines(item)


def sources(ctx, target, uid, item, lines=None):
    """How the item is got, a line per way, the first `lines` of them."""
    from . import tables
    return tables.source_lines(ctx.item_guide(uid), lines or tables.SOURCE_LINES)


def combat_groups(ctx, target, uid, item):
    """The combat skills the item's bonuses name, then None for a bonus naming none (from the tag)."""
    return item["groups"]


def bonus_kinds(ctx, target, uid, item):
    """Not a per-row value: the comparison's columns are named from every row's bonuses at once
    (compare.boost_columns). Listed here so the definition can name it."""
    raise TypeError("bonus_kinds builds a whole comparison's columns: call compare.boost_columns")


BUILDERS = {"used_as": used_as, "bonuses": bonuses, "sources": sources, "combat_groups": combat_groups,
            "bonus_kinds": bonus_kinds}


def value(column, ctx, target, uid, item):
    return BUILDERS[column["builder"]](ctx, target, uid, item, **column.get("args", {}))
