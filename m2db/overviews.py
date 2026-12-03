"""Skill overviews: the explorer's short account of a skill's place among the others, with
the checks that hold each sentence to the game's data.

The writing is in m2db/overview_written/ (one module per skill; how to write one is in
m2db/overview_text.py). This module turns it into page data:

- `for_skill(q, eid)`: the overview of one skill for its page, or None when it has none.
  A table row (receives, feeds, unlocks, loops) keeps its lines apart, each as linkable
  parts; a paragraph part (works) joins its sentences. Each line carries the result of its
  checks, which the page shows in Data view as the evidence.
- `resolve(q, ref)`: what a reference names, or None.
- `run(q, check)`: one check: (holds, finding).

A reference is one of:

    skill:Mining              a skill or system (entity MelvorBase:Mining)
    category:made-bars        a group of items, by the key of its page (m2db.categories)
    Item:Coal                 a thing, by its type and its id in the game's data
    type:Enemy                every thing of a type (in checks; in the text only for a type with
                              a list page, TYPE_LISTS, such as type:Prayer)

In text, a link is written [words](reference). With no words, [](reference), the link
shows the thing's own name, so it follows the game if the name changes.

Every check reads in-game things only: a source, a recipe or a buyer that nothing in the game
reaches does not count.
"""
from __future__ import annotations

import json
import re

from . import categories
from .overview_text import MODULES, OVERVIEWS, PARTS, TABLE

LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
EXAMPLES = 4
_cache: dict = {}


def _category_index(q):
    """{category key: category}, built once."""
    if "categories" not in _cache:
        _cache["categories"] = {c["key"]: c for c in categories.build(q)["categories"]}
    return _cache["categories"]


# The kinds of thing, other than items and monsters, that have a list page of their own:
# type -> (page, title, column heading). A link to "type:Prayer" in the text goes to that page.
TYPE_LISTS = {
    "Prayer": ("prayers", "Prayers", "Prayer"),
    "MagicSpell": ("spells", "Spells", "Spell"),
    "Imbuement": ("imbuements", "Imbuements", "Imbuement"),
    "SpellBook": ("spell-books", "Spell books", "Spell book"),
    "SlayerMaster": ("slayer-masters", "Slayer masters", "Slayer master"),
    "AgilityTechnique": ("agility-techniques", "Agility techniques", "Technique"),
    "CombatStyle": ("combat-styles", "Combat styles", "Combat style"),
    "AttackStance": ("attack-stances", "Attack stances", "Stance"),
    "Quest": ("quests", "Quests", "Quest"),
    "ThievingDistraction": ("distractions", "Thieving distractions", "Distraction"),
    "ThievingHeistBonus": ("heist-bonuses", "Heist bonuses", "Heist bonus"),
    "ToolbeltSlot": ("toolbelt-slots", "Toolbelt slots", "Slot"),
}


def type_lists(q):
    """The list pages for TYPE_LISTS, each with how many in-game things it holds."""
    out = []
    for type_, (key, title, column) in TYPE_LISTS.items():
        n = q("SELECT count(*) AS n FROM objects WHERE type=? AND in_game=1", type_)[0]["n"]
        out.append({"key": key, "title": title, "type": type_, "column": column, "count": n})
    return out


def entity_id(name):
    return name if ":" in name else "MelvorBase:" + name


def resolve(q, ref):
    """What a reference names: {"kind", "name", ...}, or None if nothing in the data has it."""
    kind, _, rest = ref.partition(":")
    if not rest:
        return None
    if kind == "skill":
        rows = q("SELECT id, name FROM entities WHERE id=?", entity_id(rest))
        return {"kind": "skill", "entity": rows[0]["id"], "name": rows[0]["name"]} if rows else None
    if kind == "category":
        cat = _category_index(q).get(rest)
        if not cat:
            return None
        return {"kind": "category", "key": cat["key"], "path": cat["path"], "name": cat["label"],
                "uids": [i["uid"] for i in cat["items"]]}
    if kind == "type":
        rows = q("SELECT uid FROM objects WHERE type=? AND in_game=1", rest)
        return {"kind": "type", "type": rest, "name": rest, "uids": [r["uid"] for r in rows]} if rows else None
    rows = q("SELECT uid, type, id, ref, name, in_game FROM objects WHERE type=? AND id=?", kind, rest)
    if len(rows) != 1:
        return None
    return dict(rows[0], kind="thing")


def _need(q, ref):
    found = resolve(q, ref)
    if not found:
        raise LookupError(f"{ref} names nothing in the game's data")
    return found


