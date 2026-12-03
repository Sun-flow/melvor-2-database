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
    "rows": {"rel": "boosts", "each": "target_entity", "in_game": 1, "qualifier": "groups"},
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

# The families of item categories that say what an item is, in the order the Item categories
# page lists them: a Found in or Used in comparison puts each item under the first of these its
# page shows (categories.main_kinds). The other families group items by skill or by a finer mark.
KIND_FAMILIES = ["slot", "toolbelt", "made", "potion", "use", "kind"]

# Found in and Used in: one view per BankTagCategory (target_uid), holding the items the game
# tags with it, in the game or not. The item category, its comparison and the item page's tag all
# read these members. A comparison row's figures come from the item's sources (or uses) that
# belong to the tag's skill or system (row_detail).
FOUND_IN = {
    "key": "found_in",
    "rows": {"rel": "found_in", "each": "target_uid", "in_game": None},
    "category": {"family": "found", "label": "{name}", "description": "Items the game tags as found in {name}.",
                 "basis": "the item has this bank tag with IsProduct set"},
    "row_detail": "tag_sources",
    "columns": [
        {"key": "level", "label": "{name} level", "kind": "number", "builder": "source_level"},
        {"key": "source-list", "label": "{name} sources", "kind": "lines", "builder": "source_list"},
        {"key": "sells-for", "label": "Sells for", "kind": "number", "builder": "sells_for", "currency_in_label": True},
        {"key": "sources", "label": "Number of sources", "kind": "number", "builder": "source_count", "default": False,
         "has_rows": True},
        {"key": "best-chance", "label": "Best chance", "kind": "number", "builder": "best_chance", "default": False},
    ],
    "pick": {"key": "way", "builder": "source_ways", "label": "Given by", "none": "No source in {name}"},
    "sections": {"by": "main_kind", "families": KIND_FAMILIES,
                 "other": {"key": "other", "label": "Other items"},
                 "unsourced": {"key": "unsourced", "short": "No {name} source",
                               "label": "Tagged as found in {name}, with no {name} source in the game's data"}},
    "by_source": True,
    "compare": {"family": "found", "family_label": "Found in by skill", "label": "Items found in {name}",
                "description": "Items the game tags as found in {name}, by kind, with where {name} gives each one.",
                "plain_description": "Items the game tags as found in {name}.",
                "read_from": "the item's sources in {name}"},
    "feeds": ["the Found in item categories (categories.build)",
              "the item page's Found in tags (categories.of_items)",
              "the Found in by skill comparisons and their by-source view (compare.relation_groups)"],
}
USED_IN = {
    "key": "used_in",
    "rows": {"rel": "used_in", "each": "target_uid", "in_game": None},
    "category": {"family": "used", "label": "{name}", "description": "Items the game tags as used in {name}.",
                 "basis": "the item has this bank tag with IsIngredient set"},
    "row_detail": "tag_uses",
    "columns": [
        {"key": "level", "label": "{name} level", "kind": "number", "builder": "use_level"},
        {"key": "use-list", "label": "{name} uses", "kind": "lines", "builder": "use_list"},
        {"key": "sells-for", "label": "Sells for", "kind": "number", "builder": "sells_for", "currency_in_label": True},
        {"key": "uses", "label": "Number of uses", "kind": "number", "builder": "use_count", "default": False,
         "has_rows": True},
    ],
    "pick": {"key": "way", "builder": "use_ways", "label": "Used as", "none": "No use in {name}"},
    "sections": {"by": "main_kind", "families": KIND_FAMILIES,
                 "other": {"key": "other", "label": "Other items"},
                 "unsourced": {"key": "unsourced", "short": "No {name} use",
                               "label": "Tagged as used in {name}, with no {name} use in the game's data"}},
    "by_source": False,
    "compare": {"family": "used", "family_label": "Used in by skill", "label": "Items used in {name}",
                "description": "Items the game tags as used in {name}, by kind, with what in {name} uses each one up.",
                "plain_description": "Items the game tags as used in {name}.",
                "read_from": "the things in {name} that use the item up"},
    "feeds": ["the Used in item categories (categories.build)",
              "the item page's Used in tags (categories.of_items)",
              "the Used in by skill comparisons (compare.relation_groups)"],
}


