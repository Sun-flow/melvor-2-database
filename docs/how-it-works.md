# How it works

For developers who want to extend or debug the explorer. Players should read
[Using the explorer](using-the-explorer.md) instead. Table and column meanings are in
the [data dictionary](data-dictionary.md).

Counts on this page are from the game build read on 2026-11-29.

## Layout

| Path | Role |
| --- | --- |
| `m2db/pck.py` | Finds the game install and reads one file out of the game executable. |
| `m2db/build.py` | Loads that file into SQLite. `SCHEMA` holds every table and view; `Loader` holds the rules. |
| `m2db/tags.py` | Writes the `relations`, `tags`, `tag_details`, `vocab` and `facts` tables at the end of the build: which things belong to which group, list or target, with where each row was read from. See [the tags table](tags.md). |
| `m2db/reqs.py` | Reads a requirement as data, and in words, from its tag and its relation's metadata, loaded once per database. |
| `m2db/goals.py` | Tags quest and Mastery Guild goals and their conditions, and reads them back as data beside their words. |
| `m2db/figures.py` | Tags combat stats, ratings, monster levels, healing, experience and time. |
| `m2db/query.py` | `select()` over the tags table, and the columnar `tags.json` the export writes for a query page. |
| `m2db/views.py` | Page definitions over the tags (the first: `BOOSTS`) and the column builders they name; their rows are read through `query.select`. |
| `m2db/tagsdoc.py` | Writes `docs/tags.md` from the `relations` table, the definitions in `m2db/views.py` and examples read from the database. |
| `m2db/export.py` | Writes every page's JSON to `data/export/` for the static site, with `relations.json` (relations, vocab, facts) and `tags.json` (every tag in columns). |
| `m2db/labels.py` | Plain-language labels and the glossary. The explorer's own wording, no game facts. |
| `m2db/termmap.py` | Writes `docs/term-map.md` from the labels and the requirement phrases. |
| `m2db/server.py` | Read-only HTTP server: the JSON API and the static files. |
| `m2db/exportdiff.py` | Compares two export folders file by file (keys sorted), to prove a change left every page alone. |
| `web/` | The front end. Plain HTML, CSS and JavaScript. No build step, no external requests. |
| `tests/` | Checks that the database agrees with the data file. |
| `data/` | Output, git-ignored: `melvor2.db` and `extracted/MelvorBase.json`. |

Only the Python standard library is used.

## The sourcing rule, in code terms

Game facts come only from the Melvor Idle 2 install. The rule limits where facts come
from. It does not stop the explorer relabelling, grouping, summarising, estimating or
drawing them. The code keeps the two apart:

- Every copied row carries `source_file_id` and `json_path`.
- Every derived value has a column that says how it was derived: `objects.entity_basis`,
  `modifiers.description_basis`, `item_sources.chance_basis`,
  `skill_links.derived_from_table` / `derived_from_id`.
- Labels and glossary text live in `m2db/labels.py`, apart from the data, and each
  glossary entry has a `basis` saying whose wording it is.
- Where the file is ambiguous the loader records the ambiguity (`unresolved_refs`)
  and does not pick.

When you add a feature, keep to this: do not hard-code a fact about the game, and give
any new derived column a basis.

## Where the data lives in the game

Melvor Idle 2 is a Godot 4 game written in C#. Godot packs a game's files into an
archive called a PCK. Here the PCK is embedded in `Melvor2.exe` itself, in a section of
the executable named `pck`.

`m2db/pck.py` does three things:

1. `find_game_dir` locates the install. It tries, in order: the `--game-dir` argument,
   the `MELVOR2_DIR` environment variable, then `steamapps/common/Melvor Idle 2` under
   each Steam library. Libraries are found by reading `libraryfolders.vdf` in the usual
   Steam locations on Windows, Linux and macOS. A folder counts only if it contains
   `Melvor2.exe`.
2. `read_index` reads the executable's section table (it is a Windows PE file), finds
   the `pck` section, checks the `GDPC` magic bytes, and reads the archive's directory:
   each file's path, byte offset, size and flags. It needs PCK format 3 or later and
   stops if the directory is encrypted.
3. `read_file` reads one file's bytes at its offset.

