# Display methods

How the explorer shows a kind of information compactly, as pills and chips instead of sentences.
Each method is drawn from structured data (the game's tables, through the export), never from
worded text. Consult this list before drawing a new kind of information, and add to it when a
new shape is settled.

Each entry is marked:

- **Owner's**: a guideline the owner gave, with the date.
- **Proposed**: Claude's design following the owner's guidelines, not yet reviewed. These are the
  first to question.

## Where the shapes live

The shape of every kind of requirement and goal is data, in the backend: each relation's
`display` in `relations.json` (`m2db/tags.py` `DISPLAY`, `m2db/goals.py` `GOAL_DISPLAY`,
`m2db/guild.py`; described in `docs/tags.md`, "Drawing a requirement"). It names the shape
(level, pill or words), the lead (an icon, a word, or a word from a field such as the
statistic's verb), the lead's picture, the chips, how the value shows (× N, a label, a word on the
target's chip, a bar to a cap, a percentage), the fields the drawing needs, and whether
alternatives share a pill. `relations.json` also holds the word said for each icon (`icons`), the
words between pills (`words`: "or", "through", "level", "No requirement") and what a page says of
a figure's origin (`origins`).

The site holds no rule per kind. `site/src/lib/req-shape.ts` turns a requirement into a drawing
from its relation's `display` (`drawingOf`) and arranges a list from the data's `group_key`,
`same_as` and `or_group` (`arrange`). Components: `Req.astro` (one pill: lead, chips, labels),
`ReqList.astro` (a group, with "or" and the Data view lines), `ReqBlocks.astro` (unlock criteria),
`Goals.astro` (a guild task's goals and their conditions), `LevelPill.astro`, `ReqChip.astro`,
`ReqIcon.astro`, `CapNote.astro` (the note naming a bar's cap and its source). To draw a new kind,
or change one, change its `display` in the backend.

## Principles

The settled principles are design tenets 92 to 107 in `docs/design-tenets.md`: say the
requirement, not how to meet it; from the data, never from words; `[ lead : chips ]`; bars only
where the scale is real, from 0 to the cap, with a note naming the cap and its source; several
conditions stack; a count is `× N`; alternatives of one kind share a pill; an "or" is always
written, with its partner; a kind with no drawing shows its words; one component draws
requirements everywhere, from the relation's metadata.

## Methods

### Skill level

`[ skill picture  name | bar | level ]`, linking to the skill. The bar runs from 0 to the skill
level cap, 99 (the `skill_level_cap` fact, origin owner; the game's data does not hold it); the
note under the table says so. The name is shown; on a narrow screen it may be cut short, the
level never is. A screen reader hears "Smithing level 55". *Owner's, 4 December 2026; the visible
name Proposed (the pictures alone carried the skill before).*

Several skills for one unlock (Blessed Core: Firemaking 72 and Smithing 72): the pills stack.
*Owner's, 4 December 2026.*

### Technique level (Agility)

Same as a skill level with the technique's picture and name; the bar runs to the technique's own
`LevelCap` from the game's data (40). *Proposed.*

### Astrology node unlocked

`[ unlock symbol : constellation chip + node chip ]`, for example
`[ 🔓 : Iridan + Major 2 ]`. *Owner's, 4 December 2026.*

### Through a parent

A condition the thing has because of a parent (its recipe category, location, group): the parent's
picture joins the lead, after the symbol, and a screen reader hears "through" and its name.
`[ 🔓 + Dragonrune Gear picture : Iridan + Major 2 ]`. A level through a parent: the parent's
picture before the skill's. *Owner's, 4 December 2026; approved for Mill Farm 1's shop purchase.*

Open: where the action and the parent could be confused (equip an item, through a location; buy
through a parent), ask the owner. *Owner's, 4 December 2026.*

### Quest

- Quest completed: `[ quest symbol : quest chip "completed" ]`. *Proposed.*
- During a quest step: `[ quest symbol : quest chip + "Step N" ]`. *Approved by the owner, 4 December 2026.*

### Shown when

A condition for the thing to be shown at all, rather than unlocked: the lead's symbol is an eye,
the chips as for the condition's kind. `[ 👁 : quest chip + "Step 3" ]`; the step's description is
left out. A shown condition with no drawing (a level) is its words after the eye:
`[ 👁 : Smithing level 5 ]`. Each run of shown conditions is one line. *Approved by the owner, 4
December 2026; the words after the eye Proposed.*

### Shop purchase

`[ cart symbol : purchase chip "× N" ]`, the count only above 1. *Proposed.*

### Mastery Guild rank

`[ guild symbol + skill picture : rank chip ]`. *Proposed.*

### Gear equipped

- Equipment: `[ equip : item chip × N ]`. *Owner's, 4 December 2026 (the word "equip" in the lead).*
- Toolbelt: `[ equip + skill picture : item chip ]`, the skill whose toolbelt it is. *Owner's word, 4
  December 2026; the skill picture is Proposed.*

### Counted statistic

Kills, items made or found, dungeons cleared, tasks done, events observed: the verb leads,
`[ verb : thing chip × N ]`, the count left out when it is 1. `[ kill : Wolf × 3 ]`,
`[ find : Map to Ashen Lands ]`. The verb is the explorer's instruction for the statistic
(vocab kind `statistic_verb`, `STATISTIC_VERBS` in `m2db/tags.py`). *Owner's, 4 December 2026; the
verbs themselves are Proposed.*

### One-time payment

`[ coin symbol : currency chip "amount" ]`. *Approved by the owner, 4 December 2026.*

### No requirement

The words "No requirement", from the data (`words.none`, a block's `text`). *Proposed; replaces
the owner's muted dash of 4 December 2026, which left the state to screen readers only.*

### Alternatives

Alternatives of one kind (one `group_key`) share a pill: `[ equip : Meteorite Air Sceptre or
Refined Meteorite Air Sceptre ]`. A thing all the alternatives name is said once: `[ 👁 :
Unfortunate Teller  Step 1 or Step 2 ]`. An "or" between pills of different kinds is written
between them. A row whose partner the table leaves out (an Unlocks row, an acquisition row) draws
the partner from its `or_group`, so no "or" stands alone. A run the data does not tie to the rows
before it (`grouping: not_stated`: a level, then alternatives of one kind) is the level's pill,
then the alternatives in one pill. A row flagged "or" with no row before it (`no_partner`) is
drawn without "or"; Data view shows the flag. *Owner's, 4 December 2026 (one pill); the partners
and flags Proposed.*

### Goals

A quest step's "Do" and "While" lines, a Mastery Guild task's goals and the conditions they are
counted under are drawn as requirements are, each from its relation's `display` (mode goal,
while, trigger or condition): `[ kill : Archery Target × 3  Ranged ]`, `[ cut : Bird Nest ]`,
`[ enemy uses : Ranged ]`. A goal with no drawing (damage dealt, a kill of any monster) is its
words. The game's own advice stays in its words. *Proposed.*

### Mastery Guild rank points

A rank's Points required is its `points_required` tag: `[ guild symbol + skill picture : 5% ]`.
What the share is of is in the game's code, so only the percentage is shown. *Proposed.*

### No drawing yet

The requirement's or goal's words (`text`), as the explorer words it, in place of a pill; each
such kind is listed in `backend-notes.md` and counted by `data-req-type` in the built pages.
*Proposed.*
