"""Local read-only web server for the Melvor Idle 2 explorer.

Usage:  python -m m2db.server [--db data/melvor2.db] [--port 8765]
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sqlite3
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
SUMMARY = ("o.uid, o.type, o.id, o.name, o.entity, o.registered, "
           "(SELECT en.name FROM entities en WHERE en.id=o.entity) AS entity_name")
_local = threading.local()
DB_PATH = None


def db():
    if not hasattr(_local, "db"):
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        _local.db = con
    return _local.db


def q(sql, *args):
    return [dict(r) for r in db().execute(sql, args).fetchall()]


def q1(sql, *args):
    r = db().execute(sql, args).fetchone()
    return dict(r) if r else None


def summary(uid):
    if uid is None:
        return None
    return q1(f"SELECT {SUMMARY} FROM objects o WHERE o.uid=?", uid)


def entity_name(eid):
    if not eid:
        return None
    r = q1("SELECT name FROM entities WHERE id=?", eid)
    return r["name"] if r else eid.split(":")[-1]


def req_text(r):
    """Plain rendering of a requirement row's own fields (no outside knowledge)."""
    ent = entity_name(r["entity"])
    tgt = summary(r["target_uid"])
    if r["type"] == "Level" and ent:
        return f"{ent} level {r['level']}"
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", r["type"])
    parts = [words]
    if tgt:
        parts.append(f"{tgt['name']}")
    elif ent:
        parts.append(f"({ent})")
    if r["level"] is not None:
        parts.append(f"level {r['level']}")
    if r["value"] is not None:
        v = r["value"]
        parts.append(f"× {int(v) if float(v).is_integer() else v}")
    return " ".join(parts)


def requirements_for(uid, fields=None):
    rows = q("SELECT * FROM requirements WHERE object_uid=? ORDER BY id", uid)
    out = []
    for r in rows:
        if fields and r["field"] not in fields:
            continue
        r["text"] = req_text(r)
        r["target"] = summary(r["target_uid"])
        r["entity_name"] = entity_name(r["entity"])
        r["data"] = json.loads(r["data"])
        out.append(r)
    return out


GATING_FIELDS = {"Requirements", "UnlockRequirements", "AccessRequirements"}


def source_rows(item_uid):
    return q("""SELECT s.*, t.roll_chance, t.roll_chance_field, t.kind AS table_kind, t.label AS table_label
                FROM item_sources s LEFT JOIN drop_tables t ON t.id=s.drop_table_id
                WHERE s.item_uid=? ORDER BY s.method, s.id""", item_uid)


def locations_for(uid):
    """Objects that list this object (e.g. combat areas / dungeons listing an enemy)."""
    return q(f"""SELECT DISTINCT {SUMMARY}, e.rel FROM edges e JOIN objects o ON o.uid=e.src_uid
                 WHERE e.dst_uid=? AND o.type IN ('CombatArea','Dungeon','SlayerMaster','ThievingLocation',
                 'FishingLocation','HuntingLocation','AgilityCourse','AgilityLocation') LIMIT 12""", uid)


def item_tree(item_uid, depth, path=(), max_sources=8):
    node = {"item": summary(item_uid)}
    rows = source_rows(item_uid)
    node["source_count"] = len(rows)
    node["unknown"] = len(rows) == 0
    if item_uid in path:
        node["cycle"] = True
        return node
    if depth <= 0:
        node["truncated"] = len(rows) > 0
        return node
    node["sources"] = []
    limit = max_sources if path else 500
    for s in rows[:limit]:
        src = summary(s["source_uid"])
        s["source"] = src
        s["source_entity_name"] = entity_name(src["entity"]) if src else None
        s["requirements"] = [{"text": r["text"], "field": r["field"], "is_or": r["is_or"]}
                             for r in requirements_for(s["source_uid"], GATING_FIELDS)]
        s["locations"] = locations_for(s["source_uid"]) if src and src["type"] == "Enemy" else []
        inputs = q("""SELECT item_uid, quantity, detail, json_path FROM item_uses
                      WHERE object_uid=? AND role='consume' ORDER BY id""", s["source_uid"])
        s["inputs"] = [{"quantity": i["quantity"], "detail": i["detail"], "json_path": i["json_path"],
                        "node": item_tree(i["item_uid"], depth - 1, path + (item_uid,), max_sources)}
                       for i in inputs]
        s["currencies"] = q("""SELECT o.name AS currency, c.qty_min, c.qty_max, c.role, c.detail, c.json_path
                               FROM currency_amounts c JOIN objects o ON o.uid=c.currency_uid
                               WHERE c.object_uid=? AND c.role='consume'""", s["source_uid"])
        node["sources"].append(s)
    if len(rows) > limit:
        node["more_sources"] = len(rows) - limit
    return node


