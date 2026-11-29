"""Read-only reader for the Godot PCK archive embedded in the Melvor Idle 2 executable.

The game executable is only ever opened in 'rb' mode. Nothing is written next to it.
"""
from __future__ import annotations

import os
import re
import struct
from dataclasses import dataclass

NUL = bytes([0])


@dataclass
class PckEntry:
    path: str      # path inside the archive, e.g. "Data/Packages/MelvorBase.json"
    offset: int    # absolute byte offset inside the executable
    size: int
    flags: int


@dataclass
class PckInfo:
    exe_path: str
    pck_offset: int
    format_version: int
    godot_version: str
    entries: dict[str, PckEntry]


def find_game_dir(explicit: str | None = None) -> str:
    """Locate the Melvor Idle 2 install. Never matches the original 'Melvor Idle' folder."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("MELVOR2_DIR"):
        candidates.append(os.environ["MELVOR2_DIR"])
    steam_roots = [
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
        os.path.expanduser("~/.steam/steam"),
        os.path.expanduser("~/Library/Application Support/Steam"),
    ]
    libs = []
    for root in steam_roots:
        vdf = os.path.join(root, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            libs.append(root)
            with open(vdf, "r", encoding="utf8", errors="replace") as f:
                for m in re.finditer(r'"path"\s+"([^"]+)"', f.read()):
                    libs.append(m.group(1).replace("\\\\", "\\"))
    for lib in libs:
        candidates.append(os.path.join(lib, "steamapps", "common", "Melvor Idle 2"))
    for c in candidates:
        if os.path.isfile(os.path.join(c, "Melvor2.exe")):
            return os.path.abspath(c)
    raise FileNotFoundError(
        "Could not find a Melvor Idle 2 install (a folder containing Melvor2.exe). "
        "Pass --game-dir or set MELVOR2_DIR."
    )


def read_index(exe_path: str) -> PckInfo:
    with open(exe_path, "rb") as f:
        f.seek(0x3C)
        pe = struct.unpack("<I", f.read(4))[0]
        f.seek(pe + 6)
        nsections = struct.unpack("<H", f.read(2))[0]
        f.seek(pe + 20)
        opt_size = struct.unpack("<H", f.read(2))[0]
        f.seek(pe + 24 + opt_size)
        start = None
        for _ in range(nsections):
            sec = f.read(40)
            if sec[:8].rstrip(NUL) == b"pck":
                start = struct.unpack("<I", sec[20:24])[0]
        if start is None:
            raise ValueError("No 'pck' section in executable; is this a Godot export with an embedded PCK?")
        f.seek(start)
        if f.read(4) != b"GDPC":
            raise ValueError("Bad PCK magic")
        fmt, vmaj, vmin, vpat = struct.unpack("<4I", f.read(16))
        if fmt < 3:
            raise ValueError(f"Unsupported PCK format {fmt} (expected >= 3)")
        flags, files_base = struct.unpack("<IQ", f.read(12))
        dir_off = struct.unpack("<Q", f.read(8))[0]
        if flags & 1:
            raise ValueError("PCK directory is encrypted; cannot read")
        rel = bool(flags & 2)
        f.seek(start + dir_off)
        count = struct.unpack("<I", f.read(4))[0]
        base = files_base + (start if rel else 0)
        entries: dict[str, PckEntry] = {}
        for _ in range(count):
            ln = struct.unpack("<I", f.read(4))[0]
            path = f.read(ln).rstrip(NUL).decode("utf8")
            off, size = struct.unpack("<QQ", f.read(16))
            f.read(16)  # md5
            eflags = struct.unpack("<I", f.read(4))[0]
            entries[path] = PckEntry(path, base + off, size, eflags)
    return PckInfo(exe_path, start, fmt, f"{vmaj}.{vmin}.{vpat}", entries)


def read_file(info: PckInfo, path: str) -> bytes:
    e = info.entries[path]
    if e.flags & 1:
        raise ValueError(f"{path} is encrypted")
    with open(info.exe_path, "rb") as f:
        f.seek(e.offset)
        return f.read(e.size)
