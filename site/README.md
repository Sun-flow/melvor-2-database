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

`m2db.export` writes what the pages need to `data/export/`. `npm run build` turns that into
about 11,000 pages in `site/dist/`, in under half a minute.

While working on one kind of page, build only that kind:

```
M2_ONLY=item npm run build
```

To build for a sub-folder address, such as GitHub Pages, set `M2_BASE=/melvor-2-database`.

## What is here

| Page | State |
|---|---|
| Item | Acquisition and Uses, with sort, filter and "show all"; a "how to get" answer beside each ingredient |
| Monster, recipe, shop purchase and every other thing | Locations, Levels, Requirements, Output or Drops, Costs, Bonuses |
| Skill | Unlock, Unlocks by level, Unlocks elsewhere, Connections |
| Home, Items, Monsters, Shop, Skills | Lists, with a filter |
| Search | In the header on every page; looks through names |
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
- `src/styles/global.css` holds the colour roles, the five text styles, the breakpoints and
  the table's phone layout. The colours are the original explorer's, from `web/style.css`.
