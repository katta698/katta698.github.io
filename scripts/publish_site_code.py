#!/usr/bin/env python3
"""Ship a site-code change: CSS, JS or a build script.

    python scripts/publish_site_code.py <change-name>
    python scripts/publish_site_code.py <change-name> --dry-run

Pushes a branch holding only source files, then asks GitHub to regenerate
blog/ and restamp CSS_VERSION / JS_VERSION across every built page. The
restamp is the point: without it a returning reader keeps the cached asset.

Generated files are refused -- they are rebuilt, so a hand-edited one would
be overwritten. Use scripts/publish_post.py for articles.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile

WORKFLOW = "publish-site-code.yml"
ALLOWED = re.compile(r'^(blog/assets/[^/]+\.(css|js)|scripts/[^/]+\.py)$')
GENERATED = re.compile(
    r'^(index\.html|sitemap\.xml|robots\.txt|blog/index\.html|blog/cards\.json'
    r'|blog/posts\.json|blog/rss\.xml|blog/[^/]+/index\.html)$')


def run(*args, check=True):
    p = subprocess.run(args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        sys.exit("  %s failed: %s" % (" ".join(args),
                                      (p.stderr or p.stdout or "").strip()))
    return (p.stdout or "").strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="short change name, used as the branch suffix")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = run("git", "rev-parse", "--show-toplevel")
    if not os.path.isdir(os.path.join(root, "blog", "assets")):
        sys.exit("  %s is not a site checkout." % root)
    os.chdir(root)

    run("git", "fetch", "origin", "main")
    changed = [l for l in run("git", "diff", "--name-only", "origin/main").split("\n") if l]
    untracked = [l for l in run("git", "ls-files", "--others",
                                "--exclude-standard").split("\n") if l]
    candidates = sorted(set(changed) | set(untracked))

    blocked = [f for f in candidates if GENERATED.match(f)]
    files = [f for f in candidates if ALLOWED.match(f)]
    other = [f for f in candidates if f not in files and f not in blocked]

    for f in files:
        print("  ship   %s" % f)
    for f in blocked:
        print("  REFUSE %s  (generated -- rebuilt by the workflow)" % f)
    for f in other:
        print("  skip   %s  (not a site-code path)" % f)

    if blocked:
        sys.exit("\n  Revert the generated files before shipping: "
                 "git checkout origin/main -- " + " ".join(blocked))
    if not files:
        sys.exit("\n  nothing to ship: no changed CSS, JS or build script.")

    branch = "sitecode/%s" % args.name
    if args.dry_run:
        print("\n  would push %s and run %s" % (branch, WORKFLOW))
        return 0

    # Plumbing, not checkout: the worktree may hold unrelated modified files,
    # and switching branches in it fails or disturbs them.
    base = run("git", "rev-parse", "origin/main")
    idx_dir = tempfile.mkdtemp(prefix="sitecode_idx_")
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(idx_dir, "index"))

    def git(*a):
        p = subprocess.run(("git",) + a, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=env)
        if p.returncode != 0:
            sys.exit("  git %s failed: %s" % (" ".join(a),
                                              (p.stderr or p.stdout or "").strip()))
        return (p.stdout or "").strip()

    try:
        git("read-tree", base)
        for f in files:
            blob = git("hash-object", "-w", "--", f)
            git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, f))
        tree = git("write-tree")
        commit = git("commit-tree", tree, "-p", base, "-m",
                     "Site code: %s" % args.name)
        run("git", "push", "--force-with-lease", "--quiet", "origin",
            "%s:refs/heads/%s" % (commit, branch))
    finally:
        import shutil
        shutil.rmtree(idx_dir, ignore_errors=True)

    print("\n  pushed %s" % branch)
    run("gh", "workflow", "run", WORKFLOW, "-f", "branch=%s" % branch)
    print("  dispatched %s" % WORKFLOW)
    print("  the run restamps every built page and checks a live post serves "
          "the new version.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
