# Using the explorer

A page-by-page guide for players. If you have not started the explorer yet, follow
[Getting started in the README](../README.md#getting-started) first, then open
<http://127.0.0.1:8765/>.

Every example on this page was looked up in the database built from the game. Your
numbers may differ after a game update.

## Two things that apply to every page

### On this page

On a wide window, a contents list sits at the left of every page that has more than one
section. Click a section to jump to it. A section with parts (Acquisition has one part
per category) opens to show them, and the arrow beside it opens or closes it by hand.
The section you are reading is highlighted as you scroll. On a narrow window the list
is hidden.

### Player view and Data view

The switch is in the bar at the top of every page, at its right-hand end on a wide
window. Your choice is remembered.

Each page can be shown two ways.

- **Player view** uses plain sentences: "Smithing level 58: Rune Sword from 2 × Runite
  Bar".
- **Data view** adds what is behind the sentence: the game's internal names, the
  separate numbers a chance was worked out from, and a "Found at" button. *Found at* is
  the exact place in the game's data that a fact was read from. It is there so that
  anything on a page can be checked against the game.

Use Player view to look things up. Switch to Data view when a figure surprises you and
you want to see where it came from.

### Whose words are these?

Names of items, monsters, skills and shop purchases are the game's own. So are item
descriptions and the sentences describing bonuses, which are filled in from the game's
own text templates.

The explorer adds its own plain labels on top, for example "Monster" for what the
game's data calls `Enemy`, and the category names listed under
[Acquisition](#acquisition). These labels only rename or group things that are already
in the game's data. They add no facts. The [Glossary](#glossary) page lists each one
and says where it comes from.

Two types of thing have no name in the game's data: Mastery Guild tasks and item
upgrades. The explorer writes a name for each from its contents, and marks it "name
written by the explorer".

## Search

**Answers:** "Where is the page for …?"

Type part of a name in the search box at the top. Press `/` to jump to the box from
anywhere. You do not have to finish a word: typing `rune sw` finds *Rune Sword* and
*Rune 2H Sword*.

How to read the results:

- An exact match on the name comes first, then items, then monsters, then everything
  else.
- The same name can appear more than once with different types. *Rune Sword* is both an
  item (the thing you own) and a recipe (the action that makes it). Pick the item if
  you want to know where it comes from.
- Search covers everything in the game's data, not only items and monsters: recipes,
  shop purchases, quests, pets and so on.

## Item pages

**Answers:** "Where does this come from?", "What do I need first?" and "What is it used
for?"

### Acquisition

The top of the Acquisition section gives one line for each category the item can come
from, showing the first source in that category. For *Rune Sword*:

- **Recipes** Smithing level 58: Rune Sword from 2 × Runite Bar
- **Combat** Phantasm Knight in Mausoleum, about 15% per kill

Every name in those lines is a link: the skill, the recipe, the ingredient, the monster
and the area.

Below that, each category is a table with one row per source. *Coal* is a good example
of an item with many sources: 2 under Gathering, 3 under Thieving, 6 under Combat, 2
under Containers and 2 under Quest rewards.

The categories, and the columns of each table:

| Category | What it means | Columns |
| --- | --- | --- |
| Recipes | A recipe turns other items into this one. | Recipe, Skill, Ingredients, Makes, XP, Time |
| Upgrading | An upgrade turns another item into this one. | Upgrade, Materials, Makes, Needs |
| Farming | A crop grows into it. Planting has a cost. | Crop, Skill, Planting cost, Harvest, XP |
| Ranching | A ranch animal produces it over time. | Animal, Skill, Chance per action, Amount |
| Gathering | A skill action gives it without using up other items. | Source, Skill, Given as, Chance per action, Amount |
| Thieving | It can be stolen from a target. | Target, Skill, Given as, Chance per action, Amount |
| Combat | A monster drops it. | Monster, Area, Chance per kill, Amount |
| Dungeon rewards | A dungeon gives it for completing it. Shown inside Combat. | Dungeon, Chance per completion, Amount, Needs |
| Shop | A shop purchase includes it. | Purchase, Cost, Amount, Description, Buy limit, Needs |
| Containers | Another item can be opened and may contain it. | Container, Chance per open, Amount, Comes from |
| Quest rewards | A quest rewards it. | Quest, Quest category, Amount |
| Random events | An event that can happen while training a skill hands it out. | Event, Skill, Chance per action, Amount, Needs |
| Skill reward modes | A reward mode of a skill can pay it out. | Mode, Skill, Chance per action, Amount, Needs |

The Skill column gives the skill and the level needed ("Smithing level 58"). "Given as"
names the list the item sits in, such as "Main product" or "Common loot". "Needs" lists
any other requirement.

Within one category, the most likely source comes first. When chances are equal, the
lowest level requirement comes first. Sources marked "Not listed in the game" come
last. Click a column heading to sort by it.

### Chance figures

A chance such as "about 15% per kill" is an **estimate made by the explorer**. The
game's data does not store a single "drop chance" for most things. It stores pieces,
and the explorer multiplies them together.

For Rune Sword from Phantasm Knight, the pieces are:

- The monster's drop list is rolled 60% of the time.
- Rune Sword has a weight of 30 in that list, and all the weights add up to 121. So it
  is 30 out of 121 of the list, about 25%.
- 60% × 25% is about 15%.

Click the "?" beside a chance to see this in one line: "Its share of the list (25%) ×
how often the list is rolled (60%)". Data view adds the weight, the name of the field
each piece was read from, and the loader's own description of the sum.

Three things to keep in mind:

1. **Estimates ignore bonuses.** Anything your character has that changes drop rates,
   doubling or preservation is not included. Treat the figure as a baseline.
2. **Some estimates are missing on purpose.** If the game's data gives an item's share
   of a list but not how often the list is rolled, the page shows "No single figure",
   gives the share and says the roll chance is not given. It does not present a partial
   number as the full odds.
3. **Containers assume one roll per open.** The game's data gives no roll chance for
   the weighted list inside a container, so the explorer assumes the list is rolled
   once per open. The "?" line says so.

"Always" in a table, or "every kill" in a sentence, means the estimate is 100%. Most
often the item is listed without any chance or weight, so the explorer treats it as
always given.

### Unknown

Some items are marked **Unknown**. This means the game's data contains nothing that
produces the item: no recipe, drop, purchase, container or reward. The item may be
unfinished, or the game may hand it out from its program code instead of its data. The
explorer does not guess. *Lava Rune* is one of 18 such items in the current data.

### Uses

The Uses section mirrors Acquisition: it lists where the item is spent or needed, one
table per category. The categories are:

- costs: Crafting ingredient, Farming cost, Upgrade material, Shop cost, Quest hand-in,
  Spell cost, Animal feed, Building cost, Entry cost and Other cost;
- requirements: Skill or page unlock, and Unlock requirement;
- the rest: Equipment set, Task or quest goal, Upgrade chain and Other mentions.

Each table has the columns "Used by" (what uses the item), "Used in" (the skill or
system that is part of) and, where the game's data gives one, "Amount".

### Following the chain

Ingredients are links. Rune Sword needs Runite Bar. Open Runite Bar and you see it
under Recipes: Smithing level 55, from 1 × Runite Ore and 6 × Coal. Keep clicking to
work back to things you can gather. The small arrow beside an ingredient shows where
that ingredient comes from without leaving the page.

### Other sections

Where the game's data gives them, an item page also has **Requirements**, **Output**
(for a container, what it can give per open) and **Bonuses**.

## Skill pages

**Answers:** "What does this skill unlock, and when?" and "How does this skill connect
to the others?"

Open **Skills** and pick one.

### Unlock

If the skill has its own unlock requirement, the page shows it first. For Smithing:
"You need Mining level 2."

### Unlocks by level

Everything in the skill that needs a level in it, grouped in bands of ten levels. For
Smithing, Level 1 opens Stone Arrowtips and Stone Sword, and Level 58 opens Rune Sword
among others. Where the game's data gives them, each line shows what the action gives,
what it uses, and the base XP and time for one action.

Levels are read from the requirements in the game's data. Nothing is filled in where
the data gives no level.

### Unlocks elsewhere

Things outside the skill that still need a level in it, grouped by the skill or system
they are part of. A Smithing level of 5 is needed for the *Copper Anvil* shop purchase,
for example.

### Connections

The page counts four types of connection between this skill and each other skill or
system. **Supports** lists the ones that rely on this skill. **Relies on** lists the
ones this skill relies on.

| Type | Meaning |
| --- | --- |
| Level requirements | Something needs a level in the other skill. |
| Other requirements | Something needs a thing from the other skill, such as a purchase or a rank. |
| Bonuses | Content in one skill grants a bonus that applies to the other. |
| Items supplied | One skill produces items that the other spends. |

These connections are worked out by the explorer from requirements, bonuses and item
use in the game's data. Open one to see the facts it was worked out from.

### Other systems

The Skills page also lists some things that are not skills, because the game's data
sets them up the same way: the Shop, Combat, the Bank, Quests and a few more. Their
pages are laid out the same way.

## Monster pages

**Answers:** "What does this monster drop, and how often?" and "Where do I find it?"

Open **Monsters** and pick one, or search for it.

A monster page has three sections. For Phantasm Knight:

- **Locations**: the combat areas, dungeons or Slayer masters that list the monster.
  Phantasm Knight is listed by Mausoleum, a combat area.
- **Levels**: Hitpoints 61, Attack 76, Strength 68, Defence 61, Ranged 1, Magic 1,
  with its damage type (Normal Damage) and element (Water).
- **Drops** (8 items), in three parts.

The first part is one line: "Currency dropped 107–412 Gold Pieces".

The second part is headed "Dropped without a roll":

| Item | Amount | Chance per kill |
| --- | --- | --- |
| Magic Dust | 1 | Always |

The third part is headed "Drop list" (7 items), with the line "This list is rolled 60%
of the time, and one roll gives one of these."

| Item | Amount | Chance per kill |
| --- | --- | --- |
| Rune Sword | 1 | 15% |
| Rune Defender | 1 | 12% |
| Attuned Essence | 25–100 | 12% |
| Gold Ruby Ring | 1 | 9.9% (about 1 in 10) |
| Gold Ruby Amulet | 1 | 7.4% (about 1 in 13) |
| Rune Platelegs | 1 | 2.5% (about 1 in 40) |
| Phantasm Sword | 1 | 0.5% (about 1 in 202) |

The chances are estimates and follow the rules under [Chance figures](#chance-figures).

## Shop

**Answers:** "What can I buy, what does it cost, and what does it give me?"

Open **Shop**. Each entry is a *shop purchase*: one thing the shop offers. A purchase
can give items, a bonus, or both. It can cost currency, items, or both. Its page shows
these under **Requirements**, **Costs**, **Output** and **Bonuses**.

Two examples:

- *Copper Anvil* costs 2,000 Gold Pieces and 25 × Copper Bar, needs Smithing level 5,
  and gives a bonus: "+5% step skipping chance in Smithing". That sentence is the
  game's own wording.
- *Cheese* costs 1 × Milk and gives the item Cheese.

38 purchases are flagged **Not listed in the game**. They are in the game's data, but
no list in the game names them and nothing in the game refers to them, so they may be
unused or unfinished.

## Graph

**Answers:** "How does everything connect?"

There are two graphs.

**The skill graph** has one dot for each skill and each other system. An arrow from A
to B means A supports B, through the connections described under
[Connections](#connections). A thicker line means more connections. You can switch each
connection type on or off. Hover or click a line to see the counts, and click a dot to
open that skill.

**Connections of one thing** starts from a single item, monster, recipe or anything
else, and draws what it names and what names it. Open it with the "Show connections"
button on any page. Arrows point from the thing that names to the thing that is named.
You can widen it from one step to two. Click a dot to put it in the centre;
double-click to open its page. When more than 150 things are connected, some are left
out, and the page says so.

The graph is for exploring. For a definite answer, open the page of the thing itself.

## Glossary

**Answers:** "What does this word mean here?"

The glossary explains the terms the explorer uses: Skill, Monster, Recipe, Shop
purchase, Item upgrade, Container, Drop list, Chance per action, Requirement, Bonus,
Toolbelt, Mastery Guild, Currency, Unknown, Not listed in the game, Part of, and
Found at. Below them it lists the Acquisition categories and the Uses categories.

Each entry gives:

- the plain meaning;
- in Data view, the name the game's data uses for the same thing;
- in Data view, where the wording comes from. Almost every entry is the explorer's own
  wording, written from the structure of the game's data. The entry says so.

## Data quality

**Answers:** "What could the explorer not work out?"

This page is the explorer being open about its gaps. Nothing on it is filled in or
guessed. In the current data its sections show:

- **Items with no known source:** 18 items (see [Unknown](#unknown)).
- **References that could not be matched:** 144 places, in 14 groups, where the game's
  data names something that could not be matched to exactly one thing. In 143 of them
  the name could mean more than one thing. The explorer leaves these unmatched and
  records the candidates. The other one names nothing in the game's data at all.
- **How "Part of" was decided.** *Part of* is the skill or system a thing is part of.
  For most things the game lists it directly. For some the explorer worked it out, and
  this section counts how many of each.
- **Not listed in the game:** 791 things of 51 types that no list in the game names
  and nothing in the game refers to, counted by type.
- **Item mentions that were not classified:** 5 places where an item is named but it
  is not clear whether it is a source, a cost or a requirement.
- **Bonuses without a sentence:** 5 bonuses for which the game has no matching text
  template.

If a page looks incomplete, check here before assuming the explorer is wrong. The
developer notes list the same gaps in more detail under
[Known limitations](how-it-works.md#known-limitations).

## Going further

- To ask your own questions of the data, see the
  [data dictionary](data-dictionary.md).
- To use the data as a reference for designing a game, see
  [for game designers](for-game-designers.md).
