"""The game's own English text catalog (`Locale/en_GB.po` in the PCK embedded in Melvor2.exe), read
only, and the goal and condition templates in it.

The catalog is a gettext file: entries separated by blank lines, each with `#.` comments (the
game's notes for translators), `#:` references (the game's source files that use the text), an
optional `msgctxt`, a `msgid` (the text in the game's code, maybe with `msgid_plural`) and `msgstr`
(the English). Strings may span lines ("..." continuation) and use C escapes.

parse(text) reads the whole catalog into entries; load(db, info) stores the entries whose source
is a goal, a character condition or a statistic (GAME_TEXT_FAMILIES: the statistic's name, "Times
Buried", and its goal template, "Bury {ItemName} {Current:F0} / {Max:F0} time(s)") in the game_text
table, origin game. The
build still succeeds where the file is missing: the table is then empty and meta says why.

Templates use BBCode ([b], [color=#..], [img height=..]{EntityIcon}[/img]) and placeholders
({Current:N0}, {EnemyName}, {0}). parts_of(template, values) fills one into parts: plain text,
an emphasised value, a linked thing with its picture. The progress part ("{Current:N0} /
{Max:N0}") becomes the goal's amount.
"""
from __future__ import annotations

import hashlib
import json
import re

CATALOG = "Locale/en_GB.po"
ORIGIN_BASIS = ("the game's English text catalog Locale/en_GB.po, embedded in Melvor2.exe; source_path is the "
                "entry's #: reference (the game's C# file that uses the text), msgid the text in the game's code, "
                "msgstr its English")
# The entries stored: those whose source is a goal, a condition or a statistic, by folder
# (.../Goals/, .../Conditions/, .../Statistics/), the Mastery Guild's screens (.../MasteryGuild/:
# "Progress Conditions:"), or by class name (ActiveCreateRecipeGoal,
# LevelCondition, Components/Actions/ItemGainedStatistic).
GAME_TEXT_FAMILIES = ("/Goals/", "/Conditions/", "/Statistics/", "/MasteryGuild/")
FAMILY_CLASS_RE = re.compile(r"(Goal|Condition|Statistics?)$")
PLACEHOLDER_RE = re.compile(r"\{([A-Za-z0-9_]+)(?::([^}]*))?\}")
_ESC = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}


def _unquote(s):
    """The value of a gettext string literal ("..." with C escapes)."""
    s = s.strip()
    if not (s.startswith('"') and s.endswith('"')):
        raise ValueError(f"not a string literal: {s[:40]!r}")
    return re.sub(r'\\(.)', lambda m: _ESC.get(m.group(1), m.group(1)), s[1:-1])


def parse(text):
    """Every entry of a gettext catalog, in its order: dicts with comments, refs, flags, msgctxt,
    msgid, msgid_plural, msgstr (msgstr[0] for a plural entry) and msgstr_plural ([msgstr[n]])."""
    out = []
    for block in re.split(r"\n[ \t]*\n", text.replace("\r\n", "\n")):
        e = {"comments": [], "refs": [], "flags": [], "msgctxt": None, "msgid": None, "msgid_plural": None,
             "msgstr": None, "msgstr_plural": []}
        field = None
        for line in block.split("\n"):
            if not line.strip():
                continue
            if line.startswith("#."):
                e["comments"].append(line[2:].strip())
            elif line.startswith("#:"):
                e["refs"].extend(line[2:].split())
            elif line.startswith("#,"):
                e["flags"].extend(f.strip() for f in line[2:].split(","))
            elif line.startswith("#"):
                continue
            elif line.startswith('"'):
                if field is None:
                    raise ValueError(f"continuation with no field: {line[:40]!r}")
                if isinstance(field, int):
                    e["msgstr_plural"][field] += _unquote(line)
                else:
                    e[field] += _unquote(line)
            else:
                m = re.match(r"(msgctxt|msgid_plural|msgid|msgstr)(?:\[(\d+)\])?\s+(.*)$", line)
                if not m:
                    raise ValueError(f"unknown catalog line: {line[:60]!r}")
                key, n, rest = m.groups()
                if key == "msgstr" and n is not None:
                    e["msgstr_plural"].append(_unquote(rest))
                    field = len(e["msgstr_plural"]) - 1
                else:
                    e[key] = _unquote(rest)
                    field = key
        if e["msgid"] is None:
            continue
        if e["msgstr"] is None and e["msgstr_plural"]:
            e["msgstr"] = e["msgstr_plural"][0]
        out.append(e)
    return out