def _names(q, uids, limit=EXAMPLES):
    """A few names from a set of things, for a finding."""
    uids = list(uids)
    if not uids:
        return ""
    marks = ",".join("?" * len(uids))
    names = sorted({r["name"] for r in q(f"SELECT name FROM objects WHERE uid IN ({marks})", *uids)})
    shown = ", ".join(names[:limit])
    return shown + (f" and {len(names) - limit:,} more" if len(names) > limit else "")


def _items(q, ref):
    """The item uids a reference (or a list of references) stands for."""
    if isinstance(ref, (list, tuple)):
        out = []
        for r in ref:
            out += [u for u in _items(q, r) if u not in out]
        return out
    found = _need(q, ref)
    if found["kind"] == "thing":
        return [found["uid"]]
    if found["kind"] in ("category", "type"):
        return list(found["uids"])
    raise LookupError(f"{ref} is not an item or a group of items")


def _things(q, ref):
    """The in-game things a place in the game stands for: a skill's things, every thing of a
    type, the recipes in a recipe category or subcategory, the purchases in a shop category,
    a constellation's nodes, or one thing."""
    found = _need(q, ref)
    if found["kind"] == "skill":
        rows = q("SELECT uid FROM objects WHERE coalesce(about_entity, entity)=? AND in_game=1", found["entity"])
    elif found["kind"] == "type":
        return list(found["uids"])
    elif found["kind"] == "category":
        return list(found["uids"])
    elif found["type"] in ("RecipeCategory", "RecipeSubcategory", "MiningRecipeCategory"):
        rows = q("""SELECT r.object_uid AS uid FROM recipes r JOIN objects o ON o.uid=r.object_uid
                    WHERE (r.category=? OR r.subcategory=?) AND o.in_game=1""", found["ref"], found["ref"])
    elif found["type"] in ("ShopCategory", "ShopSubcategory"):
        column = "category" if found["type"] == "ShopCategory" else "subcategory"
        rows = q(f"""SELECT p.object_uid AS uid FROM shop_purchases p JOIN objects o ON o.uid=p.object_uid
                     WHERE p.{column}=? AND o.in_game=1""", found["ref"])
    elif found["type"] == "AstrologyConstellation":
        raw = json.loads(q("SELECT json FROM objects WHERE uid=?", found["uid"])[0]["json"])
        refs = (raw.get("MinorNodes") or []) + (raw.get("MajorNodes") or [])
        marks = ",".join("?" * len(refs)) or "NULL"
        rows = q(f"SELECT uid FROM objects WHERE type='AstrologyNode' AND ref IN ({marks}) AND in_game=1", *refs)
    elif found["type"] == "CombatAreaCategory":
        # the combat areas and dungeons whose Category names it
        rows = q("""SELECT uid FROM objects WHERE type IN ('CombatArea', 'Dungeon') AND in_game=1
                    AND json_extract(json, '$.Category')=?""", found["ref"])
    else:
        return [found["uid"]]
    return [r["uid"] for r in rows]


def _recipes(q, skill_ref):
    """A skill's in-game recipes (its actions that the recipes table holds)."""
    eid = _need(q, skill_ref)["entity"]
    return [r["uid"] for r in q("""SELECT r.object_uid AS uid FROM recipes r JOIN objects o ON o.uid=r.object_uid
                                    WHERE r.skill=? AND o.in_game=1""", eid)]


def _in(values):
    values = list(values)
    return ",".join("?" * len(values)) or "NULL", values


def _value(raw, path):
    """A field of a thing's data by a dotted path (keys may contain colons)."""
    node = raw
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def _name(q, ref):
    """A reference's name for a finding; a thing that is not an item also says its type."""
    found = _need(q, ref)
    if found["kind"] == "thing" and found["type"] != "Item":
        return f"{found['name']} ({found['type']})"
    if found["kind"] == "category":
        return f"the category {found['name']}"
    if found["kind"] == "type":
        return f"every {found['type']}"
    return found["name"]


# Checks. Each returns (holds, finding). The finding says what the data shows, with counts
# and named examples, whether or not the check holds.

def check_takes_nothing(q, skill):
    """No in-game thing of the skill uses up an item or a currency."""
    things = _things(q, skill)
    marks, args = _in(things)
    items = q(f"SELECT DISTINCT object_uid FROM item_uses WHERE role='consume' AND object_uid IN ({marks})", *args)
    money = q(f"SELECT DISTINCT object_uid FROM currency_amounts WHERE role='consume' AND object_uid IN ({marks})", *args)
    users = {r["object_uid"] for r in items + money}
    finding = (f"{len(users):,} of the {len(things):,} in-game things of {_name(q, skill)} use up an item or currency"
               + (f": {_names(q, users)}" if users else ""))
    return not users, finding


