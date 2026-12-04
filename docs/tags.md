# The tags table

This file is generated. Regenerate it with `python -m m2db.tagsdoc` after a build, or after
changing `m2db/tags.py`, `m2db/views.py` or the hand-written parts of `m2db/tagsdoc.py`.

Every page that lists things decides which things belong in the list. Until now that was done
in five places: item categories (`m2db/categories.py`, with `m2db/boosts.py`), skill tables
(`m2db/tables.py`, `m2db/quests.py`), comparison families (`m2db/compare.py`), the by-level
table (`server.api_skill_progression`, `server.unlock_criteria`) and the lists a group's page
shows (`reverse.CONTAINS`, `reverse.unlocks`). The tags table puts those memberships in one
place, so a page can become a definition: which tags pick its rows, and which shared column
builders fill its columns. Later, a visitor's browser can query the same rows.

## What is in it

`m2db/build.py` runs `m2db/tags.py` at the end of every build. It writes five tables:
`relations`, `tags`, `tag_details`, `vocab` and `facts`.

`relations` has one row per relation:

| Column | Meaning |
| --- | --- |
| `rel` | The relation's name, such as `found_in` or `unlocked_by.level`. |
| `label` | What players see, in the site's own words ("Found in"). Game field names stay in Data view. |
| `reverse_label` | The label read the other way, from the target ("Items found in it"). |
| `target_kind` | `thing` (target_uid), `entity` (target_entity), `text` (target_text), `thing+entity` (a thing, and a skill or system where there is one, as `basis` says), or `none` (no target, only a value). |
| `family` | What kind of fact it records: `requirement`, `membership`, `classification`, `economy`, `production`, `effect` or `limit`. |
| `value_kind` | What `value` measures, where the relation has a value: `level`, `count`, `quantity`, `step`, `chance`, `priority` or `bonus`. |
| `origin` | `game`: a field of the game's data. `explorer`: a grouping of ours, made by the rule in `basis`. |
| `basis` | Where the rows come from, in words. |
| `display` | For a requirement relation, how a page draws one of its tags as a pill, as JSON (below). Empty for the others. |
| `display_origin` | `explorer` where `display` is set: the drawing rule is ours, whatever the relation's own origin. |

`tags` has one row per thing, relation and target:

| Column | Meaning |
| --- | --- |
| `id` | The row's number. Rows are written relation by relation, each in its source's order; a definition that keeps that order reads `ORDER BY id`. |
| `uid` | The thing the row is about (the subject). |
| `rel` | The relation (`relations.rel`). |
| `target_uid`, `target_entity`, `target_text` | The target, in the column the relation's `target_kind` names. |
| `value`, `value_max` | A figure where the relation has one: a level, a chance, a quantity or a range. |
| `qualifier` | A word that narrows the row: the requirement list's field, a bonus's skill, a category's family. |
| `list_no`, `is_or` | For requirements: which of the thing's lists the row is in (rows of one list share `uid`, `rel` prefix and `list_no`), and whether it joins the list with "or". For `listed_by`, `list_no` is the place in the entity's list. |
| `in_game` | The subject's `objects.in_game`. Every thing is tagged; a definition keeps only things in the game unless it says otherwise. |
| `target_in_game` | The target thing's `objects.in_game`. |
| `src_table`, `src_id`, `json_path` | The row it was read from: `objects` and `items` by uid, `entity_members` by rowid, every other table by id; and where in the game's data file. |

Indexes: `(rel, target_uid)`, `(rel, target_entity, value)`, `(rel, target_text)`, `(uid, rel)`,
`(src_table, src_id)`.

`tag_details` holds facts of a tag that its columns do not hold, one row per tag and key:

| Column | Meaning |
| --- | --- |
| `tag_id` | The tag (`tags.id`). |
| `key` | `type`: the requirement's Type in the game's data (requirements.type), such as ItemStatistic. `statistic`: the statistic a statistic requirement counts: its Statistic field, the game's id. `techniques`: how many techniques an AgilityNumTechniquesLevel requirement asks for: its NumTechniques field. `target_ref`: the id the requirement names where that id matches no thing in the data. |
| `value`, `value_text` | The fact, as a number or as text. |

`vocab` holds the explorer's words for the game's ids: `kind`, `key` (the game's id), `word`,
`origin` and `basis`. Kind `statistic_verb` is the verb that leads a statistic requirement's
pill, keyed by the statistic's id.

`facts` holds figures the game's data does not hold: `key`, `subject` (empty: it applies to every
thing the key names), `value`, `value_text`, `origin` and `basis`. Origin `owner` is a figure the
owner gave, with the date in its basis.

