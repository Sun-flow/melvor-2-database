"""Write everything the pages need as JSON files, for a site with no server.

Usage:  python -m m2db.export [--db data/melvor2.db] [--out data/export]

The files hold exactly what the local server's API returns, so both read from one set of
functions in m2db.server. The static site (site/) builds its pages from this folder.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time

from . import categories, compare, images, query, reqs, server, overviews, tables, views

TREE_DEPTH = 2
IMAGE_DIR = os.path.join("site", "public", "img")
LINK_LIMIT = 2000


def kebab(text):
    """CamelCase or snake_case to lowercase-kebab-case, for file names and addresses."""
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "-", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def page_paths(rows):
    """One address per thing: <type>/<id>, with the uid appended only if two would clash."""
    taken, paths = {}, {}
    for r in rows:
        path = f"{kebab(r['type'])}/{kebab(r['id'])}"
        if path in taken:
            path = f"{path}-{r['uid']}"
        taken[path] = r["uid"]
        paths[r["uid"]] = path
    return paths


def write(out, rel, data):
    full = os.path.join(out, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    # json.dumps uses the C encoder; json.dump to a file encodes in Python, several times slower.
    with open(full, "w", encoding="utf8") as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def export_images(image_dir):
    """Copy the pictures the data names out of the game's files. {} if the game is not here."""
    exe = (server.q1("SELECT value FROM meta WHERE key='executable'") or {}).get("value")
    if not exe or not os.path.isfile(exe):
        print("  The game's files were not found, so no pictures were copied.")
        return {}
    icons = [r["icon"] for r in server.q("SELECT DISTINCT icon FROM objects WHERE icon IS NOT NULL")]
    found = images.extract(exe, icons, image_dir)
    print(f"  {len(found):,} pictures copied to {image_dir}")
    return found


def skill_icons():
    """{skill id: picture path}, from the game's navigation entries, which name a skill and its icon."""
    found = {}
    for row in server.q("""SELECT json FROM objects WHERE type IN ('LegacySkillNavigationOption', 'SkillNavigationOption')
                           ORDER BY type DESC"""):
        raw = json.loads(row["json"])
        if isinstance(raw.get("Entity"), str) and isinstance(raw.get("Icon"), str):
            found[raw["Entity"]] = raw["Icon"]
    return found


def export_index(out, pictures):
    rows = server.q(f"""SELECT {server.SUMMARY}, o.description, o.name_is_id, o.icon,
                               coalesce(o.about_entity, o.entity) AS activity
                        FROM objects o ORDER BY o.uid""")
    paths = page_paths(rows)
    for r in rows:
        r["path"] = paths[r["uid"]]
        r["image"] = pictures.get(r.pop("icon"))
    write(out, "index.json", rows)
    return rows


def cached(fn):
    """fn with each answer kept: an item's sources and uses are asked for by the comparisons,
    the skill pages' boost tables and the item's own page, and are the same each time."""
    seen = {}

    def get(uid):
        if uid not in seen:
            seen[uid] = fn(uid)
        return seen[uid]
    return get


# Keys whose value is the game's own data, kept exactly as the data has it (nulls included).
RAW_KEYS = ("json",)
# A thing named inside a goal: only what a chip needs.
CHIP_KEYS = ("uid", "name", "type")


def without_nulls(x):
    """x with every dict key whose value is None left out, except inside the game's own data
    (RAW_KEYS). A page reads a missing key as it reads a null."""
    if isinstance(x, dict):
        return {k: (v if k in RAW_KEYS else without_nulls(v)) for k, v in x.items() if v is not None}
    if isinstance(x, list):
        return [without_nulls(v) for v in x]
    return x


def slim_goals(goals):
    """A task's goals with each named thing cut to what its chip needs."""
    def chip(t):
        return {k: t[k] for k in CHIP_KEYS if k in t} if isinstance(t, dict) else t
    for g in goals or []:
        for c in [g] + list(g.get("conditions") or []):
            if c.get("target"):
                c["target"] = chip(c["target"])
            if c.get("named"):
                c["named"] = {k: chip(v) for k, v in c["named"].items()}
    return goals


# What the source tree (Tree.astro, in Data view) shows of a source row, an input and a cost; the
# rest of each row is on the item's own page (its Acquisition, guide).
TREE_SOURCE_KEYS = ("method", "source", "source_entity_name", "qty_min", "qty_max", "chance_estimate", "json_path",
                    "requirements", "locations", "currencies", "inputs")
TREE_INPUT_KEYS = ("quantity", "node")
TREE_COST_KEYS = ("qty_min", "qty_max", "currency_uid", "currency")


def slim_tree(node):
    """An item's source tree with what Tree.astro shows: each source row's TREE_SOURCE_KEYS, and
    each requirement line cut to the fields its pill and its run are drawn from (reqs.drawn)."""
    if node.get("sources"):
        node["sources"] = [{k: s[k] for k in TREE_SOURCE_KEYS if k in s} for s in node["sources"]]
    for s in node.get("sources") or []:
        s["inputs"] = [{k: i[k] for k in TREE_INPUT_KEYS if k in i} for i in s.get("inputs") or []]
        s["currencies"] = [{k: c[k] for k in TREE_COST_KEYS if k in c} for c in s.get("currencies") or []]
        s["requirements"] = [dict({k: v for k, v in line.items() if k == "or_group"}, req=reqs.drawn(line["req"]))
                             for line in s.get("requirements") or []]
        for line in s["requirements"]:
            if line.get("or_group", {}).get("partners"):
                line["or_group"]["partners"] = [reqs.drawn(p) for p in line["or_group"]["partners"]]
        for i in s.get("inputs") or []:
            slim_tree(i.get("node") or {})
    return node


