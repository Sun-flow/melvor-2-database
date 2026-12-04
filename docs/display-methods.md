# Display methods

How the explorer shows a kind of information compactly, as pills and chips instead of sentences.
Each method is drawn from structured data (the game's tables, through the export), never from
worded text. Consult this list before drawing a new kind of information, and add to it when a
new shape is settled.

Each entry is marked:

- **Owner's**: a guideline the owner gave, with the date.
- **Proposed**: Claude's design following the owner's guidelines, not yet reviewed. These are the
  first to question.

Components: `site/src/components/Req.astro` (one requirement), `ReqList.astro` (a group of them),
`ReqBlocks.astro` (unlock criteria), `LevelPill.astro`, `ReqChip.astro`, `ReqIcon.astro`. Data:
`req_data()` and `unlock_criteria()` in `m2db/server.py`.

## Principles

1. **Say the requirement, not how to meet it.** A requirement is a compact pill that names what
   is needed; no explanation of how to unlock it. *Owner's, 4 December 2026.*
2. **From the data, never from words.** Every pill is built from a structured field. Where the data
   only has words, the line is listed in `backend-notes.md` for the backend to give it structure.
   *Owner's, 4 December 2026.*
3. **A pill is `[ lead : chips ]`.** The lead is a symbol for the kind of condition, then any
   picture that qualifies it (the skill it is in, the parent it applies through). The chips are
   the things it names, each a picture and name linking to its page. *Owner's shape (the Astrology
   example below), generalised; 4 December 2026.*
4. **Bars only where the scale is real**: chances (0 to 100%) and levels (0 to the cap). Never
   against "the largest in this table" for counts. *Owner's, 3 and 4 December 2026.*
5. **Several conditions of one kind stack**, one pill per line. "And" between them is left unsaid;
   "or" is written between the two it joins. *Owner's (stacking), 4 December 2026; the "or" is
   Proposed.*
6. **Keep the data's own labels** for columns and headings; pills replace sentences inside cells,
   not the table's structure. *Owner's, 3 December 2026.*

## Methods

### Skill level

`[ skill picture | bar | level ]`, linking to the skill. The bar runs from 0 to the skill level
cap, 99 (`SKILL_LEVEL_CAP`, `m2db/labels.py`; the game's data does not hold it). Hover and screen
readers get "Smithing level 55 of 99". *Owner's, 4 December 2026.*

Several skills for one unlock (Blessed Core: Firemaking 72 and Smithing 72): the pills stack.
*Owner's, 4 December 2026.*

### Technique level (Agility)

Same as a skill level with the technique's picture; the bar runs to the technique's own
`LevelCap` from the game's data (40). *Proposed.*

### Astrology node unlocked

`[ unlock symbol : constellation chip + node chip ]`, for example
`[ 🔓 : Iridan + Major 2 ]`. *Owner's, 4 December 2026.*

### Through a parent

A condition the thing has because of a parent (its recipe category, location, group): the parent's
picture joins the lead, after the symbol. `[ 🔓 + Dragonrune Gear picture : Iridan + Major 2 ]`.
A level through a parent: the parent's picture before the skill's. *Owner's, 4 December 2026.*

### Quest

- Quest completed: `[ quest symbol : quest chip "completed" ]`. *Proposed.*
- During a quest step: `[ quest symbol : quest chip + "Step N" ]`. *Proposed.*

### Shown when

A condition for the thing to be shown at all, rather than unlocked: the lead's symbol is an eye,
the chips as for the condition's kind. `[ 👁 : quest chip + "Step 3" ]`. *Proposed.*

### Shop purchase

`[ cart symbol : purchase chip "× N" ]`, the count only above 1. *Proposed.*

### Mastery Guild rank

`[ guild symbol + skill picture : rank chip ]`. *Proposed.*

### Gear equipped

- Equipment: `[ shield symbol : item chip "× N" ]`. *Proposed.*
- Toolbelt: `[ toolbelt symbol + skill picture : item chip ]`. *Proposed.*

### Counted statistic

Kills, items made or found, dungeons cleared, tasks done, events observed:
`[ chart symbol : thing chip "N verb" ]`, for example `[ 📊 : Goblin "50 killed" ]`. The verb is
the explorer's word for the statistic (`STATISTIC_VERBS`, `m2db/labels.py`). *Proposed.*

### One-time payment

`[ coin symbol : currency chip "amount" ]`. *Proposed.*

### No drawing yet

The requirement's words, as the data's own wording, in place of a pill; each such kind is listed in
`backend-notes.md`. *Proposed.*
