"""Compare two export folders, file by file, to prove a change left the pages alone.

Usage:  python -m m2db.exportdiff BEFORE AFTER [--sample 5] [--keep-build-time]

Each JSON file is read and written back with its keys sorted, so only a change in what the file
holds counts, not the order of an object's keys. The report lists the files only in BEFORE
(removed), only in AFTER (added), and those whose content differs (changed), with the first few
paths at which they differ. Exits 0 when nothing was removed or changed (new files are allowed),
1 otherwise. Take BEFORE with `python -m m2db.export --out <folder>` before the change.

The time the database was built (meta.json's meta.built_at) changes with every build, so it is
left out unless --keep-build-time is given. Two builds of the same code give the same export only
when Python's string hashing is fixed (PYTHONHASHSEED=0): m2db.build lists some derived rows
(skill_links) in the order of a set of strings, which otherwise changes from run to run.
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def files(root):
    """{path relative to root, with forward slashes: full path} of every file under root."""
    out = {}
    for base, _, names in os.walk(root):
        for name in names:
            full = os.path.join(base, name)
            out[os.path.relpath(full, root).replace(os.sep, "/")] = full
    return out


def load(path):
    with open(path, "rb") as f:
        raw = f.read()
    try:
        return json.loads(raw.decode("utf8"))
    except (UnicodeDecodeError, ValueError):
        return raw   # not JSON: compared byte for byte


def canonical(data):
    if isinstance(data, bytes):
        return data
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")


def differences(a, b, path="$", limit=5, out=None):
    """The first `limit` paths at which a and b differ, each as "path: what"."""
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if len(out) >= limit:
                break
            if k not in b:
                out.append(f"{path}.{k}: only before")
            elif k not in a:
                out.append(f"{path}.{k}: only after")
            elif a[k] != b[k]:
                differences(a[k], b[k], f"{path}.{k}", limit, out)
    elif isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b)):
            if len(out) >= limit:
                break
            if x != y:
                differences(x, y, f"{path}[{i}]", limit, out)
        if len(a) != len(b) and len(out) < limit:
            out.append(f"{path}: {len(a)} entries before, {len(b)} after")
    else:
        out.append(f"{path}: {short(a)} -> {short(b)}")
    return out


def short(v, n=80):
    text = json.dumps(v, ensure_ascii=False) if not isinstance(v, bytes) else f"<{len(v)} bytes>"
    return text if len(text) <= n else text[:n] + "..."


def without_build_time(rel, data):
    if rel == "meta.json" and isinstance(data, dict) and isinstance(data.get("meta"), dict):
        data["meta"].pop("built_at", None)
    return data


def compare(before, after, sample=5, keep_build_time=False):
    """{"added": [...], "removed": [...], "changed": {file: [paths]}, "same": n}"""
    a, b = files(before), files(after)
    result = {"added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b)), "changed": {}, "same": 0}
    for rel in sorted(set(a) & set(b)):
        x, y = load(a[rel]), load(b[rel])
        if not keep_build_time:
            x, y = without_build_time(rel, x), without_build_time(rel, y)
        if canonical(x) == canonical(y):
            result["same"] += 1
        else:
            result["changed"][rel] = differences(x, y, limit=sample) if not isinstance(x, bytes) else ["bytes differ"]
    return result


def report(result, limit=20):
    lines = [f"{result['same']:,} files the same, {len(result['added']):,} added, "
             f"{len(result['removed']):,} removed, {len(result['changed']):,} changed"]
    for key in ("added", "removed"):
        for rel in result[key][:limit]:
            lines.append(f"  {key}: {rel}")
        if len(result[key]) > limit:
            lines.append(f"  ... and {len(result[key]) - limit:,} more {key}")
    for rel, paths in list(result["changed"].items())[:limit]:
        lines.append(f"  changed: {rel}")
        lines += [f"      {p}" for p in paths]
    if len(result["changed"]) > limit:
        lines.append(f"  ... and {len(result['changed']) - limit:,} more changed")
    lines.append("No differences." if not (result["added"] or result["removed"] or result["changed"])
                 else "New files only." if not (result["removed"] or result["changed"]) else "DIFFERENT.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--sample", type=int, default=5, help="differing paths shown per changed file")
    ap.add_argument("--keep-build-time", action="store_true", help="also compare meta.json's built_at")
    args = ap.parse_args(argv)
    result = compare(args.before, args.after, args.sample, args.keep_build_time)
    print(report(result))
    return 1 if result["removed"] or result["changed"] else 0


if __name__ == "__main__":
    sys.exit(main())
