# Melvor Idle 2 Explorer

A local SQLite database and browser UI for exploring the data that ships inside
**Melvor Idle 2** (the Early Access sequel). It answers "how do I get this item?",
shows what each skill enables in other skills, and draws the relationships as a graph.

## Sourcing rule

Everything in the database comes from the Melvor Idle 2 install on this machine.
Nothing is taken from the original Melvor Idle, its wiki, melvoridle.com, or anywhere
else, even where names match.

- Every row records its source file (`source_file_id`) and the exact location inside
  that file (`json_path`). `tests/test_db.py` re-reads the game file and checks that
  each stored path resolves back to the stored value.
- Anything the loader *derives* rather than copies is labelled in its own column:
  `objects.entity_basis` (ownership), `modifiers.description_basis` (text rendered from
  the game's own template strings), `skill_links.derived_from_*`.
- References the game file does not disambiguate are stored in `unresolved_refs`
  with the reason, not guessed.
- An item with no acquisition source in the game files is shown as **Unknown**.

The game install is opened read-only and never modified. Extracted game data and the
database are written to `data/`, which is git-ignored (it is the game's content, not ours).

## Use

Requires Python 3.10+ and nothing else.

```
python -m m2db.build            # finds the Steam install, extracts, writes data/melvor2.db
python -m m2db.server           # http://127.0.0.1:8765/
python -m unittest discover tests
```

`--game-dir "<folder containing Melvor2.exe>"` (or `MELVOR2_DIR`) overrides auto-detection.
Re-run the build after a game update.

## Where the data lives in the game

Melvor Idle 2 is a Godot 4 / C# game. `Melvor2.exe` carries a Godot PCK archive in a PE
section named `pck`; `m2db/pck.py` reads its index and pulls out one file,
`res://Data/Packages/MelvorBase.json`, which holds every data object and the per-skill
`EntityConfig` lists.

## Database

| Table | Contents |
| --- | --- |
| `source_files`, `meta` | Provenance: executable, archive path, byte offset, SHA-256, build time |
| `entities` / view `skills` | The game's entities (skills, Shop, Combat, Bank, ...) |
| `objects` | Every data object (items, enemies, recipes, ...) with its raw JSON |
| `entity_members` | Which entity lists each object |
| `items`, `monsters`, `recipes`, `shop_purchases` | Typed columns for the main kinds |
| `item_sources` | Every way an item is produced: drops, crafting, shops, gathering, quests, upgrades, containers |
| `drop_tables` / view `drop_table_entries` | Drop lists with roll chance and weight shares |
| `item_uses`, `currency_amounts` | Ingredients, costs, requirements and other item/currency references |
| `requirements` | Unlock requirements on any object |
| `modifiers` | Bonuses an object grants and the entity they apply to |
| `edges`, `entity_refs`, `unresolved_refs` | Every object-to-object reference, for the graph |
| `skill_links` | Derived cross-skill effects (level gates, object gates, bonuses, item flow) |
| `objects_fts` | Full-text search index |

## Layout

- `m2db/pck.py` reads the archive, `m2db/build.py` loads SQLite, `m2db/server.py` serves the API and UI
- `web/` static front end (no build step, no external requests)
- `tests/` database-versus-game-file integrity checks
