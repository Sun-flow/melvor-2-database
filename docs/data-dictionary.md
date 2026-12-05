# Data dictionary

What is in the database, table by table and column by column.

The database is one file, `data/melvor2.db`. It is built by `python -m m2db.build`
from the data inside your Melvor Idle 2 install (see the [README](../README.md)). It is
a SQLite database, which is a common format that many free tools can open.

Row counts on this page are from the game build read on 2026-11-29. They will change
when the game updates.

Contents:

- [How to run a query](#how-to-run-a-query)
- [Start here: the readable views](#start-here-the-readable-views)
- [Example queries](#example-queries)
- [How to tell copied facts from worked-out ones](#how-to-tell-copied-facts-from-worked-out-ones)
- [All tables and views](#all-tables-and-views)
- [Columns, table by table](#columns-table-by-table)

## How to run a query

A *query* is a question written in SQL, the language databases understand. You can
copy the examples below as they are.

Any SQLite tool works. Two options:

- The `sqlite3` command-line program, if you have it: `sqlite3 data/melvor2.db`, then
  paste a query.
- Python, which you already have. Save this as `ask.py` in the project folder, put your
  query between the triple quotes, and run `python ask.py`:

  ```python
  import sqlite3

  db = sqlite3.connect("file:data/melvor2.db?mode=ro", uri=True)
  for row in db.execute("""
      SELECT item, way, source FROM how_to_get WHERE item = 'Rune Sword'
  """):
      print(row)
  ```

  `mode=ro` opens the file read-only, so a query can never damage it.

## Start here: the readable views

A *view* is a saved query that behaves like a table. These five use plain column names
and show names instead of internal numbers. Most questions can be answered from them
alone.

| View | Answers | Rows |
| --- | --- | --- |
| `how_to_get` | Every source of every item. | 3,547 |
| `monster_drops` | What each monster drops, and how often. | 794 |
| `recipe_book` | Every recipe: skill, level, experience, time, ingredients, products. | 1,155 |
| `shop_catalogue` | Every shop purchase: price, what it gives, limits. | 499 |
| `skill_unlocks` | Everything that needs a skill level, with the level. | 3,415 |

Every one of them ends with a `found_at` column: the place in the game's data file the
row was read from.

### `how_to_get`

One row for each source of an item.

| Column | Meaning |
| --- | --- |
| `item` | The item's name. |
| `item_id` | The item's internal id in the game's data, for example `RuneSword`. |
| `way` | The explorer's acquisition category: `Recipes`, `Upgrading`, `Farming`, `Ranching`, `Gathering`, `Thieving`, `Combat`, `Dungeon rewards`, `Shop`, `Containers`, `Quest rewards`, `Random events` or `Skill reward modes`. |
| `method` | The loader's broader category behind `way`. See [`item_sources.method`](#item_sources). |
| `source` | The name of the thing that gives the item: a recipe, monster, purchase, container, quest. |
| `source_type` | The game's type name for the source, for example `Enemy` or `ArtisanRecipe`. |
| `skill` | The skill or system the source is part of, for example `Smithing` or `Combat`. Empty when the source is part of none. |
| `level_required` | The level of that same skill the source needs. Empty when the data gives none. |
| `qty_min`, `qty_max` | The smallest and largest quantity given. |
| `chance_per_action` | The explorer's estimate of the chance per kill, per action or per open, from 0 to 1. Empty when it cannot be worked out. |
| `chance_basis` | A sentence saying how `chance_per_action` was worked out, or why it is empty. |
| `found_at` | Where in the game's data file the item is named as a product. |

### `monster_drops`

One row for each item a monster can drop.

| Column | Meaning |
| --- | --- |
| `monster` | The monster's name. |
| `item` | The item dropped. |
| `qty_min`, `qty_max` | The smallest and largest quantity. |
| `chance_per_kill` | The explorer's estimate of the chance per kill, from 0 to 1. |
| `chance_basis` | How the estimate was worked out. |
| `drop_list` | Which of the monster's lists the drop is in, as a path in the data: `Drops.FixedItems[]` or `Drops.ItemTables[].Table[]`. |
| `found_at` | Where in the game's data file the drop is written. |

### `recipe_book`

One row for each recipe. A *recipe* is one action a skill can perform. Some use up
ingredients and some only take time.

| Column | Meaning |
| --- | --- |
| `skill` | The skill the recipe is part of. Never empty. |
| `recipe` | The recipe's name. |
| `recipe_type` | The game's type name, for example `ArtisanRecipe` or `MiningRecipe`. |
| `level_required` | The level of its own skill the recipe needs. Empty for 7 recipes. |
| `experience` | The game's base experience value for one action. |
| `seconds` | The game's base time for one action, in seconds. Empty for 185 recipes where the data gives no base time. |
| `ingredients` | The items used up, as text: `2 x Runite Bar`. Empty when there are none. |
| `products` | The items produced, as text. |
| `found_at` | Where the recipe is in the game's data file. |

### `shop_catalogue`

One row for each shop purchase.

| Column | Meaning |
| --- | --- |
| `purchase` | The purchase's name. |
| `description` | The game's description text, where it has one. |
| `category` | The name of the shop category the section is in. |
| `section` | The name of the shop section it is filed under. |
| `price` | The currency cost, as text: `2000 Gold Pieces`. Empty for 130 purchases with no currency cost. |
| `item_cost` | The items it costs, as text: `25 x Copper Bar`. |
| `gives_items` | The items it gives. Empty when it gives none. |
| `bonuses` | How many bonuses it grants. The bonuses themselves are in [`modifiers`](#modifiers). |
| `buy_limit` | The game's `DefaultBuyLimit` value for the purchase. |
| `listed_in_shop` | 1 if one of the game's lists includes the purchase, 0 if none does (38 purchases). |
| `found_at` | Where the purchase is in the game's data file. |

### `skill_unlocks`

One row for each level requirement in the game's data.

| Column | Meaning |
| --- | --- |
| `skill` | The skill whose level is needed. |
| `level` | The level needed. |
| `unlocks` | The name of the thing that needs it. |
| `kind` | The game's type name for that thing. |
| `belongs_to` | The skill or system that thing is part of. Empty when it is part of none. |
| `requirement_field` | Which list in the data the requirement is in. Usually `Requirements` or `UnlockRequirements`; others such as `DisplayRequirements` mean something narrower than "unlocks". |
| `found_at` | Where the requirement is in the game's data file. |

## Example queries

Each of these was run against the database. The output shown is real.

**1. How do I get a Rune Sword?**

```sql
SELECT item, way, source, skill, level_required,
       round(chance_per_action, 3) AS chance
FROM how_to_get
WHERE item = 'Rune Sword';
```

```
item        way      source           skill     level_required  chance
Rune Sword  Recipes  Rune Sword       Smithing  58              1.0
Rune Sword  Combat   Phantasm Knight  Combat                    0.149
```

**2. What does Phantasm Knight drop?**

```sql
SELECT item, qty_min, qty_max, round(chance_per_kill * 100, 1) AS percent
FROM monster_drops
WHERE monster = 'Phantasm Knight'
ORDER BY chance_per_kill DESC;
```

```
item              qty_min  qty_max  percent
Magic Dust        1.0      1.0      100.0
Rune Sword        1.0      1.0      14.9
Rune Defender     1.0      1.0      12.4
Attuned Essence   25.0     100.0    12.4
Gold Ruby Ring    1.0      1.0      9.9
Gold Ruby Amulet  1.0      1.0      7.4
Rune Platelegs    1.0      1.0      2.5
Phantasm Sword    1.0      1.0      0.5
```

**3. What can I smith first?**

```sql
SELECT recipe, level_required, experience, seconds, ingredients
FROM recipe_book
WHERE skill = 'Smithing' AND level_required IS NOT NULL
ORDER BY level_required, recipe
LIMIT 5;
```

```
recipe           level_required  experience  seconds  ingredients
Stone Arrowtips  1               3.0         2.0      2 x Stone
Stone Sword      1               6.0         2.0      2 x Stone
Molten Glass     2               2.0         2.5      1 x Bucket of Sand
Stone Boots      2               9.0         2.0      3 x Stone
Stone Gloves     2               9.0         2.0      3 x Stone
```

**4. Which shop purchases need a Mining level?**

```sql
SELECT level, unlocks, kind, belongs_to
FROM skill_unlocks
WHERE skill = 'Mining' AND belongs_to = 'Shop'
ORDER BY level, unlocks
LIMIT 4;
```

```
level  unlocks                kind          belongs_to
5      Copper Pickaxe         ShopPurchase  Shop
5      Copper Pickaxe Head    ShopPurchase  Shop
5      Wooden Pickaxe Handle  ShopPurchase  Shop
10     Basic Pickaxe Binding  ShopPurchase  Shop
```

## How to tell copied facts from worked-out ones

The database keeps two kinds of information apart: values **copied** from the game's
data file, and values the explorer **worked out** from them. These columns are how you
tell which is which.

### Where a fact was read from

| Column | Meaning |
| --- | --- |
| `source_file_id` | Which file the row came from. It points at a row in `source_files`: 1 is the game's data file, 2 the game's English text catalog (`game_text` only). |
| `json_path` | The exact location inside that file. The file is in a format called JSON, and a path is like an address in it. `$.Objects.Enemy[96].Drops.ItemTables[0].Table[0].Item` reads as: the `Objects` section, the `Enemy` list, entry number 96 (counting from 0), its `Drops`, the first item table, the first entry, the `Item` field. |

Almost every table has both columns. The readable views show `json_path` under the name
`found_at`. A copy of the file is saved as `data/extracted/MelvorBase.json` when you
build, so you can follow a path yourself. The tests do exactly that for every row (see
[How it works](how-it-works.md#tests)).

### Where the explorer worked something out

| Column | In table | Meaning |
| --- | --- | --- |
| `entity_basis` | `objects` | How "part of" was decided for this object. `EntityConfig membership` means the game lists the object under that skill or system directly (6,570 objects). A value starting with `inferred:` (1,598), `derived:` (408) or `loader rule:` (180) means the explorer worked it out. Empty means the object is part of nothing (2,192). |
| `description_basis` | `modifiers` | Where a bonus's sentence comes from. Always one of the game's own template lists, named in the value. Empty when there is no sentence. |
| `chance_estimate` | `item_sources` | The explorer's estimate of the chance per action, from 0 to 1. Empty when a piece is missing. |
| `chance_basis` | `item_sources` | A sentence listing the pieces multiplied to get `chance_estimate`, or the reason it is empty. Never empty. |
| `derived_from_table`, `derived_from_id` | `skill_links` | The table and row a cross-skill link was worked out from. Every link has both. |

The pieces behind `chance_estimate` are kept beside it, exactly as the file gives them:
`chance`, `weight` and `weight_share` in `item_sources`, and `roll_chance` in
`drop_tables`. For Rune Sword from Phantasm Knight: weight 30 of a total 121 gives a
share of 0.248; the list's roll chance is 0.6; 0.248 × 0.6 = 0.149.

The values `chance_basis` takes, with the number of rows for each:

| `chance_basis` | Rows |
| --- | --- |
| entry Chance | 1,305 |
| share of the list's total Weight × the list's roll chance (Chance) | 686 |
| listed without a chance or weight, so treated as always given | 641 |
| share of the list's total Weight × the list's roll chance (BaseCommonLootChance) | 363 |
| share of the list's total Weight × one roll per container opened (assumed: the file gives no roll chance) | 320 |
| share of the list's total Weight × the list's roll chance (BaseRareLootChance) | 111 |
| share of the list's total Weight × the list's roll chance (FishChance) | 38 |
| share of the list's total Weight only; the file gives no roll chance for this list | 38 (no estimate) |
| 1 − FishChance (assumed: the junk item is caught whenever the fish roll fails) | 24 |
| share of the list's total Weight × the list's roll chance (CollectableWeight / (BonusXpWeight + BonusSaleValueWeight + CollectableWeight)) | 20 |
| the file gives Chance = 2, which is not a probability; shown as written | 1 (no estimate) |

The name in brackets is the field in the game's data file that holds the roll chance.

## All tables and views

Readable views (described above):

| Name | Purpose | Rows |
| --- | --- | --- |
| `how_to_get` | Every source of every item, in plain columns. | 3,547 |
| `monster_drops` | Monster drops with estimated chance. | 794 |
| `recipe_book` | Recipes with ingredients and products as text. | 1,155 |
| `shop_catalogue` | Shop purchases with price and contents as text. | 499 |
| `skill_unlocks` | Level requirements with names. | 3,415 |

Where the data came from:

| Name | Purpose | Rows |
| --- | --- | --- |
| `meta` | Facts about this build: game folder, game file date, when it was built. | 13 |
| `source_files` | The files the data was read from, with their checksums: the data file and the text catalog. | 2 |
| `game_text` | The game's own goal and condition sentences (templates) from its English text catalog. | 327 |
| `goal_templates` | The explorer's mapping of goal and condition types to the game's template classes. | 67 |

The game's objects:

| Name | Purpose | Rows |
| --- | --- | --- |
| `objects` | Every object in the game's data, of every type, with its original data. | 10,948 |
| `entities` | The game's skills and systems (Smithing, Combat, Shop, Bank …). | 33 |
| `skills` (view) | The entities that are skills. | 25 |
| `entity_members` | Which entity's lists include which object. | 8,525 |
| `items` | Extra columns for items. | 1,811 |
| `monsters` | Extra columns for monsters. | 192 |
| `recipes` | Extra columns for recipes. | 1,155 |
| `shop_purchases` | Extra columns for shop purchases. | 499 |

How objects relate:

| Name | Purpose | Rows |
| --- | --- | --- |
| `item_sources` | Every place an item is produced. | 3,547 |
| `drop_tables` | Every list of possible rewards, with its roll chance and total weight. | 801 |
| `drop_table_entries` (view) | The `item_sources` rows that are part of a list. | 2,217 |
| `item_uses` | Every place an item is spent, required or otherwise mentioned. | 5,211 |
| `currency_amounts` | Every currency amount: prices, sale values, rewards. | 2,698 |
| `requirements` | Every requirement on any object. | 4,652 |
| `modifiers` | Every bonus an object grants. | 2,598 |
| `edges` | Every reference from one object to another. | 36,918 |
| `entity_refs` | Every reference from an object to an entity. | 12,288 |
| `unresolved_refs` | References that could not be matched to one object. | 144 |
| `skill_links` | Worked-out links between skills. | 13,948 |
| `relations` | The kinds of tag: label, target kind, unit, origin and basis of each. See [the tags table](tags.md). | 68 |
| `tags` | One row per thing, relation and target: memberships the pages are made from, read from the tables above or from the explorer's rules. See [the tags table](tags.md). | 67,926 |

Search:

| Name | Purpose | Rows |
| --- | --- | --- |
| `objects_fts` | The search index over object names, ids, types and descriptions. | 10,948 |

SQLite also creates four helper tables for the search index, named `objects_fts_config`,
`objects_fts_data`, `objects_fts_docsize` and `objects_fts_idx`. Ignore them.

## Columns, table by table

Two words used throughout:

- An **object** is one thing in the game's data: an item, a monster, a recipe, a quest.
  Each has a row in `objects` and a number, `uid`. Columns ending in `_uid` hold that
  number and point at a row in `objects`.
- An **entity** is one of the game's skills or systems. Its id looks like
  `MelvorBase:Smithing`. Columns named `entity`, `from_entity`, `to_entity` and
  `target_entity` hold such an id.

`source_file_id` and `json_path` mean the same in every table (see
[above](#where-a-fact-was-read-from)) and are not repeated in each list.

### `meta`

| Column | Meaning |
| --- | --- |
| `key` | The name of a fact about the build. |
| `value` | Its value, as text. |

The keys are: `game`, `game_dir`, `executable`, `executable_size`, `executable_mtime`
(when the game file was last changed), `godot_version`, `data_namespace`,
`data_package`, `data_package_sha256`, `built_at`, `sourcing_rule`,
`task_goal_types_without_phrase` (Mastery Guild goal types the explorer has no short
phrase for, with a count of each; empty in the current build) and
`unclassified_item_paths` (a list used by the Data quality page).

### `source_files`

| Column | Meaning |
| --- | --- |
| `id` | The number other tables use in `source_file_id`. |
| `archive_path` | The file's name inside the game: `res://Data/Packages/MelvorBase.json`, or `res://Locale/en_GB.po` for the text catalog. |
| `container` | The file on disk that holds it: the full path of `Melvor2.exe`. |
| `container_kind` | What kind of holder that is. |
| `byte_offset` | How far into the container the file starts, in bytes. |
| `size` | The file's size in bytes. |
| `sha256` | A checksum of the file. It changes whenever the game's data changes. |
| `origin` | Always `Melvor Idle 2 game install (read-only)`. |

### `game_text`

The game's own sentences for goals and conditions, read from its English text catalog
(`res://Locale/en_GB.po` inside `Melvor2.exe`). One row per entry and source file that uses it.

| Column | Meaning |
| --- | --- |
| `source_path` | The game's source file that uses the text, as the catalog names it: `Entities/Combat/Goals/ActiveKillEnemyGoal.cs.uid`. |
| `class` | The class that file defines: `ActiveKillEnemyGoal`. |
| `comment` | The catalog's note for translators, where it has one. |
| `msgctxt`, `msgid` | The text's context and the text as the game's code holds it. |
| `msgstr` | The English text: a template with markup (`[b]`, `[color=…]`, `[img]…[/img]`) and places (`{Current:N0}`, `{EnemyName}`). |
| `placeholders` | The names of the places, as a JSON list. |
| `origin`, `basis` | Always `game`, and where the text was read from. |

### `goal_templates`

Which class of `game_text` the explorer matched to each goal and condition type, and how a
template is chosen. Origin always `explorer`.

| Column | Meaning |
| --- | --- |
| `kind`, `type` | `goal` or `condition`, and the type as the game's data names it: `CombatKillEnemy`. |
| `class` | The matched class, empty where no class matches the type by name. |
| `definition` | Which data fields fill which places, as JSON (`m2db/goaltext.py`). |
| `templates` | How many `game_text` rows the class has. |
| `basis` | The rule: matched by class name and by which fields the goal has; the game's own choice is in its code. |

### `objects`

One row for every object in the game's data.

| Column | Meaning |
| --- | --- |
| `uid` | The explorer's own number for the object. It can change between builds. |
| `type` | The game's type name: `Item`, `Enemy`, `ArtisanRecipe`, `Quest` … There are 130 types. |
| `id` | The game's id for the object, for example `RuneSword`. Unique within a type but not across types: the item and the recipe are both `RuneSword`. |
| `ref` | The id as the game writes it when one object points at another: `MelvorBase:RuneSword`. |
| `name` | The game's display name. If the game gives none, the id is used. |
| `name_is_id` | 0 when `name` is the game's display name. 1 when the game gives none and `name` is only the id. 2 when the loader composed the name because the game gives none: an item upgrade is named after the item it produces, and a Mastery Guild task after its goal. |
| `description` | The game's description text, where it has one. |
| `icon` | The game's path to the object's picture, where it has one. |
| `entity` | The skill or system the object is part of. Empty for 2,192 objects, including every item. |
| `entity_basis` | How `entity` was decided. See [above](#where-the-explorer-worked-something-out). |
| `about_entity` | For navigation entries only: the skill or system the entry leads to. |
| `registered` | 1 if at least one entity's list names the object directly, 0 if none does (2,580 objects). |
| `in_game` | 1 if the object is named by an entity's list, or is referred to by an object that is in the game (a combat area listing a monster, a course listing its paths). 0 for 791 objects; the web pages call those "not listed in the game". |
| `in_game_basis` | Why `in_game` is 1: `named in an EntityConfig list`, or `derived: referred to by an object that is in the game`. Empty when `in_game` is 0. |
| `json` | The object's complete original data, as JSON text. |

### `entities`

| Column | Meaning |
| --- | --- |
| `id` | The entity's id, for example `MelvorBase:Smithing`. |
| `name` | Its name. For a skill this is the display name from the skill's navigation entry; otherwise the id without its prefix. |
| `is_skill` | 1 for the 25 skills, 0 for the other 8 (Bank, Combat, Shop, Quests and so on). |
| `config_keys` | The names of the lists the game keeps for this entity, as a JSON list. |

The view `skills` has the same columns and only the rows where `is_skill` is 1.

### `entity_members`

One row each time an entity's list includes an object.

| Column | Meaning |
| --- | --- |
| `entity` | The entity. |
| `list_key` | The name of the list, for example `Recipes` or `MasteryGuildTasks`. |
| `object_uid` | The object listed. |
| `priority` | The entry's `Priority` value in the game's data. |

### `items`

| Column | Meaning |
| --- | --- |
| `object_uid` | The item. |
| `sells_for_currency` | The currency the item sells for, as a ref such as `MelvorBase:GoldPieces`. |
| `sells_for_quantity` | How much it sells for. |
| `capabilities` | What the item can do, as a JSON list of the game's capability names, for example `["Equipment", "Weapon"]`. |
| `ignore_completion` | 1 if the game's data sets `IgnoreCompletion` on the item. |

### `monsters`

| Column | Meaning |
| --- | --- |
| `object_uid` | The monster. |
| `levels` | Its combat levels, as JSON: `{"Hitpoints": 61, "Attack": 76, ...}`. |
| `damage_type` | Its damage type, as a ref. |
| `element` | Its element, as a ref. |

### `recipes`

| Column | Meaning |
| --- | --- |
| `object_uid` | The recipe. |
| `recipe_type` | The game's type name. Every type whose name ends in `Recipe` is included. |
| `skill` | The entity the recipe is part of (the same value as `objects.entity`). |
| `category` | The recipe's `Category` in the game's data, or its `Location` if it has no category. A ref. |
| `subcategory` | Its `Subcategory`, as a ref. |
| `base_experience` | The game's base experience value for one action. |
| `base_interval` | The game's base time for one action, in milliseconds. |
| `level_required` | The highest level of its own skill in the recipe's `Requirements`. |

### `shop_purchases`

| Column | Meaning |
| --- | --- |
| `object_uid` | The purchase. |
| `category` | The shop category, as a ref. A purchase names only its subcategory; the category is read from that subcategory's own `Category` field. |
| `subcategory` | The shop section, as a ref. |
| `default_buy_limit` | The game's `DefaultBuyLimit` value. |
| `allow_bulk` | 1 if the game's data sets `AllowBulkPurchase`. |

### `drop_tables`

One row for each list of possible rewards, such as a monster's drops or a container's
contents.

| Column | Meaning |
| --- | --- |
| `id` | The list's number. |
| `owner_uid` | The object the list is part of. |
| `label` | Where the list sits inside its owner, for example `Drops.ItemTables[].Table[]`. |
| `kind` | `weighted` if entries have weights (one entry is picked per roll), `fixed` if they do not. |
| `roll_chance` | The chance the list is rolled at all, where the file gives one. |
| `roll_chance_field` | The name of the field in the game's data that `roll_chance` was read from. |
| `total_weight` | The sum of all entries' weights, for weighted lists. |

### `item_sources`

One row each time an object produces an item.

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `item_uid` | The item produced. |
| `source_uid` | The object that produces it. |
| `method` | The category, decided by the type of the source. See the list below. |
| `detail` | Where inside the source the item is named, with list positions removed: `Products[].Item`. |
| `qty_min`, `qty_max` | The smallest and largest quantity. Equal when the file gives one quantity. |
| `chance` | The entry's own `Chance` value in the file, where it has one. |
| `weight` | The entry's `Weight` in a weighted list. |
| `weight_share` | `weight` divided by the list's total weight. |
| `chance_estimate` | The explorer's estimate of the chance per action. See [above](#where-the-explorer-worked-something-out). |
| `chance_basis` | How it was worked out. |
| `drop_table_id` | The list the entry is in, if any. Points at `drop_tables.id`. |

The values of `method`:

| `method` | Meaning | Category on the web pages | Rows |
| --- | --- | --- | --- |
| `craft` | Made with a recipe that uses ingredients. | Recipes (1,013); Farming when the recipe is a crop (49) | 1,062 |
| `upgrade` | Upgraded from another item. | Upgrading | 124 |
| `skill_action` | Given by a skill action with no item ingredients. | Gathering (421); Thieving (512); Ranching (47) | 980 |
| `monster_drop` | Dropped by a monster. | Combat | 794 |
| `dungeon_reward` | Given for completing a dungeon. | Dungeon rewards, shown under Combat | 14 |
| `shop` | Included in a shop purchase. | Shop | 167 |
| `open_container` | Found inside another item. | Containers | 325 |
| `quest_reward` | Given by a quest. | Quest rewards | 52 |
| `reward_mode` | Given by a skill's reward mode. | Skill reward modes | 22 |
| `event` | Given by a random event. | Random events | 7 |

The view `drop_table_entries` shows the rows that have a `drop_table_id`, with the
columns `drop_table_id`, `item_uid`, `qty_min`, `qty_max`, `weight`, `weight_share`,
`chance`, `source_file_id` and `json_path`.

### `item_uses`

One row each time an object mentions an item without producing it.

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `item_uid` | The item. |
| `object_uid` | The object that mentions it. |
| `role` | `consume` (the item is under a cost or ingredients field; 3,761 rows), `requirement` (the item is named in a requirement; 200 rows) or `reference` (anything else; 1,250 rows). |
| `detail` | Where inside the object the item is named: `Ingredients.Items[].Item`. |
| `quantity` | How many, where the file gives a quantity. |

### `currency_amounts`

One row for each amount of currency in the game's data.

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `object_uid` | The object the amount is part of. |
| `role` | `produce` (the object gives the currency, including an item's sale value; 2,054 rows), `consume` (the object costs it; 643 rows) or `reference` (1 row). |
| `detail` | Where inside the object the amount is: `SellsFor`. |
| `currency_uid` | The currency. |
| `qty_min`, `qty_max` | The smallest and largest amount. |

### `requirements`

One row for each requirement on any object.

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `object_uid` | The object that has the requirement. |
| `field` | The name of the list the requirement is in: `Requirements`, `UnlockRequirements`, `DisplayRequirements` and others. |
| `type` | The game's requirement type: `Level` (3,415 rows), `ShopPurchase`, `MasteryGuildRank`, `QuestComplete` and others. |
| `entity` | The skill or system the requirement is about, where it names one. |
| `level` | The level needed, for level requirements. |
| `target_uid` | The object the requirement names (a purchase, a quest, a monster), where it names one. |
| `value` | The number needed, where the requirement gives a value, amount, count or quantity. |
| `is_or` | 1 if the game's data marks the requirement `IsOr`. |
| `data` | The requirement's complete original data, as JSON text. |

### `modifiers`

One row for each bonus an object grants. *Modifier* is the game data's word; the web
pages say "bonus".

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `object_uid` | The object that grants the bonus. |
| `scope` | `component` (the bonus applies to one skill or system; 2,584 rows) or `global` (14 rows). |
| `stats_type` | The game's name for the group of statistics the bonus changes. |
| `stat_name` | The game's name for the statistic changed. |
| `value` | The size of the bonus, as the file gives it. 0.02 means 2% where the statistic is a percentage. |
| `target_entity` | The skill or system the bonus applies to. |
| `context` | The bonus's conditions in the game's data (a category, an item, an effect), as JSON text. |
| `description` | The sentence for the bonus, for example `+2% Input Preservation chance in Herblore`. Filled in from the game's own templates. Empty for 5 rows where no template matches. |
| `description_basis` | Which of the game's template lists the sentence came from. |
| `description_parts` | The same sentence split into pieces, as JSON text, so the web pages can turn each skill, item or other name in it into a link. Empty when the sentence names nothing. |

### `edges`

One row each time one object points at another. This is what the graph draws.

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `src_uid` | The object doing the pointing. |
| `dst_uid` | The object pointed at. |
| `rel` | The name of the field holding the reference: `Item`, `Currency`, `Enemies` … |
| `path` | Where the field sits inside the object, with list positions removed. |

### `entity_refs`

One row each time an object points at an entity instead of another object.

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `src_uid` | The object doing the pointing. |
| `entity` | The entity pointed at. |
| `path` | Where the reference sits inside the object. |

### `unresolved_refs`

References the build could not match to exactly one object. They are recorded here
instead of being guessed. See
[how references are resolved](how-it-works.md#how-references-are-resolved).

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `src_uid` | The object holding the reference. Empty for the 6 that are in an entity's list instead of in an object. |
| `value` | The reference as written, for example `MelvorBase:GlowingDepths`. |
| `rel` | The name of the field holding it. |
| `path` | Where the field sits. |
| `candidates` | The types that have an object with this id, separated by commas. |
| `reason` | Why it was not matched. |

### `skill_links`

Links between skills, worked out by the build. See
[how cross-skill links are derived](how-it-works.md#how-cross-skill-links-are-derived).

| Column | Meaning |
| --- | --- |
| `id` | The row's number. |
| `from_entity` | The skill or system that supplies or gates. |
| `to_entity` | The skill or system that receives or is gated. Empty for 765 rows where the object involved is part of none. |
| `kind` | `level_requirement` (3,416 rows), `object_requirement` (1,081), `modifier` (1,211) or `item_flow` (8,240). |
| `object_uid` | The object the link is about: the one with the requirement, the one granting the bonus, or the one spending the item. |
| `via_uid` | For `item_flow`, the item that moves. For `object_requirement`, the object required, where there is one. |
| `detail` | A short description: the requirement, the bonus sentence, or where the item is spent. |
| `derived_from_table` | The table the link was worked out from: `requirements`, `modifiers` or `item_uses`. |
| `derived_from_id` | The `id` of the row in that table. |

### `relations` and `tags`

The tags table and its relations are described, with every relation, in
[the tags table](tags.md).

### `objects_fts`

The search index. It holds the words of each object's `name`, `id` (split into words,
so `RuneSword` is found by "rune sword"), `type` and `description`. It stores no
readable text of its own, so join it to `objects` on `objects_fts.rowid = objects.uid`:

```sql
SELECT o.type, o.name
FROM objects_fts f JOIN objects o ON o.uid = f.rowid
WHERE objects_fts MATCH '"phantasm"*'
ORDER BY o.type, o.name
LIMIT 5;
```

```
type    name
Attack  Phantasm Guard
Attack  Phantasm Strike
Enemy   Phantasm Guardian
Enemy   Phantasm Knight
Enemy   Phantasm Orb
```
