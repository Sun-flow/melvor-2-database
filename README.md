# Melvor Idle 2 Explorer

A look-up tool for **Melvor Idle 2** that runs on your own computer. It reads the data
that ships inside your copy of the game and shows it as searchable pages in your web
browser: where an item comes from, what a skill unlocks at each level, what a monster
drops.

Nothing is uploaded anywhere and the game is not changed.

## What you can do with it

- **Where does this item come from?** Every source in the game's data, sorted by
  category: recipes, gathering, combat, the shop, containers, quests and more.
- **What do I need first?** The skill level, the ingredients, the price.
- **What does this monster drop, and how often?**
- **What does this skill unlock, level by level?** Both inside the skill and elsewhere.
- **What is this item used for?** The recipes, purchases and upgrades that spend it.
- **What does the shop sell, and what does each purchase give?**
- **How do the skills feed each other?** A graph of which skill supplies which, and
  which skill another one requires.

Example: search for *Rune Sword*. Its page lists it under **Recipes** (Smithing level
58, from 2 × Runite Bar) and under **Combat** (Phantasm Knight in Mausoleum, about 15%
per kill).

## Getting started

You need:

- Melvor Idle 2 installed through Steam.
- Python 3.10 or newer. Nothing else has to be installed.

Open a terminal in this folder and run:

```
python -m m2db.build
python -m m2db.server
```

Then open <http://127.0.0.1:8765/> in your browser.

The first command finds the game, reads its data and builds the database. The second
command starts the explorer and keeps running until you press Ctrl+C.

Things to know:

- **If the game is not found**, tell the build where it is. The folder is the one that
  contains `Melvor2.exe`:

  ```
  python -m m2db.build --game-dir "D:\Games\Melvor Idle 2"
  ```

  Setting an environment variable named `MELVOR2_DIR` to that folder does the same.
- **After a game update**, run the build again so the explorer shows the new data.
- **Stop the server before you rebuild.** On Windows the build fails while the server is
  running, because the database file is in use. Press Ctrl+C in the server's terminal,
  run the build, then start the server again.

## How to read a page

**Player view and Data view.** Each page can be shown two ways. Player view uses plain
sentences. Data view adds the detail behind them: the game's internal names, and where
in the game's data each fact was read from, so you can check it.

**Acquisition.** The explorer sorts every source of an item into a category. Each
category is a table with the columns that suit it:

| Category | Meaning |
| --- | --- |
| Recipes | A recipe turns other items into this one. |
| Upgrading | An upgrade turns another item into this one. |
| Farming | A crop grows into it. Planting has a cost. |
| Ranching | A ranch animal produces it over time. |
| Gathering | A skill action gives it without using up other items. |
| Thieving | It can be stolen from a target. |
| Combat | A monster drops it. Dungeon rewards are listed here too. |
| Shop | A shop purchase includes it. |
| Containers | Another item can be opened and may contain it. |
| Quest rewards | A quest rewards it. |
| Random events | An event that can happen while training a skill hands it out. |
| Skill reward modes | A reward mode of a skill can pay it out. |

**Unknown.** If an item is marked Unknown, the game's data contains nothing that
produces it. It may be unfinished, or handed out by the game's program code instead of
its data. The explorer does not guess.

**Chances are estimates.** A figure such as "about 15% per kill" is worked out by the
explorer from numbers in the game's data. It ignores any bonuses your character has,
so treat it as a baseline. When the data does not give enough to work out a figure, the
explorer says so instead of showing a partial one.

The [player guide](docs/using-the-explorer.md) goes through every page.

## Where the information comes from

Every fact about the game in this explorer comes from the Melvor Idle 2 install on your
computer. Nothing comes from the original Melvor Idle, from any wiki or website, or
from anyone's memory of how a game "usually" works, even where a name looks familiar.

That rule is about where *facts* come from. The explorer still does its own work on
top of those facts: it gives things plain names, groups them, counts them, estimates
odds and draws graphs. Anything that is the explorer's own wording or calculation is
marked as such, and Data view shows the original value it was built from.

The game install is only read, never modified. The data taken from it and the database
built from it are saved in the `data/` folder. Git ignores that folder, so the game's
content is never committed or shared with this project: it belongs to the game.

## More documentation

- [Using the explorer](docs/using-the-explorer.md): a page-by-page guide for players.
- [Term map](docs/term-map.md): every internal name the explorer replaces, and the plain
  wording shown instead.
- [Data dictionary](docs/data-dictionary.md): every table and column in the database,
  with example queries.
- [For game designers](docs/for-game-designers.md): using the database as a design
  reference.
- [Display methods](docs/display-methods.md): how the frontend overhaul build draws each kind of
  information (requirement pills and the like), with the owner's guidelines.
- [Notes for the backend](docs/backend-notes.md): what the site still shows as words because the
  export gives it no structure.
- [How it works](docs/how-it-works.md): for developers. Where the data lives in the
  game, how the database is built, the web API, the tests and the known limitations.
