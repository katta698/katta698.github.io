#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run every pre-publish check, in order, for any series on this site.

    python scripts/prepublish.py --series az          # before publishing Azure
    python scripts/prepublish.py --series gcpweekly
    python scripts/prepublish.py az-002               # one post
    python scripts/prepublish.py                      # everything, all series
    python scripts/prepublish.py --offline            # skip network checks
    python scripts/prepublish.py --ci                 # what prepublish.yml runs

Why this exists
---------------
The checks were built one at a time, each in response to something that shipped
broken, and each ended up as its own command. By the time there were four, the
real failure mode was no longer a missing check -- it was a person publishing
after running two of them.

That is not hypothetical here: `verify_claims.py` and `check_prose.py` both
found real defects in already-published posts the moment they were first run,
in posts that had passed every check that existed at the time.

So this is the one command to remember, and the answer to "what do I run before
publishing" is now the same sentence for AWS, Azure and GCP.

What it runs, and why in this order
-----------------------------------
1. `validate_arch_post.py`  structure, nav, diagrams, badge/source parity, and
                            (unless --offline) that every cited page resolves.
                            First because a post with a swallowed body or a
                            missing section is not worth checking the prose of.
2. `verify_claims.py`       every figure a claim attributes to a page is
                            actually on that page. Network; skipped by
                            --offline.
3. `check_prose.py`         retired product names, misspellings, doubled words.
4. `check_page_structure.py` where things sit on the served page, not what
                            colour they are: post navigation inside the site
                            header, two Next links, unbalanced tags or comments,
                            an empty post-nav, a page that is not valid UTF-8.
5. `check_index_complete.py` that every post in posts/ actually reached the
                            index, cards.json and rss.xml. This is the failure
                            with no symptom: four worktrees publish to one
                            branch, and a window that syncs before rebasing
                            rebuilds the index without another window's post.
                            The post's own page serves fine; its card, filter
                            count, RSS item and cards.json entry are absent, and
                            nothing errors. It happened on 2026-08-17 -- a9bbdd6
                            shipped an index missing an Azure post published
                            fifteen minutes earlier, and was noticed only
                            because a person went looking for it.
6. `fix_series_nav.py --check` that Previous/Next on the hand-built pages still
                            agrees with strict date order across every series.
7. `audit_claims.py`        which printed figures appear in no claim at all.
                            Reports rather than fails -- deciding which numbers
                            matter is a judgement, so it never blocks.

Checks 4, 5 and 6 are site-wide, not per-post, and ignore the post arguments.
They are cheap and they are exactly the checks a scoped run would miss:
publishing a post changes its NEIGHBOUR's nav and rewrites the shared index, so
the page that breaks is one this push does not touch -- and in the index case,
the post that disappears belongs to a different window entirely.

Both were written after the bug they catch and then left unwired, which is the
same failure this file exists to prevent -- a check nobody runs. `fix_series_nav`
scoped Previous/Next per series at first, making the 32 hand-built architecture
pages the only ones on the site that navigated differently from the ~110 pages
sync_blog.py generates; with three series publishing daily that put a dead end at
the front of each. Nothing failed. It was noticed by a person looking at a page.

Exit code is non-zero if any blocking check failed, so it can gate a workflow.
`audit_claims.py` is advisory and never changes the exit code.

--ci, and why it is not just --offline
--------------------------------------
Checks 1 and 2 fetch vendor documentation, so both can fail for reasons that
have nothing to do with the post: an edge returning 503, a DNS blip, a runner
without egress. Left alone, that makes the gate in `prepublish.yml` fail on
good posts at random, and a gate that cries wolf gets disabled -- at which
point the findings that *were* real stop being read.

`--offline` is the wrong answer to that. It does not run the network checks at
all, so a claim citing a figure that is not on the page sails through, and the
most valuable check in the set is the one CI never performs.

`--ci` keeps them running and narrows what they are allowed to fail on: a
finding blocks when the page loaded and the post was wrong about it, and
reports without blocking when the page could not be read. Structure and prose
are unaffected -- they need no network, so they block unconditionally.

