# To do

Work that is agreed but not started. Each entry says what it is for and what done looks like.

## Items that benefit each skill

Many items give bonuses to a skill. Mortar and Pestle gives "+3% Output Doubling chance in
Herblore", "+2% Herblore XP" and "-1% Herblore Preparation interval". Straw Hat gives "+8% product
quantity in Farming" and Disease and Pest Protection in Farming. A skill's page should surface
these.

Done: each skill page has an "Items that boost" table (`m2db/tables.py`, `item_boosts`): the
item, the slot or use that carries the bonus, its bonuses to the skill and its sources.

Still to do:

- **A tagging system for how a thing relates to a skill.** Start with three relations:
  source (the skill makes or gives it), benefit (it gives a bonus to the skill) and usage (the
  skill uses it up).
- **The compare tool can filter by tag**, so it can show everything tagged Herblore, or Mining.

Sourcing: each tag comes from the game's own data. A bonus names the skill it applies to, a
recipe names the skill that makes its product, and a recipe's costs name what the skill uses up.

## Skilling tables

Prayer and Magic have tables of their own things under "Skill unlocks" (`m2db/tables.py`). The
skilling skills show one long by-level table instead: Smithing has 208 rows, and Farming mixes
recipes with plots. Sorting and display for these needs its own design. Brainstorm first.
