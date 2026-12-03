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

`m2db/build.py` runs `m2db/tags.py` at the end of every build. It writes two tables.

`relations` has one row per relation:

| Column | Meaning |
| --- | --- |
| `rel` | The relation's name, such as `found_in` or `unlocked_by.level`. |
| `label` | What players see, in the site's own words ("Found in"). Game field names stay in Data view. |
| `reverse_label` | The label read the other way, from the target ("Items found in it"). |
| `target_kind` | `thing` (target_uid), `entity` (target_entity), `text` (target_text), or `thing+entity`: a thing, and the skill or system with the same id where there is one. |
| `unit` | What `value` measures, where the relation has a value. |
| `origin` | `game`: a field of the game's data. `explorer`: a grouping of ours, made by the rule in `basis`. |
| `basis` | Where the rows come from, in words. |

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

Indexes: `(rel, target_uid)`, `(rel, target_entity, value)`, `(rel, target_text)`, `(uid, rel)`.

Combat stats and recipe experience and time are not tagged yet.

## The relations

67,926 rows in 68 relations, from the game build in the database this file was made from.

| Relation | Label | Read the other way | Target | Unit | Origin | Rows | Basis |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `type` | Type | Things of this type | text |  | game | 10,948 | objects.type: the kind of thing it is in the game's data |
| `owned_by` | Part of | Holds | entity |  | game | 8,726 | objects.entity: the skill or system the thing is filed under; qualifier is objects.entity_basis, which says when the build derived it (Data view shows the same) |
| `about` | Is about | Things about it | entity |  | game | 42 | objects.about_entity |
| `listed_by` | Listed by | Lists | entity | priority | game | 8,525 | entity_members: the skill or system's EntityConfig list names the thing; qualifier is the list (list_key), list_no its place in the list, value its priority |
| `found_in` | Found in | Items found in it | thing+entity |  | game | 2,639 | the item's BankTags entry with IsProduct set; the target is the BankTagCategory, and the skill or system of the same id where there is one |
| `used_in` | Used in | Items used in it | thing+entity |  | game | 1,005 | the item's BankTags entry with IsIngredient set; the target is the BankTagCategory, and the skill or system of the same id where there is one |
| `boosts` | Boosts | Items that boost | entity |  | explorer | 785 | boosts.by_entity: an item in the game with a bonus whose target_entity is the skill or system; a Combat bonus also counts for each combat skill its own data names (boosts.names_of), and the Prayer Point cost bonuses (no target_entity, stats_type Prayer) count for Combat and Prayer. On Combat's rows the qualifier lists the combat skills the item's bonuses name, 'generic' for a bonus naming none |
| `gives_bonus` | Bonuses | Given by | text | bonus value | game | 2,598 | modifiers: the bonus's stat_name, its value, and in the qualifier the skill or system it names (target_entity) |
| `unlocked_by.level` | Unlocked by: level in | Unlocks: level in | entity | level | game | 3,361 | requirements of type Level in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level |
| `unlocked_by.technique` | Unlocked by: technique level | Unlocks: technique level | thing | level | game | 19 | requirements of type AgilityTechniqueLevel in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level |
| `unlocked_by.guild_rank` | Unlocked by: Mastery Guild rank | Unlocks: Mastery Guild rank | thing |  | game | 227 | requirements of type MasteryGuildRank in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `unlocked_by.shop_purchase` | Unlocked by: shop purchase | Unlocks: shop purchase | thing | quantity | game | 289 | requirements of type ShopPurchase in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity |
| `unlocked_by.quest_step` | Unlocked by: quest step | Unlocks: quest step | thing | step | game | 36 | requirements of type QuestStepActive, QuestTaskGoalActive in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quest step |
| `unlocked_by.quest_complete` | Unlocked by: quest completed | Unlocks: quest completed | thing |  | game | 30 | requirements of type QuestComplete in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `unlocked_by.astrology_node` | Unlocked by: Astrology node | Unlocks: Astrology node | thing |  | game | 16 | requirements of type AstrologyMajorNodeUnlocked in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `unlocked_by.statistic` | Unlocked by: statistic | Unlocks: statistic | thing | count | game | 227 | requirements of type ItemStatistic, DungeonStatistic, EnemyStatistic, SlayerMasterStatistic, AstrologyEventStatistic, HuntingAnimalStatistic, CurrencyStatistic, AgilityCourseStatistic in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count |
| `unlocked_by.toolbelt` | Unlocked by: item in the toolbelt | Unlocks: item in the toolbelt | thing | quantity | game | 28 | requirements of type ToolbeltItemEquipped in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity |
| `unlocked_by.equipped` | Unlocked by: item equipped | Unlocks: item equipped | thing | quantity | game | 25 | requirements of type EquipmentItemEquipped in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity |
| `unlocked_by.species` | Unlocked by: species trapped | Unlocks: species trapped | thing | count | game | 7 | requirements of type HuntingAnimalSpecies in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count |
| `unlocked_by.combat_style` | Unlocked by: combat style in use | Unlocks: combat style in use | thing |  | game | 1 | requirements of type CharacterUsingCombatStyle in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `unlocked_by.farming_recipe` | Unlocked by: crop harvested | Unlocks: crop harvested | thing | count | game | 2 | requirements of type FarmingRecipe in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count |
| `shown_when.level` | Shown when: level in | Shows: level in | entity | level | game | 1 | requirements of type Level in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level |
| `shown_when.shop_purchase` | Shown when: shop purchase | Shows: shop purchase | thing | quantity | game | 10 | requirements of type ShopPurchase in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity |
| `shown_when.quest_step` | Shown when: quest step | Shows: quest step | thing | step | game | 146 | requirements of type QuestStepActive, QuestTaskGoalActive in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quest step |
| `shown_when.quest_complete` | Shown when: quest completed | Shows: quest completed | thing |  | game | 10 | requirements of type QuestComplete in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `shown_when.demo` | Shown when: locked in the demo, by | Shows: locked in the demo, by | entity |  | game | 1 | requirements of type DemoLocked in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `feature_needs.level` | Feature needs: level in | Needed for a feature of: level in | entity | level | game | 53 | requirements of type Level in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level |
| `feature_needs.technique_count` | Feature needs: techniques at a level in | Needed for a feature of: techniques at a level in | entity | level | game | 4 | requirements of type AgilityNumTechniquesLevel in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level |
| `feature_needs.guild_rank` | Feature needs: Mastery Guild rank | Needed for a feature of: Mastery Guild rank | thing |  | game | 17 | requirements of type MasteryGuildRank in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `feature_needs.shop_purchase` | Feature needs: shop purchase | Needed for a feature of: shop purchase | thing | quantity | game | 87 | requirements of type ShopPurchase in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity |
| `feature_needs.statistic` | Feature needs: statistic | Needed for a feature of: statistic | thing | count | game | 20 | requirements of type ItemStatistic, DungeonStatistic, EnemyStatistic, SlayerMasterStatistic, AstrologyEventStatistic, HuntingAnimalStatistic, CurrencyStatistic, AgilityCourseStatistic in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count |
| `feature_needs.combat_style` | Feature needs: combat style in use | Needed for a feature of: combat style in use | thing |  | game | 2 | requirements of type CharacterUsingCombatStyle in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `feature_needs.stance` | Feature needs: stance in use | Needed for a feature of: stance in use | thing |  | game | 8 | requirements of type CharacterUsingStance in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `feature_needs.prayer_active` | Feature needs: a prayer active | Needed for a feature of: a prayer active | entity |  | game | 1 | requirements of type PrayerActive in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `feature_needs.action_active` | Feature needs: an action active in | Needed for a feature of: an action active in | entity |  | game | 23 | requirements of type ActionIsActive in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `feature_needs.slayer_task` | Feature needs: on a task of | Needed for a feature of: on a task of | entity |  | game | 1 | requirements of type FightingSlayerTask in any other requirement field (AutomationRequirements, FreeAutoWateringRequirements, TraplessRequirements, SecondaryRequirements, HighlightRequirements, BlockSlots.UnlockRequirements, PriorityRequirements): what one feature of the thing needs; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value |
| `produces.craft` | Made with a recipe | Gives | thing | chance | game | 1,062 | item_sources with method craft: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.dungeon_reward` | Dungeon completion reward | Gives | thing | chance | game | 14 | item_sources with method dungeon_reward: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.event` | Given by a random event | Gives | thing | chance | game | 7 | item_sources with method event: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.monster_drop` | Dropped by a monster | Gives | thing | chance | game | 794 | item_sources with method monster_drop: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.open_container` | Found inside a container | Gives | thing | chance | game | 325 | item_sources with method open_container: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.quest_reward` | Quest reward | Gives | thing | chance | game | 52 | item_sources with method quest_reward: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.reward_mode` | Given by a skill's reward mode | Gives | thing | chance | game | 22 | item_sources with method reward_mode: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.shop` | Bought in the shop | Gives | thing | chance | game | 167 | item_sources with method shop: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.skill_action` | Given by a skill action | Gives | thing | chance | game | 980 | item_sources with method skill_action: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.upgrade` | Upgraded from another item | Gives | thing | chance | game | 124 | item_sources with method upgrade: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `uses_up.item` | Uses up | Used up by | thing | quantity | game | 3,761 | item_uses with role consume; qualifier is the field (detail) |
| `references.item` | Mentions | Mentioned by | thing | quantity | game | 1,250 | item_uses with role reference; qualifier is the field (detail) |
| `requires.item` | Needs the item | Needed by | thing | quantity | game | 200 | item_uses with role requirement; qualifier is the field (detail) |
| `costs.currency` | Costs | Spent on | thing | quantity | game | 643 | currency_amounts with role consume: value qty_min, value_max qty_max; qualifier is the field |
| `gives.currency` | Gives | Given by | thing | quantity | game | 2,054 | currency_amounts with role produce: value qty_min, value_max qty_max; qualifier is the field |
| `sells_for` | Sells for | Items that sell for it | thing | quantity | game | 1,811 | items.sells_for_currency and sells_for_quantity |
| `parent.category` | Category | In this category | thing |  | game | 5,074 | the thing's Category field, where server.PARENT_FIELDS or reverse.CONTAINS reads it |
| `parent.subcategory` | Subcategory | In this subcategory | thing |  | game | 1,310 | the thing's Subcategory field, where reverse.CONTAINS reads it |
| `parent.location` | Location | Here | thing |  | game | 106 | the thing's Location field, where server.PARENT_FIELDS or reverse.CONTAINS reads it |
| `parent.potion_group` | Potion group | Potions | thing |  | game | 155 | a Herblore recipe's PotionGroup field |
| `parent.book` | Spellbook | Spells | thing |  | game | 48 | a spell's Book field |
| `element` | Element | Things of this element | thing |  | game | 487 | the thing's Element field, or a weapon's Capabilities.Weapon.Elements |
| `equipment_slot` | Slot | Items worn here | thing |  | game | 741 | Capabilities.Equipment.Type |
| `weapon_type` | Weapon type | Weapons | thing |  | game | 218 | Capabilities.Weapon.Type |
| `also_fills` | Also fills | Also filled by | thing |  | game | 130 | Capabilities.Equipment.OccupiesSlots |
| `fits_in_slot` | Fits in | Things that fit | thing |  | game | 481 | Capabilities.Toolbelt.FitsInSlot of an item, or a prayer's FitsInSlot |
| `slot_type` | Slot type | Slots | thing |  | game | 190 | a slot's FitsType |
| `ammo_type` | Ammo type | Ammo of this type | thing |  | game | 50 | Capabilities.Equipment.AmmoType |
| `uses_ammo` | Uses ammo | Weapons that use it | thing |  | game | 71 | Capabilities.Weapon.RequiredAmmoType |
| `located_in` | Found at | Found here | thing |  | game | 307 | a place's list that names the thing, as server.LOCATION_RELATIONS reads it: a combat area's Enemies, a dungeon's Enemy, a Thieving location's AvailableDistractions, an Agility course's Paths |
| `heist_bonus_of` | Heist bonus of | Heist bonuses | thing |  | game | 12 | a Thieving target's HeistBonuses |
| `in_category` | Item category | Items | text |  | explorer | 5,360 | categories.build: every item category other than Found in, Used in and Boosts (those are found_in, used_in and boosts); target_text is the category's key, qualifier its family, and the rule is the category's basis on its page |

