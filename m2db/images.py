"""Copy the game's own pictures out of its files, for the site to show.

The game keeps each picture as a Godot texture file (.ctex): a short header, then the
picture as WebP at full size, then smaller copies of it (mip levels), each also WebP. So
the full-size picture is written exactly as it is. A thumbnail for lists and tables is
written beside it: one of the game's own smaller copies where it has one, and otherwise a
copy shrunk here with Pillow. Pillow is optional; without it a large picture simply has no
thumbnail and the site uses the full one.

The game's install is only read.
"""
from __future__ import annotations

import io
import os
import re
import struct

from . import pck

LEVELS_AT = 52          # byte offset of the first level's length in a .ctex file
THUMB_MAX = 128         # a thumbnail is the largest copy no wider than this
PLACEHOLDER = "missing_artwork"   # the game's own stand-in picture, treated as no picture


def kebab(text):
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "-", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def texture_levels(data):
    """The pictures inside one .ctex file, largest first, as (width, height, webp bytes)."""
    if data[:4] != b"GST2":
        return []
    width, height = struct.unpack_from("<II", data, 8)
    levels, at = [], LEVELS_AT
    while at + 4 <= len(data):
        size = struct.unpack_from("<I", data, at)[0]
        chunk = data[at + 4:at + 4 + size]
        if size == 0 or len(chunk) < size or chunk[:4] != b"RIFF" or chunk[8:12] != b"WEBP":
            break
        levels.append((max(1, width >> len(levels)), max(1, height >> len(levels)), chunk))
        at += 4 + size
    return levels


def shrink(webp, width, height):
    """A WebP no wider than THUMB_MAX made from a larger one, or None without Pillow."""
    try:
        from PIL import Image
    except ImportError:
        return None
    scale = THUMB_MAX / max(width, height)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    with Image.open(io.BytesIO(webp)) as img:
        small = img.convert("RGBA").resize(size, Image.LANCZOS)
    out = io.BytesIO()
    small.save(out, "WEBP", quality=85, method=6)
    return size[0], size[1], out.getvalue()


def image_name(icon):
    """A file name for a picture path: "res://Assets/Items/SteelBar.png" is "items/steel-bar"."""
    rel = re.sub(r"^res://(Assets/)?", "", icon)
    rel = re.sub(r"\.[A-Za-z0-9]+$", "", rel)
    return "/".join(kebab(part) for part in rel.split("/") if part)


def write_if_changed(path, data):
    if os.path.isfile(path) and os.path.getsize(path) == len(data):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def extract(exe_path, icons, out_dir):
    """Write every picture in `icons` under out_dir. Returns {icon: where it went and its size}.

    A picture the game's files do not contain is left out of the result, and so is the
    game's "missing artwork" stand-in.
    """
    info = pck.read_index(exe_path)
    imports = {key[:-len(".import")]: key for key in info.entries if key.endswith(".import")}
    found = {}
    for icon in sorted(set(icons)):
        if not icon or PLACEHOLDER in icon:
            continue
        note = imports.get(icon.replace("res://", ""))
        if not note:
            continue
        m = re.search(r'path="res://([^"]+)"', pck.read_file(info, note).decode("utf8", "replace"))
        if not m or m.group(1) not in info.entries:
            continue
        levels = texture_levels(pck.read_file(info, m.group(1)))
        if not levels:
            continue
        name = image_name(icon)
        width, height, full = levels[0]
        entry = {"src": f"{name}.webp", "w": width, "h": height}
        write_if_changed(os.path.join(out_dir, *entry["src"].split("/")), full)
        if max(width, height) > THUMB_MAX:
            thumb_path = os.path.join(out_dir, *f"{name}.t.webp".split("/"))
            small = next(((w, h, d) for w, h, d in levels if max(w, h) <= THUMB_MAX), None)
            if small is None and os.path.isfile(thumb_path):
                scale = THUMB_MAX / max(width, height)
                small = (max(1, round(width * scale)), max(1, round(height * scale)), None)
            elif small is None:
                small = shrink(full, width, height)
            if small:
                entry.update(thumb=f"{name}.t.webp", tw=small[0], th=small[1])
                if small[2] is not None:
                    write_if_changed(thumb_path, small[2])
        found[icon] = entry
    return found
