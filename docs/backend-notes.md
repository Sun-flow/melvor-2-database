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

Latest build (4 December 2026): no requirement falls back to words, apart from the one shown
level after the eye that is words by design. Every requirement kind in the
game's data has a drawing; the goals below that are words are counted the same way.

## Lines that are words only

- **Quest advice** (`VisualOnly*Requirements.CustomConditions`): the game's own free text. Words by
  nature; no structure to add.
- **`unlock_criteria` "quest_content" block**: a state, not a requirement; shown as the block's
  `text`. A "none" block is a muted dash with "No requirement" for screen readers. No structure
  needed.
- **Goals with no drawing**: two goal kinds are words (`goals.WORDS_ONLY`), 30 spans in the latest
  build. Damage negated by ward (`CombatDamageNegatedByWard`: MaxProgress, an enemy ward condition):
  the data alone did not say whose ward; the game's own goal text (below) says an enemy's ward
  negates the damage, so a drawing can now be added. Animals at a level (`HuntingMaxLevelAnimals`:
  Level, Count, Component Hunting/Journal): the data does not say whether an animal counts at that
  level only or at it or above. Every other goal is drawn (4 December 2026); on a guild task's own
  page each goal is its sentence.
- **The game's own goal text**: `Melvor2.exe` embeds a gettext catalog (the one starting at the
  first `msgid ""`, about 2.5 MB) whose entries name their C# source file, among them about 240
  goal templates (`Entities/Combat/Goals/ActiveKillEnemyGoal.cs`: "Slay N Enemies", "Deal N
  damage", "Lifesteal N Hitpoints from Enemies", "Have N damage be negated by an Enemy's Ward",
  "Break any Rock early (or in 1 hit) N times", "Create N Gold Pieces worth of products"). They are
  game wording, but the build does not read them yet: the file is a binary, the class names map to
  goal types only by name (`ActiveCompleteStepGoal` for `ArtisanCompleteStep`), and which of a
  class's templates applies is decided in code. Reading them into a table (origin game, source file
  and msgid) would let a task's own page use the game's sentences.
- **Goal conditions** (`goal_condition.*`): combat style and stance lead with whose they are
  (`verb`: "enemy uses", "with"), the enemy's combat level, armour and ward are ranges after their
  word (`range_word`, and `range_word_many` "levels" for a closed level range), the active
  prayers' cost a range after "base prayer cost", a Slayer task one chip. A pill goal places its
  conditions with its chips (a kill: the enemy's style as a picture before "monsters", levels, then
  the player's style), the rest in `condition_order`.
- **Mastery Guild rank points**: `points_required` is a share; `rank_points` (origin owner) gives
  the points, the share of the skill's total base points rounded up. The total and the rounding
  match the game's Mastery Guild screen in the owner's screenshots of 4 December 2026 (Firemaking
  11 and 22, Woodcutting 42 and 83, Fishing 73 and 145), a source outside the game's files.

## Item categories

Every family reads tags: slot, ammo, weapon and element (`views.ITEM_TAG_FAMILIES`), toolbelt,
use, set, made, tier and potion (`views.CATEGORY_*`), and By kind (`m2db/kinds.py` over produces,
uses_up.item, owned_by, parent and capability tags). The Food comparison's rows are the Food
capability tags (`views.COMPARE_FOOD`). The relations added for them (`capability`, `food_bonus`,
`special_attack`, `in_set`, `potency`, and the produces tags' `field` detail) are written after
every other tag, so ids stay. The rules of ours (name groups, variants by name, upgrades, potion
tiers, kinds, seeds) are listed with origin and basis in `relations.json` `category_rules`.
Left as found: a recipe category that is not a `RecipeCategory` (Farming's plots, for example)
is named from its id, not its own name, because `combat.named` is asked for that type.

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
