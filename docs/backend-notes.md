# Notes for the backend

Things the site still shows as words because the export gives them no structure, collected while
rolling out the requirement pills (`docs/display-methods.md`). Each entry says where the words come
from and what structure would let the site draw them. Ingest these into the table (dataframe)
implementation; remove an entry once the export carries the structure.

## Requirement kinds with no drawing yet

A requirement whose pill has no shape falls back to its words (`req.text`, built by
`m2db/reqs.py` from the requirement's tag). The site marks each such span with
`data-req-type`, so the built pages can be counted:

```
grep -rhoE 'data-req-type="[A-Za-z]+"' site/dist-overhaul | sort | uniq -c | sort -rn
```

Latest build (4 December 2026): no requirement falls back to words. Every kind in the game's data
has a drawing.

## Lines that are words only

- **Quest advice** (`VisualOnly*Requirements.CustomConditions`): the game's own free text. Words by
  nature; no structure to add.
- **`unlock_criteria` "quest_content" and "none" blocks**: states, not requirements; shown as a
  muted dash or muted words. No structure needed.
- **Goals with no drawing**: a goal relation whose `display.shape` is `words` (totals with no
  target such as damage dealt, attacks evaded, shortcuts created, rare species found; a kill within
  a time; trapping in a location; Ranching's same-animal trigger) and a goal whose drawing lacks
  a field it `needs` (a kill of any monster, a statistic with no verb) are drawn as their `text`.
  Their data (`value`, `level`, `named`, `flags`, `time_ms`, `conditions`) is exported beside the
  words, so a drawing can be added in `m2db/goals.py` `GOAL_DISPLAY` without new data.
- **Goal conditions** (`goal_condition.*`: an enemy's combat level, armour or ward range, a
  combat style or stance in use, a Slayer task, the active prayers' cost): combat style and
  stance are drawn as the requirement pills are; the others have `shape: words` and their `text`.
- **Mastery Guild rank percentage**: `points_required` is a share (`value_kind: share`); what it
  is a share of is in the game's code, so the pill shows the percentage only.

## Structure that would remove a workaround

- **Grouping of "and" and "or"** in one requirement list: the game's data has no nesting,
  Component grouping or operator, only `IsOr` per row. A run in a list with other rows has
  `grouping: "not_stated"` until the owner says how the game reads "A, B or C".
- **Alternatives and repeats**: each requirement carries `group_key` (alternatives drawn in one
  pill) and `same_as` / `rows` (a requirement worded as an earlier member of its run), and shown
  blocks keep their run with its `or_group` (`docs/tags.md`). The site's `leadKey`
  (`site/src/lib/req-shape.ts`) and `ReqList.astro`'s field-by-field dedupe can read these
  instead; they are left in place until the frontend redraws from the data.
