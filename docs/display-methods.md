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

`[ skill picture | bar | level ]`, linking to the skill. The bar runs from 0 to the skill level
cap, 99 (the `skill_level_cap` fact, origin owner; the game's data does not hold it); the note under
the table says so. No visible name: the skill's name is the link's title, and a screen reader hears
"Smithing level 55 of 99" once. A skill or technique with no picture shows its name in its place.
*Owner's, 4 December 2026 (the visible name was taken back out the same day).*

Several skills for one unlock (Blessed Core: Firemaking 72 and Smithing 72): the pills stack.
*Owner's, 4 December 2026.*

### Techniques at a level (Agility)

`[ Agility picture : techniques × 2  at level 10 ]`: that many techniques, each at the level or
higher (the owner's reading, 4 December 2026); the words say "2 Agility techniques at level 10 or
higher". *Owner's.*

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
- During a quest step: `[ quest symbol : quest chip + "Step N" ]`, steps counted from 1. *Approved by the owner,
  4 December 2026; counting from 1 confirmed 5 December 2026.*

### Shown when

A condition for the thing to be shown at all, rather than unlocked: the lead's symbol is an eye,
the chips as for the condition's kind. `[ 👁 : quest chip + "Step 3" ]`; the step's description is
left out. A shown condition with no drawing (a level) is its words after the eye:
`[ 👁 : Smithing level 5 ]`. Each run of shown conditions is one line, as in Global unlocks.
*Approved by the owner, 4 December 2026; the eye plus words approved 5 December 2026.*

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

A muted dash, and "No requirement" for screen readers, both from the backend's display words
(`words.none_mark`, `words.none`; `NoReq.astro`). *Owner's, 4 December 2026.*

### Alternatives

Alternatives of one kind (one `group_key`) share a pill: `[ equip : Meteorite Air Sceptre or
Refined Meteorite Air Sceptre ]`. A thing all the alternatives name is said once: `[ 👁 :
Unfortunate Teller  Step 1 or Step 2 ]`. An "or" between pills of different kinds is written
between them. A row whose partner the table leaves out (an Unlocks row, an acquisition row) draws
the partner from its `or_group`, so no "or" stands alone. A run the data does not tie to the rows
before it (`grouping: all_then_one`: a level, then alternatives of one kind) is the level's pill,
then the alternatives in one pill: the rows before the run are all needed, then any one of the run
(the owner's reading, 4 December 2026, origin owner; Data view states the grouping and its origin).
A row flagged "or" with no other requirement in its list (`no_partner`) is drawn without "or"; Data
view says "flagged or in the data, with no other requirement in its list". *Owner's, 4 December 2026 (one pill); the partners
and flags Proposed.*

### Goals

A quest step's "Do" and "While" lines, a Mastery Guild task's goals and the conditions they are
counted under are drawn as requirements are, each from its relation's `display` (mode goal,
while, trigger or condition): `[ kill : Archery Target × 3  with Ranged ]`, `[ cut : Bird Nest ]`.
A goal's conditions are chips of its pill (`conditions: inline`). A kill reads `[ kill : 100
(Ranged) monsters  levels 1–9  with Melee ]`: the count before the target, the enemy's combat
style as its picture (screen readers and the tooltip hear "enemy uses Ranged"), the enemy's levels
and armour, then the player's style and stance; a named enemy is `[ kill : 3 Archery Target ]`.
The order is the goal's `display` (chip slots `{"conditions": [...]}`, `pictures`, value `place:
before`); other goals' conditions follow `condition_order` (levels, armour, ward, style, stance,
Slayer task, prayers' cost). Whose a style or stance is comes from the condition's Component
(Enemy: "enemy uses"; Player: "with") and from the goal's own PlayerCombatStyle and PlayerStance
fields; a closed level range says "levels 1–9", an open one "level 100+". A goal that names no
thing has a plain chip for what it counts ("monsters", "attacks", "rocks"; a total's noun such as
"major nodes"), or a chip from its fields: `[ deal : 2,000 damage ]`, `[ hit : 70+ damage × 50 ]`,
`[ kill : Kythiss, the Venom Queen  within 127.94 s ]`, `[ spend : Prayer Points 3,000  at base
cost ]`, `[ create : 150,000 (Gold Pieces picture) worth of items ]`, `[ trap : animals × 20  in Bushlands ]`,
`[ have : Chicken × 18  in one enclosure ]`, `[ skip step : × 250 ]`, `[ lifesteal : 5,000
hitpoints ]`. A Slayer task is the chip "on a Slayer task", the prayers' cost "base prayer cost
18+". The lead words are vocab kind `goal_lead` (origin explorer); the words the backend's display
words. Damage negated by ward reads `[ have negated : 40,000 damage  by an enemy's ward  ward 1–10 ]`:
whose ward is from the game's own goal text (ActiveDamageNegatedByWardGoal, "Have N damage be
negated by an Enemy's Ward"); the words accepted by the owner, 5 December 2026. Animals at a level
are drawn as techniques at a level are, `[ Hunting picture : animals × 5  at level 10 ]`: that many
animals, each at the level or above (the owner, 5 December 2026; the game's text "Reach Level N for M
Animals" agrees). The game's own advice stays in its words. *The kill goals' reading and order are the owner's, 4 December 2026; the words were
reviewed by the owner the same day (docs/verbs-to-review.md).*

### Tables and a thing's own page

Pills are for tables, where a kind of fact repeats row after row. A thing's own page may explain
in sentences: a guild task's page shows each goal and each condition as the backend's sentence
(`Goals.astro` `explain`), and the skill page's task table shows the pills. *Owner's, 4 December
2026.*

### The game's own goal sentences

On a guild task's page a goal's sentence is the game's own template where one fits
(`m2db/goaltext.py`, from the game's text catalog in `game_text`): "Spend 20,000 Prayer Points while
fighting". The backend fills the template into parts (`sentence.parts`: plain text, words the game
emphasises, linked things, numbers) and `Sentence.astro` draws them: emphasised words bold, a thing a
link, an item's link with its picture, numbers as the site writes them. The template's progress ("0 /
100") is the goal's amount; its pictures are left out. Template text keeps the game's capitalisation
and wording. A statistic goal's template is its statistic's class ("Gain 10,000 Soot from
Firemaking", ItemGainedStatistic).

A goal's conditions follow as the game's Mastery Guild screen shows them (the owner's screenshot of the
Prayer Mastery Guild, 5 December 2026): the game's heading "Progress Conditions:"
(`mastery_guild_task_view`, origin game), then each condition its own bulleted line in the game's
condition wording ("Enemy Combat Level is 10 or higher", "Enemy is using Ranged Combat Style"). The
conditions are not joined into the goal's sentence: the catalog's ActiveGoal template ("{0} while
{1:list}") is not what that screen shows. A flag no template says (a prayer spent at base cost) is in
Data view only. Where no template fits, or more than one fits equally, the goal keeps the explorer's
sentence. The data view under each sentence names the template's class and source file and says the
explorer chose the variant (for a statistic, the class too), or says why the explorer's sentence
stays. Pickpocket goals read "Successfully complete" for a Heist and "Successfully pickpocket" or
"Successfully steal from" otherwise (the explorer's reading, owner agreed, 5 December 2026). Pills in
tables keep the explorer's words. A quest's goals stay pills. *Owner approved, 4 December 2026; the
layout of conditions the owner's screenshot, 5 December 2026; the mapping and the variant rule are the
explorer's.*

### Time kept alive (Ranching)

`[ keep alive : Chicken 100 hours ]`. The unit is the owner's (fact `statistic_unit`, origin
owner, 4 December 2026); the game's data does not state it. *The unit Owner's; the verb Proposed.*

### Mastery Guild rank points

A rank's points are its `rank_points` tag: `[ guild symbol + skill picture : 5% · 21 of 413 points ]`.
The share is the game's `PointPercentRequired`; that it is a share of the skill's total guild points
is the owner's reading (4 December 2026, origin owner). The total adds up the BasePoints of the
difficulty of every task tied to the skill that is in the game; a rank's points are the share of the
total, rounded up. Both match the game's Mastery Guild screen in the owner's screenshots for
Firemaking, Woodcutting and Fishing (4 December 2026). A note under the table says so.

### No drawing yet

The requirement's or goal's words (`text`), as the explorer words it, in place of a pill; each
such kind is listed in `backend-notes.md` and counted by `data-req-type` in the built pages.
*Proposed.*
