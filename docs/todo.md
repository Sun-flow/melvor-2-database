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
with a skill that none of its sources or uses belongs to keeps blank cells, and the comparison
says how many such items it has. Each Found in and Used in category links to its comparison.

Sourcing: each tag comes from the game's own data. A bonus names the skill it applies to, a
recipe names the skill that makes its product, and a recipe's costs name what the skill uses up.

## Skilling tables

Prayer and Magic have tables of their own things under "Skill unlocks" (`m2db/tables.py`). The
skilling skills show one long by-level table instead: Smithing has 208 rows, and Farming mixes
recipes with plots. Sorting and display for these needs its own design. Brainstorm first.