The executable is opened in read-only binary mode. Nothing is written next to it.

Only one file is read: `Data/Packages/MelvorBase.json` (about 15 MB). It has two parts
the loader uses heavily:

- `Objects`: a map from type name to a list of objects. There are 130 types and 10,948
  objects.
- `EntityConfig`: for each entity (a skill or a system such as the Shop), named lists
  of the objects that belong to it.

It also holds `ComponentModifierDescriptions` and `GlobalModifierDescriptions`, the
game's own text templates for bonuses.

## The build pipeline

`python -m m2db.build [--game-dir DIR] [--db data/melvor2.db]` runs `build()`:

1. Find the game and read the PCK index.
2. Read `MelvorBase.json`, take its SHA-256, parse it.
3. Save a copy to `data/extracted/MelvorBase.json`. The tests read this copy.
4. Create a new database at `<db>.tmp` and run `SCHEMA`.
5. Record the file in `source_files` (path, container, byte offset, size, checksum).
6. Run the `Loader` passes, in this order:
   1. `build_templates`: index the game's bonus text templates.
   2. `load_objects`: one row per object. Name, description and icon are read from
      the object; the whole object is kept as JSON.
   3. `load_entities`: read `EntityConfig`, record list membership, assign first
      owners, mark which entities are skills.
   4. `collect_path_values`: for each (object type, path), note which types could
      satisfy every reference seen at that path. Used to break ties later.
   5. `process`: walk every object once. This one walk produces requirements,
      modifiers, currency amounts, edges, entity references, unresolved references,
      item sources, drop tables and item uses.
   6. `infer_owners`: assign owners to objects that got none in step 3.
   7. `typed_tables`: fill `items`, `monsters`, `recipes`, `shop_purchases`.
   8. `skill_links`: derive the cross-skill links.
7. Insert everything, fill the search index, commit, `VACUUM`.
8. Delete the old database and rename the `.tmp` file into place.
9. Print a row count per table and the number of items with no source.

Step 8 is why the build fails on Windows while the server is running: the old file
cannot be deleted while another process has it open. Stop the server first. A failed
build leaves `<db>.tmp` behind; the next build removes it.

## How references are resolved

Objects point at each other with strings of the form `MelvorBase:<Id>`. The id alone is
not enough to find the target, because ids are unique only within a type. `RuneSword`
is both an `Item` and an `ArtisanRecipe`.

`Loader.resolve` decides which object a reference means:

1. If no object of any type has the id, it is not a data object. It is recorded as
   unresolved unless it names an entity.
2. If the field's name is one that always holds an item (`Item`, `Items`, `RootItems`,
   `UpgradedItem`, `JunkItem`, `PreferredBait`, `Rune`, `BarItem`, `StorageItems`) and
   an item has the id, it is that item.
3. If exactly one type has the id, it is that object.
4. Otherwise each candidate type is scored:
   - +4 if the type name equals the field name; else +3 if one ends with the other;
     else +1 if their last words match;
   - +2 if every reference at this same path, across all objects of the source type,
     could be this type;
   - +2 if the candidate belongs to the entity in whose context the reference appears.

   The highest score wins.

A reference is **left unresolved** when no candidate scores above zero, or when the top
score is tied. It then goes to `unresolved_refs` with the candidate types and the
reason. It gets no edge and feeds nothing downstream.

Other cases:

- Strings under the keys `Type`, `StatsType`, `Statistic`, `Stat`, `Key`, `Name` and
  `StatGroup` name things defined in the game's code, not data objects. They are
  skipped.
- A reference under an `Entity` or `Entities` key that names a known entity goes to
  `entity_refs`.
- Entries in `EntityConfig` lists are resolved per list: the loader works out the one
  type that every id in the list could be, using the list's name to break ties. In a
  list that mixes types, an id that exists in only one type is still matched. An entry
  that still fits several types is recorded as unresolved.

Current result: 36,918 edges and 144 unresolved references. Of the 144, 137 are
"ambiguous: id exists in several object types", 6 are "mixed list and this id exists in
several object types", and 1 is "no data object has this id".

## How ownership is assigned

