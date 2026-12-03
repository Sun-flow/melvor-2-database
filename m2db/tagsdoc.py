"""Write docs/tags.md: what the tags table is, every relation in it, and how a page definition reads it.

Usage:  python -m m2db.tagsdoc [--db data/melvor2.db] [--out docs/tags.md]

The relations list and its counts are read from the database's relations and tags tables, and the
example definition from m2db/views.py, so the document cannot drift from them. The prose below
(the migration order, the things that do not fit) is written by hand and kept in this file.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3

from . import views

INTRO = """\
# The tags table

This file is generated. Regenerate it with `python -m m2db.tagsdoc` after a build, or after
changing `m2db/tags.py`, `m2db/views.py` or the hand-written parts of `m2db/tagsdoc.py`.

Every page that lists things decides which things belong in the list. Until now that was done
in five places: item categories (`m2db/categories.py`, with `m2db/boosts.py`), skill tables
(`m2db/tables.py`, `m2db/quests.py`), comparison families (`m2db/compare.py`), the by-level
table (`server.api_skill_progression`, `server.unlock_criteria`) and the lists a group's page
shows (`reverse.CONTAINS`, `reverse.unlocks`). The tags table puts those memberships in one
place, so a page can become a definition: which tags pick its rows, and which shared column
builders fill its columns. Later, a visitor's browser can query the same rows.

## What is in it

`m2db/build.py` runs `m2db/tags.py` at the end of every build. It writes two tables.

`relations` has one row per relation:

| Column | Meaning |
| --- | --- |
| `rel` | The relation's name, such as `found_in` or `unlocked_by.level`. |
| `label` | What players see, in the site's own words ("Found in"). Game field names stay in Data view. |
| `reverse_label` | The label read the other way, from the target ("Items found in it"). |
| `target_kind` | `thing` (target_uid), `entity` (target_entity), `text` (target_text), or `thing+entity`: a thing, and the skill or system with the same id where there is one. |
| `unit` | What `value` measures, where the relation has a value. |
| `origin` | `game`: a field of the game's data. `explorer`: a grouping of ours, made by the rule in `basis`. |
| `basis` | Where the rows come from, in words. |

`tags` has one row per thing, relation and target:

| Column | Meaning |
| --- | --- |
| `id` | The row's number. Rows are written relation by relation, each in its source's order; a definition that keeps that order reads `ORDER BY id`. |
| `uid` | The thing the row is about (the subject). |
| `rel` | The relation (`relations.rel`). |
| `target_uid`, `target_entity`, `target_text` | The target, in the column the relation's `target_kind` names. |
| `value`, `value_max` | A figure where the relation has one: a level, a chance, a quantity or a range. |
| `qualifier` | A word that narrows the row: the requirement list's field, a bonus's skill, a category's family. |
| `list_no`, `is_or` | For requirements: which of the thing's lists the row is in (rows of one list share `uid`, `rel` prefix and `list_no`), and whether it joins the list with "or". For `listed_by`, `list_no` is the place in the entity's list. |
| `in_game` | The subject's `objects.in_game`. Every thing is tagged; a definition keeps only things in the game unless it says otherwise. |
| `target_in_game` | The target thing's `objects.in_game`. |
| `src_table`, `src_id`, `json_path` | The row it was read from: `objects` and `items` by uid, `entity_members` by rowid, every other table by id; and where in the game's data file. |

Indexes: `(rel, target_uid)`, `(rel, target_entity, value)`, `(rel, target_text)`, `(uid, rel)`.

Combat stats and recipe experience and time are not tagged yet.
"""

DEFINITIONS = """\
## How a definition is written

A definition is plain data in `m2db/views.py`: a dict that could be written out as JSON. It names

- `rows`: the tag predicate. `{"rel": "boosts", "each": "target_entity"}` makes one view per
  target of the relation, each holding the things tagged with it in `id` order. `in_game: 1`
  keeps things in the game only.
- `detail`: where each row's own data comes from, where the tag alone does not carry it.
- `columns`: in page order, each with its key, label (`{name}` is the target's name), kind, the
  builder that fills it (a name in `views.BUILDERS`), the builder's `args`, and `only` where
  the column belongs to one target's view.
- `sort`, `pick`: the row order and a "Show only" list.
- `compare`: the columns of the comparison made from the same rows.
- `feeds`: the outputs made from it.

A builder takes `(ctx, target, uid, item, **args)` and delegates to the function that already
did the work. A renderer asks a builder for a value and lays it out its own way, so the skill
page's table and the comparison share builders but not cell shapes.

The first definition, `views.BOOSTS`, feeds three outputs from one set of tags:

```json
{boosts}
```

`views.members(q, views.BOOSTS)` reads the `boosts` tags (in the game only, in `id` order) and
returns `{skill or system: {item uid: item}}`. The skill page's "Items that boost" table
(`tables.item_boosts`), the Boosts item categories (`categories.build`) and the "Boosts by
skill" comparisons (`compare.boost_groups`) all iterate it. The rule that decides which items
boost which skill stays in one place, `boosts.by_entity`, which `m2db/tags.py` calls to write
the tags.

What stayed a named builder, and why:

- `bonus_kinds` (`compare.boost_columns`): a comparison's bonus columns are named from every
  row's bonuses at once (a kind of bonus, split by its condition, and by the list it sits in only
  where one kind and condition comes from more than one list). That is a procedure over the whole
  group, not a per-row value, so it is a builder the definition names rather than options.
