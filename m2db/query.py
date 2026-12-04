"""One query over the tags table, and the columnar tags.json the browser reads it from.

select(q, rel=..., target=..., where=..., columns=[...], order=...) reads tags from SQLite (q is
the database helper of m2db.server, or m2db.tags' own at build time):

    rel      a relation ("found_in"), a list of them, or a prefix ending in ".*" ("goal.*")
    target   the target, in the column the value fits: an int is target_uid; a string is
             target_entity or target_text (whichever the row has)
    where    {column: test}: a value (equal), None (IS NULL), a list (IN) or (op, value) with op
             one of = != < <= > >=. A column is a tags column, or "detail.<key>" for a tag_details
             value (a number, or the text where the detail has no number)
    columns  the columns to return, tags columns or "detail.<key>"; default uid
    order    "id" (the order the tags were written) or "list_no" (list_no, then id)

It returns a list of dicts, one per tag. m2db.views reads its definitions' rows with it.

tags.json (columnar(q)) holds the same rows in columns:

    {"count": n,
     "strings": {"rel": [...], "target_entity": [...], "target_text": [...], "qualifier": [...],
                 "src_table": [...], "detail_key": [...], "detail_text": [...]},
     "tags": {"uid": [...], "rel": [...], "target_uid": [...], "target_entity": [...],
              "target_text": [...], "value": [...], "value_max": [...], "qualifier": [...],
              "list_no": [...], "is_or": [...], "in_game": [...], "target_in_game": [...],
              "src_table": [...], "src_id": [...]},
     "details": {"tag_id": [...], "key": [...], "value": [...], "value_text": [...]}}

A column every row leaves null is left out. A column most rows leave null is sparse: {"gaps":
[...], "v": [values]}, the rows it has a value in, each as its distance from the one before (the
first from row 0); every other row is null. Read a column with column(table, name, count)
(decode() does), or in TypeScript:

    const col = (c: any, n: number) => { const a = new Array(n).fill(null); if (c == null) return a;
      if (Array.isArray(c)) return c; let i = 0; c.gaps.forEach((g: number, k: number) => { i += g; a[i] = c.v[k]; }); return a; };

Row i of "tags" is the tag with id i + 1 (ids run from 1 without a gap). A column named in
"strings" holds an index into that column's string table, or null; the other columns hold the
value itself (uids and ids as integers) or null. src_id is null where it is the subject's uid
(a tag read from the thing's own row: src_table objects, items or monsters). json_path is left out: a page reads it from the
thing's own JSON file. Things (uid -> name, type, path, entity, in_game, picture) are index.json.

The same query over the file, for a TypeScript twin (select_columnar() is it in Python):

    const R = file.strings.rel, T = file.tags;
    const rels = new Set(R.flatMap((r, i) => matchesRel(r) ? [i] : []));    // rel, list or prefix
    const out = [];
    for (let i = 0; i < file.count; i++) {
      if (!rels.has(T.rel[i])) continue;
      // target: an int is compared with T.target_uid[i]; a string with
      // file.strings.target_entity[T.target_entity[i]] or file.strings.target_text[T.target_text[i]]
      // where: each column read the same way (a "strings" column through its table); a
      // "detail.<key>" test reads the tag's details (group file.details by tag_id once)
      out.push(row(i));                       // {id: i + 1, column: decoded value, ...}
    }
    // order "list_no": sort by [list_no, id]; "id" is the loop's order
"""
from __future__ import annotations

COLUMNS = ("uid", "rel", "target_uid", "target_entity", "target_text", "value", "value_max", "qualifier", "list_no",
           "is_or", "in_game", "target_in_game", "src_table", "src_id")
# Source tables keyed by the thing's own uid: there src_id equals uid, and tags.json leaves it null.
OWN_ROW = ("objects", "items", "monsters")
# Columns stored as an index into a string table in tags.json.
STRING_COLUMNS = ("rel", "target_entity", "target_text", "qualifier", "src_table")
OPS = ("=", "!=", "<", "<=", ">", ">=")


def _rel_sql(rel):
    if rel is None:
        return "1", []
    if isinstance(rel, (list, tuple)):
        return f"t.rel IN ({','.join('?' * len(rel))})", list(rel)
    if rel.endswith(".*"):
        return "substr(t.rel, 1, ?) = ?", [len(rel) - 1, rel[:-1]]
    return "t.rel = ?", [rel]


def _test_sql(expr, test):
    if test is None:
        return f"{expr} IS NULL", []
    if isinstance(test, list):
        return f"{expr} IN ({','.join('?' * len(test))})", list(test)
    if isinstance(test, tuple):
        op, v = test
        if op not in OPS:
            raise ValueError(f"unknown operator {op!r}")
        return f"{expr} {op} ?", [v]
    return f"{expr} = ?", [test]


def _column_sql(col):
    if col.startswith("detail."):
        key = col.split(".", 1)[1].replace("'", "''")
        return (f"(SELECT coalesce(d.value, d.value_text) FROM tag_details d WHERE d.tag_id = t.id AND d.key = '{key}' "
                "ORDER BY d.rowid LIMIT 1)")
    if col != "id" and col not in COLUMNS:
        raise ValueError(f"unknown column {col!r}")
    return f"t.{col}"