def to_po(entries):
    """Entries written back as a catalog (for the round-trip test)."""
    def q(s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'
    blocks = []
    for e in entries:
        lines = [f"#. {c}" for c in e["comments"]] + [f"#: {r}" for r in e["refs"]]
        if e["flags"]:
            lines.append("#, " + ", ".join(e["flags"]))
        if e["msgctxt"] is not None:
            lines.append("msgctxt " + q(e["msgctxt"]))
        lines.append("msgid " + q(e["msgid"]))
        if e["msgid_plural"] is not None:
            lines.append("msgid_plural " + q(e["msgid_plural"]))
            lines += [f"msgstr[{i}] " + q(s) for i, s in enumerate(e["msgstr_plural"])]
        else:
            lines.append("msgstr " + q(e["msgstr"]))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def class_of(path):
    """The C# class a source path names: Entities/Combat/Goals/ActiveKillEnemyGoal.cs.uid ->
    ActiveKillEnemyGoal."""
    return re.sub(r"\.(cs|tscn)(\.uid)?$", "", path.rstrip("/").split("/")[-1])


def placeholders(s):
    """The placeholder names of a template, in order, each once."""
    seen = []
    for m in PLACEHOLDER_RE.finditer(s or ""):
        if m.group(1) not in seen:
            seen.append(m.group(1))
    return seen


def family_rows(entries):
    """(source_path, class, comment, msgctxt, msgid, msgstr, placeholders) for every entry with a
    reference in GAME_TEXT_FAMILIES, one row per such reference, in the catalog's order."""
    rows = []
    for e in entries:
        for ref in e["refs"]:
            if any(f in "/" + ref for f in GAME_TEXT_FAMILIES) or FAMILY_CLASS_RE.search(class_of(ref)):
                text = e["msgstr"] or e["msgid"]
                rows.append((ref, class_of(ref), "\n".join(e["comments"]) or None, e["msgctxt"], e["msgid"], text,
                             json.dumps(placeholders(e["msgid"] + " " + text))))
    return rows


SCHEMA = """
CREATE TABLE game_text (
  id INTEGER PRIMARY KEY, source_path TEXT, class TEXT, comment TEXT, msgctxt TEXT, msgid TEXT, msgstr TEXT,
  placeholders TEXT, origin TEXT, basis TEXT, source_file_id INTEGER);
CREATE INDEX game_text_class ON game_text(class);
"""


def load(db, info, read_file, source_file_id):
    """Read the catalog from the PCK (info, read_file: m2db.pck) and store its goal and condition
    entries in game_text. Returns {status, entries, rows, sha256} for meta; never raises for a
    missing or unreadable catalog."""
    db.executescript(SCHEMA)
    if CATALOG not in info.entries:
        return {"status": f"{CATALOG} is not in the game's PCK: game_text is empty"}
    try:
        raw = read_file(info, CATALOG)
        entries = parse(raw.decode("utf-8-sig"))
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return {"status": f"{CATALOG} could not be read ({exc}): game_text is empty"}
    sha = hashlib.sha256(raw).hexdigest()
    e = info.entries[CATALOG]
    db.execute("INSERT INTO source_files VALUES (?,?,?,?,?,?,?,?)",
               (source_file_id, "res://" + CATALOG, info.exe_path, "Godot PCK embedded in executable",
                e.offset, e.size, sha, "Melvor Idle 2 game install (read-only)"))
    rows = family_rows(entries)
    db.executemany("INSERT INTO game_text VALUES (NULL,?,?,?,?,?,?,?,'game',?,?)",
                   [r + (ORIGIN_BASIS, source_file_id) for r in rows])
    return {"status": "loaded", "entries": len(entries), "rows": len(rows), "sha256": sha}
