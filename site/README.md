# The explorer as a static site

Astro, TypeScript and Tailwind. Every page is built ahead of time into plain files, so the
site can be served from anywhere, including GitHub Pages.

It is being built to replace the pages in `web/`, following `docs/design-tenets.md`. Not
everything has been moved over yet: see "What is here" below.

## Build it

From the repository root, with the database already built (`python -m m2db.build`):

```
python -m m2db.export
cd site
npm install
npm run build
npm run preview
```

`m2db.export` writes what the pages need to `data/export/`. It also copies the game's pictures into
`site/public/img/` (not kept in git), unchanged. Large ones, mostly monsters, get a small copy
for lists as well; making those needs Pillow (`pip install pillow`), and without it the site
uses the full picture instead. `--no-images` skips copying the pictures, and the exported files
then name no picture, so the pages are built without them. `npm run build` turns that into
about 11,000 pages in `site/dist/`, in under half a minute.

While working on one kind of page, build only that kind:

```
M2_ONLY=item npm run build
```

## The design and the requirement pills

One design: near-black (or light, by the theme switch) and flat, tables whose rows are separate
strips, requirements drawn as pills (a skill's picture and name, a bar and the level;
`[ equip : item ]`, `[ 🔓 : Iridan + Major 2 ]`) instead of sentences.

- `src/styles/global.css` is the only stylesheet. Its colour roles (each with its contrast in both
  themes) and its type faces are defined once at the top; a new look changes those, never a
  component.
- The pills draw from data alone. A requirement's or goal's shape is its relation's `display` in
  `data/export/relations.json` (set in the backend, `m2db/tags.py`, `m2db/goals.py`; see
  `docs/tags.md`), and so are the words around it (`icons`, `words`, `origins`).
  `src/lib/req-shape.ts` reads it: `drawingOf` makes one drawing, `arrange` lays out a list from
  the data's `group_key`, `same_as` and `or_group`. `Req.astro` draws one pill, `ReqList.astro` a
  group (with each requirement's field and `json_path` in Data view), `ReqBlocks.astro` unlock
  criteria, `Goals.astro` a guild task's goals, `CapNote.astro` the note naming a bar's cap and
  its source. The site holds no rule for any kind of requirement: to draw a kind differently,
  change its `display` in the backend.
- A table is ranked (a muted number before each row) unless it carries `data-unranked`.
- [`docs/display-methods.md`](../docs/display-methods.md) is the list of how each kind of
  information is drawn, with the owner's guidelines; consult it before drawing a new kind.
  [`docs/backend-notes.md`](../docs/backend-notes.md) lists what is still words because the export
  gives it no structure.

## Publish it to GitHub Pages

The live site is https://sun-flow.github.io/melvor-2-database/. From the repository root:

```
python -m m2db.publish
```

GitHub cannot build the site, because the build starts from the game's install. So this
command builds it here for the Pages address into `site/dist-pages/`, pushes those files
to the `site-dist` branch as a single commit, and starts the "Deploy site to GitHub Pages"
workflow (`.github/workflows/deploy-pages.yml`), which publishes that branch.

- `--build-only` builds `site/dist-pages/` and pushes nothing.
- `--skip-export` reuses `data/export/` as it is.
- To look at the Pages build before publishing, run the `melvor2-site-pages` preview and
  open http://localhost:4322/melvor-2-database/. Astro runs one preview per project, so stop
  the ordinary preview first.

Do not set `M2_BASE` by hand in Git Bash on Windows: it rewrites a value that starts with
`/` into a file path. The publish command sets it safely.

## What is here

| Page | State |
|---|---|
| Item | Acquisition and Uses, with sort, filter and "show all"; a "how to get" answer beside each ingredient |
| Recipes and other actions | A Details section with XP, time, chances and the like, as written in the data |
| Quests | Steps with what to do and hand over, the journal text, and the dialogue folded away |
| Pictures | The game's own picture on each thing's page, and small ones in tables, lists and search |
| Equipment, weapons, food and monsters | Stat blocks in the game's own groups, attacks and passives, set bonuses, healing |
| Monster, recipe, shop purchase and every other thing | Locations, Levels, Requirements, Output or Drops, Costs, Bonuses |
| Skill | Unlock, Unlocks by level, Unlocks elsewhere, Connections |
| Home, Items, Monsters, Shop, Skills | Lists, with a filter |
| Search | In the header on every page; looks through names |
| Item categories | Groups of items shown as tags on each item's page, with a page per group. Fourteen families: the game's Found in and Used in tags, slot, required skill, sets, weapon type and element, ammo, toolbelt slots, recipe category (gear tiers) and group, name groups, potion tiers, and what an item does |
| Bonuses | One page per kind of bonus (Stealth, Max hit %...), listing everything that gives it; found by search too |
| Glossary, Data quality | Moved over |
| Skill graph | The picture, plus every connection as a list. The per-thing connection graph is not moved over; Data view's "Points to" and "Pointed to by" lists cover it |
| Data view | Ids, where each fact was read from, lists that name a thing, what it points to and is pointed to by, the source tree, raw data |

## Where things are

- `src/lib/data.ts` reads the exported files. `src/lib/format.ts` holds number and chance
  wording as pure functions.
- `src/components/` has one file per component.
- `src/scripts/table-tools.ts` holds the sort and filter rules, `search-rank.ts` the search
  ranking and `graph-layout.ts` the graph's arithmetic; `page.ts`, `search-box.ts`,
  `graph-view.ts` and `skill-graph.ts` wire them to the page.
- `src/styles/global.css` holds the colour roles, the type faces, the five text styles, the
  breakpoints, the table's phone layout and the pills.
