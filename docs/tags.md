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
| `family` | What kind of fact it records: `requirement`, `goal` (quest and Mastery Guild goals), `guild`, `membership`, `classification`, `economy`, `production`, `effect`, `limit`, `combat` (stats, ratings, monster levels, healing) or `action` (experience and time). |
| `value_kind` | What `value` measures, where the relation has a value: `level`, `count`, `quantity`, `step`, `chance`, `priority`, `bonus`, `share` (from 0 to 1), `points`, `stat` (as the stat's `number_format` writes it), `rating`, `healing`, `xp` or `ms` (milliseconds). |
| `origin` | `game`: a field of the game's data. `explorer`: a grouping of ours, made by the rule in `basis`. |
| `basis` | Where the rows come from, in words. |
| `display` | For a requirement, goal or guild relation, how a page draws one of its tags as a pill, as JSON (below). Empty for the others. |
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
| `src_table`, `src_id`, `json_path` | The row it was read from: `objects`, `items` and `monsters` by uid, `entity_members` by rowid, every other table by id; and where in the game's data file. |

Indexes: `(rel, target_uid)`, `(rel, target_entity, value)`, `(rel, target_text)`, `(uid, rel)`,
`(src_table, src_id)`.

`tag_details` holds facts of a tag that its columns do not hold, one row per tag and key:

| Column | Meaning |
| --- | --- |
| `tag_id` | The tag (`tags.id`). |
| `key` | `type`: the requirement's Type in the game's data (requirements.type), such as ItemStatistic. `statistic`: the statistic a statistic requirement counts: its Statistic field, the game's id. `techniques`: how many techniques an AgilityNumTechniquesLevel requirement asks for: its NumTechniques field. `target_ref`: the id the requirement names where that id matches no thing in the data. `quest_task`: a quest step requirement's Task field, as the data writes it (its count's base is not stated). The owner's reading, probable and not settled (5 December 2026): Task is the questline. `goal_id`: a QuestTaskGoalActive requirement's GoalId field, as the data writes it. The owner's reading, probable and not settled (5 December 2026): GoalId is the step within the questline. `field`: a produces tag's list on the source that names the item (item_sources.detail's first part: Product, Products, RandomProductsPerHit, ...). `step`: the quest step the goal is in, counted from 1 as the quest's page counts them. `task`: the task within the quest step, counted from 1. `named.<Field>`: another thing the goal's data names in that field (PlayerCombatStyle, Potency, Location, Currency, SlotCategory): value is its uid, value_text the game's id where it matches no thing. `time_ms`: a CombatKillEnemyTime goal's TimeMS, in milliseconds. `min_damage`: a CombatSingleHitDamage goal's MinDamage. `level`: a HuntingMaxLevelAnimals goal's Level. `chance`: a trigger goal's Chance, where the data gives one. `using_bait`: set to 1 where a HuntingTrapAnimal goal's UsingBait is true. `without_fail`: set to 1 where a HuntingTrapAnimal goal's WithoutFail is true. `same_enclosure`: set to 1 where a RanchingSameAnimalCount goal's SameEnclosure is true. `use_output_quantity`: set to 1 where an ArtisanCreateRecipe goal's UseOutputQuantity is true. `use_base_cost`: set to 1 where a SpendPrayerCurrency goal's UseBaseCost is true. `goal_tag`: a goal condition's goal: the id of the goal's tag. `unit`: the unit of a statistic goal's value where the owner gave one (facts statistic_unit, origin owner). `game_text`: the game_text row (the game's own template) the explorer chose for the goal's or condition's sentence (m2db.goaltext: matched by class name and by which fields the goal has; the game's own choice is in its code). `game_text_reason`: why the goal or condition keeps the explorer's sentence: no template class, none fits, or more than one fits. |
| `value`, `value_text` | The fact, as a number or as text. |

`vocab` holds the explorer's words for the game's ids: `kind`, `key` (the game's id), `word`,
`origin` and `basis`. Kind `statistic_verb` is the verb that leads a statistic requirement's or
goal's pill, keyed by the statistic's id. A statistic with no verb is drawn as its words
(`tags.STATISTICS_WITHOUT_VERB`, in `relations.json` as `statistics_without_verb`):



`facts` holds figures the game's data does not hold: `key`, `subject` (empty: it applies to every
thing the key names), `value`, `value_text`, `origin` and `basis`. Origin `owner` is a figure the
owner gave, with the date in its basis.

| Kind | Key | Word | Origin |
| --- | --- | --- | --- |
| goal_lead | `apply_effect` | apply | explorer |
| goal_lead | `auto_eat_healing` | heal | explorer |
| goal_lead | `big_hits` | hit | explorer |
| goal_lead | `brew` | brew | explorer |
| goal_lead | `burn` | burn | explorer |
| goal_lead | `clear` | clear | explorer |
| goal_lead | `collectables` | find | explorer |
| goal_lead | `complete_course` | complete | explorer |
| goal_lead | `complete_step` | complete | explorer |
| goal_lead | `cook` | cook | explorer |
| goal_lead | `cut` | cut | explorer |
| goal_lead | `damage_dealt` | deal | explorer |
| goal_lead | `early_break` | break early | explorer |
| goal_lead | `effect_damage` | deal | explorer |
| goal_lead | `evade` | evade | explorer |
| goal_lead | `fish` | fish | explorer |
| goal_lead | `gain_item` | gain | explorer |
| goal_lead | `gain_item_value` | create | explorer |
| goal_lead | `harvest` | harvest | explorer |
| goal_lead | `hitpoints_stolen` | lifesteal | explorer |
| goal_lead | `instant_cut` | cut instantly | explorer |
| goal_lead | `kill` | kill | explorer |
| goal_lead | `kill_in_time` | kill | explorer |
| goal_lead | `major_nodes` | unlock | explorer |
| goal_lead | `make` | make | explorer |
| goal_lead | `mine` | mine | explorer |
| goal_lead | `minor_nodes` | unlock | explorer |
| goal_lead | `observe` | observe | explorer |
| goal_lead | `pet_animal` | pet | explorer |
| goal_lead | `pet_unlocked` | unlock | explorer |
| goal_lead | `pickpocket` | pickpocket | explorer |
| goal_lead | `pickpocket_type` | pickpocket | explorer |
| goal_lead | `plant` | plant | explorer |
| goal_lead | `preserve` | preserve | explorer |
| goal_lead | `rare_species` | find | explorer |
| goal_lead | `same_animal` | have | explorer |
| goal_lead | `shortcuts` | create | explorer |
| goal_lead | `skip_step` | skip step | explorer |
| goal_lead | `spend` | spend | explorer |
| goal_lead | `trap` | trap | explorer |
| goal_lead | `trap_in` | trap | explorer |
| goal_lead | `tree_damage` | deal | explorer |
| goal_lead | `ward_negated` | have negated | explorer |
| statistic_noun | `MelvorBase:AstrologyTotalMajorNodesUnlocked` | major nodes | explorer |
| statistic_noun | `MelvorBase:AstrologyTotalMinorNodesUnlocked` | minor nodes | explorer |
| statistic_verb | `MelvorBase:AgilityCourseCompleted` | complete | explorer |
| statistic_verb | `MelvorBase:AgilityItemGained` | earn | explorer |
| statistic_verb | `MelvorBase:AstrologyTimesEventObserved` | observe | explorer |
| statistic_verb | `MelvorBase:AstrologyTotalMajorNodesUnlocked` | unlock | explorer |
| statistic_verb | `MelvorBase:AstrologyTotalMinorNodesUnlocked` | unlock | explorer |
| statistic_verb | `MelvorBase:BankCurrencyFromSale` | sell for | explorer |
| statistic_verb | `MelvorBase:BankItemFound` | find | explorer |
| statistic_verb | `MelvorBase:BeastcraftingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:CombatDungeonCompleted` | clear | explorer |
| statistic_verb | `MelvorBase:CombatEnemyKilled` | kill | explorer |
| statistic_verb | `MelvorBase:CombatItemGained` | loot | explorer |
| statistic_verb | `MelvorBase:CookingItemGained` | cook | explorer |
| statistic_verb | `MelvorBase:CraftingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:EnemyTasksCompleted` | task | explorer |
| statistic_verb | `MelvorBase:FarmingItemGained` | harvest | explorer |
| statistic_verb | `MelvorBase:FarmingRecipeHarvested` | harvest | explorer |
| statistic_verb | `MelvorBase:FiremakingItemGained` | gain | explorer |
| statistic_verb | `MelvorBase:FiremakingItemSpent` | burn | explorer |
| statistic_verb | `MelvorBase:FishingItemGained` | catch | explorer |
| statistic_verb | `MelvorBase:FletchingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:HerbloreItemGained` | make | explorer |
| statistic_verb | `MelvorBase:HuntingAnimalSpeciesTrapped` | trap | explorer |
| statistic_verb | `MelvorBase:HuntingAnimalTrapped` | trap | explorer |
| statistic_verb | `MelvorBase:MiningItemGained` | mine | explorer |
| statistic_verb | `MelvorBase:RanchingAnimalTimeSpentAliveStatistic` | keep alive | explorer |
| statistic_verb | `MelvorBase:RanchingItemGained` | collect | explorer |
| statistic_verb | `MelvorBase:RunecraftingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:SlayerMasterTasksCompleted` | task | explorer |
| statistic_verb | `MelvorBase:SmithingItemGained` | make | explorer |
| statistic_verb | `MelvorBase:ThievingItemGained` | steal | explorer |
| statistic_verb | `MelvorBase:WoodcuttingItemGained` | cut | explorer |

| Fact | Subject | Value | Origin | Basis |
| --- | --- | --- | --- | --- |
| `skill_level_cap` | every | 99 | owner | the highest level a skill reaches: the owner confirmed 99 for the base game on 4 December 2026; the game's data file has no level cap on a skill (its LevelCap and MaxLevel fields searched: Agility techniques' and an Astral Offerings reward's) |
| `statistic_unit` | MelvorBase:RanchingAnimalTimeSpentAliveStatistic | hours | owner | the owner said on 4 December 2026 that the value is in hours; the game's text catalog agrees (RanchingAnimalTimeSpentAliveStatistic: "spend a total of {Current} / {Max} hours alive") |

### Drawing a requirement

A requirement relation's `display` says how a page draws one of its tags, in its prefix's mode:
`unlock` (`unlocked_by.*`), `feature` (`feature_needs.*`) or `shown` (`shown_when.*`: the thing
is shown only then). Goal relations draw in mode `goal`, `while`, `trigger` or `condition`, guild
relations in mode `guild` (below). Its keys:

- `shape`: `level` (a level pill: picture, a bar to the cap, the level), `pill`
  (`[ lead : chips ]`) or `words` (the requirement's text, after the lead where there is one; no
  drawing yet). In mode `shown` every drawing leads with the `shown` icon, words included.
- `lead`: `{"icon": name}` a symbol (unlock, quest, shop, guild, shown), `{"word": w}` an action
  word, or `{"word_from": "verb"}` the requirement's `verb`: the verb of the statistic it counts,
  or for a goal condition of a combat style or stance whose it is ("enemy uses").

`relations.json` also gives what a page says around the drawings (`tags.LEAD_ICONS`,
`DISPLAY_WORDS`, `ORIGIN_WORDS`): `icons`, the word said for each lead icon (screen readers hear
it; `pay` leads a one-time payment); `words`, the words between and around pills ("or",
"through" before a parent, "level", "No requirement"); and `origins`, what a page says of a
figure's origin, as the note under a level bar names the cap's source.
- `lead_picture`: `entity`, the picture of the skill or system the row names, or `target`.
- `chips`: the things named, in order: `target`, or `constellation` then `target`; for a goal also
  `{"named": Field}`, the thing the goal's `named.<Field>` detail names, drawn where it is set.
- `extras` (goals): `[{"flag": key, "text": words}]`, a plain chip with the words where the
  goal's flag detail is set (`using_bait`: "with bait").
- `value`: `{"show": "times", "above": 1}` "× N" on the target's chip (the last chip where there is no target), left out at 1;
  `{"show": "label", "template": "Step {step}"}` a plain chip from the requirement's fields;
  `{"show": "text", "text": "completed"}` a word on the target's chip; `{"show": "bar", "cap": ...}`
  a bar to the cap, `{"fact": "skill_level_cap"}` or `{"rel": "level_cap", "of": "target"}`;
  `{"show": "percent"}` the value (a share) as a percentage. In a goal's or guild relation's
  template, `{value}` is the tag's value.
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
| `unlocked_by.statistic` | `{"alternatives": "one_pill", "chips": [{"of": "target", "or_from": "noun"}], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "unlock", "needs": ["target\|noun", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times", "unit_from": "unit"}}` |
| `unlocked_by.toolbelt` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "equip"}, "lead_picture": "entity", "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.equipped` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "equip"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.species` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "unlock", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `unlocked_by.combat_style` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "use"}, "lead_picture": null, "mode": "unlock", "needs": ["target"], "shape": "pill", "value": null}` |
| `unlocked_by.farming_recipe` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "unlock", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `shown_when.level` | `{"alternatives": "separate", "chips": [], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": [], "shape": "words", "value": null}` |
| `shown_when.shop_purchase` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `shown_when.quest_step` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": ["target"], "shape": "pill", "value": {"show": "label", "template": "Step {step}"}}` |
| `shown_when.quest_complete` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": ["target"], "shape": "pill", "value": {"show": "text", "text": "completed"}}` |
| `shown_when.demo` | `{"alternatives": "separate", "chips": [], "lead": {"icon": "shown"}, "lead_picture": null, "mode": "shown", "needs": [], "shape": "words", "value": null}` |
| `feature_needs.level` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": "entity", "mode": "feature", "needs": ["entity", "level"], "shape": "level", "value": {"cap": {"fact": "skill_level_cap"}, "show": "bar"}}` |
| `feature_needs.technique_count` | `{"alternatives": "one_pill", "chips": [{"template": "techniques × {count}"}, {"template": "at level {level}"}], "lead": null, "lead_picture": "entity", "mode": "feature", "needs": ["count", "level", "entity"], "shape": "pill", "value": null}` |
| `feature_needs.guild_rank` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "guild"}, "lead_picture": "entity", "mode": "feature", "needs": ["target"], "shape": "pill", "value": null}` |
| `feature_needs.shop_purchase` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"icon": "shop"}, "lead_picture": null, "mode": "feature", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `feature_needs.statistic` | `{"alternatives": "one_pill", "chips": [{"of": "target", "or_from": "noun"}], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "feature", "needs": ["target\|noun", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times", "unit_from": "unit"}}` |
| `feature_needs.combat_style` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "use"}, "lead_picture": null, "mode": "feature", "needs": ["target"], "shape": "pill", "value": null}` |
| `feature_needs.stance` | `{"alternatives": "one_pill", "chips": ["target"], "lead": {"word": "use"}, "lead_picture": null, "mode": "feature", "needs": ["target"], "shape": "pill", "value": null}` |
| `feature_needs.prayer_active` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "feature", "needs": [], "shape": "words", "value": null}` |
| `feature_needs.action_active` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "feature", "needs": [], "shape": "words", "value": null}` |
| `feature_needs.slayer_task` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "feature", "needs": [], "shape": "words", "value": null}` |
| `goal.gain_item` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "gain"}, "lead_picture": "entity", "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.gain_item_value` | `{"alternatives": "separate", "chips": [{"count": true, "name": "said", "named": "Currency"}, {"text": "worth of items"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "create"}, "lead_picture": "entity", "mode": "goal", "needs": ["value", "named"], "shape": "pill", "value": {"above": 0, "place": "before", "show": "times"}}` |
| `goal.complete_course` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "complete"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.make` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "make"}, "lead_picture": "entity", "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.complete_step` | `{"alternatives": "separate", "chips": ["target", {"count": true, "text": "steps"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "complete"}, "lead_picture": "entity", "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.skip_step` | `{"alternatives": "separate", "chips": ["target", {"template": "× {value}"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "skip step"}, "lead_picture": "entity", "mode": "goal", "needs": ["value"], "shape": "pill", "value": null}` |
| `goal.preserve` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "items"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "preserve"}, "lead_picture": "entity", "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.observe` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "observe"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.kill` | `{"alternatives": "separate", "chips": [{"count": true, "of": "target", "or_text": "monsters", "pictures": {"condition": "combat_style", "whose": "Enemy"}}, {"conditions": ["combat_level", "armour", "ward"]}, {"named": "PlayerCombatStyle", "word": "with"}, {"conditions": ["combat_style"]}, {"named": "PlayerStance", "word": "with"}, {"conditions": ["stance"]}, {"conditions": "rest"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "kill"}, "lead_picture": null, "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "place": "before", "show": "times"}}` |
| `goal.kill_in_time` | `{"alternatives": "separate", "chips": ["target", {"template": "within {time_ms:secs}"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "kill"}, "lead_picture": null, "mode": "goal", "needs": ["target", "time_ms"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.clear` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "clear"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.damage_dealt` | `{"alternatives": "separate", "chips": [{"template": "{value} damage"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "deal"}, "lead_picture": null, "mode": "goal", "needs": ["value"], "shape": "pill", "value": null}` |
| `goal.big_hits` | `{"alternatives": "separate", "chips": [{"count": true, "template": "{min_damage}+ damage"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "hit"}, "lead_picture": null, "mode": "goal", "needs": ["min_damage"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.evade` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "attacks"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "evade"}, "lead_picture": null, "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.auto_eat_healing` | `{"alternatives": "separate", "chips": [{"template": "{value} by auto eat"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "heal"}, "lead_picture": null, "mode": "goal", "needs": ["value"], "shape": "pill", "value": null}` |
| `goal.hitpoints_stolen` | `{"alternatives": "separate", "chips": [{"template": "{value} hitpoints"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "lifesteal"}, "lead_picture": null, "mode": "goal", "needs": ["value"], "shape": "pill", "value": null}` |
| `goal.effect_damage` | `{"alternatives": "separate", "chips": [{"template": "{value} damage"}, {"of": "target", "word": "by"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "deal"}, "lead_picture": null, "mode": "goal", "needs": ["target", "value"], "shape": "pill", "value": null}` |
| `goal.apply_effect` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "apply"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.ward_negated` | `{"alternatives": "separate", "chips": [{"template": "{value} damage"}, {"text": "by an enemy's ward"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "have negated"}, "lead_picture": null, "mode": "goal", "needs": ["value"], "shape": "pill", "value": null}` |
| `goal.spend` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "extras": [{"flag": "use_base_cost", "text": "at base cost"}], "lead": {"word": "spend"}, "lead_picture": null, "mode": "goal", "needs": ["target", "value"], "shape": "pill", "value": {"show": "amount"}}` |
| `goal.cook` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "cook"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.mine` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "mine"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.early_break` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "rocks"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "break early"}, "lead_picture": "entity", "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.fish` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "fish"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.cut` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "cut"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.tree_damage` | `{"alternatives": "separate", "chips": ["target", {"template": "{value} damage"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "deal"}, "lead_picture": "entity", "mode": "goal", "needs": ["value"], "shape": "pill", "value": null}` |
| `goal.instant_cut` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "trees"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "cut instantly"}, "lead_picture": "entity", "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.burn` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "burn"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.harvest` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "harvest"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.plant` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "plant"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.pickpocket` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "pickpocket"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.pickpocket_type` | `{"alternatives": "separate", "chips": ["target", {"named": "Location"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "pickpocket"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.brew` | `{"alternatives": "separate", "chips": ["target", {"named": "Potency"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "brew"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.trap` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "extras": [{"flag": "using_bait", "text": "with bait"}, {"flag": "without_fail", "text": "without failing"}], "lead": {"word": "trap"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.trap_in` | `{"alternatives": "separate", "chips": [{"count": true, "text": "animals"}, {"of": "target", "word": "in"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "trap"}, "lead_picture": null, "mode": "goal", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal.pet_animal` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "animals"}, {"text": "that want pets"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "pet"}, "lead_picture": null, "mode": "goal", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_while.level` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": "entity", "mode": "while", "needs": ["entity", "level"], "shape": "level", "value": {"cap": {"fact": "skill_level_cap"}, "show": "bar"}}` |
| `goal_while.statistic` | `{"alternatives": "separate", "chips": [{"of": "target", "or_from": "noun"}], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "while", "needs": ["target\|noun", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times", "unit_from": "unit"}}` |
| `goal_while.species` | `{"alternatives": "separate", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "while", "needs": ["target", "verb", "value"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_while.technique` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": "target", "mode": "while", "needs": ["target", "level"], "shape": "level", "value": {"cap": {"of": "target", "rel": "level_cap"}, "show": "bar"}}` |
| `goal_while.technique_count` | `{"alternatives": "separate", "chips": [{"template": "techniques × {count}"}, {"template": "at level {level}"}], "lead": null, "lead_picture": "entity", "mode": "while", "needs": ["count", "level", "entity"], "shape": "pill", "value": null}` |
| `goal_while.major_nodes` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "unlock"}, "lead_picture": null, "mode": "while", "needs": ["target"], "shape": "pill", "value": {"show": "label", "template": "{value} major nodes"}}` |
| `goal_while.minor_nodes` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "unlock"}, "lead_picture": null, "mode": "while", "needs": ["target"], "shape": "pill", "value": {"show": "label", "template": "{value} minor nodes"}}` |
| `goal_while.pet_unlocked` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "unlock"}, "lead_picture": null, "mode": "while", "needs": ["target"], "shape": "pill", "value": null}` |
| `goal_while.shortcuts` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "shortcuts"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "create"}, "lead_picture": "entity", "mode": "while", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_while.animals_at_level` | `{"alternatives": "separate", "chips": [{"template": "animals × {value}"}, {"template": "at level {level}"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": null, "lead_picture": "entity", "mode": "while", "needs": ["value", "level", "entity"], "shape": "pill", "value": null}` |
| `goal_while.rare_species` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "rare species"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "find"}, "lead_picture": "entity", "mode": "while", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_while.collectables` | `{"alternatives": "separate", "chips": [{"of": "target", "or_text": "collectables"}], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "lead": {"word": "find"}, "lead_picture": "entity", "mode": "while", "needs": [], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_trigger.equipped` | `{"alternatives": "separate", "chips": ["target"], "lead": {"word": "equip"}, "lead_picture": null, "mode": "trigger", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_trigger.toolbelt` | `{"alternatives": "separate", "chips": ["target"], "lead": {"word": "equip"}, "lead_picture": "entity", "mode": "trigger", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_trigger.same_animal` | `{"alternatives": "separate", "chips": ["target"], "condition_order": ["combat_level", "armour", "ward", "combat_style", "stance", "slayer_task", "prayer_cost"], "conditions": "inline", "extras": [{"flag": "same_enclosure", "text": "in one enclosure"}], "lead": {"word": "have"}, "lead_picture": null, "mode": "trigger", "needs": ["target"], "shape": "pill", "value": {"above": 1, "show": "times"}}` |
| `goal_condition.combat_level` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "condition", "needs": ["range_word", "value"], "shape": "pill", "value": {"show": "range", "word_from": "range_word"}}` |
| `goal_condition.combat_style` | `{"alternatives": "separate", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "condition", "needs": ["target", "verb"], "shape": "pill", "value": null}` |
| `goal_condition.stance` | `{"alternatives": "separate", "chips": ["target"], "lead": {"word_from": "verb"}, "lead_picture": null, "mode": "condition", "needs": ["target", "verb"], "shape": "pill", "value": null}` |
| `goal_condition.armour` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "condition", "needs": ["range_word", "value"], "shape": "pill", "value": {"show": "range", "word_from": "range_word"}}` |
| `goal_condition.ward` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "condition", "needs": ["range_word", "value"], "shape": "pill", "value": {"show": "range", "word_from": "range_word"}}` |
| `goal_condition.slayer_task` | `{"alternatives": "separate", "chips": [{"text": "on a Slayer task"}], "lead": null, "lead_picture": null, "mode": "condition", "needs": [], "shape": "pill", "value": null}` |
| `goal_condition.prayer_cost` | `{"alternatives": "separate", "chips": [], "lead": null, "lead_picture": null, "mode": "condition", "needs": ["range_word", "value"], "shape": "pill", "value": {"show": "range", "word_from": "range_word"}}` |
| `points_required` | `{"chips": [], "lead": {"icon": "guild"}, "lead_picture": "entity", "mode": "guild", "needs": ["value"], "shape": "pill", "value": {"show": "percent"}}` |
| `rank_points` | `{"chips": [], "lead": {"icon": "guild"}, "lead_picture": "entity", "mode": "guild", "needs": ["value", "total"], "shape": "pill", "value": {"show": "label", "template": "{share:percent} · {value} of {total} points"}}` |
| `base_points` | `{"chips": [], "lead": {"icon": "guild"}, "mode": "guild", "needs": ["value"], "shape": "pill", "value": {"show": "label", "template": "{value} base points"}}` |
| `follows_task` | `{"chips": ["target"], "lead": {"word": "after"}, "mode": "guild", "needs": ["target"], "shape": "pill"}` |
| `guild_skill` | `{"chips": [], "lead": {"icon": "guild"}, "lead_picture": "entity", "mode": "guild", "needs": [], "shape": "pill"}` |

### A requirement as data

`m2db/reqs.py` reads a requirement from its tag, its `tag_details`, its relation, `vocab`,
`facts` and the `constellation` and `level_cap` tags of what it names, all loaded once. Every
page that shows a requirement gets this shape (`req`), here an Astrology node requirement:

```json
{
  "tag_id": 36355,
  "rel": "unlocked_by.astrology_node",
  "kind": "astrology_node",
  "mode": "unlock",
  "type": "AstrologyMajorNodeUnlocked",
  "field": "Requirements",
  "json_path": "$.Objects.RecipeCategory[6].Requirements[0]",
  "list_no": 1,
  "is_or": false,
  "entity": "MelvorBase:Astrology",
  "entity_name": "Astrology",
  "level": null,
  "value": null,
  "target": {
    "uid": 10485,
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
    "uid": 10291,
    "type": "AstrologyConstellation",
    "id": "Iridan",
    "name": "Iridan",
    "entity": "MelvorBase:Astrology",
    "registered": 1,
    "registered_directly": 1,
    "entity_name": "Astrology"
  },
  "group_key": "t36355"
}
```

`level` is set for a level relation, `value` for a count or quantity, `step` counts from 1 (the
game's Step counts from 0; the owner confirmed counting from 1, 5 December 2026), `count` is the techniques an AgilityNumTechniquesLevel requirement
asks for, `level_cap` the cap its bar runs to. `text` is the requirement in words, `json_path` the
place in the game's data it is read from (Data view shows it beside each pill). A quest step
requirement also gives `quest_task` (the game's Task field, as written) and, for
QuestTaskGoalActive, `goal_id`. The owner's reading of these, probable and not settled (5 December
2026): Task is the questline, GoalId the step within it. The drawings do not use them.

`group_key` puts alternatives in one pill: requirements of one "or" run whose relation draws its
alternatives in one pill (`alternatives: one_pill`) share the key `r<first tag id of the
run>:<rel>` (with `:<skill>` where the pill's lead shows the skill); every other requirement has
its own key, `t<tag id>`. A page draws the requirements with one key as one pill (`[ equip : A or
B ]`), in list order, and needs no grouping of its own.

`same_as` marks a requirement worded the same as an earlier member of its run: the earlier one's
tag id. The first of them has `rows`, how many rows of the run it stands for. A page leaves out a
requirement with `same_as`, and needs no dedupe of its own.

The game's requirement lists give each row only `IsOr`, which joins it to the row before; there
is no nesting or operator. A row flagged "or", or followed by one, carries its run as `or_group`:
the row before the first "or" and the "or" rows after it, in list order. `members` are their tag
ids; a member the same list does not carry (an Unlocks row, an acquisition row, which show only
the requirement that names the page's thing) is also given whole in `partners`. `grouping` says
how far the data settles it:

- `whole_list` (game): every row of the list is in the run: any one of them.
- `all_then_one` (owner): the rows before the run are all needed, then any one of the run: the owner's reading on 4 December 2026; the game's data carries only an or flag per row.
- `not_stated` (explorer): the list has other rows joined by "and" after the run; the data does not say whether the "or" binds only the rows of the run or the rows after them too.
- `no_partner` (game): flagged or in the data, with no other requirement in its list.

```json
{
  "list_no": 1,
  "field": "UnlockRequirements",
  "grouping": "all_then_one",
  "list_size": 3,
  "members": [
    38641,
    38642
  ],
  "partners": [
    {
      "tag_id": 38641,
      "rel": "unlocked_by.equipped",
      "type": "EquipmentItemEquipped",
      "is_or": false,
      "text": "Have Meteorite Air Sceptre equipped",
      "group_key": "r38641:unlocked_by.equipped"
    }
  ]
}
```

`server.unlock_criteria` gives the display requirements as one block per run (`kind` `shown` or
`shown_after`, after its first member), with every member but those with `same_as`, and the
run's `or_group`. A run whose every member is a quest step the thing's own conditions already
name is left out, and so is a run worded as an earlier block. Every block also carries `text`, its
line in words, which a page shows for a block it draws no pill for (`none`, `quest_content`).
Icy Doorway's three display rows (the same quest step, Task 2, 4 and 6) are one requirement with
`rows: 3`:

```json
{
  "kind": "shown",
  "reqs": [
    {
      "tag_id": 39610,
      "rel": "shown_when.quest_step",
      "text": "During Cold Plunge, step 1: \"Melting alone won't do it. We'll need to hack away at the ice, too.\"",
      "step": 1,
      "quest_task": 2,
      "group_key": "r39610:shown_when.quest_step",
      "rows": 3
    }
  ],
  "or_group": {
    "list_no": 2,
    "field": "DisplayRequirements",
    "grouping": "whole_list",
    "list_size": 3,
    "members": [
      39610,
      39611,
      39612
    ],
    "partners": [
      {
        "tag_id": 39611,
        "quest_task": 4,
        "same_as": 39610
      },
      {
        "tag_id": 39612,
        "quest_task": 6,
        "same_as": 39610
      }
    ]
  },
  "text": "Shown during Cold Plunge, step 1: \"Melting alone won't do it. We'll need to hack away at the ice, too.\""
}
```

### Goals

`m2db/goals.py` tags every goal of a quest task (`Goals`, `ConditionGoals`) and of a Mastery
Guild task (`Goal`, `ConditionGoal`, `TriggerGoal`): `goal.<kind>`, `goal_while.<kind>` and
`goal_trigger.<kind>`, and each entry of a goal's `Data.Conditions` as `goal_condition.<kind>`
(its `goal_tag` detail is the goal's tag). The subject is the quest or the task: a quest's steps
are entries of the quest's own Steps list with no id in the objects table, and the requirements
that name a step (QuestStepActive) name the quest and a Step number, so the step and the task
are `tag_details` (`step`, `task`, from 1). `qualifier` is the field, `list_no` the list (one per
step, task and field; one per field for a guild task), `target_uid` the thing the goal names
(NULL for "any monster" or a total), `target_entity` its component's skill or system, `value` its
amount. A kind a requirement has too (level, statistic, technique, equipped, ...) keeps the
requirement's kind and drawing.

`goals.of_thing(uid)` reads them back in the shape of a requirement, with the goal's words
(`details.goal_line`) as `text`, the other things it names in `named`, its flags and its
conditions. A quest page's step lines carry it as `goal` beside the words; a guild task's page
and its skill's guild table carry `goals`:

```json
{
  "tag_id": 68030,
  "rel": "goal.kill",
  "kind": "kill",
  "mode": "goal",
  "type": "CombatKillEnemy",
  "field": "Goals",
  "list_no": 1,
  "is_or": false,
  "entity": "MelvorBase:Combat",
  "entity_name": "Combat",
  "level": null,
  "value": 3,
  "target": {
    "uid": 8399,
    "type": "Enemy",
    "id": "ArcheryTarget",
    "name": "Archery Target",
    "entity": "MelvorBase:Combat",
    "registered": 1,
    "registered_directly": 0,
    "entity_name": "Combat"
  },
  "text": "Kill Archery Target with Ranged × 3",
  "step": 2,
  "task": 1,
  "named": {
    "PlayerCombatStyle": {
      "uid": 8218,
      "type": "CombatStyle",
      "id": "Ranged",
      "name": "Ranged",
      "entity": null,
      "registered": 1,
      "registered_directly": 0,
      "entity_name": null
    }
  },
  "sentence": {
    "origin": "game",
    "parts": [
      {
        "t": "Slay "
      },
      {
        "t": "3",
        "n": 3,
        "em": true
      },
      {
        "t": " "
      },
      {
        "t": "Archery Target",
        "uid": 8399,
        "em": true
      },
      {
        "t": " using "
      },
      {
        "t": "Ranged",
        "uid": 8218,
        "em": true
      },
      {
        "t": " Combat Style",
        "em": true
      },
      {
        "t": " for the entire fight"
      }
    ],
    "text": "Slay 3 Archery Target using Ranged Combat Style for the entire fight",
    "template": {
      "id": 351,
      "class": "ActiveKillEnemyGoal",
      "source_path": "Entities/Combat/Goals/ActiveKillEnemyGoal.cs.uid",
      "msgid": "Slay [b][color=#{ProgressColor}]{Current:N0} / {Max:N0}[/color][/b] [color=#FFD16D]{EnemyName}[/color] using [color=#FFD16D]{PlayerCombatStyleOrStance}[/color] for the entire fight"
    },
    "variant_basis": "matched by class name and by which fields the goal has; the game's own choice is in its code"
  }
}
```

### The Mastery Guild

`points_required` is a rank's PointPercentRequired (a share; what it is a share of is in the
game's code), `base_points` a difficulty's BasePoints, `follows_task` a task's LinkedTask (the
task before it in its chain), `guild_skill` the skill a task belongs to (origin `explorer`:
qualifier `listed` where the skill's list names it, `goal` where only its goals do). A task's
difficulty is its `parent.category` tag; a rank's reward is the `gives_bonus` tags of the guild
bonus whose `unlocked_by.guild_rank` tag names it. A skill page's ranks carry
`points_required`, its tasks `goals` and `tags` (the ids of the task's guild tags):

```json
{
  "rank": {
    "rank": {
      "uid": 3687,
      "name": "Apprentice Woodcutter",
      "type": "MasteryGuildRank",
      "id": "ApprenticeWoodcutter",
      "registered": 1
    },
    "percent": 0.05,
    "points_required": {
      "tag_id": 73174,
      "rel": "points_required",
      "value": 0.05,
      "value_kind": "share",
      "entity": "MelvorBase:Woodcutting",
      "entity_name": "Woodcutting"
    }
  },
  "task": {
    "uid": 4059,
    "name": "Bird Nest gained: 1 (Novice)",
    "difficulty": {
      "uid": 4011,
      "name": "Novice",
      "type": "MasteryGuildCategory"
    },
    "base_points": 1,
    "goals": [
      {
        "tag_id": 68172,
        "rel": "goal_while.statistic",
        "kind": "statistic",
        "mode": "while",
        "type": "ItemStatistic",
        "field": "ConditionGoal",
        "list_no": 1,
        "is_or": false,
        "entity": null,
        "entity_name": null,
        "level": null,
        "value": 1,
        "target": {
          "uid": 490,
          "type": "Item",
          "id": "BirdNest",
          "name": "Bird Nest",
          "entity": null,
          "registered": 1,
          "registered_directly": 1,
          "entity_name": null
        },
        "text": "Bird Nest gained: 1",
        "statistic": "MelvorBase:WoodcuttingItemGained",
        "verb": "cut",
        "sentence": {
          "origin": "game",
          "parts": [
            {
              "t": "Gain "
            },
            {
              "t": "1",
              "n": 1,
              "em": true
            },
            {
              "t": " ",
              "em": true
            },
            {
              "t": "Bird Nest",
              "uid": 490,
              "em": true
            },
            {
              "t": " from "
            },
            {
              "t": "Woodcutting",
              "entity": "MelvorBase:Woodcutting"
            }
          ],
          "text": "Gain 1 Bird Nest from Woodcutting",
          "template": {
            "id": 46,
            "class": "ItemGainedStatistic",
            "source_path": "Components/Actions/ItemGainedStatistic.cs.uid",
            "msgid": "Gain [b][color=#{ProgressColor}]{Current:N0} / {Max:N0}[/color] [img height=1.25em]{ItemIcon}[/img] {ItemName}[/b] from {EntityName}"
          },
          "variant_basis": "matched by class name and by which fields the goal has; the game's own choice is in its code",
          "statistic_basis": "the statistic's class matched by name: the statistic's id with \"Statistic\" added, or the part after the skill or system its id begins with (MelvorBase:FiremakingItemGained -> ItemGainedStatistic); where classes of one name sit in several folders, the one in the skill's own folder, else the shared one (Components/); {EntityName} is the skill or system the id begins with. The game's own choice is in its code"
        }
      }
    ],
    "tags": {
      "parent.category": 54235,
      "guild_skill": 74916
    }
  }
}
```

### Figures

`m2db/figures.py` tags what the stat blocks, the comparisons and the by-level table show:
`stat` (target the CombatStat, value as the data states it; the stat's `number_format` tag says
how the game writes it), `power_rating` and `protection_rating` (target the damage type),
`enemy_level` (a monster's level per combat skill), `heals` (a food's BaseHealing),
`experience` and `interval` (qualifier the field). `tests/test_figures_query.py` checks that
they equal the comparison cells, the stat blocks and the by-level table's experience and times.
The game's data states no mastery experience.

```json
[
  {
    "id": 78285,
    "uid": 50,
    "rel": "stat",
    "target_uid": 8169,
    "value": 3600.0,
    "value_max": null,
    "qualifier": null
  },
  {
    "id": 78286,
    "uid": 50,
    "rel": "stat",
    "target_uid": 8172,
    "value": 38.0,
    "value_max": null,
    "qualifier": null
  },
  {
    "id": 90729,
    "uid": 2959,
    "rel": "experience",
    "target_uid": null,
    "value": 8.0,
    "value_max": null,
    "qualifier": "BaseExperience"
  },
  {
    "id": 92184,
    "uid": 2959,
    "rel": "interval",
    "target_uid": null,
    "value": 4000.0,
    "value_max": 8000.0,
    "qualifier": "BaseMinInterval/BaseMaxInterval"
  }
]
```

### Querying the tags

`m2db/query.py`'s `select(q, rel=..., target=..., where=..., columns=[...], order=...)` reads
tags from SQLite; `views.rows` and `views.members` read their definitions' rows through it. Its
docstring gives the same query over `tags.json`, the columnar file `m2db.export` writes for a
query page and for build-time queries: one array per column, `rel`, `target_entity`,
`target_text`, `qualifier` and `src_table` as indexes into string tables, uids as integers,
`tag_details` alongside. A column no row fills is left out, and a column most rows leave null is
sparse: `{"gaps": [...], "v": [...]}`, the rows it fills as distances from the row before, and
their values (`query.column` reads either). Things (uid to name, type, path, entity, in_game, picture) are
`index.json`. In this build it is 3.5 MB, 374 kB gzipped, for 101,616 tags and 22,725 details.

```json
{
  "count": 101616,
  "strings": {
    "rel": ["type", "owned_by", "about", "..."],
    "target_entity": ["MelvorBase:Layout", "MelvorBase:Firemaking", "MelvorBase:Smithing", "..."],
    "target_text": ["Item", "EntityPage", "Currency", "..."],
    "qualifier": ["EntityConfig membership", "inferred: only referenced by...", "derived: every other Farming...", "..."],
    "src_table": ["objects", "entity_members", "modifiers", "..."],
    "detail_key": ["type", "statistic", "quest_task", "..."],
    "detail_text": ["Level", "AstrologyMajorNodeUnlocked", "ShopPurchase", "..."]
  },
  "tags": {
    "uid": [1, 2, 3, 4, 5, 6, "..."],
    "rel": [0, 0, 0, 0, 0, 0, "..."],
    "target_uid": {"gaps": [28255, 1, 1, 1, "..."], "v": [8117, 8139, 8126, 8133, "..."]},
    "target_entity": {"gaps": [10953, 1, 1, 1, "..."], "v": [0, 0, 0, 0, "..."]},
    "target_text": {"gaps": [0, 1, 1, 1, "..."], "v": [0, 0, 0, 0, "..."]},
    "value": {"gaps": [19726, 1, 1, 1, "..."], "v": [0, 0, 0, 0, "..."]},
    "value_max": {"gaps": [48711, 1, 1, 1, "..."], "v": [15000, 50000, 200000, 1000000, "..."]},
    "qualifier": [null, null, null, null, null, null, "..."],
    "list_no": {"gaps": [19726, 1, 1, 1, "..."], "v": [0, 1, 2, 3, "..."]},
    "is_or": {"gaps": [35282, 1, 1, 1, "..."], "v": [0, 0, 0, 0, "..."]},
    "in_game": [0, 1, 1, 1, 1, 1, "..."],
    "target_in_game": {"gaps": [28255, 1, 1, 1, "..."], "v": [1, 1, 1, 1, "..."]},
    "src_table": [0, 0, 0, 0, 0, 0, "..."],
    "src_id": {"gaps": [19726, 1, 1, 1, "..."], "v": [1, 2, 3, 4, "..."]}
  },
  "details": {
    "tag_id": [35283, 35284, 35285, 35286, 35287, 35288, "..."],
    "key": [0, 0, 0, 0, 0, 0, "..."],
    "value": {"gaps": [4513, 2, 2, 6, "..."], "v": [0, 1, 2, 0, "..."]},
    "value_text": [0, 0, 0, 0, 0, 0, "..."]
  }
}
```

```python
query.select(q, rel="goal_while.statistic", where={"detail.statistic": "MelvorBase:FletchingItemGained",
             "value": (">=", 100)}, columns=["uid", "target_uid", "value"])
```

## The relations

101,616 rows in 147 relations, from the game build in the database this file was made from.

| Relation | Label | Read the other way | Target | Family | Value | Origin | Rows | Basis |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| `type` | Type | Things of this type | text | classification |  | game | 10,953 | objects.type: the kind of thing it is in the game's data |
| `owned_by` | Part of | Holds | entity | membership |  | game | 8,731 | objects.entity: the skill or system the thing is filed under; qualifier is objects.entity_basis, which says when the build derived it (Data view shows the same) |
| `about` | Is about | Things about it | entity | membership |  | game | 42 | objects.about_entity |
| `listed_by` | Listed by | Lists | entity | membership | priority | game | 8,529 | entity_members: the skill or system's EntityConfig list names the thing; qualifier is the list (list_key), list_no its place in the list, value its priority |
| `found_in` | Found in | Items found in it | thing+entity | membership |  | game | 2,639 | the item's BankTags entry with IsProduct set; the target is the BankTagCategory, and the skill or system of the same id where there is one |
| `used_in` | Used in | Items used in it | thing+entity | membership |  | game | 1,005 | the item's BankTags entry with IsIngredient set; the target is the BankTagCategory, and the skill or system of the same id where there is one |
| `boosts` | Boosts | Items that boost | entity | effect |  | explorer | 785 | boosts.by_entity: an item in the game with a bonus whose target_entity is the skill or system; a Combat bonus also counts for each combat skill its own data names (boosts.names_of), and the Prayer Point cost bonuses (no target_entity, stats_type Prayer) count for Combat and Prayer. On Combat's rows the qualifier lists the combat skills the item's bonuses name, 'generic' for a bonus naming none |
| `gives_bonus` | Bonuses | Given by | text | effect | bonus | game | 2,598 | modifiers: the bonus's stat_name, its value, and in the qualifier the skill or system it names (target_entity) |
| `unlocked_by.level` | Unlocked by: level in | Unlocks: level in | entity | requirement | level | game | 3,365 | requirements of type Level in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; tag_details hold its type |
| `unlocked_by.technique` | Unlocked by: technique level | Unlocks: technique level | thing+entity | requirement | level | game | 19 | requirements of type AgilityTechniqueLevel in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.guild_rank` | Unlocked by: Mastery Guild rank | Unlocks: Mastery Guild rank | thing+entity | requirement |  | game | 227 | requirements of type MasteryGuildRank in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.shop_purchase` | Unlocked by: shop purchase | Unlocks: shop purchase | thing+entity | requirement | quantity | game | 289 | requirements of type ShopPurchase in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.quest_step` | Unlocked by: quest step | Unlocks: quest step | thing+entity | requirement | step | game | 36 | requirements of type QuestStepActive, QuestTaskGoalActive in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quest step (the game's Step, counted from 0); target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.quest_complete` | Unlocked by: quest completed | Unlocks: quest completed | thing+entity | requirement |  | game | 30 | requirements of type QuestComplete in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.astrology_node` | Unlocked by: Astrology node | Unlocks: Astrology node | thing+entity | requirement |  | game | 16 | requirements of type AstrologyMajorNodeUnlocked in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.statistic` | Unlocked by: statistic | Unlocks: statistic | thing | requirement | count | game | 227 | requirements of type ItemStatistic, DungeonStatistic, EnemyStatistic, SlayerMasterStatistic, AstrologyEventStatistic, HuntingAnimalStatistic, CurrencyStatistic, AgilityCourseStatistic in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `unlocked_by.toolbelt` | Unlocked by: item in the toolbelt | Unlocks: item in the toolbelt | thing+entity | requirement | quantity | game | 31 | requirements of type ToolbeltItemEquipped in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.equipped` | Unlocked by: item equipped | Unlocks: item equipped | thing+entity | requirement | quantity | game | 25 | requirements of type EquipmentItemEquipped in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.species` | Unlocked by: species trapped | Unlocks: species trapped | thing | requirement | count | game | 7 | requirements of type HuntingAnimalSpecies in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `unlocked_by.combat_style` | Unlocked by: combat style in use | Unlocks: combat style in use | thing+entity | requirement |  | game | 1 | requirements of type CharacterUsingCombatStyle in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; no value; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `unlocked_by.farming_recipe` | Unlocked by: crop harvested | Unlocks: crop harvested | thing | requirement | count | game | 2 | requirements of type FarmingRecipe in a field that gates the thing: Requirements, UnlockRequirements, AccessRequirements; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the count; tag_details hold its type, statistic |
| `shown_when.level` | Shown when: level in | Shows: level in | entity | requirement | level | game | 1 | requirements of type Level in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the level; tag_details hold its type |
| `shown_when.shop_purchase` | Shown when: shop purchase | Shows: shop purchase | thing+entity | requirement | quantity | game | 10 | requirements of type ShopPurchase in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quantity; target_entity is the skill or system the row's Component names; tag_details hold its type |
| `shown_when.quest_step` | Shown when: quest step | Shows: quest step | thing+entity | requirement | step | game | 149 | requirements of type QuestStepActive, QuestTaskGoalActive in DisplayRequirements: when the thing is shown; qualifier is the field, list_no the list within the thing, is_or the row's IsOr; value is the quest step (the game's Step, counted from 0); target_entity is the skill or system the row's Component names; tag_details hold its type |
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
| `produces.craft` | Made with a recipe | Gives | thing | production | chance | game | 1,064 | item_sources with method craft: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.dungeon_reward` | Dungeon completion reward | Gives | thing | production | chance | game | 14 | item_sources with method dungeon_reward: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.event` | Given by a random event | Gives | thing | production | chance | game | 7 | item_sources with method event: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.monster_drop` | Dropped by a monster | Gives | thing | production | chance | game | 794 | item_sources with method monster_drop: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.open_container` | Found inside a container | Gives | thing | production | chance | game | 325 | item_sources with method open_container: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.quest_reward` | Quest reward | Gives | thing | production | chance | game | 52 | item_sources with method quest_reward: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.reward_mode` | Given by a skill's reward mode | Gives | thing | production | chance | game | 22 | item_sources with method reward_mode: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.shop` | Bought in the shop | Gives | thing | production | chance | game | 167 | item_sources with method shop: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.skill_action` | Given by a skill action | Gives | thing | production | chance | game | 980 | item_sources with method skill_action: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `produces.upgrade` | Upgraded from another item | Gives | thing | production | chance | game | 124 | item_sources with method upgrade: the source gives the item; value is chance_estimate (the explorer's estimate of the chance per action from the game's chance, weight and roll chance; NULL where the data gives none), qualifier the quantity ('2' or '1-3') |
| `uses_up.item` | Uses up | Used up by | thing | economy | quantity | game | 3,763 | item_uses with role consume; qualifier is the field (detail) |
| `references.item` | Mentions | Mentioned by | thing | economy | quantity | game | 1,252 | item_uses with role reference; qualifier is the field (detail) |
| `requires.item` | Needs the item | Needed by | thing | economy | quantity | game | 203 | item_uses with role requirement; qualifier is the field (detail) |
| `costs.currency` | Costs | Spent on | thing | economy | quantity | game | 643 | currency_amounts with role consume: value qty_min, value_max qty_max; qualifier is the field |
| `gives.currency` | Gives | Given by | thing | economy | quantity | game | 2,056 | currency_amounts with role produce: value qty_min, value_max qty_max; qualifier is the field |
| `sells_for` | Sells for | Items that sell for it | thing | economy | quantity | game | 1,811 | items.sells_for_currency and sells_for_quantity |
| `parent.category` | Category | In this category | thing | membership |  | game | 5,078 | the thing's Category field, where server.PARENT_FIELDS or reverse.CONTAINS reads it |
| `parent.subcategory` | Subcategory | In this subcategory | thing | membership |  | game | 1,313 | the thing's Subcategory field, where reverse.CONTAINS reads it |
| `parent.location` | Location | Here | thing | membership |  | game | 106 | the thing's Location field, where server.PARENT_FIELDS or reverse.CONTAINS reads it |
| `parent.potion_group` | Potion group | Potions | thing | membership |  | game | 155 | a Herblore recipe's PotionGroup field |
| `parent.book` | Spellbook | Spells | thing | membership |  | game | 48 | a spell's Book field |
| `element` | Element | Things of this element | thing | classification |  | game | 487 | the thing's Element field, or a weapon's Capabilities.Weapon.Elements |
| `equipment_slot` | Slot | Items worn here | thing | classification |  | game | 741 | Capabilities.Equipment.Type |
| `weapon_type` | Weapon type | Weapons | thing | classification |  | game | 218 | Capabilities.Weapon.Type |
| `also_fills` | Also fills | Also filled by | thing | classification |  | game | 131 | Capabilities.Equipment.OccupiesSlots |
| `fits_in_slot` | Fits in | Things that fit | thing | classification |  | game | 481 | Capabilities.Toolbelt.FitsInSlot of an item, or a prayer's FitsInSlot |
| `slot_type` | Slot type | Slots | thing | classification |  | game | 190 | a slot's FitsType |
| `ammo_type` | Ammo type | Ammo of this type | thing | classification |  | game | 51 | Capabilities.Equipment.AmmoType |
| `uses_ammo` | Uses ammo | Weapons that use it | thing | classification |  | game | 71 | Capabilities.Weapon.RequiredAmmoType |
| `located_in` | Found at | Found here | thing | membership |  | game | 307 | a place's list that names the thing, as server.LOCATION_RELATIONS reads it: a combat area's Enemies, a dungeon's Enemy, a Thieving location's AvailableDistractions, an Agility course's Paths |
| `heist_bonus_of` | Heist bonus of | Heist bonuses | thing | membership |  | game | 12 | a Thieving target's HeistBonuses |
| `constellation` | Constellation | Major nodes | thing | membership |  | game | 48 | an Astrology constellation's MajorNodes list names the node; the row reads from the node to the constellation |
| `in_category` | Item category | Items | text | classification |  | explorer | 5,366 | categories.build: every item category other than Found in, Used in and Boosts (those are found_in, used_in and boosts); target_text is the category's key, qualifier its family, and the rule is the category's basis on its page |
| `level_cap` | Level cap | Level cap of | none | limit | level | game | 5 | the thing's LevelCap field (Agility techniques): the highest level it reaches; value is the cap |
| `goal.gain_item` | Goal: items gained | Goal of: items gained | thing+entity | goal | count | game | 31 | goals of type ActionGainItem in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Item field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.gain_item_value` | Goal: item value gained | Goal of: item value gained | thing+entity | goal | quantity | game | 72 | goals of type ActionGainItemValue in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Item field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress or Value); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.complete_course` | Goal: courses completed | Goal of: courses completed | thing+entity | goal | count | game | 3 | goals of type AgilityCompleteCourse in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Course field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.make` | Goal: recipes made | Goal of: recipes made | thing+entity | goal | count | game | 175 | goals of type ArtisanCreateRecipe, ArtisanCreateRecipeGoalCategory in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Category or GoalCategory or Recipe or Subcategory field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.complete_step` | Goal: recipe steps completed | Goal of: recipe steps completed | thing+entity | goal | count | game | 86 | goals of type ArtisanCompleteStep in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Category or Recipe or Subcategory field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.skip_step` | Goal: recipe steps skipped | Goal of: recipe steps skipped | thing+entity | goal | count | game | 6 | goals of type ArtisanSkipStep in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.preserve` | Goal: items preserved | Goal of: items preserved | thing+entity | goal | count | game | 51 | goals of type ArtisanPreserveItem, PreserveHerbloreItem, PreserveCookingItem in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Item field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.observe` | Goal: events observed | Goal of: events observed | thing+entity | goal | count | game | 3 | goals of type AstrologyObserveEvent in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Event field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.kill` | Goal: monsters killed | Goal of: monsters killed | thing+entity | goal | count | game | 534 | goals of type CombatKillEnemy in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Enemy field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.kill_in_time` | Goal: monsters killed within a time | Goal of: monsters killed within a time | thing+entity | goal | count | game | 33 | goals of type CombatKillEnemyTime in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Enemy field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.clear` | Goal: dungeons cleared | Goal of: dungeons cleared | thing+entity | goal | count | game | 1 | goals of type CompleteDungeon in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Dungeon field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.damage_dealt` | Goal: damage dealt | Goal of: damage dealt | thing+entity | goal | count | game | 182 | goals of type CombatDamageEnemy in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.big_hits` | Goal: hits of at least a damage | Goal of: hits of at least a damage | thing+entity | goal | count | game | 34 | goals of type CombatSingleHitDamage in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.evade` | Goal: attacks evaded | Goal of: attacks evaded | thing+entity | goal | count | game | 71 | goals of type CombatEvadeAttacks in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.auto_eat_healing` | Goal: healing by auto eat | Goal of: healing by auto eat | thing+entity | goal | count | game | 17 | goals of type CombatHealFromAutoEat in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.hitpoints_stolen` | Goal: hitpoints stolen | Goal of: hitpoints stolen | thing+entity | goal | count | game | 15 | goals of type CombatStealHitpoints in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.effect_damage` | Goal: damage from an effect | Goal of: damage from an effect | thing+entity | goal | count | game | 15 | goals of type CombatDamageDealtByEffect in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its CombatEffect field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.apply_effect` | Goal: effects applied | Goal of: effects applied | thing+entity | goal | count | game | 10 | goals of type CombatApplyEffect in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Effect field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.ward_negated` | Goal: damage negated by ward | Goal of: damage negated by ward | thing+entity | goal | count | game | 9 | goals of type CombatDamageNegatedByWard in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.spend` | Goal: prayer currency spent | Goal of: prayer currency spent | thing+entity | goal | quantity | game | 51 | goals of type SpendPrayerCurrency in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Currency field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress or Value); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.cook` | Goal: recipes cooked | Goal of: recipes cooked | thing+entity | goal | count | game | 125 | goals of type CookRecipe in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Category or Recipe or Subcategory field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.mine` | Goal: rocks mined | Goal of: rocks mined | thing+entity | goal | count | game | 77 | goals of type MiningMineRock in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Category or Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.early_break` | Goal: early rock breaks | Goal of: early rock breaks | thing+entity | goal | count | game | 6 | goals of type MiningEarlyBreak in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.fish` | Goal: spots fished | Goal of: spots fished | thing+entity | goal | count | game | 69 | goals of type FishingFishRecipe in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.cut` | Goal: trees cut | Goal of: trees cut | thing+entity | goal | count | game | 50 | goals of type WoodcuttingCutTree in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.tree_damage` | Goal: tree damage dealt | Goal of: tree damage dealt | thing+entity | goal | count | game | 6 | goals of type WoodcuttingDamageTree in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.instant_cut` | Goal: instant cuts | Goal of: instant cuts | thing+entity | goal | count | game | 6 | goals of type WoodcuttingInstantCut in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.burn` | Goal: logs burned | Goal of: logs burned | thing+entity | goal | count | game | 45 | goals of type FiremakingBurnRecipe in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.harvest` | Goal: crops harvested | Goal of: crops harvested | thing+entity | goal | count | game | 51 | goals of type FarmingHarvestRecipe in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Category or Recipe or Subcategory field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.plant` | Goal: crops planted | Goal of: crops planted | thing+entity | goal | count | game | 3 | goals of type FarmingPlantRecipe in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Recipe field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.pickpocket` | Goal: targets pickpocketed | Goal of: targets pickpocketed | thing+entity | goal | count | game | 4 | goals of type ThievingPickpocketTarget in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Target field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.pickpocket_type` | Goal: targets of a type pickpocketed | Goal of: targets of a type pickpocketed | thing+entity | goal | count | game | 74 | goals of type ThievingPickpocketTargetType in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its TargetType field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.brew` | Goal: potions brewed | Goal of: potions brewed | thing+entity | goal | count | game | 168 | goals of type HerbloreBrewPotionGroup, HerbloreBrewPotionCategory in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Category or PotionGroup field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.trap` | Goal: animals trapped | Goal of: animals trapped | thing+entity | goal | count | game | 67 | goals of type HuntingTrapAnimal in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Animal or Species field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.trap_in` | Goal: animals trapped in a location | Goal of: animals trapped in a location | thing+entity | goal | count | game | 35 | goals of type HuntingTrapAnimalLocation in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Location field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal.pet_animal` | Goal: animals petted | Goal of: animals petted | thing+entity | goal | count | game | 6 | goals of type RanchingPetAnimal in a quest task's Goals entry or a Mastery Guild task's Goal: progress made while the step or task is active; target_uid is the thing its Animal or Variant field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.level` | While: level in | Held while doing: level in | thing+entity | goal | level | game | 150 | goals of type Level in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the Level; tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.statistic` | While: statistic | Held while doing: statistic | thing+entity | goal | count | game | 732 | goals of type ItemStatistic, AgilityCourseStatistic, AstrologyEventStatistic, SlayerMasterStatistic, RanchingAnimalStatistic, ValueStatistic in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is the thing its Animal or Course or Event or Item or Master field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.species` | While: species trapped | Held while doing: species trapped | thing+entity | goal | count | game | 2 | goals of type HuntingAnimalSpecies in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is the thing its Species field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.technique` | While: technique level | Held while doing: technique level | thing+entity | goal | level | game | 28 | goals of type AgilityTechniqueLevel in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is the thing its Technique field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the Level; tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.technique_count` | While: techniques at a level in | Held while doing: techniques at a level in | thing+entity | goal | level | game | 5 | goals of type AgilityNumTechniquesLevel in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the Level; tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.major_nodes` | While: major nodes unlocked | Held while doing: major nodes unlocked | thing+entity | goal | count | game | 49 | goals of type AstrologyMajorNodeUnlockCount in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is the thing its Constellation field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.minor_nodes` | While: minor nodes unlocked | Held while doing: minor nodes unlocked | thing+entity | goal | count | game | 48 | goals of type AstrologyMinorNodeUnlockCount in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is the thing its Constellation field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.pet_unlocked` | While: pet unlocked | Held while doing: pet unlocked | thing+entity | goal |  | game | 27 | goals of type PetUnlocked in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is the thing its Pet field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; no value; tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.shortcuts` | While: shortcuts created | Held while doing: shortcuts created | thing+entity | goal | count | game | 5 | goals of type AgilityShortcutsCreated in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.animals_at_level` | While: animals at a level | Held while doing: animals at a level | thing+entity | goal | count | game | 6 | goals of type HuntingMaxLevelAnimals in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.rare_species` | While: rare species found | Held while doing: rare species found | thing+entity | goal | count | game | 5 | goals of type HuntingUniqueRareSpeciesFound in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_while.collectables` | While: collectables found | Held while doing: collectables found | thing+entity | goal | count | game | 4 | goals of type HuntingUniqueCollectablesFound in a quest task's ConditionGoals entry or a Mastery Guild task's ConditionGoal: a total or state that has to hold; target_uid is NULL: the goal names no thing; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_trigger.equipped` | Trigger: item equipped | Triggers: item equipped | thing+entity | goal |  | game | 141 | goals of type EquipmentItemEquipped in a Mastery Guild task's TriggerGoal; target_uid is the thing its Item field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; no value; tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_trigger.toolbelt` | Trigger: item in the toolbelt | Triggers: item in the toolbelt | thing+entity | goal |  | game | 4 | goals of type ToolbeltItemEquipped in a Mastery Guild task's TriggerGoal; target_uid is the thing its Item field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; no value; tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_trigger.same_animal` | Trigger: animals of one kind | Triggers: animals of one kind | thing+entity | goal | count | game | 108 | goals of type RanchingSameAnimalCount in a Mastery Guild task's TriggerGoal; target_uid is the thing its Animal field names, NULL where it names none; target_entity the skill or system its Data.Component names; qualifier is the field, list_no the list within the thing; value is the goal's amount (MaxProgress, Value, Count or MinimumCount); tag_details hold its type, step and task (quests) and the other fields it names |
| `goal_condition.combat_level` | Goal condition: combat level | Condition of goals: combat level | thing+entity | goal | level | game | 811 | Data.Conditions entries of type EnemyCombatLevelCondition: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); value is MinCombatLevel, value_max MaxCombatLevel |
| `goal_condition.combat_style` | Goal condition: combat style in use | Condition of goals: combat style in use | thing+entity | goal |  | game | 490 | Data.Conditions entries of type CharacterUsingCombatStyle: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_uid is the thing its Style names; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); no value |
| `goal_condition.stance` | Goal condition: stance in use | Condition of goals: stance in use | thing+entity | goal |  | game | 218 | Data.Conditions entries of type CharacterUsingStance: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_uid is the thing its Stance names; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); no value |
| `goal_condition.armour` | Goal condition: armour | Condition of goals: armour | thing+entity | goal | count | game | 16 | Data.Conditions entries of type CharacterHasArmour: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); value is MinArmour, value_max MaxArmour |
| `goal_condition.ward` | Goal condition: ward | Condition of goals: ward | thing+entity | goal | count | game | 9 | Data.Conditions entries of type CharacterHasWard: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); value is MinWard, value_max MaxWard |
| `goal_condition.slayer_task` | Goal condition: on a Slayer task | Condition of goals: on a Slayer task | thing+entity | goal |  | game | 54 | Data.Conditions entries of type FightingSlayerTask: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); no value |
| `goal_condition.prayer_cost` | Goal condition: base cost of the active prayers | Condition of goals: base cost of the active prayers | thing+entity | goal | count | game | 40 | Data.Conditions entries of type TotalPrayerCostActive: an entry of a goal's Data.Conditions; tag_details goal_tag is the goal's tag; target_uid is the thing its PrayerCurrency names; target_entity the skill or system its Component names, qualifier whose condition it is (the Component's own Component: Enemy, Player, ...); value is MinBaseTotalCost |
| `points_required` | Points required | Ranks of | entity | guild | share | game | 175 | a Mastery Guild rank's PointPercentRequired, a share from 0 to 1; target_entity is the skill whose EntityConfig list names the rank. The game's data does not say what the share is of |
| `rank_points` | Points needed | Ranks needing points | entity | guild | points | owner | 175 | the owner's reading on 4 December 2026 that a rank's PointPercentRequired is a share of the skill's total Mastery Guild points; the total is the sum of BasePoints of the difficulty (Category) of every task tied to the skill (guild_skill) that is in the game, from the game's data; value is the share times the total, rounded up to a whole point. Both the total and the rounding up match the game's Mastery Guild screen in the owner's screenshots of 4 December 2026 (build 27079290: Firemaking, Woodcutting and Fishing), a source outside the game's files; target_entity is the skill, tag_details share and total |
| `base_points` | Base points | Difficulty with base points | none | guild | points | game | 6 | a Mastery Guild difficulty's (MasteryGuildCategory) BasePoints; how they become a task's points is in the game's code, not its data |
| `follows_task` | Follows | Followed by | thing | guild |  | game | 1,520 | a Mastery Guild task's LinkedTask: the task before it in its chain |
| `guild_skill` | Guild task of | Guild tasks | entity | guild |  | explorer | 3,369 | guild._tasks: the skill whose EntityConfig list names the task (qualifier 'listed'), else the one skill its goals' Data.Component names (qualifier 'goal'); a task tied by neither has no row |
| `stat` | Combat stat | Things with this stat | thing | combat | stat | game | 9,459 | a Stats entry {Stat, Value} of an item's Capabilities.Equipment.Stats, a monster's Stats or a spell's Stats: the target is the CombatStat, value its Value as the data states it; the stat's number_format tag says how the game writes it |
| `power_rating` | Power rating | Power ratings | thing | combat | rating | game | 416 | a PowerRatings entry {DamageType, Value} of the same node: the target is the damage type |
| `protection_rating` | Protection rating | Protection ratings | thing | combat | rating | game | 526 | a ProtectionRatings entry {DamageType, Value} of the same node: the target is the damage type |
| `number_format` | Number format | Stats written this way | text | classification |  | game | 26 | a combat stat's NumberFormat, as the game writes it ({0:N0} a whole number, {0:P0} a percentage, {0:intervaltime:} a time) |
| `enemy_level` | Level | Monsters with this level | text | combat | level | game | 1,152 | monsters.levels: a monster's level in each combat skill; target_text the skill's name as the data writes it, value the level |
| `heals` | Heals | Food that heals | none | combat | healing | game | 57 | a food item's Capabilities.Food.BaseHealing |
| `experience` | XP | XP of | none | action | xp | game | 1,455 | an experience field of the thing: BaseExperience, BaseTechniqueExperience, BaseSurveyingExperience, BaseJournalTrackingExperience, BaseJournalTrappingExperience; qualifier is the field, value the figure. The game's data states no mastery experience |
| `interval` | Time | Time of | none | action | ms | game | 2,180 | a time field of the thing in milliseconds: BaseInterval, BasePreparingInterval, BaseHeatingInterval, BaseStirringInterval, BaseBottlingInterval, GrownInterval, RegrowInterval, BaseVariantInterval, ProductInterval, LifespanInterval, BaseSurveyInterval, ProcInterval; or a shortest and longest time (BaseMinInterval/BaseMaxInterval, BaseMinTrackInterval/BaseMaxTrackInterval, BaseMinTrapInterval/BaseMaxTrapInterval), value the shortest and value_max the longest; qualifier is the field. A 0 is left out, as the thing's page leaves it out (the game writes 0 for a time that does not apply) |
| `member_of` | Listed in | Lists | thing | membership |  | game | 5,954 | an edge one of a container's member lists reads (reverse.CONTAINS) where no parent relation holds it: the subject is the member, the target the container, one row per edge; qualifier is the list (<container type>.<key>) |
| `capability` | Can be | Items that can be | text | classification |  | game | 1,540 | a key of the item's Capabilities, such as MelvorBase:Food; target_text is the key, one row each |
| `food_bonus` | Bonus when eaten | Food with a bonus | text | classification |  | game | 34 | the item's Capabilities.Food.Bonuses is not empty; target_text names that field |
| `special_attack` | Special attack | Items with this special attack | thing | classification |  | game | 77 | an entry of the item's Capabilities.Equipment.Attacks: the target is its Attack |
| `in_set` | In the set | Items of the set | thing | membership |  | game | 168 | an equipment set's (EquipmentSetBonus) Items list names the item; the row reads from the item to the set |
| `potency` | Potency | Recipes of this potency | thing | classification |  | game | 155 | a Herblore recipe's Potency field |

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
- `compare_slots`: the Equipment by slot comparisons (compare.equipment_groups)
- `compare_weapons`: the Weapons by type comparisons (compare.equipment_groups)
- `compare_monsters`: the Monsters comparison (compare.monster_group)
- `compare_food`: the Food comparison (compare.food_group)
- `category_slot`: the slot item categories (categories.build)
- `category_ammo`: the ammo item categories (categories.build)
- `category_weapon`: the weapon item categories (categories.build)
- `category_element`: the element item categories (categories.build)
- `category_toolbelt`: the toolbelt item categories (categories.build)
- `category_use`: the use item categories (categories.build)
- `category_set`: the set item categories (categories.build)
- `category_made`: the made item categories (categories.build); the tier and potion item categories (categories.build)
- `progression`: the skill page's by-level table (server.api_skill_progression)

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
      "short": "No {name} source matched",
      "label": "Tagged as found in {name}; the explorer has not matched a {name} source"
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
  (`server.api_item_guide`, `server.api_item_uses`) and the thing's owner (`compare.belongs`; a
  monster or dungeon belongs to Combat whoever lists it), or a level the thing needs in the skill
  (a spell, owned by Combat, needs a Magic level), or for Quests any requirement there (a recipe
  shown while a quest step is active); a container's contents belong where the container is got
  (`views.tag_sources`, three containers deep). Uses count what uses the item up (role `consume`),
  what the item's own capabilities make it (`server.capability_uses`, role `use`: the toolbelt slot
  type or trap type the capability names, or the skill a FishingBait or Compost capability's
  bonuses are for) and an animal's `PreferredBait` (`labels.USE_REFERENCES`).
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
4. The comparison stat families (`compare.equipment_groups`, `monster_group`, `food_group`):
   the `stat`, `power_rating`, `protection_rating`, `enemy_level` and `heals` tags hold their
   figures (tested equal), so each family can become a definition.
5. The by-level table's experience and time: the `experience` and `interval` tags hold them
   (tested equal).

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
- A goal relation's `target_kind` is `thing+entity`, but its `target_uid` is NULL where the goal
  names no thing (a kill of any monster, a total). 15 CombatDamageDealtByEffect goals name
  `MelvorBase:Bleed`, which matches no thing; the id is their `target_ref` detail.
- `interval` holds pairs (shortest and longest) as one row with `value_max`, and every other
  time field as its own row; a 0 is left out, as the thing's page leaves it out.
- The words of a quest goal (`details.goal_line`) name its things through `combat.by_ref`, which
  names none for an id two kinds share (ClimbingHook is an item and a recipe); the goal's tag
  reads the build's edge, so its `target` is set there while the words' `things` are empty.