def slim_page(page):
    """What a page file holds, less what the site does not read: null keys, the source file
    (meta.json has every source file, by the object's source_file_id), the goals' full summaries
    and the tree's requirement words."""
    page.pop("source_file", None)
    guild = page.get("guild")
    if isinstance(guild, dict):
        slim_goals(guild.get("goals"))
        for t in guild.get("tasks") or []:
            slim_goals(t.get("goals"))
    if page.get("tree"):
        slim_tree(page["tree"])
    return without_nulls(page)


def export_object(out, row, item_categories, guide=server.api_item_guide, uses=server.api_item_uses):
    uid = row["uid"]
    page = server.api_object(uid)
    page["path"] = row["path"]
    if row["type"] == "Item":
        page["categories"] = item_categories.get(uid, [])
    if row["type"] == "Item":
        page["guide"] = guide(uid)
        page["uses"] = uses(uid)
        page["tree"] = server.item_tree(uid, TREE_DEPTH)
    write(out, f"object/{uid}.json", slim_page(page))


def export_skill(out, entity, group_tables=(), boosts=None):
    eid = entity["id"]
    page = server.api_skill(eid)
    page["progression"] = server.api_skill_progression(eid)
    # The skill's own tables (its prayers, ...) show those things, so they leave "elsewhere".
    page["tables"] = tables.of_skill(group_tables, eid)
    page["boosts"] = (boosts or {}).get(eid)
    page["progression"]["elsewhere"] = tables.without_own(page["progression"]["elsewhere"], page["tables"])
    page["links_out"] = server.api_skill_links(eid, {"direction": "out", "limit": LINK_LIMIT})
    page["links_in"] = server.api_skill_links(eid, {"direction": "in", "limit": LINK_LIMIT})
    write(out, f"skill/{kebab(eid.split(':')[-1])}.json", slim_page(page))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    ap.add_argument("--out", default=os.path.join("data", "export"))
    ap.add_argument("--limit", type=int, default=0, help="export only the first N things (for a quick try)")
    ap.add_argument("--no-images", action="store_true", help="do not copy pictures from the game's files")
    args = ap.parse_args(argv)
    server.DB_PATH = os.path.abspath(args.db).replace("\\", "/")
    if not os.path.isfile(server.DB_PATH):
        sys.exit(f"{server.DB_PATH} not found. Run:  python -m m2db.build")

    started = time.time()
    if os.path.isdir(args.out):
        shutil.rmtree(args.out)
    pictures = {} if args.no_images else export_images(IMAGE_DIR)
    index = export_index(args.out, pictures)
    write(args.out, "meta.json", server.api_meta({}))
    write(args.out, "labels.json", server.api_labels({}))
    write(args.out, "quality.json", server.api_quality({}))
    write(args.out, "graph-skills.json", server.api_graph_skills({}))
    write(args.out, "shop.json", server.api_shop({}))
    write(args.out, "lists.json", overviews.type_lists(server.q))
    # Every page definition and shared column builder, as data, for the site and a later query page.
    write(args.out, "definitions.json", views.as_data())
    # Every relation with its family, value kind and pill drawing, the explorer's words and the facts.
    write(args.out, "relations.json", reqs.catalogue())
    # Every tag and tag detail in columns, for a query page and build-time queries (m2db/query.py).
    write(args.out, "tags.json", query.columnar(server.q))
    bonuses = server.api_bonuses({})
    for b in bonuses["bonuses"]:
        b["path"] = "bonus/" + kebab(b["label"].replace("%", "percent"))
    write(args.out, "bonuses.json", bonuses)
    groups = server.api_categories({})
    write(args.out, "categories.json", groups)
    item_categories = categories.of_items(groups)
    guide, uses = cached(server.api_item_guide), cached(server.api_item_uses)
    write(args.out, "compare.json", compare.build(server.q, item_categories, guide, uses,
                                               categories.main_kinds(groups)))
    group_tables = tables.build(server.q, server.api_object, server.summary, server.entity_name)
    write(args.out, "tables.json", group_tables)
    boosts = tables.item_boosts(server.q, server.summary, server.entity_name, guide)
    skills = server.api_skills({})
    icons = skill_icons()
    for e in skills["entities"]:
        e["path"] = "skill/" + kebab(e["id"].split(":")[-1])
        e["image"] = pictures.get(icons.get(e["id"]))
        export_skill(args.out, e, group_tables, boosts)
    write(args.out, "skills.json", skills)

    todo = index[:args.limit] if args.limit else index
    for n, row in enumerate(todo, 1):
        export_object(args.out, row, item_categories, guide, uses)
        if n % 2000 == 0:
            print(f"  {n:,} of {len(todo):,}")
    print(f"Exported {len(todo):,} things and {len(skills['entities'])} skills and systems "
          f"to {args.out} in {time.time() - started:.0f}s")


if __name__ == "__main__":
    main()