def api_meta(_):
    return {
        "meta": {r["key"]: r["value"] for r in q("SELECT * FROM meta")},
        "source_files": q("SELECT * FROM source_files"),
        "types": q("SELECT type, count(*) AS n FROM objects GROUP BY type ORDER BY n DESC"),
        "tables": {t: q1(f"SELECT count(*) AS n FROM {t}")["n"] for t in
                   ("objects", "items", "monsters", "recipes", "shop_purchases", "drop_tables",
                    "item_sources", "item_uses", "requirements", "modifiers", "edges", "skill_links",
                    "unresolved_refs")},
    }


def fts_query(text):
    toks = re.findall(r"[\w']+", text)
    return " ".join(f'"{t}"*' for t in toks)


def api_search(p):
    text = p.get("q", "").strip()
    limit = min(int(p.get("limit", 60)), 300)
    typ = p.get("type")
    if not text:
        return {"results": []}
    fq = fts_query(text)
    if not fq:
        return {"results": []}
    sql = f"""SELECT {SUMMARY}, o.description, o.name_is_id FROM objects_fts f JOIN objects o ON o.uid=f.rowid
              WHERE objects_fts MATCH ? {{t}} ORDER BY
              (lower(o.name)=lower(?)) DESC, (o.type='Item') DESC, (o.type='Enemy') DESC,
              o.name_is_id, bm25(objects_fts, 10, 5, 1, 1) LIMIT ?"""
    if typ:
        rows = q(sql.format(t="AND o.type=?"), fq, typ, text, limit)
    else:
        rows = q(sql.format(t=""), fq, text, limit)
    return {"results": rows}


def api_list(p):
    where, args = [], []
    for col in ("type", "entity"):
        if p.get(col):
            where.append(f"o.{col}=?")
            args.append(p[col])
    if p.get("q"):
        where.append("o.name LIKE ?")
        args.append(f"%{p['q']}%")
    w = ("WHERE " + " AND ".join(where)) if where else ""
    total = q1(f"SELECT count(*) AS n FROM objects o {w}", *args)["n"]
    limit = min(int(p.get("limit", 100)), 1000)
    rows = q(f"SELECT {SUMMARY} FROM objects o {w} ORDER BY o.type, o.name LIMIT ? OFFSET ?",
             *args, limit, int(p.get("offset", 0)))
    return {"total": total, "rows": rows}