| Kind | Key | Word | Origin |
| --- | --- | --- | --- |
| statistic_verb | `MelvorBase:AgilityCourseCompleted` | complete | explorer |
| statistic_verb | `MelvorBase:AstrologyTimesEventObserved` | observe | explorer |
| statistic_verb | `MelvorBase:BankCurrencyFromSale` | sell for | explorer |
| statistic_verb | `MelvorBase:BankItemFound` | find | explorer |
| statistic_verb | `MelvorBase:CombatDungeonCompleted` | clear | explorer |
| statistic_verb | `MelvorBase:CombatEnemyKilled` | kill | explorer |
| statistic_verb | `MelvorBase:CookingItemGained` | cook | explorer |
| statistic_verb | `MelvorBase:CraftingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:EnemyTasksCompleted` | task | explorer |
| statistic_verb | `MelvorBase:FarmingRecipeHarvested` | harvest | explorer |
| statistic_verb | `MelvorBase:FiremakingItemSpent` | burn | explorer |
| statistic_verb | `MelvorBase:FishingItemGained` | catch | explorer |
| statistic_verb | `MelvorBase:HerbloreItemGained` | make | explorer |
| statistic_verb | `MelvorBase:HuntingAnimalSpeciesTrapped` | trap | explorer |
| statistic_verb | `MelvorBase:HuntingAnimalTrapped` | trap | explorer |
| statistic_verb | `MelvorBase:MiningItemGained` | mine | explorer |
| statistic_verb | `MelvorBase:SlayerMasterTasksCompleted` | task | explorer |
| statistic_verb | `MelvorBase:SmithingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:WoodcuttingItemGained` | cut | explorer |

| Fact | Subject | Value | Origin | Basis |
| --- | --- | --- | --- | --- |
| `skill_level_cap` | every | 99 | owner | the highest level a skill reaches: the owner confirmed 99 for the base game on 4 December 2026; the game's data does not hold it |

### Drawing a requirement

A requirement relation's `display` says how a page draws one of its tags, in its prefix's mode:
`unlock` (`unlocked_by.*`), `feature` (`feature_needs.*`) or `shown` (`shown_when.*`: the thing
is shown only then). Its keys:

- `shape`: `level` (a level pill: picture, a bar to the cap, the level), `pill`
  (`[ lead : chips ]`) or `words` (the requirement's text; no drawing yet).
- `lead`: `{"icon": name}` a symbol (unlock, quest, shop, guild, shown), `{"word": w}` an action
  word, or `{"word_from": "verb"}` the verb of the statistic the requirement counts.
- `lead_picture`: `entity`, the picture of the skill or system the row names, or `target`.
- `chips`: the things named, in order: `target`, or `constellation` then `target`.
- `value`: `{"show": "times", "above": 1}` "× N" after the last chip, left out at 1;
  `{"show": "label", "template": "Step {step}"}` a plain chip from the requirement's fields;
  `{"show": "text", "text": "completed"}` a word on the target's chip; `{"show": "bar", "cap": ...}`
  a bar to the cap, `{"fact": "skill_level_cap"}` or `{"rel": "level_cap", "of": "target"}`.
- `needs`: fields the requirement must have for this drawing; without one it is drawn as its text.
- `alternatives`: `one_pill` where requirements of the relation joined by "or" share one pill
  (`[ equip : A or B ]`), `separate` where each is drawn alone.

| Relation | Drawing |
| --- | --- |
| `unlocked_by.level` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": "entity", "mode": "unlock", "needs": ["entity", "level"], "shape": "level", "value": {"cap": {"fact": "skill_level_cap"}, "show": "bar"}}` |
| `unlocked_by.technique` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": "target", "mode": "unlock", "needs": ["target", "level"], "shape": "level", "value": {"cap": {"of": "target", "rel": "level_cap"}, "show": "bar"}}` |
| `unlocked_by.guild_rank` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "guild"}, "lead_picture": "entity", "mode": "unlock", "needs": ["target"], "shape": "pill", "value": null}` |
| `unlocked_by.shop_purchase` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shop"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.quest_step` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "quest"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"show": "label", "template": "Step {step}"}}` |
| `unlocked_by.quest_complete` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "quest"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"show": "text", "text": "completed"}}` |
| `unlocked_by.astrology_node` | `{"alternatives": "one_pill", "chips": ["constellation", "target"], "lead": {"icon": "unlock"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": null}` |
| `unlocked_by.statistic` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "unlock", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.toolbelt` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "equip"}, "lead_picture": "entity", "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.equipped` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "equip"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.species` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "unlock", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.combat_style` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "use"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": null}` |
| `unlocked_by.farming_recipe` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "unlock", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `shown_when.level` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "shown", "needs": [], "shape": "words", "value": null}` |
| `shown_when.shop_purchase` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `shown_when.quest_step` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": ["target"], "shape": "pill", "value": {"show": "label", "template": "Step {step}"}}` |
| `shown_when.quest_complete` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": ["target"], "shape": "pill", "value": {"show": "text", "text": "completed"}}` |
| `shown_when.demo` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "shown", "needs": [], "shape": "words", "value": null}` |
| `feature_needs.level` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": "entity", "mode": "feature", "needs": ["entity", "level"], "shape": "level", "value": {"cap": {"fact": "skill_level_cap"}, "show": "bar"}}` |
| `feature_needs.technique_count` | `{"alternatives": "one_pill", "chips": [], "lead": {"word": "techniques"}, "lead_picture": "entity", "mode": "feature", "needs": ["count", "level"], "shape": "pill", "value": {"show": "label", "template": "{count} at level {level}"}}` |
| `feature_needs.guild_rank` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "guild"}, "lead_picture": "entity", "mode": "feature", "needs": ["target"], "shape": "pill", "value": null}` |
| `feature_needs.shop_purchase` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shop"}, "lead_picture": null, "mode": "feature", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `feature_needs.statistic` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "feature", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `feature_needs.combat_style` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "use"}, "lead_picture": null, "mode": "feature", "needs": ["target"], "shape": "pill", "value": null}` |
| `feature_needs.stance` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "use"}, "lead_picture": null, "mode": "feature", "needs": ["target"], "shape": "pill", "value": null}` |
| `feature_needs.prayer_active` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "feature", "needs": [], "shape": "words", "value": null}` |
| `feature_needs.action_active` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "feature", "needs": [], "shape": "words", "value": null}` |
| `feature_needs.slayer_task` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "feature", "needs": [], "shape": "words", "value": null}` |