def check_takes_from(q, skill, source, items=None):
    """Some items the skill's recipes use up are given by `source` (and every item in `items` is)."""
    recipes = _recipes(q, skill)
    marks, args = _in(recipes)
    inputs = [r["item_uid"] for r in q(f"""SELECT DISTINCT item_uid FROM item_uses
                                            WHERE role='consume' AND object_uid IN ({marks})""", *args)]
    givers = _things(q, source)
    gm, gargs = _in(givers)
    im, iargs = _in(inputs)
    given = {r["item_uid"] for r in q(f"SELECT DISTINCT item_uid FROM item_sources WHERE source_uid IN ({gm}) AND item_uid IN ({im})",
                                       *gargs, *iargs)}
    wanted = _items(q, items) if items else []
    missing = [u for u in wanted if u not in given]
    finding = (f"{len(given):,} of the {len(inputs):,} items {_name(q, skill)} recipes use up come from {_name(q, source)}"
               + (f", e.g. {_names(q, wanted or given)}" if given else ""))
    if missing:
        finding += f"; not from there: {_names(q, missing)}"
    return bool(given) and not missing, finding


def check_gives_to(q, skill, consumer, items=None):
    """Some items the skill's recipes make are used up by `consumer` (and every item in `items` is)."""
    recipes = _recipes(q, skill)
    marks, args = _in(recipes)
    outputs = [r["item_uid"] for r in q(f"SELECT DISTINCT item_uid FROM item_sources WHERE source_uid IN ({marks})", *args)]
    users = _things(q, consumer)
    um, uargs = _in(users)
    om, oargs = _in(outputs)
    used = {r["item_uid"] for r in q(f"""SELECT DISTINCT item_uid FROM item_uses WHERE role='consume'
                                          AND object_uid IN ({um}) AND item_uid IN ({om})""", *uargs, *oargs)}
    wanted = _items(q, items) if items else []
    missing = [u for u in wanted if u not in used]
    finding = (f"{len(used):,} of the {len(outputs):,} items {_name(q, skill)} recipes make are used up by {_name(q, consumer)}"
               + (f", e.g. {_names(q, wanted or used)}" if used else ""))
    if missing:
        finding += f"; not used there: {_names(q, missing)}"
    return bool(used) and not missing, finding


def check_makes(q, skill, what, count=None):
    """Every item of `what` is made by one of the skill's recipes; `count` is how many there are."""
    recipes = _recipes(q, skill)
    marks, args = _in(recipes)
    items = _items(q, what)
    im, iargs = _in(items)
    made = {r["item_uid"] for r in q(f"SELECT DISTINCT item_uid FROM item_sources WHERE source_uid IN ({marks}) AND item_uid IN ({im})",
                                       *args, *iargs)}
    missing = [u for u in items if u not in made]
    finding = f"{len(made):,} of {len(items):,} ({_names(q, items)}) are made by {_name(q, skill)} recipes"
    if missing:
        finding += f"; not made there: {_names(q, missing)}"
    return not missing and (count is None or len(items) == count), finding


def check_used_by(q, what, by, role="consume", some=False, count=None):
    """Every item of `what` (or, with some=True, at least one) is used, in this role, by `by`;
    with `count`, that many of the place's things use one of them."""
    items = _items(q, what)
    users = _things(q, by)
    um, uargs = _in(users)
    im, iargs = _in(items)
    rows = q(f"""SELECT DISTINCT item_uid, object_uid FROM item_uses WHERE role=?
                 AND object_uid IN ({um}) AND item_uid IN ({im})""", role, *uargs, *iargs)
    used = {r["item_uid"] for r in rows}
    by_things = {r["object_uid"] for r in rows}
    missing = [u for u in items if u not in used]
    how = "used up" if role == "consume" else f"named ({role})"
    finding = (f"{len(used):,} of {len(items):,} ({_names(q, items)}) are {how} by {len(by_things):,} of "
               f"{_name(q, by)}" + (f": {_names(q, by_things)}" if by_things and len(users) > 1 else ""))
    if missing and not some:
        finding += f"; not used there: {_names(q, missing)}"
    return (bool(used) if some else not missing) and (count is None or len(by_things) == count), finding


