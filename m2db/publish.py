"""Build the static site for GitHub Pages and publish it.

Usage:  python -m m2db.publish [--build-only] [--skip-export] [--base /melvor-2-database]

GitHub cannot build the site itself: the build starts from the game's install, which is
only on this machine. So this builds here, pushes the finished files to the `site-dist`
branch as a single commit, and asks the "Deploy site to GitHub Pages" workflow to publish
that branch.

Steps:
  1. python -m m2db.export          (skipped with --skip-export)
  2. astro build, for the Pages address, into site/dist-pages
  3. push site/dist-pages to the site-dist branch   (skipped with --build-only)
  4. start the deploy workflow                      (skipped with --build-only)

The database must already be built (python -m m2db.build).
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
OUT = os.path.join(SITE, "dist-pages")
BRANCH = "site-dist"
WORKFLOW = "deploy-pages.yml"


def run(args, cwd=ROOT, env=None, capture=False):
    print("  $", " ".join(args))
    done = subprocess.run(args, cwd=cwd, env=env, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None)
    return done.stdout.strip() if capture else None


def find(tool, fallback=None):
    path = shutil.which(tool) or (fallback if fallback and os.path.isfile(fallback) else None)
    if not path:
        sys.exit(f"{tool} was not found on PATH.")
    return path


def build(base, skip_export):
    if not skip_export:
        run([sys.executable, "-m", "m2db.export"])
    astro = os.path.join(SITE, "node_modules", "astro", "bin", "astro.mjs")
    if not os.path.isfile(astro):
        sys.exit("site/node_modules is missing. Run:  cd site && npm install")
    env = dict(os.environ, M2_BASE=base, M2_OUT="./dist-pages", M2_EXPORT=os.path.join(ROOT, "data", "export"))
    run([find("node"), astro, "build"], cwd=SITE, env=env)
    # Tells GitHub Pages to serve the files as they are, including folders that start with "_".
    open(os.path.join(OUT, ".nojekyll"), "w").close()


def push():
    git = find("git")
    remote = run([git, "remote", "get-url", "origin"], capture=True)
    name = run([git, "config", "user.name"], capture=True)
    email = run([git, "config", "user.email"], capture=True)
    source = run([git, "rev-parse", "--short", "HEAD"], capture=True)
    # A fresh repository each time, so the branch holds one commit and never keeps old builds.
    shutil.rmtree(os.path.join(OUT, ".git"), ignore_errors=True)
    try:
        run([git, "init", "-q", "-b", BRANCH], cwd=OUT)
        run([git, "add", "-A"], cwd=OUT)
        run([git, "-c", f"user.name={name}", "-c", f"user.email={email}", "commit", "-q",
             "-m", f"Built site from {source}"], cwd=OUT)
        run([git, "push", "-q", "--force", remote, f"{BRANCH}:{BRANCH}"], cwd=OUT)
    finally:
        shutil.rmtree(os.path.join(OUT, ".git"), ignore_errors=True)


def deploy():
    gh = find("gh", r"C:\Program Files\GitHub CLI\gh.exe")
    run([gh, "workflow", "run", WORKFLOW, "--ref", "main"])
    print("Deploy started. Watch it with:  gh run watch")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", default="/melvor-2-database", help="the folder the site is served from")
    ap.add_argument("--skip-export", action="store_true", help="reuse data/export as it is")
    ap.add_argument("--build-only", action="store_true", help="build site/dist-pages and stop")
    args = ap.parse_args(argv)
    build(args.base, args.skip_export)
    if args.build_only:
        print(f"Built {OUT}. Nothing was pushed.")
        return
    push()
    deploy()


if __name__ == "__main__":
    main()