### A requirement as data

`m2db/reqs.py` reads a requirement from its tag, its `tag_details`, its relation, `vocab`,
`facts` and the `constellation` and `level_cap` tags of what it names, all loaded once. Every
page that shows a requirement gets this shape (`req`), here an Astrology node requirement:

```json
{
  "tag_id": 36341,
  "rel": "unlocked_by.astrology_node",
  "kind": "astrology_node",
  "mode": "unlock",
  "type": "AstrologyMajorNodeUnlocked",
  "field": "Requirements",
  "list_no": 1,
  "is_or": false,
  "entity": "MelvorBase:Astrology",
  "entity_name": "Astrology",
  "level": null,
  "value": null,
  "target": {
    "uid": 10480,
    "type": "AstrologyNode",
    "id": "IridanMajor2",
    "name": "Major 2",
    "entity": "MelvorBase:Astrology",
    "registered": 1,
    "registered_directly": 0,
    "entity_name": "Astrology"
  },
  "text": "Unlock the Astrology node Major 2 of Iridan",
  "constellation": {
    "uid": 10286,
    "type": "AstrologyConstellation",
    "id": "Iridan",
    "name": "Iridan",
    "entity": "MelvorBase:Astrology",
    "registered": 1,
    "registered_directly": 1,
    "entity_name": "Astrology"
  }
}
```