"Part of" is `objects.entity`. The pages show it as "Used in" in Uses tables and as
"Skill" in Acquisition tables. `objects.entity_basis` says how it was decided.

| `entity_basis` | Rule | Objects |
| --- | --- | --- |
| `EntityConfig membership` | The object is in the lists of exactly one entity. Stated by the game. | 6,570 |
| `inferred: only referenced by objects of this entity` | The object is in no list, and every owned object that points at it has the same owner. Repeated up to three times so that ownership spreads along chains. | 1,598 |
| `derived: …` | The object still has no owner, and its own data settles it. A recipe takes the skill of its only level requirement. A Mastery Guild task takes the skill its id starts with. Any other object takes the owner that every other object of its type has, when there is exactly one. | 408 |
| `loader rule: every <Type> is combat data` | The object still has no owner and its type is `Enemy`, `Dungeon`, `CombatArea`, `Attack` or `CombatPassive`. It is assigned to Combat. | 180 |
| (empty) | No owner. | 2,192 |

Every row after the first is an inference, and the Data quality page counts them
separately.

Six types never get an owner, because they are shared across skills: `Item`,
`Currency`, `CombatStat`, `Element`, `DamageType`, `CombatStyle`. That accounts for
most of the 2,192. An object listed by more than one entity also gets no owner
(8 objects).

`objects.registered` is separate from ownership. It is 1 when any entity's list
names the object. `objects.in_game` widens that: starting from the registered objects,
the loader follows references outward, so a monster named by a registered combat area
counts as in the game even though no list names the monster itself. `in_game_basis`
records which of the two applied. The web pages use `in_game` for "not listed in the
game"; the API's object summaries return it as `registered` and the raw flag as
`registered_directly`.

Navigation objects (types ending in `NavigationOption`) get `about_entity`: the entity
they lead to. A skill navigation option is also what marks an entity as a skill and
supplies its display name.

## How item sources and uses are classified

When the walk reaches a reference to an item, `classify_item_role` looks at the names
of the fields on the way down to it:

1. If any field on the path is context for a bonus or a goal (`LocalContext`, `Bonuses`,
   `Modifiers`, `Goal`, `Conditions`, `ConsumesOn` and similar), the role is
   `reference`.
2. Otherwise the nearest enclosing field decides:
   - a name ending in `Requirements` gives `requirement`;
   - a name ending in `Product(s)`, `Reward(s)`, `Provides`, `Drops`, `DropTable`,
     `AlwaysDrops`, `Collectables`, `RandomProductsPerHit` or `RandomProductsPerCut`,
     or the fields `UpgradedItem` and `JunkItem`, gives `produce`;
   - a name ending in `Cost(s)`, `Ingredients`, `Eats` or `Treats` gives `consume`.
3. If nothing matches, the role is `reference`.

One type is handled by name: the `Item` field of an `AstrologyItemEvent` is always
`produce`.

`produce` rows go to `item_sources`. Everything else goes to `item_uses` with its role.

The `method` of a source comes from the type of the producing object (`method_for`):

| Producing object | `method` |
| --- | --- |
| `Enemy` | `monster_drop` |
| `Dungeon` | `dungeon_reward` |
| `Item` | `open_container` |
| `ShopPurchase` | `shop` |
| `Quest` | `quest_reward` |
| `ItemUpgrade` | `upgrade` |
| anything else with item ingredients | `craft` |
| a type with `Event` in its name | `event` |
| a type with `RewardMode` in its name | `reward_mode` |
| anything else | `skill_action` |

`labels.category_of` then turns the method and the source's type into the acquisition
category shown to players. Most methods map to one category. Two are split by source
type: `craft` becomes Farming for a `FarmingRecipe` and Recipes otherwise, and
`skill_action` becomes Thieving for a `ThievingRecipe`, Ranching for a `RanchingAnimal`
and Gathering otherwise. Each category in `labels.CATEGORIES` lists the columns of its
table. The `how_to_get` view repeats the same mapping in SQL, and `labels.use_category`
does the mirror-image job for `item_uses`. [The term map](term-map.md) lists every
category with its native condition.

A produced item that sits in a list of entries becomes part of a `drop_tables` row. The
list is `weighted` if any entry has a `Weight`, otherwise `fixed`. Plain recipe product
lists without weights are not treated as drop tables.