def select(q, rel=None, target=None, where=None, columns=("uid",), order="id"):
    """Tags as dicts of `columns`: those of `rel` whose target is `target` and that pass `where`."""
    sql, args = _rel_sql(rel)
    clauses = [sql]
    if target is not None:
        if isinstance(target, int) and not isinstance(target, bool):
            clauses.append("t.target_uid = ?")
            args.append(target)
        else:
            clauses.append("(t.target_entity = ? OR t.target_text = ?)")
            args += [target, target]
    for col, test in (where or {}).items():
        s, a = _test_sql(_column_sql(col), test)
        clauses.append(s)
        args += a
    by = "t.list_no, t.id" if order == "list_no" else "t.id"
    cols = ", ".join(f'{_column_sql(c)} AS "{c}"' for c in columns)
    return q(f"SELECT {cols} FROM tags t WHERE {' AND '.join(clauses)} ORDER BY {by}", *args)


# --- The columnar file ----------------------------------------------------------------------------

def columnar(q):
    """tags.json: every tag and tag detail, one array per column, strings as indexes (module docstring)."""
    rows = q(f"SELECT id, {', '.join(COLUMNS)} FROM tags ORDER BY id")
    if [r["id"] for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError("tag ids do not run from 1 without a gap")
    tables, index = {c: [] for c in STRING_COLUMNS}, {c: {} for c in STRING_COLUMNS}

    def code(col, v):
        if v is None:
            return None
        if v not in index[col]:
            index[col][v] = len(tables[col])
            tables[col].append(v)
        return index[col][v]

    def plain(v):
        return int(v) if isinstance(v, float) and v.is_integer() else v
    tags = {c: [code(c, r[c]) if c in STRING_COLUMNS else plain(r[c]) for r in rows] for c in COLUMNS}
    tags["src_id"] = [None if r["src_table"] in OWN_ROW and r["src_id"] == r["uid"] else r["src_id"] for r in rows]
    det = q("SELECT tag_id, key, value, value_text FROM tag_details ORDER BY rowid")
    keys, key_index, texts, text_index = [], {}, [], {}

    def coded(table, idx, v):
        if v is None:
            return None
        if v not in idx:
            idx[v] = len(table)
            table.append(v)
        return idx[v]
    details = {"tag_id": [d["tag_id"] for d in det], "key": [coded(keys, key_index, d["key"]) for d in det],
               "value": [plain(d["value"]) for d in det],
               "value_text": [coded(texts, text_index, d["value_text"]) for d in det]}
    strings = dict(tables, detail_key=keys, detail_text=texts)
    return {"count": len(rows), "strings": strings, "tags": _packed(tags), "details": _packed(details)}


def _packed(cols):
    """Columns with an all-null column left out and a mostly-null one sparse (module docstring)."""
    out = {}
    for name, values in cols.items():
        have = [i for i, v in enumerate(values) if v is not None]
        if not have:
            continue
        gaps = [have[0]] + [b - a for a, b in zip(have, have[1:])]
        out[name] = {"gaps": gaps, "v": [values[i] for i in have]} if len(have) * 2 < len(values) else values
    return out


def column(table, name, count):
    """A column of a packed table as a full list: null where it is left out or sparse."""
    c = table.get(name)
    if c is None:
        return [None] * count
    if isinstance(c, list):
        return c
    full, i = [None] * count, 0
    for gap, v in zip(c["gaps"], c["v"]):
        i += gap
        full[i] = v
    return full


def decode(data):
    """The rows of a columnar file, as select() gives them with every column and id."""
    s = data["strings"]
    t = {c: column(data["tags"], c, data["count"]) for c in COLUMNS}
    out = []
    for i in range(data["count"]):
        row = {"id": i + 1}
        for c in COLUMNS:
            v = t[c][i]
            row[c] = s[c][v] if c in STRING_COLUMNS and v is not None else v
        if row["src_id"] is None and row["src_table"] in OWN_ROW:
            row["src_id"] = row["uid"]
        out.append(row)
    return out


def decode_details(data):
    s = data["strings"]
    n = len(data["details"]["tag_id"])
    d = {c: column(data["details"], c, n) for c in ("tag_id", "key", "value", "value_text")}
    return [{"tag_id": d["tag_id"][i], "key": s["detail_key"][d["key"][i]], "value": d["value"][i],
             "value_text": s["detail_text"][d["value_text"][i]] if d["value_text"][i] is not None else None}
            for i in range(len(d["tag_id"]))]


def select_columnar(data, rel=None, target=None, where=None, columns=("uid",), order="id"):
    """select() over a columnar file: the reference for the TypeScript twin in the module docstring."""
    import operator
    ops = {"=": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
    rows = decode(data)
    details = {}
    for d in decode_details(data):
        details.setdefault(d["tag_id"], {}).setdefault(d["key"], d["value"] if d["value"] is not None else d["value_text"])

    def get(row, col):
        return details.get(row["id"], {}).get(col.split(".", 1)[1]) if col.startswith("detail.") else row[col]

    def passes(v, test):
        if test is None:
            return v is None
        if isinstance(test, list):
            return v in test
        if isinstance(test, tuple):
            return v is not None and ops[test[0]](v, test[1])
        return v == test

    def rel_ok(r):
        if rel is None:
            return True
        if isinstance(rel, (list, tuple)):
            return r in rel
        return r.startswith(rel[:-1]) if rel.endswith(".*") else r == rel
    out = []
    for row in rows:
        if not rel_ok(row["rel"]):
            continue
        if target is not None:
            if isinstance(target, int) and not isinstance(target, bool):
                if row["target_uid"] != target:
                    continue
            elif target not in (row["target_entity"], row["target_text"]):
                continue
        if all(passes(get(row, c), test) for c, test in (where or {}).items()):
            out.append(row)
    if order == "list_no":
        out.sort(key=lambda r: (r["list_no"] is not None, r["list_no"] or 0, r["id"]))
    return [{c: get(r, c) for c in columns} for r in out]
