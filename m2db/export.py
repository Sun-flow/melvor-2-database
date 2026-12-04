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
    with open(full, "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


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
    write(out, f"object/{uid}.json", page)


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
    write(out, f"skill/{kebab(eid.split(':')[-1])}.json", page)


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