Item references that end up as `reference` without being bonus or goal context are
counted in `meta.unclassified_item_paths`, so that a new game version with a new field
shows up on the Data quality page.

## How the chance estimate is composed

`estimate_chance` produces `item_sources.chance_estimate` and `chance_basis`. It
multiplies only the pieces the file gives:

- the entry's own `Chance`, if it has one;
- the entry's share of its list (`Weight` divided by the list's total weight), if the
  list is weighted;
- the list's roll chance, if the file gives one. It is read from the `Chance` beside
  a `Table`, or from a field on the owning object: `BaseCommonLootChance` for
  `CommonDropTable`, `BaseRareLootChance` for `RareDropTable`, `FishChance` for
  `RandomProducts`.

Special cases:

- **No chance and no weight.** The estimate is 1, with the basis "listed without a
  chance or weight, so treated as always given".
- **Weighted list inside a container, no roll chance.** The estimate is the share
  alone. The basis states the assumption: one roll per container opened.
- **Weighted list elsewhere, no roll chance.** The estimate is **left empty**. A share
  alone would be presented as the full odds, and it is not. The basis says the file
  gives no roll chance for the list. 38 rows are in this state.
- **`JunkItem`.** The estimate is 1 − `FishChance`. The basis states the assumption:
  the junk item is caught whenever the fish roll fails. 24 rows.

The estimate ignores every bonus. It is per roll of the list, so it is the chance per
kill, per action or per open only on the assumption that the list is rolled once each
time.

Worked example, Rune Sword from Phantasm Knight: `Weight` 30 of a total 121, and the
table's `Chance` is 0.6. 30 / 121 × 0.6 = 0.1488. The web pages show "15%" in
the sentence and "15%" in the table.

## How cross-skill links are derived

`Loader.skill_links` builds `skill_links` from three tables. Every row records the
table and row it came from.

An object's *effective entity* is its `about_entity` if it has one, otherwise its
owner.

| `kind` | From table | `from_entity` | `to_entity` |
| --- | --- | --- | --- |
| `level_requirement` | `requirements` (type `Level`) | The skill whose level is needed. | The effective entity of the object that has the requirement. |
| `object_requirement` | `requirements` (other types) | The owner of the required object, or else the entity the requirement names. | The effective entity of the object that has the requirement. |
| `modifier` | `modifiers` | The effective entity of the object granting the bonus. | The entity the bonus applies to. |
| `item_flow` | `item_uses` (role `consume`) | Each entity that owns an object producing the item. | The effective entity of the object spending it. |

Details:

- Items and shop purchases have no owning skill. For a requirement on one of them, the
  link goes to each entity that the object's own bonuses apply to, and `detail` notes
  "gates a bonus that applies here".
- `to_entity` is empty when the object has no effective entity (765 rows).
- A `modifier` link is made only when both ends are known entities.
- `item_flow` is recorded once per (from, to, item, spending object). Where several entities
  produce the item, their rows are written in order of the entity's name, as the skill list
  orders skills, so every build lists them the same way.
- Links from an entity to itself are kept (3,513 rows). The skill graph leaves them
  out.

## API endpoints

`python -m m2db.server [--db data/melvor2.db] [--port 8765]` serves on `127.0.0.1`
only. The `PORT` environment variable also sets the port. The database is opened
read-only. Every endpoint is a `GET` that returns JSON.