def check_used_for(q, what, products, by=None, some=False):
    """Every item of `what` (or, with some=True, at least one) is used up by an in-game thing
    that gives an item of `products`; with `by`, only the things of that place count (a skill,
    a recipe category, a shop category, ...). For "X to Smithing for bars"."""
    items = _items(q, what)
    made = _items(q, products)
    im, iargs = _in(items)
    pm, pargs = _in(made)
    sql = f"""SELECT DISTINCT u.item_uid, u.object_uid FROM item_uses u
              JOIN objects o ON o.uid=u.object_uid AND o.in_game=1
              JOIN item_sources s ON s.source_uid=u.object_uid
              WHERE u.role='consume' AND u.item_uid IN ({im}) AND s.item_uid IN ({pm})"""
    args = iargs + pargs
    if by:
        bm, bargs = _in(_things(q, by))
        sql += f" AND u.object_uid IN ({bm})"
        args += bargs
    rows = q(sql, *args)
    used = {r["item_uid"] for r in rows}
    users = {r["object_uid"] for r in rows}
    missing = [u for u in items if u not in used]
    finding = (f"{len(used):,} of {len(items):,} ({_names(q, items)}) are used up by {len(users):,} things"
               + (f" of {_name(q, by)}" if by else "")
               + f" that give {_name(q, products) if isinstance(products, str) else _names(q, made)}"
               + (f": {_names(q, users)}" if users else ""))
    if missing and not some:
        finding += f"; not used for that: {_names(q, missing)}"
    return (bool(used) if some else bool(items) and not missing), finding


def _users(q, what, products, by):
    """The in-game things that use up an item of `what` and, where `products` is given, give an
    item of it."""
    im, iargs = _in(_items(q, what))
    sql = f"""SELECT DISTINCT u.object_uid FROM item_uses u
              JOIN objects o ON o.uid=u.object_uid AND o.in_game=1
              WHERE u.role='consume' AND u.item_uid IN ({im})"""
    args = iargs
    if products:
        pm, pargs = _in(_items(q, products))
        sql += f" AND u.object_uid IN (SELECT source_uid FROM item_sources WHERE item_uid IN ({pm}))"
        args += pargs
    if by:
        bm, bargs = _in(_things(q, by))
        sql += f" AND u.object_uid IN ({bm})"
        args += bargs
    return {r["object_uid"] for r in q(sql, *args)}


def _group_names(q, groups, joiner):
    return joiner.join(_name(q, g) if isinstance(g, str) else _names(q, _items(q, g)) for g in groups)


def check_together(q, groups, products, by=None):
    """One in-game thing uses up an item of every group and gives an item of `products`.
    For "A + B → C": the inputs are combined."""
    sets = [_users(q, g, products, by) for g in groups]
    both = set.intersection(*sets) if sets else set()
    return bool(both), (f"{len(both):,} things" + (f" of {_name(q, by)}" if by else "")
                        + f" use up {_group_names(q, groups, ' + ')} together"
                        + (f": {_names(q, both)}" if both else ""))


def check_either(q, groups, products, by=None):
    """Each group is used up by a thing that gives an item of `products`, and no one thing uses
    two of the groups. For "A / B → C": the inputs are alternatives."""
    sets = [_users(q, g, products, by) for g in groups]
    shared = set()
    for i, a in enumerate(sets):
        for b in sets[i + 1:]:
            shared |= a & b
    finding = f"{_group_names(q, groups, ' / ')}: used up by {', '.join(f'{len(x):,}' for x in sets)} things"
    finding += f"; {len(shared):,} use more than one: {_names(q, shared)}" if shared else "; none uses more than one"
    return all(sets) and not shared, finding


def check_gives(q, source, item, chance=None, count=None):
    """`source` gives `item`; with `chance`, at that stated chance; with `count`, from that many sources."""
    givers = _things(q, source)
    gm, gargs = _in(givers)
    item_uid = _items(q, item)[0]
    rows = q(f"SELECT source_uid, chance FROM item_sources WHERE item_uid=? AND source_uid IN ({gm})", item_uid, *gargs)
    sources = {r["source_uid"] for r in rows}
    chances = sorted({r["chance"] for r in rows if r["chance"] is not None})
    if len(givers) == 1:
        finding = f"{_name(q, source)} {'gives' if sources else 'does not give'} {_name(q, item)}"
    else:
        finding = (f"{len(sources):,} of {len(givers):,} in {_name(q, source)} give {_name(q, item)}"
                   + (f": {_names(q, sources)}" if sources else ""))
    if chances:
        finding += ", stated chance " + " or ".join(f"{c:g}" for c in chances)
    ok = bool(sources)
    if chance is not None:
        ok = ok and chances == [chance]
    if count is not None:
        ok = ok and len(sources) == count
    return ok, finding


def check_requires(q, thing, target):
    """`thing` has a requirement that names `target`."""
    a, b = _need(q, thing), _need(q, target)
    rows = q("SELECT field, type FROM requirements WHERE object_uid=? AND target_uid=?", a["uid"], b["uid"])
    kinds = sorted({f"{r['field']} {r['type']}" for r in rows})
    finding = f"{a['name']} requires {b['name']}: " + (", ".join(kinds) if rows else "no requirement names it")
    return bool(rows), finding