## How a definition is written

A definition is plain data in `m2db/views.py`: a dict that could be written out as JSON. It names

- `rows`: the tag predicate. `{"rel": "boosts", "each": "target_entity"}` makes one view per
  target of the relation, each holding the things tagged with it in `id` order. `in_game: 1`
  keeps things in the game only.
- `detail`: where each row's own data comes from, where the tag alone does not carry it.
- `columns`: in page order, each with its key, label (`{name}` is the target's name), kind, the
  builder that fills it (a name in `views.BUILDERS`), the builder's `args`, and `only` where
  the column belongs to one target's view.
- `sort`, `pick`: the row order and a "Show only" list.
- `compare`: the columns of the comparison made from the same rows.
- `feeds`: the outputs made from it.

A builder takes `(ctx, target, uid, item, **args)` and delegates to the function that already
did the work. A renderer asks a builder for a value and lays it out its own way, so the skill
page's table and the comparison share builders but not cell shapes.

The first definition, `views.BOOSTS`, feeds three outputs from one set of tags:

```json
{
  "key": "boosts",
  "rows": {
    "rel": "boosts",
    "each": "target_entity",
    "in_game": 1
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
      "builder": "bonuses"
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

What stayed a named builder, and why:

- `bonus_kinds` (`compare.boost_columns`): a comparison's bonus columns are named from every
  row's bonuses at once (a kind of bonus, split by its condition, and by the list it sits in only
  where one kind and condition comes from more than one list). That is a procedure over the whole
  group, not a per-row value, so it is a builder the definition names rather than options.
- The bonus rows themselves (`detail: boost_rows`, which is `boosts.by_entity`): a tag is one row
  per item and skill, so the item's bonus sentences for that skill are read from the rule's
  output. A tag naming one bonus row each would let the rows come from the tags too.

## Migration order still to do

1. Found in and Used in: categories and comparisons from `found_in` / `used_in` (the tags
   already match the categories exactly; `compare.relation_groups` then needs its per-item
   sources and uses as builders).
2. Skill tables and quests (`tables.TABLES`, `quests.table`): rows by `owned_by` or
   `unlocked_by.level` on the owning skill, columns as builders over `api_object`.
3. The lists a group's page shows (`reverse.CONTAINS`): the `parent.*`, slot, element, ammo and
   heist relations, one definition per container and key.
4. The remaining category families (`in_category`), then `categories.build` itself as
   definitions, so `in_category` stops being a copy of its output.
5. The by-level table (`server.api_skill_progression`): rows from `unlocked_by.level` and
   `owned_by`, its criteria from the `unlocked_by.*` lists.
6. The comparison stat families (`compare.equipment_groups`, `monster_group`, `food_group`),
   which need the combat `stat` tags first.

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
  relation, `*.statistic`; which statistic is in the requirement row's data.
- `owned_by` copies `objects.entity`, which includes owners the build derived; the qualifier is
  `objects.entity_basis`, so the derived ones can be told apart. The relation's origin is `game`.
- `in_category` holds every category, twins included; an item's page shows only the kept twin
  (`same_as`), so a definition reading it has to do the same.
- `categories.build` runs inside the tags build before the tags are written, so its Boosts
  family is empty there. `in_category` leaves that family out, so nothing depends on it.
- One `currency_amounts` row has role `reference`; it is not tagged.
- Two builds of the same game data list `skill_links` in different orders unless Python's string
  hashing is fixed (`PYTHONHASHSEED=0`), because the build reads a set of strings. That reorders
  the "links in" and "links out" lists on skill pages from build to build. `m2db.exportdiff`
  comparisons need builds made with the same seed.