- The bonus rows themselves (`detail: boost_rows`, which is `boosts.by_entity`): a tag is one row
  per item and skill, so the item's bonus sentences for that skill are read from the rule's
  output. A tag naming one bonus row each would let the rows come from the tags too.
"""

MIGRATION = """\
## Migration order still to do

1. Found in and Used in: categories and comparisons from `found_in` / `used_in` (the tags
   already match the categories exactly; `compare.relation_groups` then needs its per-item
   sources and uses as builders).
2. Skill tables and quests (`tables.TABLES`, `quests.table`): rows by `owned_by` or
   `unlocked_by.level` on the owning skill, columns as builders over `api_object`.
3. The lists a group's page shows (`reverse.CONTAINS`): the `parent.*`, slot, element, ammo and
   heist relations, one definition per container and key.
4. The remaining category families (`in_category`), then `categories.build` itself as
   definitions, so `in_category` stops being a copy of its output.
5. The by-level table (`server.api_skill_progression`): rows from `unlocked_by.level` and
   `owned_by`, its criteria from the `unlocked_by.*` lists.
6. The comparison stat families (`compare.equipment_groups`, `monster_group`, `food_group`),
   which need the combat `stat` tags first.
"""

MISFITS = """\
## Things that do not fit cleanly

- `located_in` copies what `server.locations_for` reads: every edge from a combat area's
  Enemies, a dungeon's Enemy, a Thieving location's AvailableDistractions and an Agility course's
  Paths, whatever its path. That includes 9 edges from a dungeon's UnlockRequirements (a kill
  count, not a place the monster is in), and 8 pairs appear twice (a place listing the thing
  more than once). Kept so a page moved to tags stays the same; worth fixing in both together.
- `boosts` qualifier: on Combat's rows it is a list (the combat skills the item's bonuses name,
  `generic` for one naming none) joined by commas in one text column.
- `found_in` and `used_in` set two targets (the BankTagCategory and, where one has the same id,
  the skill or system). The Upgrade tag has no entity.
- `produces.*`: `value` is the explorer's chance estimate (NULL where the data gives none) and
  the quantity is text in `qualifier` ("1-3"), since one row has only one numeric range.
- Every statistic requirement (items found, dungeons completed, monsters' tasks, Slayer
  masters' tasks, Astrology events, animals trapped, currency from sales, Agility courses) is one
  relation, `*.statistic`; which statistic is in the requirement row's data.
- `owned_by` copies `objects.entity`, which includes owners the build derived; the qualifier is
  `objects.entity_basis`, so the derived ones can be told apart. The relation's origin is `game`.
- `in_category` holds every category, twins included; an item's page shows only the kept twin
  (`same_as`), so a definition reading it has to do the same.
- `categories.build` runs inside the tags build before the tags are written, so its Boosts
  family is empty there. `in_category` leaves that family out, so nothing depends on it.
- One `currency_amounts` row has role `reference`; it is not tagged.
- Two builds of the same game data list `skill_links` in different orders unless Python's string
  hashing is fixed (`PYTHONHASHSEED=0`), because the build reads a set of strings. That reorders
  the "links in" and "links out" lists on skill pages from build to build. `m2db.exportdiff`
  comparisons need builds made with the same seed.
"""


def render(con):
    con.row_factory = sqlite3.Row
    counts = dict(con.execute("SELECT rel, count(*) FROM tags GROUP BY rel").fetchall())
    total = sum(counts.values())
    out = [INTRO, f"## The relations\n\n{total:,} rows in {len(counts)} relations, from the game build in "
                  f"the database this file was made from.\n",
           "| Relation | Label | Read the other way | Target | Unit | Origin | Rows | Basis |",
           "| --- | --- | --- | --- | --- | --- | ---: | --- |"]
    for r in con.execute("SELECT * FROM relations ORDER BY rowid"):
        cells = [f"`{r['rel']}`", r["label"], r["reverse_label"], r["target_kind"], r["unit"] or "",
                 r["origin"], f"{counts.get(r['rel'], 0):,}", r["basis"]]
        out.append("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")
    out.append("")
    out.append(DEFINITIONS.replace("{boosts}", json.dumps(views.BOOSTS, indent=2, ensure_ascii=False)))
    out.append(MIGRATION)
    out.append(MISFITS)
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    ap.add_argument("--out", default=os.path.join("docs", "tags.md"))
    args = ap.parse_args(argv)
    con = sqlite3.connect(f"file:{os.path.abspath(args.db).replace(os.sep, '/')}?mode=ro", uri=True)
    text = render(con)
    con.close()
    with open(args.out, "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