Mechanically: `verify_claims.py --fail-on missing`, plus the transient-status
retry in `validate_arch_post.py`, which downgrades 429/5xx to a warning after
three attempts while leaving 404 an error. Both still print everything they
found; only the exit code changes.
"""
import argparse
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# (script, blocking, needs_network, passes_series, passes_posts)
#
# check_page_structure.py and fix_series_nav.py take neither --series nor post
# names: both look at every served page. That is deliberate rather than an
# omission -- publishing a post rewrites its neighbour's Previous/Next, so the
# page a scoped run would need to check is the one the push did not touch.
CHECKS = [
    ("validate_arch_post.py",   True,  True,  True,  True),
    ("verify_claims.py",        True,  True,  True,  True),
    ("check_prose.py",          True,  False, True,  True),
    # The half of a post nothing else reads. verify_claims.py confirms every
    # claim is on its cited page and the verbatim pass confirms every quotation
    # is exact -- both come back clean. Every correction Jay has sent has been
    # about the unquoted sentence next to the quote: an absolute the docs never
    # stated (#110, #111, #113, #124, #127, #132), a recommendation read as a
    # requirement (#123, then #132 again nine posts later), or a mechanism
    # asserted from an outcome (#107, #118, #120, #131).
    #
    # ADVISORY and low precision on purpose. It flags absolute language in
    # paragraphs that cite nothing, which catches editorial absolutes as well
    # as factual ones -- roughly seven sentences a post, most of them fine.
    # It is a read-list, not a gate, and promoting it to blocking would make it
    # the thing people learn to skip. Its canaries are the real pre-correction
    # sentences, so it fails loudly if it stops catching what it was built for.
    ("check_unbacked_absolutes.py", False, False, True,  True),
    ("check_page_structure.py", True,  False, False, False),
    # Diagrams, not prose: an inline SVG that leans on currentColor renders
    # correctly inline and vanishes once blog.js lightboxes it. Every other
    # check here is about content, so nothing caught that until a reader did.
    ("check_theme_render.py",   True,  False, True,  True),
    # The stylesheet half of the same problem. check_theme_render.py asks
    # whether a diagram survives being re-coloured; this asks whether dark mode
    # ever reaches an element at all. `code.inline` sat inside the dark
    # blanket's :not(code) exclusion and kept a white chip on a dark page, on
    # every post using inline code, until a reader asked about it on
    # 2026-08-28. Nothing caught it because every other check reads posts and
    # this lived in blog.css.
    ("check_dark_theme.py",     True,  False, True,  True),
    # Text that cannot be read against what is behind it. BLOCKING as of
    # 2026-10-05, and the change is narrow: the checker itself now fails only
    # on pages that are currently clean (STRICT in check_contrast.py), while
    # still reporting the ~40 pre-existing findings on /, /blog/ and
    # /now.html without stopping anything. The original reasoning for
    # advisory -- a gate that fails every run from day one is a gate people
    # learn to skip -- still holds and is what the page list protects.
    #
    # What changed is that advisory was measured and found insufficient. The
    # GitHub incident badges shipped at 1.05:1 in light mode and were
    # reported by a reader, not by a check. This check HAD caught them: it
    # printed 1.05:1 and 1.51:1 on that page, in that run, and the push went
    # out anyway because findings print on every run and these looked like
    # the backlog. A finding nobody can distinguish from noise is not a
    # finding.
    ("check_contrast.py",       True,  False, False, False),
    # Nothing arrives after first paint. Blocking, and offline: it was
    # reported by a reader from a phone three times before it was checked
    # once, each time on a different page, and each time it was fixed in
    # isolation because nothing held the pages to one another. Browser-based
    # and so not cheap, but it runs at one width on sixteen pages -- the
    # alternative is a fourth report.
    ("check_entrance_blink.py", True,  False, False, False),
    # Whether the page knows everything the vendor told it. Blocking, and
    # offline. Every other check here asks whether what is ON the page is
    # correct; this asks whether anything is MISSING, which is a different
    # question and the one nothing was asking. Five Google incidents reached
    # the page with no region while the store held regions: ["us-central1"],
    # and nothing failed -- a dropped field looks exactly like "the vendor did
    # not say" unless something compares the two.
    ("check_status_fields.py",  True,  False, False, False),
    # The generalisation of the one above. Every cosmetic defect a reader has
    # found on this site has had the same shape: three vendors describe one
    # thing differently, a reader takes one shape, and the rest is dropped
    # silently -- an absent field renders exactly like "the vendor did not
    # say". This prints the per-vendor fill rate for every field in every
    # store and fails on an asymmetry nobody has written a reason for. Both
    # answers are legitimate; what is not legitimate is not knowing which.
    ("check_vendor_shapes.py",  True,  False, False, False),
    # Whether links actually go anywhere. Blocking, because the structural mode
    # runs offline and a malformed host is always a bug in this repo -- never
    # the network. Every Google incident link on the status page pointed at
    # "status.cloud.google.comincidents/..." for want of one slash, and nothing
    # here checked that a hyperlink resolved, so the whole category was
    # untested while contrast and structure were watched closely.
    # The live fetch stays opt-in (--live): a vendor's site being slow must not
    # be able to block a publish.
    ("check_links.py",          True,  False, False, False),
    # One cloud palette across every file that colour-codes AWS, Azure and
    # Google. Blocking, and offline: a near-miss hex looks correct on its own
    # page and only shows up when a reader moves between pages, which is
    # exactly the kind of thing review never catches. Two files had coloured
    # Google and Azure the same blue, 6 apart in RGB, for who knows how long.
    ("check_cloud_colors.py",   True,  False, False, False),
    # Developer leftovers that reach a reader: conflict markers, template
    # placeholders, printf specifiers, links to raw data files, internal ids.
    # Blocking, because every rule in it corresponds to something that actually
    # shipped to this live site in one day and was found by a person reading
    # the page rather than by any of the checks above -- all of which passed.
    ("check_reader_facing.py",   True,  False, False, False),
    # The head is the half of a page no reader looks at and every
    # share, search result and browser tab depends on. Eleven pages
    # served with no og block, no canonical, no feed links and no
    # favicon because one description substitution used ".*?" with
    # re.S against a self-closing tag and ran to the next '">' in
    # the head. Nothing reported it: re.sub returns the string
    # unchanged on no match, and a head missing tags renders
    # perfectly. Blocking, and it reads the BUILT pages, so a
    # builder that writes its own head still has to carry them.
    ("check_head_meta.py",      True,  False, False, False),
    # Screenshots are numbered in capture order, so inside "How We Built It"
    # they must ascend -- a lower number after a higher one is a picture of
    # live state sitting above the step that creates it. Week 18 shipped that
    # twice in one day and a reader found both. Scoped to changed posts, so it
    # gates what is being published rather than re-litigating the archive.
    # Site-wide, not scoped to the diff. The archive is clean as of
    # 2026-09-12, so a full pass costs nothing and cannot cry wolf -- and it
    # means a post cannot drift back later without a red run.
    ("check_figure_order.py",    True,  False, False, False),

    # A "Step N" in prose must point at the step it names, and a sentence that
    # says the deploy happens at Step N must land on a step that is one. GCP
    # Week 16 renumbered its figures at publication, which moved the HCP apply
    # from Step 4 to Step 5, and left behind "the apply at Step 4 is what
    # actually created everything". A reader asked whether the first four steps
    # were done by hand -- which is what the stale sentence says. Every other
    # check passed: the figures ascended, each had a note, the deploy step
    # existed. None compared the numbers in the prose against the headings.
    ("check_step_refs.py",       True,  False, False, False),

    # A section heading that names a form is a promise. "Architecture -- How It
    # Fits Together" with only an ASCII <pre> under it, and "What You Need to
    # Know -- Skills & Tools" with no list of either, both shipped in the GCP
    # series and both were found by Jay reading the page. Presence only; this
    # cannot judge whether a diagram is any good.
    ("check_lab_post_shape.py",  True,  False, True,  True),

    # No GCP account identifier in a GCP lab post. Added 2026-10-25 after the
    # published Week 09 post was found carrying two project numbers, in default
    # Compute Engine service account addresses, for a day. The screenshots were
    # masked correctly by the lab's capture tooling and the lab repo has its own
    # sweep; neither covers post prose in THIS repository, which is where the
    # leak was. It matches derived values AND the shape of the leak, and exits
    # non-zero rather than reporting a pass if it cannot derive the values.
    ("check_gcp_identifiers.py", True,  False, False, True),

    # A post going live for the first time must carry today's date. Week 20 was
    # written on 24 Sep, reviewed for two days, and published on the 26th
    # reading "Sep 24" -- Jay found it on the site. Weeks 18 and 19 were written
    # and published the same day, so their dates were right by accident and this
    # never came up until a review separated the two. Already-published posts
    # are exempt: editing a post later does not change when it was published.
    # The share of checks that can prove they work may rise and must never
    # fall. Counted the day Jay asked how to break the fix-recur-fix loop:
    # 3 of 73. The other 70 are in the position the sign-in guard was in the
    # day before -- green every run, never once watched to fail. Blocking, so
    # a new check cannot ship without a self-test; advisory would put it in the
    # same drawer as the account-id warning that was true and ignored for
    # twelve days.
    ("check_selftest_ratchet.py", True, False, False, False),
    ("check_publish_date.py",   True,  False, False, False),

    ("check_index_complete.py", True,  False, False, False),

    # Is the served page even built from the post that was committed?
    # check_index_complete.py above asks whether a post REACHED the generated
    # surfaces and skips drafts, which are deliberately absent from all of
    # them. This asks a different question of every post including drafts: is
    # blog/<slug>/index.html older than posts/<slug>.html. A posts/-only
    # commit pushes clean, lands on origin, and serves the previous version
    # forever -- three pushes did exactly that on 2026-10-16 and each one was
    # reported as delivered.
    ("check_built_pages_current.py", True, False, False, True),
    ("fix_series_nav.py",       True,  False, False, False),
    # Is anything MISSING? Every other check here inspects what is on the page,
    # so a hand-written structural element that gets dropped is invisible to
    # all of them: gcpweekly-006 shipped with no "On this page" block and all
    # 41 checks passed. This one derives each series' skeleton from the series
    # itself -- the classes present in >=90% of the OTHER posts -- so it catches
    # the next omission too, not just the one that prompted it.
    #
    # Advisory, deliberately. A first run found 59 departures across 10 series,
    # nearly all of them pre-existing and in series this window does not own.
    # Making it blocking would stop every window's push for somebody else's
    # backlog, which is how a useful check gets deleted. Read it, fix your own
    # series, and promote it to blocking once the count is near zero.
    ("check_series_skeleton.py", False, False, False, False),
    # The announcement store behind /intelligence/whats-new/. Nothing else in
    # this list reads it, and every way it breaks is silent: a stalled ingest,
    # a dead feed or a tagging regression all look exactly like a quiet week.
    # A stale "what's new" page is worse than no page -- it makes a claim about
    # the present out of the past, and a reader cannot tell.
    ("check_news.py",           True,  False, False, False),
    # The job-to-service mapping behind /intelligence/services/. Editorial,
    # so it rots when a cloud renames something -- and the first alias is
    # also the cell's label, so a dead one prints a service that does not
    # exist beside a real number. It found five on its first run.
    ("check_services_jobs.py",  True,  False, False, False),
    ("check_deploy_triggers.py", True,  False, False, False),
    # The half of a post the other checks cannot see. verify_claims.py checks
    # quotations and validate_arch_post.py checks arithmetic that carries a
    # claim; neither can see a sentence written in the author's own voice, and
    # every factual error found in this series so far has been exactly that.
    # Blocking only for defects in example policy code, which are unambiguous
    # and have shipped twice; prose findings are advisory for the same reason
    # audit_claims.py is.
    ("check_assertions.py",     True,  False, True,  True),
    # The blind spot in verify_claims.py: it checks the source I chose, never
    # whether I chose the right one. Architecture #48 priced AWS CloudTrail
    # Lake in detail, citing the pricing page, which carries rates and says
    # nothing about availability -- the service had been closed to new
    # customers since 31 May 2026 and the notice sits on the Lake user guide
    # page the post never opened. Every check passed; a reader found it.
    # Advisory rather than blocking: a pricing page cited without its
    # documentation is a prompt to go and look, not proof of an error, and
    # three older posts are in that state already.
    ("check_sources.py",        False, False, True,  False),
    ("audit_claims.py",         False, False, False, True),
    # Not about a post's content: about whether a published post reaches the
    # reader at all. CLAUDE.md forbids cache-first HTML in as many words --
    # "Navigations are network-first so a live fix to a post page takes effect
    # on the next load" -- and sw.template.js stopped doing that on
    # 2026-09-14. Nothing said so, so a post published with both floating
    # controls present in its HTML appeared to lack them for four days, and
    # again on the next publish: every reload returned the previous copy.
    ("check_sw_strategy.py",    False, False, False, False),
    # The other half of the same question. check_sw_strategy asks whether a
    # published post REACHES the reader; this asks whether it looks like every
    # other post once it does. Two faults on 2026-09-15 were the same species
    # -- a page differing from its neighbours in the shared shell -- and both
    # survived because nothing compared posts against each other.
    # check_shell_consistency.py does exactly this, properly, and only across
    # the five top-level tabs; the 248 post pages were compared to nothing.
    # Advisory while one page is still outstanding.
    ("check_post_shell.py",     False, False, False, False),
    # The third consistency question. check_post_shell compares the served
    # SHELL across posts; this compares the POST -- its front matter and its
    # structure -- against the rest of its own series. Asked for directly:
    # "certain posts are missing a few things and I don't have time to look at
    # each and every post." Advisory: a post shorter than its neighbours, or
    # without a table, is an editorial choice far more often than a defect.
    ("check_series_pattern.py", False, False, True,  False),
]


def git_state_is_clean_enough():
    """Refuse to publish out of a half-finished or stale rebase.

    **Ask git where its directory is; never test a literal `.git/rebase-merge`.**
    In a worktree `.git` is a *file* pointing elsewhere, so the real state lives
    under `<repo>/.git/worktrees/<name>/`. Testing the literal path reports "no
    rebase in progress" while one is stuck.

    That is not hypothetical. On 2026-08-19 a `git rebase` hit a command
    timeout and died mid-run, leaving a stale `rebase-merge` directory. Every
    later rebase refused to start, and the hand-rolled check that should have
    caught it was looking at a path that does not exist in a worktree, so it
    reported the tree as clean. Recovery cost a detached HEAD and a branch
    pointer that had to be moved by hand.

    Returns (ok, message).
    """
    try:
        git_dir = subprocess.run(
            ["git", "rev-parse", "--git-dir"], cwd=ROOT,
            capture_output=True, text=True, check=True).stdout.strip()
    except Exception as exc:                                  # noqa: BLE001
        # Not fatal: a source tree without git still publishes fine.
        return True, "could not determine the git dir (%s); skipping" % exc

    if not os.path.isabs(git_dir):
        git_dir = os.path.join(ROOT, git_dir)

    for name in ("rebase-merge", "rebase-apply"):
        path = os.path.join(git_dir, name)
        if os.path.isdir(path):
            return False, (
                "a rebase is in progress or was left behind:\n"
                "  %s\n"
                "Finish it with `git rebase --continue`, abandon it with "
                "`git rebase --abort`, or if neither applies, remove that "
                "directory. Publishing from this state pushes a tree git does "
                "not consider settled." % path)
    return True, ""


def run(script, args):
    import time
    started = time.monotonic()
    print("\n" + "=" * 74)
    print("  %s %s" % (script, " ".join(args)))
    print("=" * 74)
    proc = subprocess.run([sys.executable, os.path.join(HERE, script)] + args,
                          cwd=ROOT)
    print("  %s took %.1fs" % (script, time.monotonic()-started), flush=True)
    return proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts", nargs="*", help="substring of a post filename")
    ap.add_argument("--series", help="restrict to one series key")
    ap.add_argument("--offline", action="store_true",
                    help="skip the checks that fetch vendor pages")
    ap.add_argument("--ci", action="store_true",
                    help="run the network checks but let them fail only on a "
                         "real defect, not on an unreachable page")
    ap.add_argument("--sitewide-only", action="store_true",
                    help="run only the checks that another window's push can "
                         "invalidate; skip the per-post ones")
    args = ap.parse_args()

    if args.ci and args.offline:
        print("--ci and --offline are contradictory: --offline does not run "
              "the network checks at all, so there is nothing for --ci to "
              "narrow. Pick one.")
        return 2

    ok, why = git_state_is_clean_enough()
    if not ok:
        print("\n" + "=" * 74)
        print("  GIT STATE")
        print("=" * 74)
        print("  " + why.replace("\n", "\n  "))
        print("\n  DO NOT PUBLISH — resolve the rebase first.")
        return 1

    results, blocked = [], False
    for script, blocking, network, takes_series, takes_posts in CHECKS:
        # --sitewide-only exists for publish.py's convergence loop. When another
        # window pushes mid-run, the tree changes underneath us and has to be
        # re-verified -- but only the site-wide invariants can actually have
        # changed. Whether THIS post's cited pages resolve does not depend on
        # what else landed, and re-fetching every link on every retry is what
        # made the full run slower than the interval between pushes, so it could
        # never finish against a tree that was still current.
        #
        # The site-wide checks are exactly those that take neither --series nor
        # post names, because they look at every served page by design.
        if args.sitewide_only and (takes_series or takes_posts):
            continue
        if network and args.offline:
            results.append((script, "skipped (offline)"))
            continue

        argv = []
        if takes_series and args.series:
            argv += ["--series", args.series]
        if takes_posts and args.posts:
            argv += list(args.posts)
        # Only validate_arch_post.py knows how to fetch cited pages itself; the
        # rest fetch unconditionally or not at all.
        if script == "validate_arch_post.py" and not args.offline:
            argv.append("--check-links")
        # See "--ci" above: a page that would not load is not a defect in the
        # post, and must not fail an automated gate.
        if script == "verify_claims.py" and args.ci:
            argv += ["--fail-on", "missing"]
        # fix_series_nav.py REWRITES pages when run bare. A gate must report,
        # never edit -- a CI run that silently corrected the tree would make the
        # push pass while the committed pages stayed wrong.
        if script == "fix_series_nav.py":
            argv.append("--check")

        code = run(script, argv)
        if code == 0:
            results.append((script, "pass"))
        elif not blocking:
            results.append((script, "advisory findings (does not block)"))
        else:
            results.append((script, "FAILED (exit %d)" % code))
            blocked = True

    print("\n" + "=" * 74)
    print("  PRE-PUBLISH SUMMARY%s%s"
          % (" — %s" % args.series if args.series else "",
             "  [ci]" if args.ci else ""))
    print("=" * 74)
    for script, status in results:
        print("  %-26s %s" % (script, status))
    print()
    if args.ci:
        print("  ci mode: unreachable vendor pages reported, not failed.")
    print("  %s" % ("DO NOT PUBLISH — fix the failures above." if blocked
                    else "All blocking checks passed."))
    if (not blocked and len(args.posts) == 1 and not args.sitewide_only
            and not args.offline and not args.ci):
        print("  Validation only. For an explicit owner publish request, follow "
              "the publish-article skill and installed delegated route. "
              "Reconcile existing previews. Never dispatch from this check.")
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