def api_object(uid):
    o = q1("SELECT * FROM objects WHERE uid=?", uid)
    if not o:
        return None
    o["json"] = json.loads(o["json"])
    o["entity_name"] = entity_name(o["entity"])
    o["about_entity_name"] = entity_name(o["about_entity"])
    out = {"object": o, "source_file": q1("SELECT * FROM source_files WHERE id=?", o["source_file_id"])}
    out["memberships"] = q("SELECT entity, list_key, priority, json_path FROM entity_members WHERE object_uid=?", uid)
    out["requirements"] = requirements_for(uid)
    out["modifiers"] = q("SELECT * FROM modifiers WHERE object_uid=? ORDER BY id LIMIT 400", uid)
    for m in out["modifiers"]:
        known = q1("SELECT name FROM entities WHERE id=?", m["target_entity"]) if m["target_entity"] else None
        m["target_entity_name"] = known["name"] if known else None
        m["target_entity_known"] = bool(known)
    out["produces"] = q(f"""SELECT {SUMMARY}, s.method, s.detail, s.qty_min, s.qty_max, s.chance, s.weight,
                            s.weight_share, s.drop_table_id, s.json_path, t.roll_chance, t.roll_chance_field,
                            t.kind AS table_kind, t.label AS table_label
                            FROM item_sources s JOIN objects o ON o.uid=s.item_uid
                            LEFT JOIN drop_tables t ON t.id=s.drop_table_id WHERE s.source_uid=? ORDER BY s.id""", uid)
    out["consumes"] = q(f"""SELECT {SUMMARY}, u.role, u.detail, u.quantity, u.json_path
                            FROM item_uses u JOIN objects o ON o.uid=u.item_uid WHERE u.object_uid=? ORDER BY u.id""", uid)
    out["currencies"] = q("""SELECT o.name AS currency, c.role, c.detail, c.qty_min, c.qty_max, c.json_path
                             FROM currency_amounts c JOIN objects o ON o.uid=c.currency_uid WHERE c.object_uid=?""", uid)
    out["drop_tables"] = q("SELECT * FROM drop_tables WHERE owner_uid=? ORDER BY id", uid)
    out["locations"] = locations_for(uid)
    if o["type"] == "Item":
        out["item"] = q1("SELECT * FROM items WHERE object_uid=?", uid)
        out["item"]["capabilities"] = json.loads(out["item"]["capabilities"])
        out["source_count"] = q1("SELECT count(*) AS n FROM item_sources WHERE item_uid=?", uid)["n"]
        out["used_in"] = q(f"""SELECT {SUMMARY}, u.role, u.detail, u.quantity, u.json_path
                               FROM item_uses u JOIN objects o ON o.uid=u.object_uid WHERE u.item_uid=?
                               ORDER BY u.role, o.type, o.name LIMIT 400""", uid)
        out["used_in_total"] = q1("SELECT count(*) AS n FROM item_uses WHERE item_uid=?", uid)["n"]
    if o["type"] == "Enemy":
        out["monster"] = q1("SELECT * FROM monsters WHERE object_uid=?", uid)
        out["monster"]["levels"] = json.loads(out["monster"]["levels"])
    out["refs_out"] = q(f"""SELECT {SUMMARY}, e.rel, e.path, e.json_path FROM edges e JOIN objects o ON o.uid=e.dst_uid
                            WHERE e.src_uid=? ORDER BY e.id LIMIT 300""", uid)
    out["refs_in"] = q(f"""SELECT {SUMMARY}, e.rel, e.path, e.json_path FROM edges e JOIN objects o ON o.uid=e.src_uid
                           WHERE e.dst_uid=? ORDER BY o.type, o.name LIMIT 300""", uid)
    out["refs_in_total"] = q1("SELECT count(*) AS n FROM edges WHERE dst_uid=?", uid)["n"]
    out["refs_out_total"] = q1("SELECT count(*) AS n FROM edges WHERE src_uid=?", uid)["n"]
    out["unresolved"] = q("SELECT value, rel, path, candidates, reason, json_path FROM unresolved_refs WHERE src_uid=?", uid)
    return out


def api_skills(_):
    return {"entities": q("""SELECT e.id, e.name, e.is_skill,
                             (SELECT count(*) FROM objects o WHERE o.entity=e.id) AS object_count
                             FROM entities e ORDER BY e.is_skill DESC, e.name""")}


