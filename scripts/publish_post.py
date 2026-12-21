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
        if not os.path.exists(rel):
            continue
        # Differs from main, whether committed, modified or untracked. Asking
        # `git status` here dropped the diagram of any post that had been
        # committed before publishing, which is the documented flow.
        if (run("git", "diff", "--name-only", "origin/main", "--", rel) or
                run("git", "ls-files", "--others", "--exclude-standard", "--", rel)):
            out.append(rel)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--dry-run", action="store_true",
                    help="show what would be pushed, change nothing")
    args = ap.parse_args()

    os.chdir(repo_root())
    run("git", "fetch", "origin", "main")      # assets_for compares against it
    post = find_post(args.slug)
    files = [post] + assets_for(post)

    print("  slug   %s" % args.slug)
    for f in files:
        print("  file   %s" % f)

    # Compare against origin/main, not the working tree.
    #
    # This used to ask `git status --porcelain`, which is empty once the files
    # are committed -- so following the documented flow ("commit the post, then
    # publish") made the script exit claiming there was nothing to publish. It
    # only appeared to work while the files happened to be uncommitted. What
    # matters is whether these bytes differ from main, which is equally true
    # when they are committed, modified or untracked.
    run("git", "fetch", "origin", "main")
    changed = run("git", "diff", "--name-only", "origin/main", "--", *files)
    untracked = run("git", "ls-files", "--others", "--exclude-standard", "--", *files)
    if not changed and not untracked:
        sys.exit("  nothing to publish: these files already match origin/main. "
                 "Already live?")

    branch = "publish/%s" % args.slug
    if args.dry_run:
        print("\n  would push %s and run %s" % (branch, WORKFLOW))
        return 0
    # Build the branch with plumbing, never by switching branches.
    #
    # checkout -B into the agent's worktree fails the moment it holds modified
    # tracked files -- a GCP worktree had 325 regenerated pages and the publish
    # died on "local changes would be overwritten". The version before that
    # used the stash, which is shared by every worktree on this one .git and
    # could take another window's entry. This touches neither: the blob, tree
    # and commit go straight to the object store against origin/main, and HEAD,
    # the index and the working tree are left exactly as they were found.
    base = run("git", "rev-parse", "origin/main")
    idx_dir = tempfile.mkdtemp(prefix="publish_idx_")
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(idx_dir, "index"))

    def git(*args):
        p = subprocess.run(("git",) + args, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=env)
        if p.returncode != 0:
            sys.exit("  git %s failed: %s"
                     % (" ".join(args), (p.stderr or p.stdout or "").strip()))
        return (p.stdout or "").strip()

    try:
        git("read-tree", base)
        for f in files:
            blob = git("hash-object", "-w", "--", f)
            git("update-index", "--add", "--cacheinfo",
                "100644,%s,%s" % (blob, f.replace(os.sep, "/")))
        tree = git("write-tree")
        commit = git("commit-tree", tree, "-p", base, "-m", "Add %s" % args.slug)
        run("git", "push", "--force-with-lease", "--quiet", "origin",
            "%s:refs/heads/%s" % (commit, branch))
    finally:
        shutil.rmtree(idx_dir, ignore_errors=True)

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