`level` is set for a level relation, `value` for a count or quantity, `step` counts from 1 (the
game's Step counts from 0), `count` is the techniques an AgilityNumTechniquesLevel requirement
asks for, `level_cap` the cap its bar runs to. `text` is the requirement in words.

The game's requirement lists give each row only `IsOr`, which joins it to the row before; there
is no nesting or operator. A row flagged "or", or followed by one, carries its run as `or_group`:
the row before the first "or" and the "or" rows after it, in list order. `grouping` says how far
the data settles it:

- `whole_list`: every row of the list is in the run: any one of them.
- `not_stated`: the list has other rows joined by "and"; the data does not say whether the "or" binds only the rows of the run or the rows before them too.
- `no_partner`: the run's first row is flagged "or" and no row comes before it in its list.

```json
{
  "list_no": 1,
  "field": "UnlockRequirements",
  "grouping": "not_stated",
  "list_size": 3,
  "members": [
    {
      "tag_id": 38623,
      "rel": "unlocked_by.equipped",
      "type": "EquipmentItemEquipped",
      "is_or": false,
      "text": "Have Meteorite Air Sceptre equipped"
    },
    {
      "tag_id": 38624,
      "rel": "unlocked_by.equipped",
      "type": "EquipmentItemEquipped",
      "is_or": true,
      "text": "Have Refined Meteorite Air Sceptre equipped"
    }
  ]
}
```

Combat stats and recipe experience and time are not tagged yet.

## The relations

67,979 rows in 70 relations, from the game build in the database this file was made from.

| Relation | Label | Read the other way | Target | Family | Value | Origin | Rows | Basis |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| `type` | Type | Things of this type | text | classification |  | game | 10,948 | objects.type: the kind of thing it is in the game's data |
| `owned_by` | Part of | Holds | entity | membership |  | game | 8,726 | objects.entity: the skill or system the thing is filed under; qualifier is objects.entity_basis, which says when the build derived it (Data view shows the same) |
| `about` | Is about | Things about it | entity | membership |  | game | 42 | objects.about_entity |
| `listed_by` | Listed by | Lists | entity | membership | priority | game | 8,525 | entity_members: the skill or system's EntityConfig list names the thing; qualifier is the list (list_key), list_no its place in the list, value its priority |
| `found_in` | Found in | Items found in it | thing+entity | membership |  | game | 2,639 | the item's BankTags entry with IsProduct set; the target is the BankTagCategory, and the skill or system of the same id where there is one |
| `used_in` | Used in | Items used in it | thing+entity | membership |  | game | 1,005 | the item's BankTags entry with IsIngredient set; the target is the BankTagCategory, and the skill or system of the same id where there is one |
| `boosts` | Boosts | Items that boost | entity | effect |  | explorer | 785 | boosts.by_entity: an item in the game with a bonus whose target_entity is the skill or system; a Combat bonus also counts for each combat skill its own data names (boosts.names_of), and the Prayer Point cost bonuses (no target_entity, stats_type Prayer) count for Combat and Prayer. On Combat's rows the qualifier lists the combat skills the item's bonuses name, 'generic' for a bonus naming none |
| `gives_bonus` | Bonuses | Given by | text | effect | bonus | game | 2,598 | modifiers: the bonus's stat_name, its value, and in the qualifier the skill or system it names (target_entity) |
| `unlocked_by.level` | Unlocked by: level in | Unlocks: level in | entity | requirement | level | game | 3,361 | requirements of type Level in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; tag_details hold its type |
| `unlocked_by.technique` | Unlocked by: technique level | Unlocks: technique level | thing+entity | requirement | level | game | 19 | requirements of type AgilityTechniqueLevel in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.guild_rank` | Unlocked by: Mastery Guild rank | Unlocks: Mastery Guild rank | thing+entity | requirement |  | game | 227 | requirements of type MasteryGuildRank in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.shop_purchase` | Unlocked by: shop purchase | Unlocks: shop purchase | thing+entity | requirement | quantity | game | 289 | requirements of type ShopPurchase in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.quest_step` | Unlocked by: quest step | Unlocks: quest step | thing+entity | requirement | step | game | 36 | requirements of type QuestStepActive, QuestTaskGoalActive in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quest step (the game's Step, counted from 0); target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.quest_complete` | Unlocked by: quest completed | Unlocks: quest completed | thing+entity | requirement |  | game | 30 | requirements of type QuestComplete in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.astrology_node` | Unlocked by: Astrology node | Unlocks: Astrology node | thing+entity | requirement |  | game | 16 | requirements of type AstrologyMajorNodeUnlocked in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.statistic` | Unlocked by: statistic | Unlocks: statistic | thing | requirement | count | game | 227 | requirements of type ItemStatistic, DungeonStatistic, EnemyStatistic, SlayerMasterStatistic, AstrologyEventStatistic, HuntingAnimalStatistic, CurrencyStatistic, AgilityCourseStatistic in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `unlocked_by.toolbelt` | Unlocked by: item in the toolbelt | Unlocks: item in the toolbelt | thing+entity | requirement | quantity | game | 28 | requirements of type ToolbeltItemEquipped in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.equipped` | Unlocked by: item equipped | Unlocks: item equipped | thing+entity | requirement | quantity | game | 25 | requirements of type EquipmentItemEquipped in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.species` | Unlocked by: species trapped | Unlocks: species trapped | thing | requirement | count | game | 7 | requirements of type HuntingAnimalSpecies in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `unlocked_by.combat_style` | Unlocked by: combat style in use | Unlocks: combat style in use | thing+entity | requirement |  | game | 1 | requirements of type CharacterUsingCombatStyle in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.farming_recipe` | Unlocked by: crop harvested | Unlocks: crop harvested | thing | requirement | count | game | 2 | requirements of type FarmingRecipe in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `shown_when.level` | Shown when: level in | Shows: level in | entity | requirement | level | game | 1 | requirements of type Level in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; tag_details hold its type |
| `shown_when.shop_purchase` | Shown when: shop purchase | Shows: shop purchase | thing+entity | requirement | quantity | game | 10 | requirements of type ShopPurchase in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `shown_when.quest_step` | Shown when: quest step | Shows: quest step | thing+entity | requirement | step | game | 146 | requirements of type QuestStepActive, QuestTaskGoalActive in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quest step (the game's Step, counted from 0); target_entity is the skill or system the row's Component names; tag_details hold its type |
| `shown_when.quest_complete` | Shown when: quest completed | Shows: quest completed | thing+entity | requirement |  | game | 10 | requirements of type QuestComplete in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `shown_when.demo` | Shown when: locked in the demo, by | Shows: locked in the demo, by | entity | requirement |  | game | 1 | requirements of type DemoLocked in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; tag_details hold its type |
| `feature_needs.level` | Feature needs: level in | Needed for a feature of: level in | entity | requirement | level | game | 53 | requirements of type Level in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; tag_details hold its type |
| `feature_needs.technique_count` | Feature needs: techniques at a level in | Needed for a feature of: techniques at a level in | entity | requirement | level | game | 4 | requirements of type AgilityNumTechniquesLevel in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; tag_details hold its type, techniques |
| `feature_needs.guild_rank` | Feature needs: Mastery Guild rank | Needed for a feature of: Mastery Guild rank | thing+entity | requirement |  | game | 17 | requirements of type MasteryGuildRank in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `feature_needs.shop_purchase` | Feature needs: shop purchase | Needed for a feature of: shop purchase | thing+entity | requirement | quantity | game | 87 | requirements of type ShopPurchase in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `feature_needs.statistic` | Feature needs: statistic | Needed for a feature of: statistic | thing | requirement | count | game | 20 | requirements of type ItemStatistic, DungeonStatistic, EnemyStatistic, SlayerMasterStatistic, AstrologyEventStatistic, HuntingAnimalStatistic, CurrencyStatistic, AgilityCourseStatistic in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `feature_needs.combat_style` | Feature needs: combat style in use | Needed for a feature of: combat style in use | thing+entity | requirement |  | game | 2 | requirements of type CharacterUsingCombatStyle in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `feature_needs.stance` | Feature needs: stance in use | Needed for a feature of: stance in use | thing+entity | requirement |  | game | 8 | requirements of type CharacterUsingStance in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `feature_needs.prayer_active` | Feature needs: a prayer active | Needed for a feature of: a prayer active | entity | requirement |  | game | 1 | requirements of type PrayerActive in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; tag_details hold its type |
| `feature_needs.action_active` | Feature needs: an action active in | Needed for a feature of: an action active in | entity | requirement |  | game | 23 | requirements of type ActionIsActive in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; tag_details hold its type |
| `feature_needs.slayer_task` | Feature needs: on a task of | Needed for a feature of: on a task of | entity | requirement |  | game | 1 | requirements of type FightingSlayerTask in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; tag_details hold its type |
| `produces.craft` | Made with a recipe | Gives | thing | production | chance | game | 1,062 | item_sources with method craft: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.dungeon_reward` | Dungeon completion reward | Gives | thing | production | chance | game | 14 | item_sources with method dungeon_reward: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.event` | Given by a random event | Gives | thing | production | chance | game | 7 | item_sources with method event: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.monster_drop` | Dropped by a monster | Gives | thing | production | chance | game | 794 | item_sources with method monster_drop: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.open_container` | Found inside a container | Gives | thing | production | chance | game | 325 | item_sources with method open_container: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.quest_reward` | Quest reward | Gives | thing | production | chance | game | 52 | item_sources with method quest_reward: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.reward_mode` | Given by a skill's reward mode | Gives | thing | production | chance | game | 22 | item_sources with method reward_mode: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.shop` | Bought in the shop | Gives | thing | production | chance | game | 167 | item_sources with method shop: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.skill_action` | Given by a skill action | Gives | thing | production | chance | game | 980 | item_sources with method skill_action: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.upgrade` | Upgraded from another item | Gives | thing | production | chance | game | 124 | item_sources with method upgrade: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `uses_up.item` | Uses up | Used up by | thing | economy | quantity | game | 3,761 | item_uses with role consume; qualifier is the field (detail) |
| `references.item` | Mentions | Mentioned by | thing | economy | quantity | game | 1,250 | item_uses with role reference; qualifier is the field (detail) |
| `requires.item` | Needs the item | Needed by | thing | economy | quantity | game | 200 | item_uses with role requirement; qualifier is the field (detail) |
| `costs.currency` | Costs | Spent on | thing | economy | quantity | game | 643 | currency_amounts with role consume: value qty_min, value_max qty_max; qualifier is the field |
| `gives.currency` | Gives | Given by | thing | economy | quantity | game | 2,054 | currency_amounts with role produce: value qty_min, value_max qty_max; qualifier is the field |
| `sells_for` | Sells for | Items that sell for it | thing | economy | quantity | game | 1,811 | items.sells_for_currency and sells_for_quantity |
| `parent.category` | Category | In this category | thing | membership |  | game | 5,074 | the thing's Category field, where server.PARENT_FIELDS or reverse.CONTAINS reads it |
| `parent.subcategory` | Subcategory | In this subcategory | thing | membership |  | game | 1,310 | the thing's Subcategory field, where reverse.CONTAINS reads it |
| `parent.location` | Location | Here | thing | membership |  | game | 106 | the thing's Location field, where server.PARENT_FIELDS or reverse.CONTAINS reads it |
| `parent.potion_group` | Potion group | Potions | thing | membership |  | game | 155 | a Herblore recipe's PotionGroup field |
| `parent.book` | Spellbook | Spells | thing | membership |  | game | 48 | a spell's Book field |
| `element` | Element | Things of this element | thing | classification |  | game | 487 | the thing's Element field, or a weapon's Capabilities.Weapon.Elements |
| `equipment_slot` | Slot | Items worn here | thing | classification |  | game | 741 | Capabilities.Equipment.Type |
| `weapon_type` | Weapon type | Weapons | thing | classification |  | game | 218 | Capabilities.Weapon.Type |
| `also_fills` | Also fills | Also filled by | thing | classification |  | game | 130 | Capabilities.Equipment.OccupiesSlots |
| `fits_in_slot` | Fits in | Things that fit | thing | classification |  | game | 481 | Capabilities.Toolbelt.FitsInSlot of an item, or a prayer's FitsInSlot |
| `slot_type` | Slot type | Slots | thing | classification |  | game | 190 | a slot's FitsType |
| `ammo_type` | Ammo type | Ammo of this type | thing | classification |  | game | 50 | Capabilities.Equipment.AmmoType |
| `uses_ammo` | Uses ammo | Weapons that use it | thing | classification |  | game | 71 | Capabilities.Weapon.RequiredAmmoType |
| `located_in` | Found at | Found here | thing | membership |  | game | 307 | a place's list that names the thing, as server.LOCATION_RELATIONS reads it: a combat area's Enemies, a dungeon's Enemy, a Thieving location's AvailableDistractions, an Agility course's Paths |
| `heist_bonus_of` | Heist bonus of | Heist bonuses | thing | membership |  | game | 12 | a Thieving target's HeistBonuses |
| `constellation` | Constellation | Major nodes | thing | membership |  | game | 48 | an Astrology constellation's MajorNodes list names the node; the row reads from the node to the constellation |
| `in_category` | Item category | Items | text | classification |  | explorer | 5,360 | categories.build: every item category other than Found in, Used in and Boosts (those are found_in, used_in and boosts); target_text is the category's key, qualifier its family, and the rule is the category's basis on its page |
| `level_cap` | Level cap | Level cap of | none | limit | level | game | 5 | the thing's LevelCap field (Agility techniques): the highest level it reaches; value is the cap |

## How a definition is written

A definition is plain data in `m2db/views.py`: a dict that could be written out as JSON, and is:
`m2db.export` writes every definition, with what each builder gives, to `definitions.json`. It
names

- `rows`: the tag predicate, in one of two shapes.
  - `{"rel": "boosts", "each": "target_entity"}` (or `"each": "target_uid"`) makes one view per
    target of the relation, each holding the things tagged with it in `id` order
    (`views.members`).
  - `{"rel": "type", "target_text": "Prayer", "and": [...], "order": "list_no"}` makes one list:
    the things with a row matching the first condition (any of `target_uid`, `target_entity`,
    `target_text`, `qualifier`), in `id` or `list_no` order, that also have a row matching every
    condition in `and` (`views.rows`).
  - `in_game: 1` keeps things in the game only; without it every thing is kept.
- `detail` / `row_detail`: where each row's own data comes from, where the tag alone does not
  carry it (all rows at once, or one row at a time).
- `columns`: in page order, each with its key, label (`{name}` is the target's name), kind (the
  builder's name where it is left out), the builder that fills it (a name in `views.BUILDERS`),
  the builder's `args`, and `only` where the column belongs to one target's view.
- `sort`, `pick`, `sections`: the row order, a "Show only" list, and the sections rows fall in.
- `compare`: the comparison made from the same rows, or its words.
- `feeds`: the outputs made from it.

A builder takes `(ctx, target, uid, item, **args)` and delegates to the function that already
did the work. A renderer asks a builder for a value and lays it out its own way, so the skill
page's table and the comparison share builders but not cell shapes.

These are the definitions so far:

- `boosts`: the skill page's Items that boost table (tables.item_boosts); the Boosts item categories (categories.build); the Boosts by skill comparisons (compare.boost_groups)
- `found_in`: the Found in item categories (categories.build); the item page's Found in tags (categories.of_items); the Found in by skill comparisons and their by-source view (compare.relation_groups)
- `used_in`: the Used in item categories (categories.build); the item page's Used in tags (categories.of_items); the Used in by skill comparisons (compare.relation_groups)
- `prayers`: the prayers table on the Prayer list page and its skill's page (tables.render)
- `spells`: the spells table on the MagicSpell list page and its skill's page (tables.render)
- `imbuements`: the imbuements table on the Imbuement list page and its skill's page (tables.render)
- `distractions`: the distractions table on the ThievingDistraction list page and its skill's page (tables.render)
- `heist-bonuses`: the heist-bonuses table on the ThievingHeistBonus list page and its skill's page (tables.render)
- `agility-techniques`: the agility-techniques table on the AgilityTechnique list page and its skill's page (tables.render)
- `toolbelt-slots`: the toolbelt-slots table on the ToolbeltSlot list page and its skill's page (tables.render)
- `quests`: the quests table on the Quest list page and its skill's page (tables.render)

### Boosts

`views.BOOSTS` feeds three outputs from one set of tags:

```json
{
  "key": "boosts",
  "rows": {
    "rel": "boosts",
    "each": "target_entity",
    "in_game": 1,
    "qualifier": "groups"
  },
  "detail": "boost_rows",
  "columns": [
    {
      "key": "slot",
      "label": "Used as",
      "kind": "fact",
      "builder": "used_as"
    },
    {
      "key": "skills",
      "label": "Boosts",
      "kind": "fact",
      "builder": "combat_groups",
      "only": "MelvorBase:Combat"
    },
    {
      "key": "bonuses",
      "label": "Bonuses to {name}",
      "kind": "bonuses",
      "builder": "bonuses_to"
    },
    {
      "key": "sources",
      "label": "Sources",
      "kind": "sources",
      "builder": "sources",
      "args": {
        "lines": 3
      }
    }
  ],
  "sort": [
    "slot",
    "name"
  ],
  "pick": {
    "column": "skills",
    "label": "Show only",
    "all": "Every item"
  },
  "compare": {
    "columns": [
      {
        "key": "used-as",
        "label": "Used as",
        "builder": "used_as"
      },
      {
        "key": "skills",
        "label": "Boosts",
        "builder": "combat_groups",
        "only": "MelvorBase:Combat"
      },
      {
        "key": "bonus-*",
        "builder": "bonus_kinds"
      }
    ]
  },
  "feeds": [
    "the skill page's Items that boost table (tables.item_boosts)",
    "the Boosts item categories (categories.build)",
    "the Boosts by skill comparisons (compare.boost_groups)"
  ]
}
```

`views.members(q, views.BOOSTS)` reads the `boosts` tags (in the game only, in `id` order) and
returns `{skill or system: {item uid: item}}`. The skill page's "Items that boost" table
(`tables.item_boosts`), the Boosts item categories (`categories.build`) and the "Boosts by
skill" comparisons (`compare.boost_groups`) all iterate it. The rule that decides which items
boost which skill stays in one place, `boosts.by_entity`, which `m2db/tags.py` calls to write
the tags.

### Found in and Used in

`views.FOUND_IN` and `views.USED_IN` make one view per bank tag (`target_uid`), in the game or
not. The Found in and Used in item categories (`categories.build`), the item page's tags made
from them (`categories.of_items`), and the comparisons (`compare.relation_groups`, with the
by-kind sections and the by-source view) all read their members. A comparison's columns, its
"Given by" or "Used as" list, its sections and its words are in the definition:

```json
{
  "key": "found_in",
  "rows": {
    "rel": "found_in",
    "each": "target_uid",
    "in_game": null
  },
  "category": {
    "family": "found",
    "label": "{name}",
    "description": "Items the game tags as found in {name}.",
    "basis": "the item has this bank tag with IsProduct set"
  },
  "row_detail": "tag_sources",
  "columns": [
    {
      "key": "level",
      "label": "{name} level",
      "kind": "number",
      "builder": "source_level"
    },
    {
      "key": "source-list",
      "label": "{name} sources",
      "kind": "lines",
      "builder": "source_list"
    },
    {
      "key": "sells-for",
      "label": "Sells for",
      "kind": "number",
      "builder": "sells_for",
      "currency_in_label": true
    },
    {
      "key": "sources",
      "label": "Number of sources",
      "kind": "number",
      "builder": "source_count",
      "default": false,
      "has_rows": true
    },
    {
      "key": "best-chance",
      "label": "Best chance",
      "kind": "number",
      "builder": "best_chance",
      "default": false
    }
  ],
  "pick": {
    "key": "way",
    "builder": "source_ways",
    "label": "Given by",
    "none": "No source in {name}"
  },
  "sections": {
    "by": "main_kind",
    "families": [
      "slot",
      "toolbelt",
      "made",
      "potion",
      "use",
      "kind"
    ],
    "other": {
      "key": "other",
      "label": "Other items"
    },
    "unsourced": {
      "key": "unsourced",
      "short": "No {name} source",
      "label": "Tagged as found in {name}, with no {name} source in the game's data"
    }
  },
  "by_source": true,
  "compare": {
    "family": "found",
    "family_label": "Found in by skill",
    "label": "Items found in {name}",
    "description": "Items the game tags as found in {name}, by kind, with where {name} gives each one.",
    "plain_description": "Items the game tags as found in {name}.",
    "read_from": "the item's sources in {name}"
  },
  "feeds": [
    "the Found in item categories (categories.build)",
    "the item page's Found in tags (categories.of_items)",
    "the Found in by skill comparisons and their by-source view (compare.relation_groups)"
  ]
}
```

### Skill tables and quests

Each skill table (`views.TABLES`) and the quest table (`views.QUESTS`) is a list definition,
drawn by `tables.render`. A level table picks the things of its type with a level requirement in
the table's skill; a criteria table those of its type filed under the skill; the quest table the
Quests system's own list, in its order. Each builder returns the table's cell:

```json
{
  "key": "prayers",
  "type": "Prayer",
  "owner": "MelvorBase:Prayer",
  "basis": "level",
  "rows": {
    "rel": "type",
    "target_text": "Prayer",
    "in_game": 1,
    "and": [
      {
        "rel": "unlocked_by.level",
        "target_entity": "MelvorBase:Prayer"
      }
    ]
  },
  "columns": [
    {
      "key": "level",
      "label": "Level",
      "builder": "level"
    },
    {
      "key": "needs",
      "label": "Also needs",
      "builder": "needs"
    },
    {
      "key": "cost",
      "label": "Cost",
      "builder": "cost"
    },
    {
      "key": "when",
      "label": "Used up on",
      "builder": "fact",
      "args": {
        "key": "ConsumesOn"
      }
    },
    {
      "key": "bonuses",
      "label": "Bonuses",
      "builder": "bonuses"
    }
  ],
  "sort": [
    [
      "cells.level.v",
      0
    ],
    [
      "thing.name",
      ""
    ]
  ]
}
```

```json
{
  "key": "distractions",
  "type": "ThievingDistraction",
  "owner": "MelvorBase:Thieving",
  "basis": "criteria",
  "rows": {
    "rel": "type",
    "target_text": "ThievingDistraction",
    "in_game": 1,
    "and": [
      {
        "rel": "owned_by",
        "target_entity": "MelvorBase:Thieving"
      }
    ]
  },
  "columns": [
    {
      "key": "criteria",
      "label": "Unlock criteria",
      "builder": "criteria"
    },
    {
      "key": "locations",
      "label": "Locations",
      "builder": "locations"
    },
    {
      "key": "bonuses",
      "label": "Bonuses",
      "builder": "bonuses"
    }
  ]
}
```

```json
{
  "key": "quests",
  "type": "Quest",
  "owner": "MelvorBase:Quests",
  "basis": "quests",
  "rows": {
    "rel": "listed_by",
    "target_entity": "MelvorBase:Quests",
    "qualifier": "Quests",
    "in_game": 1,
    "and": [
      {
        "rel": "type",
        "target_text": "Quest"
      }
    ],
    "order": "list_no"
  },
  "columns": [
    {
      "key": "category",
      "label": "Category",
      "kind": "fact",
      "builder": "quest_category"
    },
    {
      "key": "criteria",
      "label": "Unlock criteria",
      "builder": "criteria"
    },
    {
      "key": "rewards",
      "label": "Rewards",
      "kind": "lines",
      "builder": "rewards"
    },
    {
      "key": "during",
      "label": "During the quest",
      "kind": "lines",
      "builder": "during"
    },
    {
      "key": "after",
      "label": "After the quest",
      "kind": "lines",
      "builder": "after"
    },
    {
      "key": "characters",
      "label": "Characters",
      "kind": "lines",
      "builder": "characters"
    }
  ],
  "table": {
    "section": true,
    "standalone": true,
    "lead": "In the order the game lists them. During the quest: things the game shows or unlocks only while one of its steps is active. After the quest: things that need the quest complete. Characters: who speaks in its dialogue."
  },
  "row_entity": false
}
```

A new table whose columns are existing builders is a definition and nothing else: add it to
`views.TABLES` (its type needs an entry in `overviews.TYPE_LISTS` for its list page). For
example, Agility techniques (on the Agility page; `tests/test_definitions.py` checks it):

```json
{
  "key": "agility-techniques",
  "type": "AgilityTechnique",
  "owner": "MelvorBase:Agility",
  "basis": "criteria",
  "rows": {
    "rel": "type",
    "target_text": "AgilityTechnique",
    "in_game": 1,
    "and": [
      {
        "rel": "owned_by",
        "target_entity": "MelvorBase:Agility"
      }
    ]
  },
  "columns": [
    {
      "key": "criteria",
      "label": "Unlock criteria",
      "builder": "criteria"
    },
    {
      "key": "cap",
      "label": "Level cap",
      "builder": "fact",
      "args": {
        "key": "LevelCap"
      }
    },
    {
      "key": "bonuses",
      "label": "Bonuses",
      "builder": "bonuses"
    }
  ]
}
```

### What stayed a named builder, and why

- `bonus_kinds` (`compare.boost_columns`): a comparison's bonus columns are named from every
  row's bonuses at once (a kind of bonus, split by its condition, and by the list it sits in only
  where one kind and condition comes from more than one list). That is a procedure over the whole
  group, not a per-row value, so it is a builder the definition names rather than options.
- The bonus rows themselves (`detail: boost_rows`, which is `boosts.by_entity`): a tag is one row
  per item and skill, so the item's bonus sentences for that skill are read from the rule's
  output. A tag naming one bonus row each would let the rows come from the tags too.
- `tag_sources` and `tag_uses` (row details of Found in and Used in): which of an item's sources
  or uses belong to the bank tag's skill or system is read from the item's own page
  (`server.api_item_guide`, `server.api_item_uses`) and the thing's owner (`compare.belongs`).
  The tags do not hold the item page's ways, levels and chances, so each Found in or Used in
  column is a builder over those (`source_level`, `use_level`, `source_count`, `use_count`,
  `source_list`, `use_list`, `best_chance`, `sells_for`, `source_ways`, `use_ways`).
- The by-kind sections read `categories.main_kinds`: an item's kind is the first of its item
  categories in the Item categories page's order, a procedure over the categories, not a tag.
  The families it looks at, the "Other items" section and the "no source there" section are
  declared in the definition.
- The by-source view (`compare.by_source`) is one procedure over every row's sources, named by
  `by_source: true`.
- The skill-table builders read the thing's page (`server.api_object`) through `tables.cell`,
  and the quest builders call `m2db/quests.py`: the figures (requirements worded as sentences,
  stats, effects, what a quest gates) are not in the tags.
- A table's key, title and noun come from `overviews.TYPE_LISTS`, which the list pages share.

## Migration status

Done, each with an export identical to the one before (`m2db.exportdiff`):

1. Boosts: the skill page's table, the categories and the comparisons from `boosts`.
2. Found in and Used in: categories, item tags and comparisons from `found_in` / `used_in`.
3. Skill tables and quests (`views.TABLES`, `views.QUESTS`): rows from `type`, `owned_by`,
   `unlocked_by.level` and `listed_by`, columns from the shared builders.

Left, in this order:

1. The lists a group's page shows (`reverse.CONTAINS`): the `parent.*`, slot, element, ammo and
   heist relations, one definition per container and key. With them, the site's `tableLists`
   (`site/src/lib/reverse.ts`) and `ownTable` (`Contains.astro`), which find a table's rows that
   name a page's thing by scanning `tables.json` cells: the cells name things the tags do not
   all hold yet (a prayer's "Used up on", a spell's attack), so the mapping stays in the site.
2. The remaining category families (`in_category`), then `categories.build` itself as
   definitions, so `in_category` stops being a copy of its output.
3. The by-level table (`server.api_skill_progression`): rows from `unlocked_by.level` and
   `owned_by`, its criteria from the `unlocked_by.*` lists.
4. The comparison stat families (`compare.equipment_groups`, `monster_group`, `food_group`),
   which need the combat `stat` tags first.

Two builds of the same game data give the same database and the same export, whatever Python's
string hashing (`tests/test_determinism.py`; its docstring gives the commands that check the
export too), so a baseline for `m2db.exportdiff` can be taken at any time.

## Things that do not fit cleanly

- `located_in` copies what `server.locations_for` reads: every edge from a combat area's
  Enemies, a dungeon's Enemy, a Thieving location's AvailableDistractions and an Agility course's
  Paths, whatever its path. That includes 9 edges from a dungeon's UnlockRequirements (a kill
  count, not a place the monster is in), and 8 pairs appear twice (a place listing the thing
  more than once). Kept so a page moved to tags stays the same; worth fixing in both together.
- `boosts` qualifier: on Combat's rows it is a list (the combat skills the item's bonuses name,
  `generic` for one naming none) joined by commas in one text column.
- `found_in` and `used_in` set two targets (the BankTagCategory and, where one has the same id,
  the skill or system). The Upgrade tag has no entity.
- `produces.*`: `value` is the explorer's chance estimate (NULL where the data gives none) and
  the quantity is text in `qualifier` ("1-3"), since one row has only one numeric range.
- Every statistic requirement (items found, dungeons completed, monsters' tasks, Slayer
  masters' tasks, Astrology events, animals trapped, currency from sales, Agility courses) is one
  relation, `*.statistic`; which statistic is in `tag_details` (key `statistic`).
- `owned_by` copies `objects.entity`, which includes owners the build derived; the qualifier is
  `objects.entity_basis`, so the derived ones can be told apart. The relation's origin is `game`.
- `in_category` holds every category, twins included; an item's page shows only the kept twin
  (`same_as`), so a definition reading it has to do the same.
- `categories.build` runs inside the tags build before the tags are written, so its Boosts
  family is empty there. `in_category` leaves that family out, so nothing depends on it.
- One `currency_amounts` row has role `reference`; it is not tagged.
