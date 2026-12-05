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

`m2db/build.py` runs `m2db/tags.py` at the end of every build. It writes five tables:
`relations`, `tags`, `tag_details`, `vocab` and `facts`.

`relations` has one row per relation:

| Column | Meaning |
| --- | --- |
| `rel` | The relation's name, such as `found_in` or `unlocked_by.level`. |
| `label` | What players see, in the site's own words ("Found in"). Game field names stay in Data view. |
| `reverse_label` | The label read the other way, from the target ("Items found in it"). |
| `target_kind` | `thing` (target_uid), `entity` (target_entity), `text` (target_text), `thing+entity` (a thing, and a skill or system where there is one, as `basis` says), or `none` (no target, only a value). |
| `family` | What kind of fact it records: `requirement`, `goal` (quest and Mastery Guild goals), `guild`, `membership`, `classification`, `economy`, `production`, `effect`, `limit`, `combat` (stats, ratings, monster levels, healing) or `action` (experience and time). |
| `value_kind` | What `value` measures, where the relation has a value: `level`, `count`, `quantity`, `step`, `chance`, `priority`, `bonus`, `share` (from 0 to 1), `points`, `stat` (as the stat's `number_format` writes it), `rating`, `healing`, `xp` or `ms` (milliseconds). |
| `origin` | `game`: a field of the game's data. `explorer`: a grouping of ours, made by the rule in `basis`. |
| `basis` | Where the rows come from, in words. |
| `display` | For a requirement, goal or guild relation, how a page draws one of its tags as a pill, as JSON (below). Empty for the others. |
| `display_origin` | `explorer` where `display` is set: the drawing rule is ours, whatever the relation's own origin. |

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
| `src_table`, `src_id`, `json_path` | The row it was read from: `objects`, `items` and `monsters` by uid, `entity_members` by rowid, every other table by id; and where in the game's data file. |

Indexes: `(rel, target_uid)`, `(rel, target_entity, value)`, `(rel, target_text)`, `(uid, rel)`,
`(src_table, src_id)`.

`tag_details` holds facts of a tag that its columns do not hold, one row per tag and key:

| Column | Meaning |
| --- | --- |
| `tag_id` | The tag (`tags.id`). |
| `key` | {detail_keys} |
| `value`, `value_text` | The fact, as a number or as text. |

`vocab` holds the explorer's words for the game's ids: `kind`, `key` (the game's id), `word`,
`origin` and `basis`. Kind `statistic_verb` is the verb that leads a statistic requirement's or
goal's pill, keyed by the statistic's id. A statistic with no verb is drawn as its words
(`tags.STATISTICS_WITHOUT_VERB`, in `relations.json` as `statistics_without_verb`):

{no_verb}

`facts` holds figures the game's data does not hold: `key`, `subject` (empty: it applies to every
thing the key names), `value`, `value_text`, `origin` and `basis`. Origin `owner` is a figure the
owner gave, with the date in its basis.

{vocab_facts}

### Drawing a requirement

A requirement relation's `display` says how a page draws one of its tags, in its prefix's mode:
`unlock` (`unlocked_by.*`), `feature` (`feature_needs.*`) or `shown` (`shown_when.*`: the thing
is shown only then). Goal relations draw in mode `goal`, `while`, `trigger` or `condition`, guild
relations in mode `guild` (below). Its keys:

- `shape`: `level` (a level pill: picture, a bar to the cap, the level), `pill`
  (`[ lead : chips ]`) or `words` (the requirement's text, after the lead where there is one; no
  drawing yet). In mode `shown` every drawing leads with the `shown` icon, words included.
- `lead`: `{"icon": name}` a symbol (unlock, quest, shop, guild, shown), `{"word": w}` an action
  word, or `{"word_from": "verb"}` the requirement's `verb`: the verb of the statistic it counts,
  or for a goal condition of a combat style or stance whose it is ("enemy uses").

`relations.json` also gives what a page says around the drawings (`tags.LEAD_ICONS`,
`DISPLAY_WORDS`, `ORIGIN_WORDS`): `icons`, the word said for each lead icon (screen readers hear
it; `pay` leads a one-time payment); `words`, the words between and around pills ("or",
"through" before a parent, "level", "No requirement"); and `origins`, what a page says of a
figure's origin, as the note under a level bar names the cap's source.
- `lead_picture`: `entity`, the picture of the skill or system the row names, or `target`.
- `chips`: the things named, in order: `target`, or `constellation` then `target`; for a goal also
  `{"named": Field}`, the thing the goal's `named.<Field>` detail names, drawn where it is set.
- `extras` (goals): `[{"flag": key, "text": words}]`, a plain chip with the words where the
  goal's flag detail is set (`using_bait`: "with bait").
- `value`: `{"show": "times", "above": 1}` "× N" on the target's chip (the last chip where there is no target), left out at 1;
  `{"show": "label", "template": "Step {step}"}` a plain chip from the requirement's fields;
  `{"show": "text", "text": "completed"}` a word on the target's chip; `{"show": "bar", "cap": ...}`
  a bar to the cap, `{"fact": "skill_level_cap"}` or `{"rel": "level_cap", "of": "target"}`;
  `{"show": "percent"}` the value (a share) as a percentage. In a goal's or guild relation's
  template, `{value}` is the tag's value.
- `needs`: fields the requirement must have for this drawing; without one it is drawn as its text.
- `alternatives`: `one_pill` where requirements of the relation joined by "or" share one pill
  (`[ equip : A or B ]`), `separate` where each is drawn alone.

{displays}

### A requirement as data

`m2db/reqs.py` reads a requirement from its tag, its `tag_details`, its relation, `vocab`,
`facts` and the `constellation` and `level_cap` tags of what it names, all loaded once. Every
page that shows a requirement gets this shape (`req`), here an Astrology node requirement:

```json
{req_example}
```

`level` is set for a level relation, `value` for a count or quantity, `step` counts from 1 (the
game's Step counts from 0; the owner confirmed counting from 1, 5 December 2026), `count` is the techniques an AgilityNumTechniquesLevel requirement
asks for, `level_cap` the cap its bar runs to. `text` is the requirement in words, `json_path` the
place in the game's data it is read from (Data view shows it beside each pill). A quest step
requirement also gives `quest_task` (the game's Task field, as written) and, for
QuestTaskGoalActive, `goal_id`. The owner's reading of these, probable and not settled (5 December
2026): Task is the questline, GoalId the step within it. The drawings do not use them.

`group_key` puts alternatives in one pill: requirements of one "or" run whose relation draws its
alternatives in one pill (`alternatives: one_pill`) share the key `r<first tag id of the
run>:<rel>` (with `:<skill>` where the pill's lead shows the skill); every other requirement has
its own key, `t<tag id>`. A page draws the requirements with one key as one pill (`[ equip : A or
B ]`), in list order, and needs no grouping of its own.

`same_as` marks a requirement worded the same as an earlier member of its run: the earlier one's
tag id. The first of them has `rows`, how many rows of the run it stands for. A page leaves out a
requirement with `same_as`, and needs no dedupe of its own.

The game's requirement lists give each row only `IsOr`, which joins it to the row before; there
is no nesting or operator. A row flagged "or", or followed by one, carries its run as `or_group`:
the row before the first "or" and the "or" rows after it, in list order. `members` are their tag
ids; a member the same list does not carry (an Unlocks row, an acquisition row, which show only
the requirement that names the page's thing) is also given whole in `partners`. `grouping` says
how far the data settles it:

{groupings}

```json
{group_example}
```

`server.unlock_criteria` gives the display requirements as one block per run (`kind` `shown` or
`shown_after`, after its first member), with every member but those with `same_as`, and the
run's `or_group`. A run whose every member is a quest step the thing's own conditions already
name is left out, and so is a run worded as an earlier block. Every block also carries `text`, its
line in words, which a page shows for a block it draws no pill for (`none`, `quest_content`).
Icy Doorway's three display rows (the same quest step, Task 2, 4 and 6) are one requirement with
`rows: 3`:

```json
{shown_example}
```

### Goals

`m2db/goals.py` tags every goal of a quest task (`Goals`, `ConditionGoals`) and of a Mastery
Guild task (`Goal`, `ConditionGoal`, `TriggerGoal`): `goal.<kind>`, `goal_while.<kind>` and
`goal_trigger.<kind>`, and each entry of a goal's `Data.Conditions` as `goal_condition.<kind>`
(its `goal_tag` detail is the goal's tag). The subject is the quest or the task: a quest's steps
are entries of the quest's own Steps list with no id in the objects table, and the requirements
that name a step (QuestStepActive) name the quest and a Step number, so the step and the task
are `tag_details` (`step`, `task`, from 1). `qualifier` is the field, `list_no` the list (one per
step, task and field; one per field for a guild task), `target_uid` the thing the goal names
(NULL for "any monster" or a total), `target_entity` its component's skill or system, `value` its
amount. A kind a requirement has too (level, statistic, technique, equipped, ...) keeps the
requirement's kind and drawing.

`goals.of_thing(uid)` reads them back in the shape of a requirement, with the goal's words
(`details.goal_line`) as `text`, the other things it names in `named`, its flags and its
conditions. A quest page's step lines carry it as `goal` beside the words; a guild task's page
and its skill's guild table carry `goals`:

```json
{goal_example}
```

### The Mastery Guild

`points_required` is a rank's PointPercentRequired (a share; what it is a share of is in the
game's code), `base_points` a difficulty's BasePoints, `follows_task` a task's LinkedTask (the
task before it in its chain), `guild_skill` the skill a task belongs to (origin `explorer`:
qualifier `listed` where the skill's list names it, `goal` where only its goals do). A task's
difficulty is its `parent.category` tag; a rank's reward is the `gives_bonus` tags of the guild
bonus whose `unlocked_by.guild_rank` tag names it. A skill page's ranks carry
`points_required`, its tasks `goals` and `tags` (the ids of the task's guild tags):

```json
{guild_example}
```

### Figures

`m2db/figures.py` tags what the stat blocks, the comparisons and the by-level table show:
`stat` (target the CombatStat, value as the data states it; the stat's `number_format` tag says
how the game writes it), `power_rating` and `protection_rating` (target the damage type),
`enemy_level` (a monster's level per combat skill), `heals` (a food's BaseHealing),
`experience` and `interval` (qualifier the field). `tests/test_figures_query.py` checks that
they equal the comparison cells, the stat blocks and the by-level table's experience and times.
The game's data states no mastery experience.

```json
{figure_example}
```

### Querying the tags

`m2db/query.py`'s `select(q, rel=..., target=..., where=..., columns=[...], order=...)` reads
tags from SQLite; `views.rows` and `views.members` read their definitions' rows through it. Its
docstring gives the same query over `tags.json`, the columnar file `m2db.export` writes for a
query page and for build-time queries: one array per column, `rel`, `target_entity`,
`target_text`, `qualifier` and `src_table` as indexes into string tables, uids as integers,
`tag_details` alongside. A column no row fills is left out, and a column most rows leave null is
sparse: `{"gaps": [...], "v": [...]}`, the rows it fills as distances from the row before, and
their values (`query.column` reads either). Things (uid to name, type, path, entity, in_game, picture) are
`index.json`. {tags_json_size}

```json
{tags_json_head}
```

```python
query.select(q, rel="goal_while.statistic", where={"detail.statistic": "MelvorBase:FletchingItemGained",
             "value": (">=", 100)}, columns=["uid", "target_uid", "value"])
```
"""

DEFINITIONS = """\
## How a definition is written

A definition is plain data in `m2db/views.py`: a dict that could be written out as JSON, and is:
`m2db.export` writes every definition, with what each builder gives, to `definitions.json`. It
names

- `rows`: the tag predicate, in one of two shapes.
  - `{"rel": "boosts", "each": "target_entity"}` (or `"each": "target_uid"`) makes one view per
    target of the relation, each holding the things tagged with it in `id` order
    (`views.members`).
  - `{"rel": "type", "target_text": "Prayer", "and": [...], "order": "list_no"}` makes one list:
    the things with a row matching the first condition (any of `target_uid`, `target_entity`,
    `target_text`, `qualifier`), in `id` or `list_no` order, that also have a row matching every
    condition in `and` (`views.rows`).
  - `in_game: 1` keeps things in the game only; without it every thing is kept.
- `detail` / `row_detail`: where each row's own data comes from, where the tag alone does not
  carry it (all rows at once, or one row at a time).
- `columns`: in page order, each with its key, label (`{name}` is the target's name), kind (the
  builder's name where it is left out), the builder that fills it (a name in `views.BUILDERS`),
  the builder's `args`, and `only` where the column belongs to one target's view.
- `sort`, `pick`, `sections`: the row order, a "Show only" list, and the sections rows fall in.
- `compare`: the comparison made from the same rows, or its words.
- `feeds`: the outputs made from it.

A builder takes `(ctx, target, uid, item, **args)` and delegates to the function that already
did the work. A renderer asks a builder for a value and lays it out its own way, so the skill
page's table and the comparison share builders but not cell shapes.

These are the definitions so far:

{list}

### Boosts

`views.BOOSTS` feeds three outputs from one set of tags:

```json
{boosts}
```

`views.members(q, views.BOOSTS)` reads the `boosts` tags (in the game only, in `id` order) and
returns `{skill or system: {item uid: item}}`. The skill page's "Items that boost" table
(`tables.item_boosts`), the Boosts item categories (`categories.build`) and the "Boosts by
skill" comparisons (`compare.boost_groups`) all iterate it. The rule that decides which items
boost which skill stays in one place, `boosts.by_entity`, which `m2db/tags.py` calls to write
the tags.

### Found in and Used in

`views.FOUND_IN` and `views.USED_IN` make one view per bank tag (`target_uid`), in the game or
not. The Found in and Used in item categories (`categories.build`), the item page's tags made
from them (`categories.of_items`), and the comparisons (`compare.relation_groups`, with the
by-kind sections and the by-source view) all read their members. A comparison's columns, its
"Given by" or "Used as" list, its sections and its words are in the definition:

```json
{found_in}
```

### Skill tables and quests

Each skill table (`views.TABLES`) and the quest table (`views.QUESTS`) is a list definition,
drawn by `tables.render`. A level table picks the things of its type with a level requirement in
the table's skill; a criteria table those of its type filed under the skill; the quest table the
Quests system's own list, in its order. Each builder returns the table's cell:

```json
{prayers}
```

```json
{distractions}
```

```json
{quests}
```

A new table whose columns are existing builders is a definition and nothing else: add it to
`views.TABLES` (its type needs an entry in `overviews.TYPE_LISTS` for its list page). For
example, Agility techniques (on the Agility page; `tests/test_definitions.py` checks it):

```json
{techniques}
```

### What stayed a named builder, and why

- `bonus_kinds` (`compare.boost_columns`): a comparison's bonus columns are named from every
  row's bonuses at once (a kind of bonus, split by its condition, and by the list it sits in only
  where one kind and condition comes from more than one list). That is a procedure over the whole
  group, not a per-row value, so it is a builder the definition names rather than options.
- The bonus rows themselves (`detail: boost_rows`, which is `boosts.by_entity`): a tag is one row
  per item and skill, so the item's bonus sentences for that skill are read from the rule's
  output. A tag naming one bonus row each would let the rows come from the tags too.
- `tag_sources` and `tag_uses` (row details of Found in and Used in): which of an item's sources
  or uses belong to the bank tag's skill or system is read from the item's own page
  (`server.api_item_guide`, `server.api_item_uses`) and the thing's owner (`compare.belongs`; a
  monster or dungeon belongs to Combat whoever lists it), or a level the thing needs in the skill
  (a spell, owned by Combat, needs a Magic level), or for Quests any requirement there (a recipe
  shown while a quest step is active); a container's contents belong where the container is got
  (`views.tag_sources`, three containers deep). Uses count what uses the item up (role `consume`),
  what the item's own capabilities make it (`server.capability_uses`, role `use`: the toolbelt slot
  type or trap type the capability names, or the skill a FishingBait or Compost capability's
  bonuses are for) and an animal's `PreferredBait` (`labels.USE_REFERENCES`).
  The tags do not hold the item page's ways, levels and chances, so each Found in or Used in
  column is a builder over those (`source_level`, `use_level`, `source_count`, `use_count`,
  `source_list`, `use_list`, `best_chance`, `sells_for`, `source_ways`, `use_ways`).
- The by-kind sections read `categories.main_kinds`: an item's kind is the first of its item
  categories in the Item categories page's order, a procedure over the categories, not a tag.
  The families it looks at, the "Other items" section and the "no source there" section are
  declared in the definition.
- The by-source view (`compare.by_source`) is one procedure over every row's sources, named by
  `by_source: true`.
- The skill-table builders read the thing's page (`server.api_object`) through `tables.cell`,
  and the quest builders call `m2db/quests.py`: the figures (requirements worded as sentences,
  stats, effects, what a quest gates) are not in the tags.
- A table's key, title and noun come from `overviews.TYPE_LISTS`, which the list pages share.
"""

MIGRATION = """\
## Migration status

Done, each with an export identical to the one before (`m2db.exportdiff`):

1. Boosts: the skill page's table, the categories and the comparisons from `boosts`.
2. Found in and Used in: categories, item tags and comparisons from `found_in` / `used_in`.
3. Skill tables and quests (`views.TABLES`, `views.QUESTS`): rows from `type`, `owned_by`,
   `unlocked_by.level` and `listed_by`, columns from the shared builders.

Left, in this order:

1. The lists a group's page shows (`reverse.CONTAINS`): the `parent.*`, slot, element, ammo and
   heist relations, one definition per container and key. With them, the site's `tableLists`
   (`site/src/lib/reverse.ts`) and `ownTable` (`Contains.astro`), which find a table's rows that
   name a page's thing by scanning `tables.json` cells: the cells name things the tags do not
   all hold yet (a prayer's "Used up on", a spell's attack), so the mapping stays in the site.
2. The remaining category families (`in_category`), then `categories.build` itself as
   definitions, so `in_category` stops being a copy of its output.
3. The by-level table (`server.api_skill_progression`): rows from `unlocked_by.level` and
   `owned_by`, its criteria from the `unlocked_by.*` lists.
4. The comparison stat families (`compare.equipment_groups`, `monster_group`, `food_group`):
   the `stat`, `power_rating`, `protection_rating`, `enemy_level` and `heals` tags hold their
   figures (tested equal), so each family can become a definition.
5. The by-level table's experience and time: the `experience` and `interval` tags hold them
   (tested equal).

Two builds of the same game data give the same database and the same export, whatever Python's
string hashing (`tests/test_determinism.py`; its docstring gives the commands that check the
export too), so a baseline for `m2db.exportdiff` can be taken at any time.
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
  relation, `*.statistic`; which statistic is in `tag_details` (key `statistic`).
- `owned_by` copies `objects.entity`, which includes owners the build derived; the qualifier is
  `objects.entity_basis`, so the derived ones can be told apart. The relation's origin is `game`.
- `in_category` holds every category, twins included; an item's page shows only the kept twin
  (`same_as`), so a definition reading it has to do the same.
- `categories.build` runs inside the tags build before the tags are written, so its Boosts
  family is empty there. `in_category` leaves that family out, so nothing depends on it.
- One `currency_amounts` row has role `reference`; it is not tagged.
- A goal relation's `target_kind` is `thing+entity`, but its `target_uid` is NULL where the goal
  names no thing (a kill of any monster, a total). 15 CombatDamageDealtByEffect goals name
  `MelvorBase:Bleed`, which matches no thing; the id is their `target_ref` detail.
- `interval` holds pairs (shortest and longest) as one row with `value_max`, and every other
  time field as its own row; a 0 is left out, as the thing's page leaves it out.
- The words of a quest goal (`details.goal_line`) name its things through `combat.by_ref`, which
  names none for an id two kinds share (ClimbingHook is an item and a recipe); the goal's tag
  reads the build's edge, so its `target` is set there while the words' `things` are empty.
"""


def row(cells):
    return "| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |"


def intro(con):
    """INTRO with the detail keys, vocabulary, facts, drawings and examples read from the database."""
    from . import goals, guild, query, reqs, server, tags
    keys = " ".join(f"`{k}`: {v}." for k, v in reqs._detail_keys().items())
    no_verb = "\n".join(f"- `{k}`: {v}." for k, v in sorted(tags.STATISTICS_WITHOUT_VERB.items()))
    vocab = ["| Kind | Key | Word | Origin |", "| --- | --- | --- | --- |"]
    vocab += [row([v["kind"], f"`{v['key']}`", v["word"], v["origin"]])
              for v in con.execute("SELECT * FROM vocab ORDER BY kind, key")]
    facts = ["| Fact | Subject | Value | Origin | Basis |", "| --- | --- | --- | --- | --- |"]
    facts += [row([f"`{f['key']}`", f["subject"] or "every", "%g" % f["value"] if f["value"] is not None else f["value_text"],
                   f["origin"], f["basis"]]) for f in con.execute("SELECT * FROM facts ORDER BY key")]
    displays = ["| Relation | Drawing |", "| --- | --- |"]
    displays += [row([f"`{r['rel']}`", f"`{r['display']}`"])
                 for r in con.execute("SELECT rel, display FROM relations WHERE display IS NOT NULL ORDER BY rowid")]
    groupings = "\n".join(f"- `{k}` ({o}): {b}." for k, (o, b) in reqs.GROUPINGS.items())
    node = con.execute("""SELECT src_id FROM tags WHERE src_table='requirements' AND rel='unlocked_by.astrology_node'
                          ORDER BY id LIMIT 1""").fetchone()
    first_or = con.execute("""SELECT t.src_id FROM tags t JOIN tag_details d ON d.tag_id=t.id AND d.key='type'
                              WHERE t.src_table='requirements' AND t.is_or=1 AND d.value_text='EquipmentItemEquipped'
                              ORDER BY t.id LIMIT 1""").fetchone()
    server.DB_PATH = con.execute("PRAGMA database_list").fetchone()[2].replace(os.sep, "/")
    shown = lambda d: json.dumps(d, indent=2, ensure_ascii=False)
    group = reqs.or_group(first_or[0]) if first_or else None
    if group:
        # As an Unlocks row gives it: only the requirement naming the page's thing is on the row.
        group = reqs.slim_group(group, {group["members"][-1]["tag_id"]})
        group["partners"] = [{k: m[k] for k in ("tag_id", "rel", "type", "is_or", "text", "group_key")}
                             for m in group.get("partners", [])]
    icy = con.execute("SELECT uid, entity FROM objects WHERE name='Icy Doorway'").fetchone()
    shown_block = next((b for b in server.unlock_criteria(icy["uid"], icy["entity"])["blocks"] if b["kind"] == "shown"),
                       None) if icy else None
    if shown_block:
        shown_block = dict(shown_block, reqs=[{k: x.get(k) for k in ("tag_id", "rel", "text", "step", "quest_task",
                                                                      "group_key", "rows")} for x in shown_block["reqs"]])
        shown_block["or_group"] = dict(shown_block["or_group"], partners=[
            {k: m.get(k) for k in ("tag_id", "quest_task", "same_as")} for m in shown_block["or_group"]["partners"]])
    quest = con.execute("SELECT uid FROM objects WHERE type='Quest' AND json LIKE '%ArcheryTarget%' ORDER BY uid").fetchone()
    goal = next((g for g in goals.of_thing(quest["uid"]).values() if g["rel"] == "goal.kill"), None) if quest else None
    if goal:
        goal = {k: v for k, v in goal.items() if k != "json_path"}
    guild._cache.clear()
    wc = guild.skill_guild("MelvorBase:Woodcutting") or {"ranks": [], "tasks": []}
    task = next((t for t in wc["tasks"] if any(g.get("conditions") for g in t["goals"])), wc["tasks"][0] if wc["tasks"] else None)
    guild_example = {"rank": {k: wc["ranks"][1][k] for k in ("rank", "percent", "points_required")} if len(wc["ranks"]) > 1 else None,
                     "task": {k: task[k] for k in ("uid", "name", "difficulty", "base_points", "goals", "tags")} if task else None}
    item = con.execute("""SELECT t.uid FROM tags t JOIN objects o ON o.uid=t.uid WHERE t.rel='power_rating'
                          AND o.type='Item' AND o.in_game=1 ORDER BY t.id""").fetchone()
    recipe = con.execute("SELECT uid FROM tags WHERE rel='interval' AND qualifier LIKE '%/%' ORDER BY id").fetchone()
    cols = ("id", "uid", "rel", "target_uid", "value", "value_max", "qualifier")
    figures = (query.select(server.q, rel=["stat", "power_rating"], where={"uid": item["uid"] if item else -1}, columns=cols)[:2]
               + query.select(server.q, rel=["experience", "interval"], where={"uid": recipe["uid"] if recipe else -1},
                              columns=cols))
    data = query.columnar(server.q)
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    import gzip
    size = (f"In this build it is {len(raw) / 1e6:.1f} MB, {len(gzip.compress(raw, 9)) / 1e3:,.0f} kB gzipped, for "
            f"{data['count']:,} tags and {len(data['details']['tag_id']):,} details.")
    head = {"count": data["count"],
            "strings": {k: [x if len(x) < 30 else x[:28] + "..." for x in v[:3]] + (["..."] if len(v) > 3 else [])
                        for k, v in data["strings"].items()},
            "tags": {k: _head(v) for k, v in data["tags"].items()},
            "details": {k: _head(v) for k, v in data["details"].items()}}
    compact = lambda d: json.dumps(d, ensure_ascii=False, separators=(", ", ": "))
    head_text = "{\n" + ",\n".join(f'  "{k}": ' + (compact(v) if not isinstance(v, dict) else "{\n" + ",\n".join(
        f'    "{c}": {compact(x)}' for c, x in v.items()) + "\n  }") for k, v in head.items()) + "\n}"
    return (INTRO.replace("{detail_keys}", keys).replace("{vocab_facts}", "\n".join(vocab) + "\n\n" + "\n".join(facts))
            .replace("{no_verb}", no_verb)
            .replace("{displays}", "\n".join(displays)).replace("{groupings}", groupings)
            .replace("{req_example}", shown(reqs.of(node[0])) if node else "")
            .replace("{group_example}", shown(group) if group else "")
            .replace("{shown_example}", shown(shown_block) if shown_block else "")
            .replace("{goal_example}", shown(goal) if goal else "")
            .replace("{guild_example}", shown(guild_example))
            .replace("{figure_example}", shown(figures))
            .replace("{tags_json_size}", size).replace("{tags_json_head}", head_text))


def _head(col):
    """The first values of a tags.json column, dense or sparse."""
    if isinstance(col, dict):
        return {"gaps": col["gaps"][:4] + ["..."], "v": col["v"][:4] + ["..."]}
    return col[:6] + ["..."]


def render(con):
    con.row_factory = sqlite3.Row
    counts = dict(con.execute("SELECT rel, count(*) FROM tags GROUP BY rel").fetchall())
    total = sum(counts.values())
    out = [intro(con), f"## The relations\n\n{total:,} rows in {len(counts)} relations, from the game build in "
                       f"the database this file was made from.\n",
           "| Relation | Label | Read the other way | Target | Family | Value | Origin | Rows | Basis |",
           "| --- | --- | --- | --- | --- | --- | --- | ---: | --- |"]
    for r in con.execute("SELECT * FROM relations ORDER BY rowid"):
        cells = [f"`{r['rel']}`", r["label"], r["reverse_label"], r["target_kind"], r["family"], r["value_kind"] or "",
                 r["origin"], f"{counts.get(r['rel'], 0):,}", r["basis"]]
        out.append(row(cells))
    out.append("")
    shown = lambda d: json.dumps(d, indent=2, ensure_ascii=False)
    listed = "\n".join(f"- `{d['key']}`: " + "; ".join(d.get("feeds") or [
        f"the {d['key']} table on the {d['type']} list page and its skill's page (tables.render)"])
        for d in views.DEFINITIONS)
    text = DEFINITIONS.replace("{list}", listed)
    for key, d in (("boosts", views.BOOSTS), ("found_in", views.FOUND_IN), ("prayers", views.PRAYERS),
                   ("distractions", views.DISTRACTIONS), ("quests", views.QUESTS), ("techniques", views.EXAMPLE_TABLE)):
        text = text.replace("{" + key + "}", shown(d))
    out.append(text)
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
