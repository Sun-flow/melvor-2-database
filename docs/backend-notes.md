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
game's data has a drawing; the goal below that is words is counted the same way.

## Lines that are words only

- **Quest advice** (`VisualOnly*Requirements.CustomConditions`): the game's own free text. Words by
  nature; no structure to add.
- **`unlock_criteria` "quest_content" block**: a state, not a requirement; shown as the block's
  `text`. A "none" block is a muted dash with "No requirement" for screen readers. No structure
  needed.
- **Goals with no drawing**: none (`goals.WORDS_ONLY` is empty). Animals at a level
  (`HuntingMaxLevelAnimals`) is drawn since 5 December 2026: at that level or above, the owner's
  reading; the game's text "Reach Level N for M Animals in Hunting" agrees. Damage negated by ward
  is drawn (its words accepted 5 December 2026). On a guild task's own page each goal is its
  sentence.
- **The game's own goal text** (loaded 4 December 2026; statistics added 5 December 2026): the build
  reads `Locale/en_GB.po` from the PCK embedded in `Melvor2.exe` (`m2db/gametext.py`, a gettext
  reader; source file 2) and keeps every entry whose source is a goal, a condition or a statistic (a
  `.../Goals/`, `.../Conditions/` or `.../Statistics/` folder, or a class named `...Goal`,
  `...Condition` or `...Statistic`, such as `Components/Actions/ItemGainedStatistic`) in `game_text`
  (origin game, one row per source reference: 734 rows). Where the catalog is missing or unreadable
  the table is empty and `meta.game_text` says why. Which template the game shows is decided in its
  code: the explorer's mapping (`m2db/goaltext.py`, table `goal_templates`, origin explorer) matches
  each goal type to a class by name and picks the class's template whose placeholders the goal's data
  fills exactly; each goal and condition tag records the template (`tag_details` `game_text`) or why
  there is none (`game_text_reason`).
  A statistic goal (`ItemStatistic` and the other `...Statistic` types, `HuntingAnimalSpecies`)
  counts the statistic its `Data.Statistic` names; the statistic's class is matched by name (the id
  with "Statistic" added, or the part after the skill the id begins with:
  `MelvorBase:FiremakingItemGained` → `ItemGainedStatistic`, "Gain {Current} / {Max} {ItemName} from
  {EntityName}"; `SlayerMasterTasksCompleted` → `TasksCompletedStatistic`), and its `{EntityName}` is
  the skill the id begins with (Firemaking). Of two classes of one name (`ItemSpentStatistic` in
  `Components/Actions` and in `Entities/Shop/Statistics`), the one in the skill's folder, else the
  shared one. `goal_templates` kind `statistic` holds the 31 statistics the goals and requirements
  count; each matches a class, and 30 have a goal template. 690 of the 734 statistic goals take the
  game's sentence. Kept as the explorer's sentence: `AstrologyTimesEventObserved` (20 goals: its class
  `TimesEventObservedStatistic` has only a name, "Times Observed"), `AgilityCourseCompleted` (24
  goals: its only template, "Complete {CourseName} once in {EntityName}", says once, and every goal's
  amount is above 1). Requirements that count a statistic keep their pills; their templates are
  shown beside the verbs in `docs/verbs-to-review.md`.
  Pickpocket goals: "Successfully complete" where the target is a Heist (the goal's `TargetType`
  `MelvorBase:Heist`, or the target's `RecipeType`), "Successfully pickpocket" (a named target) or
  "Successfully steal from" (a target type) otherwise: the explorer's reading, owner agreed 5
  December 2026 (17 Heist goals, 61 others).
  Other types that keep the explorer's sentence: `ToolbeltItemEquipped`, `RanchingSameAnimalCount`
  and `WoodcuttingInstantCut` (no class of that name in the catalog); `CombatApplyEffect` ("Apply"
  and "Inflict" fit alike: all ten goals name Stun, whose `IsPositive` is false, so no goal in the
  data tells the two apart; the catalog's combined "Apply/Inflict" template names no effect);
  `CookRecipe` on a Subcategory (the class has no Subcategory place); one `HuntingTrapAnimal` with a
  Species field. The Mastery Guild's own screen text (`.../MasteryGuild/`) is loaded for the
  conditions' heading; the catalog also holds modifier templates and other screen text, not loaded.
- **Joining a goal's conditions**: the catalog's `ActiveGoal` template ("{0} while {1:list:0|, |, and
  }") stays in `game_text`, but a guild task's page does not use it: the game's Mastery Guild screen
  shows the goal's sentence, then "Progress Conditions:" and a bullet per condition (owner's
  screenshot of the Prayer Mastery Guild, 5 December 2026).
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
