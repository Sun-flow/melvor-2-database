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

- **Quest steps: "Do" and "While" goals** (`site/src/components/QuestSteps.astro`). `m2db/details.py`
  `quest_detail` → `goal_line` exports only `{text, things, skill}` for goals and ConditionGoals; the
  goal's Type, Statistic, MaxProgress/Value and target are lost. Export each goal in the `reqs.of`
  shape (type, statistic, statistic_verb, value, target, entity) so the lines can become pills.
- **Quest advice** (`VisualOnly*Requirements.CustomConditions`): the game's own free text. Words by
  nature; no structure to add.
- **Mastery Guild ranks and tasks** (`Guild.astro`): the export has no requirement fields for them
  (ranks carry `percent_text`, `gives`, `unlocks`; tasks carry difficulty, points, chain).
- **`unlock_criteria` "quest_content" and "none" blocks**: states, not requirements; shown as a
  muted dash or muted words. No structure needed.

## Structure that would remove a workaround

- **An "or" whose partner a table leaves out**: done. A requirement flagged "or", or followed by
  one, carries its run as `or_group` (`m2db/reqs.py`, `docs/tags.md`) on Unlocks rows,
  acquisition rows (`other_requirements`), area lists and a thing's own requirements; those rows
  also carry `req`, so the site need not join by `json_path`.
- **Grouping of "and" and "or"** in one requirement list: the game's data has no nesting,
  Component grouping or operator, only `IsOr` per row. A run in a list with other rows has
  `grouping: "not_stated"` until the owner says how the game reads "A, B or C".
