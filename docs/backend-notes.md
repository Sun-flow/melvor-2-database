# Notes for the backend

Things the site still shows as words because the export gives them no structure, collected while
rolling out the requirement pills (`docs/display-methods.md`). Each entry says where the words come
from and what structure would let the site draw them. Ingest these into the table (dataframe)
implementation; remove an entry once the export carries the structure.

## Requirement kinds with no drawing yet

A requirement whose pill has no shape falls back to its words (`req.words`, built by
`m2db/server.py` `req_parts` from the row's own fields). The site marks each such span with
`data-req-type`, so the built pages can be counted:

```
grep -rhoE 'data-req-type="[A-Za-z]+"' site/dist-overhaul | sort | uniq -c | sort -rn
```

Latest build (4 December 2026): no requirement falls back to words. Every kind in the game's data
has a drawing.

## Lines that are words only

- **Quest steps: "Do" and "While" goals** (`site/src/components/QuestSteps.astro`). `m2db/details.py`
  `quest_detail` → `goal_line` exports only `{text, things, skill}` for goals and ConditionGoals; the
  goal's Type, Statistic, MaxProgress/Value and target are lost. Export each goal in the `req_data`
  shape (type, statistic, statistic_verb, value, target, entity) so the lines can become pills.
- **Quest advice** (`VisualOnly*Requirements.CustomConditions`): the game's own free text. Words by
  nature; no structure to add.
- **Mastery Guild ranks and tasks** (`Guild.astro`): the export has no requirement fields for them
  (ranks carry `percent_text`, `gives`, `unlocks`; tasks carry difficulty, points, chain).
- **`unlock_criteria` "quest_content" and "none" blocks**: states, not requirements; shown as a
  muted dash or muted words. No structure needed.

## Structure that would remove a workaround

- **`other_requirements`, `area.display_requirements`, `area.block_slots`** on a thing's page carry
  no `req`; the site joins each line to its `requirements` row by `json_path` to draw it. Put `req`
  on those rows.
- **An "or" whose partner a table leaves out**: acquisition rows (`other_requirements` leave out the
  source's own skill level), Unlocks (only rows naming this thing) and some area lists show a
  requirement flagged "or" without the requirement it is an alternative to. Export the whole "or"
  group, or the partner, with such a row. Seen by players (Unlocks shows in Player view): about 19
  Unlocks rows (e.g. `item/refined-meteorite-air-sceptre`: Star Blast shows only this sceptre, not
  the Meteorite Air Sceptre it is an alternative to), about 42 acquisition rows and a few area
  lists. Until then the site writes the lone "or" before the pill. The owner chose to leave this to
  the backend on 4 December 2026.
- **Grouping of "and" and "or"** in one requirement list: rows carry only `is_or` (joined to the
  previous row by "or"). A list flagged and, and, or (e.g. `magic-spell/star-blast`: Magic 75, one
  sceptre, the other sceptre) does not say whether the "or" binds the last two or all three. If the
  game's data has a grouping (a Component or nesting), export it.
