# For game designers

How to use the database as a reference while designing your own idle game.

This page only shows **how to ask**. It does not say what the answers mean or whether
the numbers are good design. The data is Melvor Idle 2's, read from your own install;
see [where the information comes from](../README.md#where-the-information-comes-from).

To run the queries, see
[How to run a query](data-dictionary.md#how-to-run-a-query). Column meanings are in the
[data dictionary](data-dictionary.md). Output shown here is real, from the game build
read on 2026-11-29.

## Which table answers which question

| Question | Look in |
| --- | --- |
| How are drop chances spread out? | `monster_drops` (`chance_per_kill`), or `how_to_get` for all source types |
| How many entries do reward lists have, and how are weights shared? | `drop_tables`, `drop_table_entries` (`weight`, `weight_share`) |
| What does a recipe cost, give and take, by level? | `recipe_book` |
| How many things unlock at each level of a skill? | `skill_unlocks` |
| How do skills depend on each other? | `skill_links` |
| What do things cost in the shop, and what do they require? | `shop_catalogue`, `requirements` |
| What kinds of bonus exist, and how large are they? | `modifiers` (`stat_name`, `value`, `description`) |
| How many sources does a typical item have? | `how_to_get`, grouped by `item` |
| What does an item sell for? | `items` (`sells_for_quantity`) |
| What is the complete definition of one object? | `objects.json` |

Two cautions when reading numbers:

- `chance_per_kill` and `chance_per_action` are the explorer's estimates, not values
  stored by the game. `chance_basis` says how each was worked out. They ignore bonuses.
  See [how the estimate is composed](how-it-works.md#how-the-chance-estimate-is-composed).
- `skill_links` is derived by the explorer. Each row names the row it came from in
  `derived_from_table` and `derived_from_id`.

## Example 1: how drop chances are distributed

Count monster drops in bands of estimated chance per kill.

```sql
SELECT CASE WHEN chance_per_kill >= 0.5   THEN '1. 50% or more'
            WHEN chance_per_kill >= 0.1   THEN '2. 10% to 50%'
            WHEN chance_per_kill >= 0.01  THEN '3. 1% to 10%'
            WHEN chance_per_kill >= 0.001 THEN '4. 0.1% to 1%'
            ELSE '5. under 0.1%' END AS band,
       count(*) AS drops
FROM monster_drops
GROUP BY band
ORDER BY band;
```

```
band            drops
1. 50% or more  131
2. 10% to 50%   235
3. 1% to 10%    304
4. 0.1% to 1%   87
5. under 0.1%   37
```

To see the same for one monster, add `WHERE monster = 'Phantasm Knight'`. To see the
raw pieces instead of the estimate, query `drop_tables` for `roll_chance` and
`total_weight`, and `drop_table_entries` for each entry's `weight`.

## Example 2: recipe experience and time by level

Group one skill's recipes into bands of ten levels, with the average experience and
time per action.

```sql
SELECT (level_required / 10) * 10 AS level_band,
       count(*) AS recipes,
       round(avg(experience), 1) AS avg_xp,
       round(avg(seconds), 2) AS avg_seconds,
       round(avg(experience / seconds), 2) AS avg_xp_per_second
FROM recipe_book
WHERE skill = 'Smithing' AND level_required IS NOT NULL
GROUP BY level_band
ORDER BY level_band;
```

```
level_band  recipes  avg_xp  avg_seconds  avg_xp_per_second
0           22       10.9    2.05         5.43
10          20       16.4    2.05         8.18
20          16       47.4    2.03         23.64
30          19       50.9    2.05         25.35
40          19       82.2    2.03         40.99
50          26       137.6   2.04         68.6
60          13       547.2   2.0          273.62
70          23       175.3   2.04         87.24
80          18       761.7   2.03         380.51
90          32       1741.7  2.03         870.17
```

`experience` and `seconds` are the game's base values for one action. For the cost
side, `recipe_book.ingredients` gives the inputs as text. For inputs as rows you can
add up, use `item_uses` where `role = 'consume'`.

## Example 3: how skills feed each other

Count the links into one skill, by where they come from and what kind they are.

```sql
SELECT (SELECT name FROM entities WHERE id = from_entity) AS from_skill,
       kind,
       count(*) AS links
FROM skill_links
WHERE to_entity = 'MelvorBase:Smithing' AND from_entity <> to_entity
GROUP BY from_skill, kind
ORDER BY links DESC
LIMIT 6;
```

```
from_skill  kind       links
Quests      item_flow  143
Combat      item_flow  96
Thieving    item_flow  88
Mining      item_flow  39
Shop        modifier   11
Crafting    item_flow  9
```

The four kinds:

| `kind` | A row means |
| --- | --- |
| `item_flow` | Something owned by `from_entity` produces an item that something in `to_entity` spends. One row per item and spending object. |
| `level_requirement` | Something in `to_entity` needs a level in `from_entity`. |
| `object_requirement` | Something in `to_entity` needs a thing from `from_entity`, such as a purchase or a rank. |
| `modifier` | Something in `from_entity` grants a bonus that applies to `to_entity`. |

Swap `to_entity` and `from_entity` in the query to see what a skill supplies instead of
what it receives. Remove the `WHERE to_entity = ...` condition and group by both ends
to get the whole network, which is what the skill graph in the web pages draws.

To see the individual facts behind a count, select `object_uid`, `via_uid` and `detail`
and join to `objects` for the names:

```sql
SELECT o.name AS spent_by, i.name AS item
FROM skill_links l
JOIN objects o ON o.uid = l.object_uid
JOIN objects i ON i.uid = l.via_uid
WHERE l.kind = 'item_flow'
  AND l.from_entity = 'MelvorBase:Mining'
  AND l.to_entity = 'MelvorBase:Smithing'
ORDER BY o.name, i.name
LIMIT 5;
```

```
spent_by        item
Abyssal Bar     Adamantite Ore
Abyssal Bar     Golden Stardust
Adamantite Bar  Adamantite Ore
Adamantite Bar  Coal
Copper Bar      Copper Ore
```

## Things to check before trusting a number

- **Gaps.** The Data quality page, and
  [Known limitations](how-it-works.md#known-limitations), list what the build could not
  settle: items with no source, sources with no chance estimate, references left
  unmatched.
- **Unlisted objects.** `objects.in_game = 0` marks objects that none of the game's
  lists name and nothing in the game refers to. Decide whether to count them. `shop_catalogue.listed_in_shop` exposes
  the same flag for purchases.
- **Empty levels.** `level_required` is empty where the data gives no level in the
  recipe's own skill. Filter with `IS NOT NULL`, as the examples do.
- **Game updates.** The game is in Early Access. Rebuild after an update and expect the
  numbers to move.