def api_skill(eid):
    e = q1("SELECT * FROM entities WHERE id=?", eid)
    if not e:
        return None
    e["config_keys"] = json.loads(e["config_keys"])
    out = {"entity": e, "source_file": q1("SELECT * FROM source_files WHERE id=?", e["source_file_id"])}
    navs = q(f"SELECT {SUMMARY} FROM objects o WHERE o.about_entity=? ORDER BY o.type DESC", eid)
    out["unlock"] = [{"option": n, "requirements": requirements_for(n["uid"])} for n in navs]
    out["members"] = q("""SELECT m.list_key, o.type, count(*) AS n FROM entity_members m
                          JOIN objects o ON o.uid=m.object_uid WHERE m.entity=? GROUP BY 1,2 ORDER BY n DESC""", eid)
    out["owned_types"] = q("SELECT type, count(*) AS n FROM objects WHERE entity=? GROUP BY 1 ORDER BY n DESC", eid)

    def grouped(mine, other):
        rows = q(f"""SELECT {other} AS entity, kind, count(*) AS n FROM skill_links
                     WHERE {mine}=? AND ({other} IS NULL OR {other}<>?) GROUP BY 1,2""", eid, eid)
        agg = {}
        for r in rows:
            a = agg.setdefault(r["entity"], {"entity": r["entity"], "name": entity_name(r["entity"]) or
                                             "Items and other unowned objects", "kinds": {}, "total": 0})
            a["kinds"][r["kind"]] = r["n"]
            a["total"] += r["n"]
        return sorted(agg.values(), key=lambda a: -a["total"])
    out["enables"] = grouped("from_entity", "to_entity")
    out["enabled_by"] = grouped("to_entity", "from_entity")
    out["self_links"] = {r["kind"]: r["n"] for r in
                         q("SELECT kind, count(*) AS n FROM skill_links WHERE from_entity=? AND to_entity=? GROUP BY 1", eid, eid)}
    return out


def api_skill_links(eid, p):
    direction = p.get("direction", "out")
    mine, other = ("from_entity", "to_entity") if direction == "out" else ("to_entity", "from_entity")
    where, args = [f"l.{mine}=?"], [eid]
    oth = p.get("other")
    if oth == "none":
        where.append(f"l.{other} IS NULL")
    elif oth:
        where.append(f"l.{other}=?")
        args.append(oth)
    else:
        where.append(f"(l.{other} IS NULL OR l.{other}<>?)")
        args.append(eid)
    if p.get("kind"):
        where.append("l.kind=?")
        args.append(p["kind"])
    limit = min(int(p.get("limit", 400)), 2000)
    w = " AND ".join(where)
    total = q1(f"SELECT count(*) AS n FROM skill_links l WHERE {w}", *args)["n"]
    rows = q(f"""SELECT l.id, l.kind, l.from_entity, l.to_entity, l.detail, l.object_uid, l.via_uid,
                        l.derived_from_table, l.derived_from_id
                 FROM skill_links l WHERE {w} ORDER BY l.kind, l.id LIMIT ?""", *args, limit)
    for r in rows:
        r["object"] = summary(r["object_uid"])
        r["via"] = summary(r["via_uid"])
        r["from_name"] = entity_name(r["from_entity"])
        r["to_name"] = entity_name(r["to_entity"])
        src = q1(f"SELECT * FROM {r['derived_from_table']} WHERE id=?", r["derived_from_id"])
        r["json_path"] = src["json_path"] if src else None
        if r["derived_from_table"] == "requirements" and src:
            r["text"] = req_text(src)
            r["level"] = src["level"]
    return {"total": total, "rows": rows}


def api_graph_skills(_):
    nodes = q("SELECT id, name, is_skill FROM entities ORDER BY name")
    rows = q("""SELECT from_entity, to_entity, kind, count(*) AS n FROM skill_links
                WHERE to_entity IS NOT NULL AND from_entity<>to_entity GROUP BY 1,2,3""")
    edges = {}
    for r in rows:
        e = edges.setdefault((r["from_entity"], r["to_entity"]),
                             {"from": r["from_entity"], "to": r["to_entity"], "kinds": {}, "total": 0})
        e["kinds"][r["kind"]] = r["n"]
        e["total"] += r["n"]
    return {"nodes": nodes, "edges": list(edges.values())}


def api_graph(p):
    center = int(p.get("uid", 0))
    depth = max(1, min(int(p.get("depth", 1)), 2))
    cap = min(int(p.get("limit", 120)), 400)
    if not summary(center):
        return None
    seen, frontier, edges, truncated = {center}, [center], {}, False
    for _ in range(depth):
        nxt = []
        for uid in frontier:
            rows = q("""SELECT src_uid, dst_uid, rel FROM edges WHERE src_uid=?
                        UNION SELECT src_uid, dst_uid, rel FROM edges WHERE dst_uid=?""", uid, uid)
            for r in rows:
                other = r["dst_uid"] if r["src_uid"] == uid else r["src_uid"]
                if other not in seen:
                    if len(seen) >= cap:
                        truncated = True
                        continue
                    seen.add(other)
                    nxt.append(other)
                edges.setdefault((r["src_uid"], r["dst_uid"]), set()).add(r["rel"])
        frontier = nxt
    nodes = [summary(u) for u in seen]
    return {"center": center, "truncated": truncated, "nodes": nodes,
            "edges": [{"src": s, "dst": d, "rels": sorted(rels)} for (s, d), rels in edges.items()
                      if s in seen and d in seen]}


