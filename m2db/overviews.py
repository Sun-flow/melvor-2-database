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
    type:Enemy                every thing of a type (in checks only)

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
    words = [", ".join(a) if isinstance(a, (list, tuple)) else str(a) for a in args]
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
            out.append({"t": words or found["name"]} if found["entity"] == page
                       else {"t": words or found["name"], "entity": found["entity"]})
        elif found["kind"] == "category":
            out.append({"t": words or found["name"], "path": found["path"]})
        elif found["kind"] == "thing":
            out.append({"t": words or found["name"], "uid": found["uid"]})
        else:
            problems.append(f"{ref} cannot be a link")
            out.append({"t": words or ref})
        at = m.end()
    if at < len(text):
        out.append({"t": text[at:]})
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
            parts.append({"key": key, "label": label, "lines": lines})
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
