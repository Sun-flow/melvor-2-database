# Using the explorer

A page-by-page guide for players. If you have not started the explorer yet, follow
[Getting started in the README](../README.md#getting-started) first, then open
<http://127.0.0.1:8765/>.

Every example on this page was looked up in the database built from the game. Your
numbers may differ after a game update.

## Two things that apply to every page

### Player view and Data view

The switch is at the top of every page, under the navigation links. Your choice is remembered.

Each page can be shown two ways.

- **Player view** uses plain sentences: "Smithing level 58: Rune Sword from 2 x Runite
  Bar".
- **Data view** adds what is behind the sentence: the game's internal names, the
  separate numbers a chance was worked out from, and a "found at" line. *Found at* is
  the exact place in the game's data file that a fact was read from. It is there so
  that anything on a page can be checked against the game.

Use Player view to look things up. Switch to Data view when a figure surprises you and
you want to see where it came from.

### Whose words are these?

Names of items, monsters, skills and shop purchases are the game's own. So are item
descriptions and the sentences describing bonuses, which are filled in from the game's
own text templates.

The explorer adds its own plain labels on top, for example "Monster" for what the
game's data calls `Enemy`, and the six group names below. These labels only rename or
group things that are already in the game's data. They add no facts. The
[Glossary](#glossary) page lists each one and says where it comes from.

## Search

**Answers:** "Where is the page for ...?"

Type part of a name in the search box at the top. Press `/` to jump to the box from
anywhere. You do not have to finish a word: typing `rune sw` finds *Rune Sword* and
*Rune 2H Sword*.

How to read the results:

- An exact match on the name comes first, then items, then monsters, then everything
  else.
- The same name can appear more than once with different kinds. *Rune Sword* is both an
  item (the thing you own) and a recipe (the action that makes it). Pick the item if
  you want to know how to get it.
- Search covers everything in the game's data, not only items and monsters: recipes,
  shop purchases, quests, pets and so on.

## Item pages

**Answers:** "How do I get this?", "What do I need first?" and "What is it used for?"

### Acquisition

The top of an item page gives one line for each category the item can come from,
showing the best option in that category. For *Rune Sword*:

- **Crafting:** Smithing level 58: Rune Sword from 2 x Runite Bar
- **Combat:** Phantasm Knight in Mausoleum, about 15% per kill

Every name in those lines is a link: the skill, the recipe, the ingredient, the monster
and the zone.

Below that, each category is a table. *Coal* is a good example of an item with many
sources: 2 gathering nodes, 3 thieving targets, 6 monsters, 2 containers and 2 quests.

The categories, and what each table shows:

| Category | What it means | Columns |
| --- | --- | --- |
| Crafting | A recipe turns other items into this one. | Recipe, skill and level, ingredients, amount made, XP, time. |
| Upgrading | An upgrade turns another item into this one. | What it is upgraded from plus materials, anything else needed. |
| Farming | A crop grows into it. Planting has a cost. | Crop, skill and level, planting cost, harvest, XP. |
| Ranching | A ranch animal produces it over time. | Animal, skill and level, chance, amount. |
| Gathering | A skill action gives it without using up other items. | Node, skill and level, how it is given, chance, amount. |
| Thieving | It can be stolen from a target. | Target, skill and level, which loot list, chance, amount. |
| Combat | A monster drops it. | Monster, zone, chance per kill, amount. Dungeon completion rewards are listed underneath. |
| Shop | A shop purchase includes it. | Purchase, cost, what it gives, description, buy limit, anything else needed. |
| Containers | Another item can be opened and may contain it. | Container, chance per container, amount, where the container comes from. |
| Quest rewards | A quest rewards it. | Quest, the part of the story it belongs to, amount. |
| Random events | An event that can happen while training a skill hands it out. | Event, skill, chance, amount, anything needed. |
| Skill reward modes | An optional mode of a crafting skill can pay it out. | Mode, skill, chance, amount, anything needed. |

Within one category, rows are ordered with the most likely first. When chances are
equal, the lowest level requirement comes first.

### Chance figures

A chance such as "about 15% per kill" is an **estimate made by the explorer**. The game's
data file does not store a single "drop chance" for most things. It stores pieces, and
the explorer multiplies them together.

For Rune Sword from Phantasm Knight, the pieces are:

- The monster's drop list is rolled 60% of the time.
- Rune Sword has a weight of 30 in that list, and all the weights add up to 121. So it
  is 30 out of 121 of the list, about 25%.
- 60% x 25% is about 15%.

Data view shows these pieces and the sentence that says how they were combined.

Three things to keep in mind:

1. **Estimates ignore bonuses.** Anything your character has that changes drop rates,
   doubling or preservation is not included. Treat the figure as a baseline.
2. **Some estimates are missing on purpose.** If the file gives an item's share of a
   list but not how often the list is rolled, the explorer shows the share and says the
   roll chance is not given. It does not present a partial number as the full odds.
3. **Containers assume one roll per open.** The file gives no roll chance for the
   weighted list inside a container, so the explorer assumes the list is rolled once
   each time you open one. Data view states this assumption next to the figure.

"Every kill" or no percentage at all means the item is listed without any chance or
weight, so the explorer treats it as always given.

### Unknown

Some items are marked **Unknown**. This means the game's data file contains nothing
that produces the item: no recipe, drop, purchase, container or reward. The item may be
unfinished, or the game may hand it out from its program code instead of its data. The
explorer does not guess. *Lava Rune* is one of 18 such items in the current data.

### Uses

The Uses section mirrors Acquisition: it lists where the item is spent or needed, sorted
by activity. The categories are crafting ingredient, farming cost, upgrade material,
shop cost, quest hand-in, spell rune cost, animal feed, building cost, entry cost,
needed to unlock, part of an equipment set, task and quest goals, and upgrade chain.
Anything that merely names the item is collected under "Mentioned by".

Each table says what uses the item, which skill or part of the game that is in ("Used in"),
and how many are needed.

### Following the chain

Ingredients are links. Rune Sword needs Runite Bar. Open Runite Bar and you see it is
made with Smithing at level 55 from 1 Runite Ore and 6 Coal. Keep clicking to work back
to things you can gather.

## Skill pages

**Answers:** "What does this skill unlock, and when?" and "How does this skill connect
to the others?"

Open **Skills** and pick one.

### Unlocks by level

The page lists what becomes available at each level, in two parts:

- **In this skill.** For Smithing, level 1 opens Stone Sword and Stone Arrowtips, and
  level 58 opens Rune Sword. Where the game's data gives them, the experience and time
  for one action, the ingredients and the products are shown.
- **Elsewhere.** Things outside the skill that still need a level in it. A Smithing
  level of 5 is needed for the *Copper Anvil* shop purchase, for example.

Levels are read from the requirements in the game's data file. Nothing is filled in
where the file gives no level.

### What unlocks the skill itself

If the skill has its own unlock requirement, the page shows it. Smithing needs Mining
level 2.

### Links to other skills

The page counts four kinds of link between this skill and each other skill, in both
directions:

| Kind | Meaning |
| --- | --- |
| Level gates | Something needs a level in the other skill. |
| Other gates | Something needs a thing from the other skill, such as a purchase or a rank. |
| Bonuses | Content in one skill grants a bonus that applies to the other. |
| Items supplied | One skill produces items that the other spends. |

These links are worked out by the explorer from requirements, bonuses and item use in
the game's data. Every link can be opened to see the fact it was worked out from.

The page also lists some things that are not skills, because the game's data treats
them the same way: the Shop, Combat, the Bank and Quests.

## Monster pages

**Answers:** "What does this monster drop, and how often?" and "Where do I find it?"

Open **Monsters** and pick one, or search for it.

A monster page shows:

- **Combat levels**, as the game's data gives them.
- **Where it appears**: the combat areas, dungeons or Slayer masters that list it.
  Phantasm Knight is listed by the Mausoleum.
- **Drops.** Each drop has a quantity and a chance per kill.

Phantasm Knight's drops, as an example:

| Drop | Quantity | Chance per kill |
| --- | --- | --- |
| Magic Dust | 1 | every kill |
| Rune Sword | 1 | about 15% |
| Rune Defender | 1 | about 12% |
| Attuned Essence | 25 to 100 | about 12% |
| Gold Ruby Ring | 1 | about 9.9% |
| Gold Ruby Amulet | 1 | about 7.4% |
| Rune Platelegs | 1 | about 2.5% |
| Phantasm Sword | 1 | about 0.5% |

The chances are estimates and follow the rules under [Chance figures](#chance-figures).

## Shop

**Answers:** "What can I buy, what does it cost, and what does it give me?"

Open **Shop**. Each entry is a *shop purchase*: one thing the shop offers. A purchase
can give items, a permanent bonus, or both. It can cost currency, items, or both.

Two examples:

- *Copper Anvil* costs 2000 Gold Pieces and 25 Copper Bar, needs Smithing level 5, and
  gives a bonus: "+5% step skipping chance in Smithing". That sentence is the game's
  own wording.
- *Cheese* costs 1 Milk and gives the item Cheese.

Some purchases are flagged **not listed in the game**. They exist in the data file but
none of the game's lists include them, so they may be unused or unfinished.

## Graph

**Answers:** "How does everything connect?"

There are two graphs.

**The skill graph** has one dot for each skill (and for the Shop, Combat and similar).
An arrow from A to B means A feeds B through the links described under
[Links to other skills](#links-to-other-skills). A thicker arrow means more links. You
can switch each kind of link on or off. Hover or click an arrow to see the counts, and
click a dot to open that skill.

**The graph around one thing** starts from a single item, monster, recipe or anything
else, and draws what it refers to and what refers to it. Arrows point from the thing
doing the referring to the thing referred to. You can widen it from one step to two.
Click a dot to move the centre there; double-click to open its page. Busy
neighbourhoods are cut off at 150 dots, and the page says when that happens.

The graph is for exploring. For a definite answer, open the page of the thing itself.

## Glossary

**Answers:** "What does this word mean here?"

The glossary explains the terms the explorer uses: Skill, Monster, Recipe, Shop
purchase, Item upgrade, Container, Drop list, Chance per action, Requirement, Bonus,
Toolbelt, Mastery Guild, Currency, Unknown, Not listed in the game, Part of, and
Found at.

Each entry gives:

- the plain meaning;
- the name the game's data uses for the same thing;
- where the wording comes from. Almost every entry is the explorer's own wording,
  written from the structure of the game's data file. The entry says so.

## Data quality

**Answers:** "What could the explorer not work out?"

This page is the explorer being open about its gaps. Nothing on it is filled in or
guessed. In the current data it shows:

- **Items with no known source:** 18 items (see [Unknown](#unknown)).
- **References that could not be matched:** 144 places where the game's data points at
  a name that could belong to more than one thing. The explorer leaves these unmatched
  and records the candidates.
- **How "part of" was decided.** *Part of* is the skill or system a thing is part
  of. For most things the game lists it directly. For some the explorer worked it out,
  and this section counts how many of each.
- **Things not listed in the game:** counted by kind.
- **Item mentions the explorer did not sort:** places where an item is mentioned but it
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
