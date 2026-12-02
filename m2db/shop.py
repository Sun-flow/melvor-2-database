"""The shop as one catalogue: every purchase under its subcategory, under its category.

The grouping is the game's: a purchase names its ShopSubcategory and a subcategory names its
ShopCategory. The rows are the ones a subcategory's own page lists (`reverse.contains`), so
the requirements and costs read the same in both places.

The order is the game's too. The Shop's own lists (EntityConfig['MelvorBase:Shop'].Categories,
.Subcategories and .Purchases) give each entry a Priority: lowest first, and entries with the
same Priority in the order the list names them. A thing in none of those lists is not
reachable in the game; it goes after the listed ones, in the order of the game's data file.

Inside a subcategory, purchases are grouped by tool where the game's data says which tool each
one upgrades (Hunting Tools: Tracking Stick, Binoculars, Animal Whistle, Spirit Lantern). The
tool is the one a purchase's bonus names (LocalContext.Tool). Where the bonus names none, it is
the tool of the same type whose icon the purchase uses. A subcategory is grouped only when every
purchase in it has a tool and there is more than one tool.
"""
from __future__ import annotations

import json

from . import reverse

SHOP = "MelvorBase:Shop"
LISTS = ("Categories", "Subcategories", "Purchases")
ORDER_NOTE = ("Categories, subcategories and purchases are in the order of the Shop's own lists in the game's data: "
              "by Priority, lowest first, then by place in the list. Things in none of those lists come last, "
              "in the order of the data file.")


def _srv():
    from . import server
    return server


def _order():
    """{uid: (0, priority, place in its list)} for everything the Shop's lists name."""
    rows = _srv().q(f"""SELECT object_uid, priority FROM entity_members
                        WHERE entity=? AND list_key IN ({",".join("?" * len(LISTS))}) ORDER BY rowid""", SHOP, *LISTS)
    return {r["object_uid"]: (0, r["priority"] or 0, place) for place, r in enumerate(rows)}


def _ordered(rows, order):
    return sorted(rows, key=lambda r: order.get(r["uid"], (1, 0, r["uid"])))


def _members(uid, type_name, key):
    """One member list of a container, as `reverse.contains` gives it."""
    return next((l["rows"] for l in reverse.contains(uid, type_name) if l["key"] == key), [])


def _tools(srv, purchases):
    """{purchase uid: (tool uid, basis)} for the purchases whose tool the data states."""
    if not purchases:
        return {}
    marks = ",".join("?" * len(purchases))
    rows = srv.q(f"SELECT uid, icon, json FROM objects WHERE uid IN ({marks})", *[p["uid"] for p in purchases])
    named, icons = {}, {}
    for r in rows:
        bonuses = ((json.loads(r["json"]).get("Provides") or {}).get("Bonuses") or {})
        refs = {(b.get("LocalContext") or {}).get("Tool")
                for b in (bonuses.get("Component") or []) + (bonuses.get("Global") or [])} - {None}
        if len(refs) == 1:
            named[r["uid"]] = refs.pop()
        icons[r["uid"]] = r["icon"]
    if not named:
        return {}
    tools = {t["ref"]: t for t in srv.q(
        f"SELECT uid, type, ref, icon FROM objects WHERE ref IN ({','.join('?' * len(set(named.values())))})",
        *sorted(set(named.values())))}
    out = {uid: (tools[ref]["uid"], "the tool its bonus names") for uid, ref in named.items() if ref in tools}
    by_icon = {t["icon"]: t["uid"] for t in srv.q(
        f"SELECT uid, icon FROM objects WHERE type IN ({','.join('?' * len({t['type'] for t in tools.values()}))})",
        *sorted({t["type"] for t in tools.values()})) if t["icon"]}
    for uid, icon in icons.items():
        if uid not in out and icon in by_icon:
            out[uid] = (by_icon[icon], "its bonus names no tool; it uses this tool's icon")
    return out


def _group(srv, sub):
    """Group a subcategory's purchases by tool, when every one has a tool and there are several."""
    tools = _tools(srv, sub["purchases"])
    order = []
    for p in sub["purchases"]:
        if p["uid"] not in tools:
            return
        if tools[p["uid"]][0] not in order:
            order.append(tools[p["uid"]][0])
    if len(order) < 2:
        return
    for p in sub["purchases"]:
        p["group"], p["group_basis"] = tools[p["uid"]]
    sub["groups"] = []
    for uid in order:
        tool = srv.q(f"SELECT {srv.SUMMARY} FROM objects o WHERE o.uid=?", uid)[0]
        tool["count"] = sum(1 for p in sub["purchases"] if p["group"] == uid)
        sub["groups"].append(tool)


def catalogue():
    """Every shop category with its subcategories and their purchases. Subcategories with no
    purchases, and categories left with none, are listed apart under `empty`."""
    srv = _srv()
    order = _order()
    described = {r["uid"]: r["description"] for r in
                 srv.q("SELECT uid, description FROM objects WHERE type IN ('ShopCategory', 'ShopSubcategory')")}
    limits = {r["object_uid"]: r["default_buy_limit"] for r in
              srv.q("SELECT object_uid, default_buy_limit FROM shop_purchases")}
    out = {"total": 0, "order": ORDER_NOTE, "categories": [], "empty": []}
    for cat in _ordered(srv.q(f"SELECT {srv.SUMMARY} FROM objects o WHERE o.type='ShopCategory'"), order):
        cat["description"] = described.get(cat["uid"])
        cat["subcategories"] = []
        for sub in _ordered(_members(cat["uid"], "ShopCategory", "subcategories"), order):
            sub = {k: sub[k] for k in ("uid", "type", "id", "name", "registered")}
            sub["description"] = described.get(sub["uid"])
            sub["purchases"] = _ordered(_members(sub["uid"], "ShopSubcategory", "purchases"), order)
            for p in sub["purchases"]:
                # A limit of 0 is the game's way of setting none (details.SKIP_ZERO).
                p["buy_limit"] = limits.get(p["uid"]) or None
            sub["count"] = len(sub["purchases"])
            if sub["count"]:
                _group(srv, sub)
                cat["subcategories"].append(sub)
            else:
                sub.pop("purchases")
                out["empty"].append(dict(sub, category=cat["name"]))
        cat["count"] = sum(s["count"] for s in cat["subcategories"])
        if cat["count"]:
            out["categories"].append(cat)
            out["total"] += cat["count"]
        else:
            out["empty"].append({k: cat[k] for k in ("uid", "type", "id", "name", "registered")})
    return out