# --- Row details ---------------------------------------------------------------------------------
def boost_rows(q):
    """{skill or system: {item uid: {"name", "raw", "rows"}}}: each item's bonus rows that name
    the skill. The tags say which items; the bonus rows themselves stay with the rule."""
    return boosts.by_entity(q)


DETAILS = {"boost_rows": boost_rows}


def members(q, definition):
    """{target: {uid: item}} for an `each` definition, read from the tags in the order they were
    written. An item is its detail row ({} where the definition names none); with
    "qualifier": "groups", "groups" is read from the tag's qualifier (a list of entity ids, None
    for "generic"), or None where the tag has none."""
    spec = definition["rows"]
    each = spec.get("each")
    if each not in ("target_entity", "target_uid"):
        raise ValueError("an `each` definition makes one view per target_entity or target_uid")
    detail = DETAILS[definition["detail"]](q) if definition.get("detail") else {}
    where = " AND in_game=?" if spec.get("in_game") is not None else ""
    args = (spec["rel"],) + ((spec["in_game"],) if where else ())
    out = {}
    for r in q(f"SELECT uid, {each} AS target, qualifier FROM tags WHERE rel=?{where} ORDER BY id", *args):
        item = dict(detail[r["target"]][r["uid"]]) if detail else {}
        if spec.get("qualifier") == "groups":
            item["groups"] = ([None if g == "generic" else g for g in r["qualifier"].split(",")]
                              if r["qualifier"] is not None else None)
        out.setdefault(r["target"], {})[r["uid"]] = item
    return out


def columns_for(columns, target):
    """The columns of one target's view: those with no "only", and those whose "only" it is."""
    return [c for c in columns if c.get("only") in (None, target)]


