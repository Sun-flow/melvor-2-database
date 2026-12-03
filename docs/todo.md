# To do

Work that is agreed but not started. Each entry says what it is for and what done looks like.

## Items that benefit each skill

Many items give bonuses to a skill. Mortar and Pestle gives "+3% Output Doubling chance in
Herblore", "+2% Herblore XP" and "-1% Herblore Preparation interval". Straw Hat gives "+8% product
quantity in Farming" and Disease and Pest Protection in Farming. A skill's page should surface
these.

Done: each skill page has an "Items that boost" table (`m2db/tables.py`, `item_boosts`): the
item, the slot or use that carries the bonus, its bonuses to the skill and its sources.

Done: an item carries three rows of skill tags. Found in (source) and Used in (usage) are the
game's own bank tags. Boosts (benefit) is a category family with one category per skill or
system, holding the same items as its "Items that boost" table (`m2db/boosts.py`, `by_entity`).
Item pages, the categories index and search show the Boosts tags.

Done: the compare tool has a "Boosts by skill" family, one comparison per skill or system
(`m2db/compare.py`, `boost_groups`): a row per item, the slot or use, then a column per kind
of bonus, named as the Bonuses pages name it. The skill page and the Boosts category link to it.

Done: the compare tool has "Found in by skill" and "Used in by skill" families, one comparison
per Found in or Used in category, holding its items (`m2db/compare.py`, `relation_groups`): what
each item sells for, and the lowest level, the number of sources (or uses) and, for chance-based
sources, the best chance in that skill or system, read from the item's own page. An item tagged
with a skill that none of its sources or uses belongs to is listed in a last section of its own.
Each Found in and Used in category links to its comparison. The rows come in sections by kind
of item (`categories.main_kinds`: an item's first category, in the categories page's order,
among the slot, toolbelt, recipe group, potion, "what an item does" and "by kind" families),
and where most sources give more than one of the items, a second page lists them by where they
come from (`compare.by_source`, `/compare/found-<skill>/by-source/`).

Done: the combat skills have items too. The game aims every combat bonus at Combat; a bonus
also counts for the combat skill its own data names (`m2db/boosts.py`, `names_of`): the level it
raises (CombatLevel), the style it is for (CombatStyle; Melee counts for Attack and Strength), a
combat stat whose id names Ranged or Magic, the MagicSpells or Prayer part of Combat, or a
MagicSpell or Prayer stats_type (which brings in the seven Prayer Point cost bonuses that name no
entity). Attack, Strength, Defence, Ranged, Magic and Prayer get the table, the Boosts category
and the comparison; Hitpoints has no items. Combat holds every item once with all its combat
bonuses, a Boosts column naming the combat skills those bonuses name or "Generic combat boosts",
and a "Show only" list by those groups.

Sourcing: each tag comes from the game's own data. A bonus names the skill it applies to, a
recipe names the skill that makes its product, and a recipe's costs name what the skill uses up.

## Skilling tables

Prayer and Magic have tables of their own things under "Skill unlocks" (`m2db/tables.py`). The
skilling skills show one long by-level table instead: Smithing has 208 rows, and Farming mixes
recipes with plots. Sorting and display for these needs its own design. Brainstorm first.

Done: the by-level table's level column is "Unlock criteria" (`m2db/server.py`, `unlock_criteria`):
the skill's level first, then every other gating condition joined by "and" / "or" as the data
flags them, a Farming plot's one-time payment, a parent's conditions ("Through Mill Farm: ..."),
and the quest step it is shown during. Rows sit in three groups: by level, "Not unlocked by level"
and "Quest content".

Done: a quest table (`m2db/quests.py`), on the Quests system page and the quests list page: a row
per in-game quest in the order of the Quests system's own list, with its category, unlock
criteria, rewards, what it gates during the quest and after it, and the characters who speak in
it. Each quest's page lists what it gates, a list per step (with the step's journal text) and one
for after the quest, each thing with its unlock criteria. The quest-content rows on skill pages
link to their quest through the criteria line.

Done: tables that open on unlock criteria instead of a level (`m2db/tables.py`, basis
"criteria"), each on its list page too: Thieving distractions (criteria, locations, bonuses) and
heist bonuses (criteria, heists, bonuses) on the Thieving page, and toolbelt slots (slot type,
criteria, how many items fit) on each skill's page, all 175 on one list page with a Skill column.
A Thieving location's distractions, a target's heist bonuses and a slot type's slots show the same
rows. A distraction gated by another skill's level stays in that skill's Global unlocks.

Left: what a Hunting journal level means is not known from the data; the quests' visual-only conditions (the levels and
techniques a quest's page could list as "The game says you need") are not loaded, so only their
free text is shown.

## One tags table behind every list

Which things belong to a table, category, comparison or list is decided in five places
(categories and boosts, skill tables and quests, comparison families, the by-level table, and
`reverse.CONTAINS`). One table of tags, one row per thing, relation and target, lets a page be a
definition: which tags pick its rows and which shared builders fill its columns. Done means every
list page is a definition over the tags, and visitors can query the same rows in the browser.

Done: the `relations` and `tags` tables, written at the end of every build (`m2db/tags.py`,
described with every relation in [the tags table](tags.md), generated by `m2db/tagsdoc.py`). Game
fields and the explorer's own groupings share the table, each relation marked `game` or
`explorer` with its basis. Things not in the game are tagged too.

Done: the pilot. Boosts reads its members from the `boosts` tags through the first definition,
`views.BOOSTS`, which feeds the skill page's "Items that boost" table, the Boosts categories and
the "Boosts by skill" comparisons. The export is identical to the one before.

Done: Found in and Used in. `views.FOUND_IN` and `views.USED_IN` read the `found_in` and
`used_in` tags; the categories, the item pages' tags and both views of the comparisons come from
them, each comparison cell from a named builder.

Done: the skill tables and the quest table are definitions (`views.TABLES`, `views.QUESTS`), rows
from the `type`, `owned_by`, `unlocked_by.level` and `listed_by` tags, columns from the shared
builders; a new table whose columns are existing builders is a definition and no code. The export
writes every definition to `definitions.json`. The build is deterministic (two builds with
different hash seeds give the same database and export). Each step left the export identical.

Left, in this order: the `reverse.CONTAINS` lists (and with them the site's `tableLists` and
`ownTable`, which still find a table's rows naming a page's thing by scanning `tables.json`
cells); the remaining category families; the by-level table; the comparison stat families
(which need combat `stat` tags). Shipping the tags to the site for queries in the browser comes
after. The list of things that do not fit cleanly is at the end of [the tags table](tags.md).