| Endpoint | Returns |
| --- | --- |
| `/api/meta` | Build facts, the source file, object counts by type, row counts by table. |
| `/api/labels` | Plain labels for types and methods, the acquisition categories, the use categories, the requirement groups, the list names, the link kinds and the glossary. |
| `/api/search?q=&type=&limit=` | Full-text search over objects. Prefix match on each word. |
| `/api/list?type=&entity=&q=&limit=&offset=` | Objects filtered by type, owner or name. |
| `/api/object/<uid>` | Everything about one object: raw data, requirements, bonuses, what it produces and spends, references in and out. |
| `/api/item/<uid>/guide` | Where an item comes from: its sources grouped by acquisition category, with a headline sentence per category. |
| `/api/item/<uid>/uses` | What an item is used for: the objects that spend, require or mention it, grouped by use category. |
| `/api/item/<uid>/tree?depth=` | The item's sources, then the sources of their ingredients, to a depth of 1 to 4. |
| `/api/skills` | All entities with object counts. |
| `/api/skill/<id>` | One entity: its unlock requirements, its lists, and link counts to and from each other entity. |
| `/api/skill/<id>/links?direction=&other=&kind=&limit=` | The individual `skill_links` rows behind those counts. |
| `/api/skill/<id>/progression` | Unlocks by level: inside the skill, and elsewhere. |
| `/api/graph/skills` | Nodes and edges for the skill graph. |
| `/api/graph?uid=&depth=&limit=` | The neighbourhood of one object in `edges`, to depth 1 or 2. |
| `/api/quality` | The gaps: unknown items, unresolved references, ownership basis, unlisted objects, unclassified item paths, bonuses without text. |

Any other path is served from `web/`.

## Tests

```
python -m unittest discover tests -v
```

Run the build first. The tests are skipped if `data/melvor2.db` or
`data/extracted/MelvorBase.json` is missing.

`tests/test_db.py` checks the database against the data file:

- every object is loaded exactly once, and each type's count matches;
- every stored `json_path` for objects, item sources, item uses, edges, requirements
  and modifiers leads back to the stored value in the file;
- monster drops, recipe products and shop items are recounted directly from the file
  and compared;
- weight shares within each drop table sum to 1;
- there is one source file, it is the game's, and no row lacks a `json_path`;
- every `skill_links` row points at an existing row.

`tests/test_readable.py` checks the plain-language layer:

- every source row has a `chance_basis`, and estimates lie between 0 and 1;
- monster drop estimates are recomputed from the file and compared;
- no estimate is given for a weighted list without a roll chance;
- the readable views exist and have as many rows as the tables under them;
- every type and method has a label;
- the guide endpoint lists each source exactly once and reports Unknown without
  guessing;
- progression levels match the `requirements` table.

## Known limitations

All of these can be confirmed in the code or the current database.

**Data the loader could not settle**

- 144 references are unresolved and produce no edge.
- 18 items have no source in the data and are shown as Unknown.
- 38 item sources have no chance estimate, because the file gives a weight but no roll
  chance for the list. All 38 are in the completion loot of thieving recipes. One more
  has none because the file's own value is not a probability (see below).
- 320 estimates for container contents rest on an assumption (one roll per open).
- 2,580 objects are in no entity list. Whether they are unused is not something the
  data says.
- 313 objects have no display name and no composed one, so their id is shown as the
  name. Item upgrades and Mastery Guild tasks (3,527 objects) have none in the file
  either; the loader names them after the item they produce and after their goal, and
  the pages mark those names as written by the explorer.
- 5 bonuses have no description because no game template matches them.
- 353 item mentions on 5 paths are not classified as a source, a cost or a
  requirement. The largest are `EquipmentSetBonus.Items[]` (168) and
  `ItemUpgrade.RootItems[]` (130).
- 113 bonuses have a `target_entity` of `Placeholder:Placeholder`, which is not an
  entity. They produce no `skill_links` row.

**Things the estimate does not cover**

- Bonuses of any kind are ignored.
- One source has a `Chance` of 2 in the data file (the recipe for Ironsteel
  Platebody). That is not a probability, so its `chance_estimate` is left empty and
  `chance_basis` says why. The value as written stays in `item_sources.chance`.

**Scope**

- Only `MelvorBase.json` is read. Anything the game defines in program code is absent.
  That is one reason an item can be Unknown.
- The typed tables hold only a few columns. `monsters` has levels, damage type and
  element; everything else about a monster is in `objects.json`.

**Level required**

- "Level required" always means the highest level in the object's own skill among its
  `Requirements`, `UnlockRequirements` and `AccessRequirements`. The `how_to_get` view,
  `recipes.level_required` and the API all use that same rule.

**Operation**

- The game is found only through Steam's library folders. Other installs need
  `--game-dir` or `MELVOR2_DIR`.
- On Windows the build cannot replace the database while the server has it open.
- `objects.uid` is assigned in file order and can change when the game updates. Do not
  store uids outside the database.
