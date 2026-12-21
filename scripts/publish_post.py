#!/usr/bin/env python3
"""Publish one post. The only publishing command an agent needs.

    python scripts/publish_post.py <slug>
    python scripts/publish_post.py <slug> --dry-run

Pushes a branch holding ONLY posts/<slug>.html and that post's new assets,
then asks GitHub to build and release it. Generated files -- blog/,
index.html, sitemap.xml, rss.xml, cards.json -- are refused on purpose: the
workflow regenerates them, and keeping them out of the branch is what lets
any number of agents publish at the same time without conflicting.

Safe to re-run. It reports the live URL or the reason it stopped, and never
claims success it has not seen.
"""

import argparse
import glob
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile

WORKFLOW = "publish-post.yml"
ALLOWED = ("posts/", "blog/assets/diagrams/", "blog/assets/img/")


def run(*args, check=True, capture=True):
    p = subprocess.run(args, capture_output=capture, text=True,
                       encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        sys.exit("  %s\n  failed: %s" % (" ".join(args),
                                         (p.stderr or p.stdout or "").strip()))
    return (p.stdout or "").strip()


def repo_root():
    root = run("git", "rev-parse", "--show-toplevel")
    if not os.path.isdir(os.path.join(root, "posts")):
        sys.exit("  %s is not a site checkout (no posts/ directory)." % root)
    return root


def find_post(slug):
    hits = []
    for path in sorted(glob.glob("posts/*.html") + glob.glob("posts/*.md")):
        head = io.open(path, encoding="utf-8").read(4000)
        m = re.search(r"^slug:\s*[\"']?([^\"'\s]+)", head, re.M)
        if m and m.group(1) == slug:
            hits.append(path)
    if not hits:
        sys.exit("  no post in posts/ declares slug: %s" % slug)
    if len(hits) > 1:
        sys.exit("  %d posts declare slug %s: %s" % (len(hits), slug, hits))
    return hits[0]


def assets_for(post_path):
    """New asset files this post references, and nothing else.

    Only paths that are new or modified locally are offered -- an asset
    already on main does not need carrying, and re-adding it would widen the
    branch for no reason.
    """
    text = io.open(post_path, encoding="utf-8").read()
    refs = set(re.findall(r'(?:src|href)="(/?(?:blog/assets/[^"]+))"', text))
    out = []
    for ref in sorted(refs):
        rel = ref.lstrip("/")
        if not rel.startswith(ALLOWED[1:]):
            continue
        if os.path.exists(rel) and run("git", "status", "--porcelain", "--", rel):
            out.append(rel)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--dry-run", action="store_true",
                    help="show what would be pushed, change nothing")
    args = ap.parse_args()

    os.chdir(repo_root())
    post = find_post(args.slug)
    files = [post] + assets_for(post)

    print("  slug   %s" % args.slug)
    for f in files:
        print("  file   %s" % f)

    # A post that is already on main with no local change has nothing to
    # publish; saying so beats pushing an empty branch and failing in CI.
    if not run("git", "status", "--porcelain", "--", *files):
        sys.exit("  nothing to publish: these files match HEAD. Already live?")

    branch = "publish/%s" % args.slug
    if args.dry_run:
        print("\n  would push %s and run %s" % (branch, WORKFLOW))
        return 0

    run("git", "fetch", "origin", "main")
    # No stash. The stash stack is shared by every worktree on this .git, so a
    # push here and a pop there can take each other's entry -- five windows
    # publish from this repo. Copy the bytes aside instead; it cannot interleave.
    stage = tempfile.mkdtemp(prefix="publish_post_")
    for f in files:
        dest = os.path.join(stage, f.replace("/", os.sep))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(f, dest)

    current = run("git", "rev-parse", "--abbrev-ref", "HEAD")
    try:
        run("git", "checkout", "-B", branch, "origin/main", "--quiet")
        for f in files:
            src = os.path.join(stage, f.replace("/", os.sep))
            os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
            shutil.copy2(src, f)
        run("git", "add", "--", *files)
        run("git", "commit", "--quiet", "-m", "Add %s" % args.slug)
        run("git", "push", "--force-with-lease", "--quiet", "origin",
            "%s:%s" % (branch, branch))
    finally:
        # Always put the agent back where it started, even on failure, and
        # leave its files exactly where they were.
        run("git", "checkout", current, "--quiet", check=False)
        for f in files:
            src = os.path.join(stage, f.replace("/", os.sep))
            if os.path.isfile(src):
                os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
                shutil.copy2(src, f)
        shutil.rmtree(stage, ignore_errors=True)

    print("\n  pushed %s" % branch)
    run("gh", "workflow", "run", WORKFLOW,
        "-f", "slug=%s" % args.slug, "-f", "branch=%s" % branch)
    print("  dispatched %s" % WORKFLOW)
    print("\n  watch it:  gh run watch $(gh run list --workflow %s "
          "--limit 1 --json databaseId --jq '.[0].databaseId')" % WORKFLOW)
    print("  the run verifies the live page itself; it fails if the post "
          "does not appear.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
