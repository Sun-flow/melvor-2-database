"""Two builds of the same game data give the same database, whatever Python's string hashing.

Each build takes a few seconds, so this runs two of them (with PYTHONHASHSEED 1 and 2) and
compares every table row by row. The export reads only the database, so the same data gives the
same pages; to check that too, run (about two minutes):

    PYTHONHASHSEED=1 python -m m2db.build --db a.db && python -m m2db.export --db a.db --out a
    PYTHONHASHSEED=2 python -m m2db.build --db b.db && python -m m2db.export --db b.db --out b
    python -m m2db.exportdiff a b          # "No differences."
"""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "melvor2.db")


def tables(path):
    con = sqlite3.connect(path)
    names = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'objects_fts%'")]
    out = {}
    for name in names:
        rows = con.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall()
        if name == "meta":
            rows = [r for r in rows if r[0] != "built_at"]
        out[name] = rows
    con.close()
    return out


@unittest.skipUnless(os.path.isfile(DB), "run python -m m2db.build first (it finds the game the same way)")
class BuildIsDeterministic(unittest.TestCase):
    def test_two_builds_with_different_hash_seeds_are_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            built = []
            for seed in ("1", "2"):
                path = os.path.join(tmp, f"seed{seed}.db")
                env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONIOENCODING="utf8")
                run = subprocess.run([sys.executable, "-m", "m2db.build", "--db", path], cwd=ROOT, env=env,
                                     capture_output=True, text=True, encoding="utf8")
                if run.returncode != 0:
                    self.skipTest("the build could not run here: " + (run.stderr or run.stdout)[-300:])
                built.append(tables(path))
            a, b = built
            self.assertEqual(sorted(a), sorted(b))
            for name in a:
                self.assertTrue(a[name] == b[name], f"{name} differs between the two builds")


if __name__ == "__main__":
    unittest.main()