# --- Column builders -----------------------------------------------------------------------------
# Each takes (ctx, target, uid, item, **args). ctx holds q, summary, entity_name, item_guide
# (server.api_item_guide) and item_uses (server.api_item_uses), and keeps what a builder reads
# once for the rest (ctx.once).
class Context:
    def __init__(self, q, summary=None, entity_name=None, item_guide=None, item_uses=None):
        self.q, self.summary, self.entity_name, self.item_guide = q, summary, entity_name, item_guide
        self.item_uses = item_uses
        self.cache = {}

    def once(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    def ref(self, uid):
        """A thing's ref (a bank tag's "MelvorBase:Mining")."""
        return self.once(("ref", uid), lambda: (self.q("SELECT ref FROM objects WHERE uid=?", uid) or [{"ref": None}])[0]["ref"])

    def own_level(self, uid, entity):
        """The level a thing needs in a skill, as server.own_level reads it."""
        def read():
            r = self.q("""SELECT max(level) AS lv FROM requirements WHERE object_uid=? AND type='Level' AND entity=?
                          AND field IN ('Requirements','UnlockRequirements','AccessRequirements')""", uid, entity)
            return r[0]["lv"] if r else None
        return self.once(("own_level", uid, entity), read)

    def detail(self, definition, target, uid):
        """The row's own data, from the definition's row_detail, read once."""
        name = definition["row_detail"]
        return self.once((name, target, uid), lambda: ROW_DETAILS[name](self, target, uid))


# --- Found in and Used in ------------------------------------------------------------------------
# A row's detail: the item's sources (or uses) that belong to the bank tag's skill or system
# (compare.belongs), from the item's own page.
def tag_sources(ctx, target, uid):
    """[(way, option)]: the item's sources (server.api_item_guide) that belong to the tag."""
    from . import compare
    ref = ctx.ref(target)
    guide = ctx.once(("guide", uid), lambda: ctx.item_guide(uid) or {"groups": []})
    return [(grp, o) for grp in guide["groups"] for o in grp["options"]
            if compare.belongs(ref, o["source"], o["source"]["entity"])]


def tag_uses(ctx, target, uid):
    """[(way, row)]: what uses the item up (server.api_item_uses) and belongs to the tag."""
    from . import compare
    ref = ctx.ref(target)
    uses = ctx.once(("uses", uid), lambda: ctx.item_uses(uid) or {"groups": []})
    return [(grp, r) for grp in uses["groups"] for r in grp["rows"]
            if r["role"] == "consume" and compare.belongs(ref, r, r["activity"])]


ROW_DETAILS = {"tag_sources": tag_sources, "tag_uses": tag_uses}


def _number_cell(v):
    from . import compare
    return {"v": v, "t": compare.number_text(v)} if v is not None else None


def source_level(ctx, target, uid, item):
    """The lowest level among the item's sources there."""
    levels = [o["level"] for _, o in ctx.detail(FOUND_IN, target, uid) if o["level"] is not None]
    return _number_cell(min(levels)) if levels else None


def use_level(ctx, target, uid, item):
    """The lowest level the things there that use the item up need in the tag's skill."""
    ref = ctx.ref(target)
    levels = [lv for lv in (ctx.own_level(r["uid"], ref) for _, r in ctx.detail(USED_IN, target, uid)) if lv is not None]
    return _number_cell(min(levels)) if levels else None


def source_count(ctx, target, uid, item):
    """How many sources there give the item (a source listed under two ways counts once)."""
    return _number_cell(len({o["source"]["uid"] for _, o in ctx.detail(FOUND_IN, target, uid)}) or None)


def use_count(ctx, target, uid, item):
    """How many things there use the item up."""
    return _number_cell(len({r["uid"] for _, r in ctx.detail(USED_IN, target, uid)}) or None)


def source_list(ctx, target, uid, item, lines=None):
    """The sources there, a line each (compare.source_lines), as a list cell."""
    from . import compare, tables
    found = compare.source_lines(ctx.detail(FOUND_IN, target, uid))
    return compare.lines_cell(found, lines or tables.SOURCE_LINES) if found else None


def use_list(ctx, target, uid, item, lines=None):
    """The things there that use the item up, a line each (compare.use_lines), as a list cell."""
    from . import compare, tables
    found = compare.use_lines(ctx.detail(USED_IN, target, uid), ctx.ref(target), ctx.own_level)
    return compare.lines_cell(found, lines or tables.SOURCE_LINES) if found else None


def best_chance(ctx, target, uid, item):
    """The best chance among the sources there that have one, as the item page writes it."""
    from . import compare
    chances = [o["chance_estimate"] for grp, o in ctx.detail(FOUND_IN, target, uid)
               if grp["key"] in compare.CHANCE_WAYS and o["chance_estimate"] is not None]
    return {"v": max(chances), "t": compare.chance_text(max(chances))} if chances else None


def sells_for(ctx, target, uid, item):
    """What the item sells for: {"v", "t", "cur"}; the renderer names the currency in the
    column's label when every row shares one (currency_in_label), else after the figure."""
    from . import compare

    def read():
        return {r["uid"]: (r["sells"], r["cur"]) for r in ctx.q(
            """SELECT o.uid, i.sells_for_quantity AS sells, c.name AS cur FROM objects o JOIN items i ON i.object_uid=o.uid
               LEFT JOIN objects c ON c.ref=i.sells_for_currency AND c.type='Currency' WHERE o.type='Item'""")}
    sells, cur = ctx.once("sales", read).get(uid, (None, None))
    return {"v": sells, "t": compare.number_text(sells), "cur": cur} if sells is not None else None


def source_ways(ctx, target, uid, item):
    """The ways the item is got there (the item page's headings), each once: the "Given by" pick."""
    ways = []
    for grp, _ in ctx.detail(FOUND_IN, target, uid):
        if grp["label"] not in ways:
            ways.append(grp["label"])
    return ways


def use_ways(ctx, target, uid, item):
    """The ways the item is used up there, each once: the "Used as" pick."""
    ways = []
    for grp, _ in ctx.detail(USED_IN, target, uid):
        if grp["label"] not in ways:
            ways.append(grp["label"])
    return ways


def source_pairs(ctx, target, uid):
    """[(way key, option)]: each source there once, for the comparison's by-source view."""
    listed, out = set(), []
    for grp, o in ctx.detail(FOUND_IN, target, uid):
        if o["source"]["uid"] not in listed:
            listed.add(o["source"]["uid"])
            out.append((grp["key"], o))
    return out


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
            "bonus_kinds": bonus_kinds,
            "source_level": source_level, "use_level": use_level, "source_count": source_count, "use_count": use_count,
            "source_list": source_list, "use_list": use_list, "best_chance": best_chance, "sells_for": sells_for,
            "source_ways": source_ways, "use_ways": use_ways}


def value(column, ctx, target, uid, item):
    return BUILDERS[column["builder"]](ctx, target, uid, item, **column.get("args", {}))