def api_quality(_):
    return {
        "unknown_items": q(f"""SELECT {SUMMARY} FROM items i JOIN objects o ON o.uid=i.object_uid
                               WHERE NOT EXISTS (SELECT 1 FROM item_sources s WHERE s.item_uid=i.object_uid)
                               ORDER BY o.name"""),
        "unresolved": q("""SELECT reason, rel, path, count(*) AS n, min(value) AS example,
                           min(candidates) AS candidates FROM unresolved_refs GROUP BY 1,2,3 ORDER BY n DESC"""),
        "ownership": q("SELECT coalesce(entity_basis,'no owner entity') AS basis, count(*) AS n FROM objects GROUP BY 1 ORDER BY n DESC"),
        "unregistered": q("SELECT type, count(*) AS n FROM objects WHERE registered=0 GROUP BY 1 ORDER BY n DESC"),
        "unclassified_item_paths": json.loads(q1("SELECT value FROM meta WHERE key='unclassified_item_paths'")["value"]),
        "modifiers_without_text": q1("SELECT count(*) AS n FROM modifiers WHERE description IS NULL")["n"],
    }


ROUTES = [
    (re.compile(r"^/api/meta$"), lambda m, p: api_meta(p)),
    (re.compile(r"^/api/search$"), lambda m, p: api_search(p)),
    (re.compile(r"^/api/list$"), lambda m, p: api_list(p)),
    (re.compile(r"^/api/object/(\d+)$"), lambda m, p: api_object(int(m.group(1)))),
    (re.compile(r"^/api/item/(\d+)/tree$"),
     lambda m, p: item_tree(int(m.group(1)), max(1, min(int(p.get("depth", 2)), 4))) if summary(int(m.group(1))) else None),
    (re.compile(r"^/api/skills$"), lambda m, p: api_skills(p)),
    (re.compile(r"^/api/skill/([\w:]+)/links$"), lambda m, p: api_skill_links(m.group(1), p)),
    (re.compile(r"^/api/skill/([\w:]+)$"), lambda m, p: api_skill(m.group(1))),
    (re.compile(r"^/api/graph/skills$"), lambda m, p: api_graph_skills(p)),
    (re.compile(r"^/api/graph$"), lambda m, p: api_graph(p)),
    (re.compile(r"^/api/quality$"), lambda m, p: api_quality(p)),
]


class Handler(BaseHTTPRequestHandler):
    server_version = "m2db/1.0"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        path = unquote(url.path)
        params = {k: v[0] for k, v in parse_qs(url.query).items()}
        if path.startswith("/api/"):
            for rx, fn in ROUTES:
                m = rx.match(path)
                if m:
                    try:
                        res = fn(m, params)
                    except (ValueError, sqlite3.Error) as e:
                        return self._send(400, json.dumps({"error": str(e)}).encode(), "application/json")
                    if res is None:
                        return self._send(404, b'{"error":"not found"}', "application/json")
                    return self._send(200, json.dumps(res).encode(), "application/json")
            return self._send(404, b'{"error":"unknown endpoint"}', "application/json")
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        full = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not full.startswith(WEB_DIR) or not os.path.isfile(full):
            return self._send(404, b"not found", "text/plain")
        with open(full, "rb") as f:
            body = f.read()
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, body, ctype)


def main(argv=None):
    global DB_PATH
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join("data", "melvor2.db"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8765)))
    args = ap.parse_args(argv)
    DB_PATH = os.path.abspath(args.db).replace("\\", "/")
    if not os.path.isfile(DB_PATH):
        sys.exit(f"{DB_PATH} not found. Run:  python -m m2db.build")
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Melvor Idle 2 explorer: http://127.0.0.1:{args.port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