def check_states(q, subject, field, low=None, high=None, size=None, equals=None, contains=None):
    """Every in-game recipe of a skill (or thing of a type, or item of a category) states `field`;
    a number's lowest and highest are `low` and `high`; a list has `size` entries; every value
    equals `equals`, or holds the text `contains`."""
    found = _need(q, subject)
    uids = _recipes(q, subject) if found["kind"] == "skill" else _things(q, subject)
    marks, args = _in(uids)
    values = [_value(json.loads(r["json"]), field) for r in q(f"SELECT json FROM objects WHERE uid IN ({marks})", *args)]
    stated = [v for v in values if v is not None]
    finding = f"{len(stated):,} of {len(values):,} in {found['name']} state {field}"
    ok = bool(values) and len(stated) == len(values)
    numbers = [v for v in stated if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if numbers:
        finding += f", from {min(numbers):g} to {max(numbers):g}"
        ok = ok and (low is None or min(numbers) == low) and (high is None or max(numbers) == high)
    if size is not None:
        sizes = sorted({len(v) for v in stated if isinstance(v, list)})
        finding += ", entries per list: " + ", ".join(str(s) for s in sizes)
        ok = ok and sizes == [size]
    if equals is not None:
        unequal = [v for v in stated if v != equals]
        finding += f"; {len(stated) - len(unequal):,} equal {json.dumps(equals)}"
        ok = ok and not unequal
    if contains is not None:
        lacking = [v for v in stated if contains not in (v if isinstance(v, str) else json.dumps(v))]
        finding += f"; {len(stated) - len(lacking):,} hold {contains}"
        ok = ok and not lacking
    return ok, finding


def check_says(q, thing, field, contains=None, equals=None):
    """A field of one thing's data says something: holds a text, or equals a value."""
    found = _need(q, thing)
    value = _value(json.loads(q("SELECT json FROM objects WHERE uid=?", found["uid"])[0]["json"]), field)
    text = value if isinstance(value, str) else json.dumps(value)
    finding = f"{found['name']} {field}: {text[:160]}"
    ok = value is not None
    if contains is not None:
        ok = ok and contains in text
    if equals is not None:
        ok = ok and value == equals
    return ok, finding


def check_bonus(q, target, stat=None, source=None, count=None):
    """In-game things give a bonus for `target` (a skill or system), of the stat `stat` if given,
    from `source` if given; `count` is how many things give it."""
    eid = _need(q, target)["entity"]
    sql = """SELECT m.object_uid, m.description FROM modifiers m JOIN objects o ON o.uid=m.object_uid
             WHERE m.target_entity=? AND o.in_game=1"""
    args = [eid]
    if stat:
        sql += " AND m.stat_name=?"
        args.append(stat)
    if source:
        marks, sargs = _in(_things(q, source))
        sql += f" AND m.object_uid IN ({marks})"
        args += sargs
    rows = q(sql, *args)
    givers = {r["object_uid"] for r in rows}
    example = next((r["description"] for r in rows if r["description"]), None)
    finding = (f"{len(givers):,} things{' in ' + _name(q, source) if source else ''} give a bonus"
               f"{' (' + stat + ')' if stat else ''} for {_name(q, target)}"
               + (f": {_names(q, givers)}" if givers else "") + (f'; e.g. "{example}"' if example else ""))
    return bool(givers) and (count is None or len(givers) == count), finding


def check_count(q, subject, n):
    """How many in-game things a type has, how many recipes a skill has, or how many recipes a
    recipe category holds."""
    found = _need(q, subject)
    uids = _recipes(q, subject) if found["kind"] == "skill" else _things(q, subject)
    return len(uids) == n, f"{len(uids):,} in {found['name']}"


def check_outputs(q, skill, items):
    """The items that in-game things of the skill give are exactly `items`."""
    things = _things(q, skill)
    marks, args = _in(things)
    given = {r["item_uid"] for r in q(f"SELECT DISTINCT item_uid FROM item_sources WHERE source_uid IN ({marks})", *args)}
    wanted = set(_items(q, items))
    return given == wanted, f"{_name(q, skill)} things give {len(given):,} items: {_names(q, given, limit=10)}"


def _places(q, refs):
    """The in-game things of one place or of a list of places, in order, without repeats."""
    out = []
    for ref in (refs if isinstance(refs, (list, tuple)) else [refs]):
        out += [u for u in _things(q, ref) if u not in out]
    return out


def _label(q, refs):
    return ", ".join(_name(q, r) for r in refs) if isinstance(refs, (list, tuple)) else _name(q, refs)


def check_level_gated(q, things, skill, count=None, low=None, high=None, some=False):
    """Every in-game thing of `things` (a place, a category, or a list of them) has a level
    requirement on `skill`; with some=True, at least one has. `count` is how many have one;
    `low` and `high` are the lowest and highest level they ask for."""
    eid = _need(q, skill)["entity"]
    uids = _places(q, things)
    marks, args = _in(uids)
    rows = q(f"""SELECT object_uid, level FROM requirements WHERE type='Level' AND entity=?
                 AND object_uid IN ({marks})""", eid, *args)
    gated = {r["object_uid"] for r in rows}
    levels = [r["level"] for r in rows if r["level"] is not None]
    finding = f"{len(gated):,} of {len(uids):,} in {_label(q, things)} need a level in {_name(q, skill)}"
    if levels:
        finding += f", from {min(levels):g} to {max(levels):g}"
    if gated and len(uids) > 1:
        finding += f": {_names(q, gated)}"
    missing = [u for u in uids if u not in gated]
    if missing and not some:
        finding += f"; no such requirement: {_names(q, missing)}"
    ok = bool(gated) and (some or not missing)
    ok = ok and (count is None or len(gated) == count)
    ok = ok and (low is None or (levels and min(levels) == low)) and (high is None or (levels and max(levels) == high))
    return bool(ok), finding


def check_currency(q, things, currency, role="consume", count=None, some=False):
    """Every in-game thing of `things` (a place, a category, or a list of them) uses up
    (role="consume") or gives (role="produce") the currency `currency`, such as
    Currency:SlayerCoins; with some=True, at least one does. `count` is how many do."""
    cur = _need(q, currency)
    uids = _places(q, things)
    marks, args = _in(uids)
    rows = q(f"""SELECT DISTINCT object_uid FROM currency_amounts WHERE role=? AND currency_uid=?
                 AND object_uid IN ({marks})""", role, cur["uid"], *args)
    doing = {r["object_uid"] for r in rows}
    how = "use up" if role == "consume" else ("give" if role == "produce" else f"name ({role})")
    finding = f"{len(doing):,} of {len(uids):,} in {_label(q, things)} {how} {cur['name']}"
    if doing and len(uids) > 1:
        finding += f": {_names(q, doing)}"
    missing = [u for u in uids if u not in doing]
    if missing and not some:
        finding += f"; not: {_names(q, missing)}"
    ok = bool(doing) and (some or not missing) and (count is None or len(doing) == count)
    return ok, finding

# Sources outside the game's files that a `told` check may name: key -> how the page words it.
TOLD = {
    "owner-play": "From playing the game, told by the site's owner on 1 December 2026. Not in the game's files.",
}


def check_told(q, source):
    """The sentence is NOT from the game's files: someone who plays the game said so. It always
    holds, because there is nothing in the data to test; the page marks the sentence instead."""
    if source not in TOLD:
        raise LookupError(f"{source} is not a known source (overviews.TOLD)")
    return True, TOLD[source]


CHECKS ={name[len("check_"):]: fn for name, fn in globals().items() if name.startswith("check_")}


def run(q, check):
    """One check, written as (name, *arguments) with an optional dict of options last."""
    name, *args = check
    opts = args.pop() if args and isinstance(args[-1], dict) else {}
    try:
        return CHECKS[name](q, *args, **opts)
    except LookupError as e:
        return False, str(e)


def describe(check):
    """A check as one line of plain text, for Data view."""
    name, *args = check
    opts = args.pop() if args and isinstance(args[-1], dict) else {}
    def word(a):
        # a list of references, which may hold groups of references
        return ", ".join(" or ".join(x) if isinstance(x, (list, tuple)) else str(x) for x in a)             if isinstance(a, (list, tuple)) else str(a)
    words = [word(a) for a in args]
    words += [f"{k}={', '.join(v) if isinstance(v, (list, tuple)) else v}" for k, v in opts.items()]
    return f"{name}({'; '.join(words)})"


def refs_in(text):
    return [m.group(2) for m in LINK.finditer(text)]


def parts_of(q, text, problems, page=None):
    """A sentence as linkable parts. A reference that names nothing becomes plain text and a
    problem. A link to `page`, the skill whose page this is, stays plain text."""
    out, at = [], 0
    for m in LINK.finditer(text):
        if m.start() > at:
            out.append({"t": text[at:m.start()]})
        words, ref = m.group(1), m.group(2)
        found = resolve(q, ref)
        if not found:
            problems.append(f"{ref} names nothing in the game's data")
            out.append({"t": words or ref})
        elif found["kind"] == "skill":
            out.append({"t": words or found["name"], "own": found["entity"]} if found["entity"] == page
                       else {"t": words or found["name"], "entity": found["entity"]})
        elif found["kind"] == "category":
            out.append({"t": words or found["name"], "path": found["path"]})
        elif found["kind"] == "thing":
            out.append({"t": words or found["name"], "uid": found["uid"]})
        elif found["kind"] == "type" and found["type"] in TYPE_LISTS:
            key, title, _ = TYPE_LISTS[found["type"]]
            out.append({"t": words or title.lower(), "path": key})
        else:
            problems.append(f"{ref} cannot be a link")
            out.append({"t": words or ref})
        at = m.end()
    if at < len(text):
        out.append({"t": text[at:]})
    return out


# --- A table line as a flow: steps with arrows between them --------------------------------
# The page draws a line as "source → items → output" where the line's wording allows it:
#   Receives   "<items> from <skill>[, for <output>]"            ->  items·skill [→ output]
#              "<a> from <x> + <b> from <y>, for <output>"       ->  a·x + b·y → output   (combined)
#              "<a> from <x> / <b> from <y>, for <output>"       ->  a·x / b·y → output   (either)
#   Feeds      "<items> to <skill>[ for <output>]"               ->  items → output·skill
#              "<items> to <x> for <a> / to <y> for <b>"         ->  items → a·x / b·y, one a row
#   loops      "a → b → c"                               ->  a → b → c
# Anything after another comma is kept as a note beside the flow. A line worded any other way
# has no flow, and the page shows it as written. Only the order on screen changes: the words
# and links are the line's own, so the checks still cover what is shown.
_TAIL = re.compile(r",\s+(for|to)\s+")
_NOTE = re.compile(r",\s+(?!(and|or)\b)(?=\w)")
_LEAD = re.compile(r"^\s*(the|a|an)\s+")


def _is_text(part):
    return not any(k in part for k in ("uid", "entity", "path", "own", "told"))


def _cut(parts, at, start, end):
    """Split parts in two inside text part `at`, dropping its characters start..end."""
    text = parts[at]["t"]
    before = parts[:at] + ([{"t": text[:start]}] if text[:start].strip() else [])
    after = ([{"t": text[end:]}] if text[end:].strip() else []) + parts[at + 1:]
    return before, after


def _split_once(parts, token):
    """(before, after) when the token is in the line's plain text exactly once, else None."""
    hits = [(i, p["t"].find(token)) for i, p in enumerate(parts) if _is_text(p) and token in p["t"]]
    if len(hits) != 1 or parts[hits[0][0]]["t"].count(token) != 1:
        return None
    i, start = hits[0]
    return _cut(parts, i, start, start + len(token))


def _split_first(parts, pattern):
    """(before, after, match) at the first place the pattern is found in plain text, else None."""
    for i, p in enumerate(parts):
        m = pattern.search(p["t"]) if _is_text(p) else None
        if m:
            return _cut(parts, i, m.start(), m.end()) + (m,)
    return None


def _step(parts):
    """A step without a leading "the" or "a"; None when nothing is left."""
    parts = [dict(p) for p in parts]
    if parts and _is_text(parts[0]):
        parts[0]["t"] = _LEAD.sub("", parts[0]["t"])
    parts = [p for p in parts if not _is_text(p) or p["t"].strip()]
    return parts or None


_JOIN = re.compile(r"\s+([+/])\s+")
_FOR = re.compile(r",?\s+for\s+")
_TO = re.compile(r"\s+to\s+")


def _split_all(parts, pattern):
    """(segments, the joiners between them) at every place the pattern is found in plain text."""
    segments, joiners, rest = [], [], parts
    while True:
        cut = _split_first(rest, pattern)
        if not cut:
            return segments + [rest], joiners
        segments.append(cut[0])
        joiners.append(cut[2].group(1) if cut[2].groups() else cut[2].group(0))
        rest = cut[1]


def _aside(items, other, has_tail):
    """Fold a trailing aside into the term: "also X" joins the skills, "such as X" stays with
    the items. Any other aside is the line's note, when nothing follows it."""
    aside = _split_first(other, _NOTE)
    if not aside or not _is_text(aside[1][0]):
        return items, other, None
    first = aside[1][0]["t"].lstrip()
    if first.startswith("also "):
        return items, aside[0] + [{"t": ","}, {"t": first[len("also "):]}] + aside[1][1:], None
    if first.startswith("such as"):
        return items + [{"t": " " + first}] + aside[1][1:], aside[0], None
    return (items, other, None) if has_tail else (items, aside[0], aside[1])


def _terms(pairs, join=None, stack=False):
    """A step of terms: each a run of items with the skill they come from or go to."""
    terms = [{"items": _step(items), "by": _step(by) if by else None} for items, by in pairs]
    return {"join": join, "stack": stack, "terms": terms} if all(t["items"] for t in terms) else None


def flow_of(key, parts):
    """A table line as a flow, or None when its wording does not allow one.
    {"steps": [step, ...], "note": parts or None}; a step is a run of parts, or
    {"join": "+" | "/" | None, "stack": bool, "terms": [{"items": parts, "by": parts or None}]}."""
    parts = [p for p in parts if "told" not in p]
    note = None
    if key == "loops":
        steps = _split_all(parts, re.compile(r"\s+→\s+"))[0]
    elif key == "receives":
        tail = _split_first(parts, _TAIL)
        head, output = (tail[0], tail[1]) if tail else (parts, None)
        segments, joiners = _split_all(head, _JOIN)
        if len(set(joiners)) > 1:
            return None
        pairs = []
        for segment in segments:
            cut = _split_once(segment, " from ")
            if not cut and len(segments) == 1 and not tail:
                return None
            items, source = cut if cut else (segment, None)
            if source:
                items, source, aside = _aside(items, source, bool(tail) or len(segments) > 1)
                note = note or aside
            pairs.append((items, source))
        steps = [_terms(pairs, joiners[0] if joiners else None)] + ([output] if output else [])
    elif key == "feeds":
        segments, joiners = _split_all(parts, _JOIN)
        if len(segments) > 1:
            # "<items> to A for x / to B for y": one item, a branch per destination
            first = _split_first(segments[0], _TO)
            if not first or set(joiners) != {"/"}:
                return None
            branches = [first[1]]
            for segment in segments[1:]:
                lead = segment[0]["t"] if segment and _is_text(segment[0]) else ""
                if not re.match(r"\s*to\s+", lead):
                    return None
                branches.append([{"t": re.sub(r"^\s*to\s+", "", lead)}] + segment[1:])
            pairs = []
            for branch in branches:
                cut = _split_first(branch, _FOR)
                pairs.append((cut[1], cut[0]) if cut else (branch, None))
            steps = [first[0], _terms(pairs, "/", stack=True)]
        else:
            cut = _split_once(parts, " to ")
            if not cut:
                return None
            items, rest = cut
            tail = _split_first(rest, _TAIL) or _split_first(rest, _FOR)
            if tail:
                steps = [items, _terms([(tail[1], tail[0])])]
            else:
                items, other, note = _aside(items, rest, False)
                steps = [items, other]
    else:
        return None
    steps = [s if isinstance(s, dict) else _step(s) for s in steps]
    if not all(steps) or len(steps) < (1 if key == "receives" else 2):
        return None
    return {"steps": steps, "note": _step(note) if note else None}


def flow_parts(flow):
    """Every part a flow shows, in order."""
    out = []
    for step in flow["steps"]:
        if isinstance(step, dict):
            for term in step["terms"]:
                out += term["items"] + (term["by"] or [])
        else:
            out += step
    return out + (flow["note"] or [])


def _skills_in(lines, page):
    """The other skills a row's lines link to, each once, in the order met."""
    seen, out = set(), []
    for line in lines:
        for p in line:
            if p.get("entity") and p["entity"] != page and p["entity"] not in seen:
                seen.add(p["entity"])
                out.append({"t": p["t"], "entity": p["entity"]})
    return out


def for_skill(q, eid):
    """A skill's overview for its page, or None when it has none."""
    written = OVERVIEWS.get(eid)
    if not written:
        return None
    problems, parts, evidence = [], [], []
    for key, label in PARTS:
        lines = []
        for text, checks in written.get(key) or []:
            parts_here = parts_of(q, text, problems, page=eid)
            told = [c[1] for c in checks if c[0] == "told"]
            lines.append(parts_here + ([{"t": "", "told": TOLD.get(told[0], told[0])}] if told else []))
            results = []
            for check in checks:
                ok, finding = run(q, check)
                results.append({"check": describe(check), "holds": ok, "finding": finding})
            evidence.append({"part": label, "text": "".join(p["t"] for p in parts_here), "checks": results,
                             "told": bool(told)})
        if not lines:
            continue
        if key in TABLE:
            # a table row: one line per row line
            row = {"key": key, "label": label, "lines": lines, "flows": [flow_of(key, line) for line in lines]}
            if key in ("receives", "feeds"):
                # the row's skills at a glance, before its lines
                row["skills"] = _skills_in(lines, eid)
            parts.append(row)
        else:
            # a paragraph: the sentences joined
            joined = []
            for n, line in enumerate(lines):
                joined += ([{"t": " "}] if n else []) + line
            parts.append({"key": key, "label": label, "parts": joined})
    return {
        "module": MODULES.get(eid),
        "parts": parts,
        "evidence": evidence,
        "problems": problems,
        "note": "Written by the explorer from the game's data. Each line is checked against the data when the site is built.",
    }
