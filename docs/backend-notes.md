# Notes for the backend

Things the site still shows as words because the export gives them no structure, collected while
rolling out the requirement pills (`docs/display-methods.md`). Each entry says where the words come
from and what structure would let the site draw them. Ingest these into the table (dataframe)
implementation; remove an entry once the export carries the structure.

## Requirement kinds with no drawing yet

A requirement whose pill has no shape falls back to its words (`req.text`, built by
`m2db/reqs.py` from the requirement's tag). The site marks each such span with
`data-req-type` (its relation), so the built pages can be counted:

```
grep -rhoE 'data-req-type="[a-z_.]+"' site/dist | sort | uniq -c | sort -rn
```

Latest build (4 December 2026): no requirement falls back to words. Every requirement kind in the
game's data has a drawing; the goals below that are words are counted the same way.

## Lines that are words only

- **Quest advice** (`VisualOnly*Requirements.CustomConditions`): the game's own free text. Words by
  nature; no structure to add.
- **`unlock_criteria` "quest_content" block**: a state, not a requirement; shown as the block's
  `text`. A "none" block is a muted dash with "No requirement" for screen readers. No structure
  needed.
- **Goals with no drawing**: a goal relation whose `display.shape` is `words` (totals with no
  target such as damage dealt, attacks evaded, shortcuts created, rare species found; a kill within
  a time; trapping in a location; Ranching's same-animal trigger) is drawn as its `text`. A kill of
  any monster, an Astrology total, Ranching's time alive and a preserve or pet goal with no target
  are drawn (4 December 2026).
  Their data (`value`, `level`, `named`, `flags`, `time_ms`, `conditions`) is exported beside the
  words, so a drawing can be added in `m2db/goals.py` `GOAL_DISPLAY` without new data.
- **Goal conditions** (`goal_condition.*`): combat style and stance lead with whose they are
  (`verb`: "enemy uses", "with"), the enemy's combat level, armour and ward are ranges after their
  word (`range_word`); a Slayer task and the active prayers' cost have `shape: words` and their
  `text`. A pill goal draws its conditions as chips of its pill.
- **Mastery Guild rank points**: `points_required` is a share; `rank_points` (origin owner) gives
  the points, the share of the skill's total base points rounded up. The game's own rounding is
  not known.

## Structure that would remove a workaround

- **Grouping of "and" and "or"** in one requirement list: the game's data has no nesting,
  Component grouping or operator, only `IsOr` per row. The owner reads a run after other rows as
  "the rows before are all needed, then any one of the run" (`grouping: "all_then_one"`, origin
  owner, 4 December 2026). A run with rows after it would still be `not_stated`; none is in the
  data now.
- **Alternatives and repeats**: settled. Each requirement carries `group_key` (alternatives drawn in
  one pill) and `same_as` / `rows` (a requirement worded as an earlier member of its run), and
  shown blocks keep their run with its `or_group` (`docs/tags.md`). The site draws from these
  alone (`site/src/lib/req-shape.ts` `arrange`); its own dedupe keys are gone.
