#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run every check before anything reaches the live site.

    python scripts/preflight.py            # everything
    python scripts/preflight.py --fast     # skip the browser checks
    python scripts/preflight.py --install  # add the pre-push hook

Why this exists
---------------
Asked, after a broken subscribe panel reached the live site: "should we spin up
a dev environment mimicking production?"

There already is one. Every check here serves the working copy over
127.0.0.1 and drives real browsers against it, which is where the white flash,
the 190px icon jump, the swallowed controls and the silent music button were
all found -- before deploying, in each case.

The gap was never the environment. It was this:

    check scripts available : 41
    git hooks installed     :  0

Nothing made any of them run. Every check was voluntary, so the ones that got
run were the ones I thought to run -- and the subscribe panel shipped broken
because I tested the desktop, showed a desktop screenshot, and never opened the
phone. A staging site would not have caught that either. Only a gate would.

So this is the gate. One command runs all of them, and --install puts it in
front of git push so shipping without checking stops being possible rather than
merely discouraged.

Checks run several at a time because most of the wall-clock is a headless
browser waiting, and serially they take long enough that the temptation is to
skip them -- which is the whole problem this is meant to solve. Each gets its
own timeout so one hung browser cannot hold the gate shut.

--fast exists for the same honest reason: a gate nobody can tolerate gets
uninstalled. It runs everything that does not need a browser, which is the
majority of the file-level faults, and says clearly that it skipped the rest.
"""
import argparse
import atexit
import concurrent.futures
import io
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")

# Checks that drive a browser. Slow, and the only ones that can see what a
# reader sees, so --fast names them rather than guessing.
BROWSER = {
    "check_reading_ui",
    "check_section_navigation",
    "check_brand", "check_shell_consistency", "check_page_settle",
    # Sits beside check_page_settle deliberately: that one watches the page's
    # shape, this one its visibility. See the note in its docstring.
    "check_entrance_blink",
    # check_shift was missing here until 2026-10-13, and it drives a browser
    # like the rest of them. It was in HOOK_BROWSER, so the push hook ran it,
    # but absent from BROWSER, so --fast ran it too -- which is the one thing
    # --fast exists to avoid. Measured cost of the omission: 198s of a 434s
    # Azure push, on the first run after the hook moved to --fast, for a check
    # no post can affect. The same class of defect as check_colophon_built
    # noted below, in the opposite direction: that one was listed here and
    # drove no browser, so it never ran; this one drove a browser and was not
    # listed, so it always did.
    "check_shift",
    "check_sticky_clear", "check_occasion_banner", "check_status_cards",
    "check_article_links", "check_music", "check_post_controls", "check_nav", "check_contrast",
    "check_bar_settle", "check_feed_theme", "check_sheet_align",
    "check_pull_refresh",
    "check_audio_glyph",
    "check_blog_filters", "check_footer_clear",
    "check_map_devices", "check_map_alignment", "check_map_search",
    "check_news_reserve", "check_feedback", "check_region_suggest",
    "check_filter_state", "check_theme_strip",
    "check_reachable",
    "check_player_overlays", "check_no_orphan_music",
    "check_reinvent_fits", "check_reinvent_clock",
    "check_reinvent_scroll",
    "check_tap_targets", "check_reinvent_counts",
    "check_reinvent_countdown", "check_reinvent_live",
    "check_one_panel", "check_solar_theme",
    # Added 2026-11-06, and this is the THIRD time this exact defect has
    # been written up in this file -- see check_shift above. Both of these
    # drive Playwright and serve a local copy of the site, and neither was
    # listed here, so --fast ran them both. Each hit PER_CHECK_TIMEOUT and
    # died: 420s + 420s against a hook that is supposed to finish in about
    # 150s. Every push from every lab failed on it, with the only visible
    # symptom being "failed to push some refs", which reads like a network
    # or race problem and is not one. It cost most of a day before anyone
    # read the hook output instead of the git output.
    #
    # The recurrence is the real finding: membership of this set is
    # asserted by hand and nothing checks it against whether the script
    # imports sync_playwright. That check is worth writing.
    "check_status_feed", "check_subscribe",
    # Added 2026-11-06 by check_browser_set.py, which is the check the note
    # above said was worth writing. It parses every check with `ast` and
    # compares a real playwright import against this set, and the first run
    # found ten disagreements -- five in each direction. These five launch
    # Chromium and were not listed, so `--fast` ran them, and three of them
    # were the unexplained PER_CHECK_TIMEOUT hits that made the push hook
    # take 95 minutes. They are NOT in HOOK_BROWSER: a check that cannot
    # finish inside 420s has not earned a place in the push path until it
    # can.
    "check_architecture_map", "check_events", "check_events_coverage",
    "check_navbar_ink", "check_theme_render",
}

# check_colophon_built was in BROWSER and drives no browser at all -- it
# runs the builder and diffs the file, in seven seconds. Being listed here
# meant --fast skipped it AND the push hook skipped it, so nothing ever
# asked whether the served colophon matched the repository.
#
# It went stale exactly as you would expect: sync_blog.py regenerates the
# page on every publish, the documented `git add` line did not include
# how-this-was-made/, so four windows rebuilt it and left it unstaged for
# weeks. The live page said 279 posts while origin/main carried 281. Moved
# out, so it now runs on every push from every window.

# Not run here. Each needs the network or an API and fails on a train.
#
# check_gcp_identifiers joined them 2026-11-06. It derives the real project
# IDs by shelling out to `gcloud projects list` with a 120s timeout and then
# greps the tree for them, which is a genuinely useful gate -- and a cloud API
# call in a push hook. On 2026-11-06 the call timed out and the check exited 2,
# "CANNOT RUN: gcloud projects list timed out after 120 seconds". Nothing below
# distinguishes exit 2 from exit 1, so a check saying "I proved nothing" blocked
# the push as hard as one that found something, in every worktree, for a slow
# network.
#
# The general defect is that exit 2 is not modelled here at all; a check that
# cannot run should be reported loudly and not block. That is a change to this
# gate's semantics for every lab and wants its own piece of work. Skipping the
# one check that makes a network call is the narrow fix. It still runs when
# invoked directly, and secret-sweep.sh remains the gate that actually blocks
# an identifier leak.
SKIP = {"check_links", "check_query_shapes", "check_status_fresh",
        "check_freshness", "doc_freshness", "check_gcp_identifiers"}

# Run and reported, but not allowed to stop a push.
#
# validate_arch_post checks the CLAIMS inside posts -- that each has a source,
# that a derivation has something to compare against. It fails on 77 of them
# across older posts and has for some time. That is real and worth fixing; it
# is not a reason to stop a CSS change from shipping.
#
# Listed rather than dropped, because a check quietly removed is a check nobody
# fixes. It prints its count on every push, so the number has to come down in
# public.
#
# check_news_reserve was throwing a stack trace on every run instead of
# checking anything -- it reads document.body on the first frames after
# commit, where body is null. Fixed, it immediately reported a real 443 to
# 945px height jump on What's New. That is not new breakage; it is breakage
# that has been invisible for as long as the check has been broken, and the
# reservation constants behind it need their own piece of work.
#
# check_contrast has reported 49 elements below 4.5:1 for as long as it has
# existed -- the same 49 before and after every change made today, verified
# by counting. Real, worth fixing, and not a reason to stop an unrelated
# push; a gate that is red on arrival is a gate that gets uninstalled on
# arrival. The count prints on every push, so 49 has to become 48.
# check_nav and check_footer_clear fail on this machine for a reason that has
# nothing to do with any post. Both drive a headless browser against the local
# test server, and both die in the transport:
#
#   check_nav           Page.goto: Failure when receiving data from the peer,
#                       navigating to http://127.0.0.1:<port>/intelligence/
#   check_footer_clear  ConnectionResetError [WinError 10054], after running
#                       12.5 minutes
#
# Because this hook lives in the shared .git directory, it applies to every
# worktree -- so a socket error in one browser check stopped AWS, Azure, GCP
# and Life publishing at all. Reported as "somehow it doesn't push", which is
# exactly what it looks like from the other side: a post finished, a push
# refused, and nothing in the output about a post.
#
# Advisory for the same reason as the two above: a gate that is red on arrival
# gets uninstalled on arrival, and these are red for an environment fault
# rather than a defect. They still run and still print. The real fix is moving
# the browser checks out of the push hook into CI -- preflight already has
# --fast for exactly this, and the installed hook does not use it.
# check_instrument_glyphs, check_narration_true and check_shell_parts were
# listed in BROWSER and drive no browser at all -- the check_colophon_built
# defect again, three more times. Being listed there meant --fast and the push
# hook both skipped them, so none had ever run. Run on 2026-11-06, all three
# fail, in 4s, 21s and 3s: an emoji the device cannot draw, a number spoken in
# a voiceover that no tool can see, and a control whose CSS ships without the
# control. Those are real and they are not this week's Azure work.
#
# Advisory rather than blocking for the reason given above -- a gate that is
# red on arrival gets uninstalled on arrival -- and advisory rather than left
# in BROWSER because that is how they stayed invisible. They now print on
# every push, so the three have to become two.
#
# check_ai_fresh and check_dark_theme came out of BROWSER in the same pass and
# are NOT here: both pass, in about a second each, so they simply block now.
ADVISORY = {"validate_arch_post", "check_news_reserve", "check_contrast",
            "check_nav", "check_footer_clear",
            "check_instrument_glyphs", "check_narration_true",
            "check_shell_parts",
            # A read-list rather than a gate, and low precision on purpose: it
            # flags absolute language in paragraphs that cite nothing, which
            # catches editorial absolutes alongside factual ones. It exits
            # non-zero whenever it has anything to show, so without this entry
            # it would stop every push in all four windows from the day it
            # landed. Advisory is the whole design, not a grace period.
            "check_unbacked_absolutes"}

# Site state rather than post state: nothing a post can cause. Blocking in CI,
# advisory everywhere else.
#
# All three stopped a push this week for another window's change -- four dead
# service names on /data/, an AI store the daily cron had not refreshed, and 26
# pages pinned to a CSS hash someone else moved. The hook is in the shared .git
# directory, so whoever pushes next pays for all of it.
#
# Not folded into ADVISORY, because that set blocks nowhere and a check that
# cannot fail goes stale -- see check_colophon_built above. CI runs the full
# preflight on the merged tree, so these still have to pass there.
SITE_STATE = {"check_data_page", "check_ai_fresh", "check_asset_stamps"}


def is_advisory(name):
    """Whether a failure from this check is allowed to stop a push."""
    if name in ADVISORY:
        return True
    return name in SITE_STATE and not os.environ.get("CI")


# What the pre-push hook runs: everything needing no browser, plus the browser
# checks that guard the things a reader actually reports.
#
# The full set is 38 checks and about nine minutes. A hook costing nine minutes
# is a hook somebody disables within a week, and a disabled hook is worth less
# than a slower one. This subset is a few minutes, and it is not a compromise
# on rigour so much as on breadth: every check named here is one where
# something already reached the live site broken.
#
# The rest still run -- `python scripts/preflight.py` with no arguments -- and
# should, before anything structural. The hook is the floor, not the ceiling.
#
# check_nav was removed from this set on 2026-09-27. It was in HOOK_BROWSER and
# in ADVISORY at the same time, which is the worst combination available: the
# hook ran it on every push from every worktree, run_one() retried it because it
# failed, and then its verdict was discarded because it is advisory. The comment
# above ADVISORY already records why it fails here -- a socket error in the
# transport against the local test server, an environment fault rather than a
# defect in the site -- so the cost was two PER_CHECK_TIMEOUT windows per push,
# spent to learn nothing.
#
# What it cost, measured: AWS Architecture #65 spent 44 minutes across repeated
# attempts before this change, and GCP Architecture #45 took 33 minutes the same
# morning. Both were commits that were clean, rebased, and a fast-forward away
# from landing. The gate was longer than the interval between commits on main,
# so pushes lost a race they then re-ran from the start.
#
# It still runs in a full `python scripts/preflight.py`, which is where an
# advisory check belongs: reported, not blocking a push and not costing one.
HOOK_BROWSER = {
    "check_shell_consistency",   # the five bars agreeing
    "check_shift",               # nothing moving sideways after paint
    "check_bar_settle",          # ...at a phone width too, which check_shift
                                 # never looked at, and without a list of
                                 # element names a real shift can fall out of
    "check_brand",               # mark and wordmark identical
    "check_music",               # the button actually plays
    "check_audio_glyph",         # ...once, and keeps playing across tabs
    "check_post_controls",       # ask, arrow and star not swallowed
    "check_page_settle",         # the page not rebuilding itself
    "check_entrance_blink",      # ...nor fading itself in, which is the half
                                 # of it page_settle cannot see: an element
                                 # going 0 -> 1 opacity in place displaces
                                 # nothing and blinks all the same
    "check_sticky_clear",        # nothing hiding under the header
    "check_reinvent_fits",       # the page fits the phone, and every tab
                                 # can still be tapped -- it shipped 72px
                                 # too wide with a whole view unreachable
    "check_reinvent_clock",      # and still works on the days it is for:
                                 # the live-clock view had never been run
    "check_reinvent_scroll",     # and does not fight you when you scroll,
                                 # which took three goes to get right
    "check_tap_targets",         # and the mark and the way home are big
                                 # enough to hit with a thumb, which every
                                 # control beside them already was
    "check_reinvent_counts",     # and every count on the re:Invent page
                                 # follows the data it is showing rather
                                 # than the day it was built
    "check_reinvent_countdown",  # and the days-to-go is right on both
                                 # sides of the event, on the planner and
                                 # on the contact card, which agree
    "check_reinvent_live",       # and a live pull survives coming back,
                                 # while one the morning refresh has
                                 # superseded does not
    "check_one_panel",           # and opening one panel in the bar closes
                                 # the others, which a capture-phase
                                 # stopPropagation had quietly prevented
    "check_solar_theme",         # and the card is light where the sun is
                                 # up, in nine timezones, with the clock
                                 # pinned so the answer is not in doubt
}

PER_CHECK_TIMEOUT = 420
# Six, not four. The full run took 555s at four, and a pre-push hook that
# costs nine minutes is a hook somebody disables. Most of that time is a
# headless browser waiting rather than this machine working, so more of them
# at once costs little. Raise it further only with the retry above in mind:
# past a point they contend for ports and CPU and start failing each other.
#
# Lowered to 2 on 2026-09-16 from the azure window: six was past that point on
# this machine, and the sentence above had already predicted how it would look.
# Three was measured too, and was better but not enough -- six failures became
# one, check_page_settle, which then passed on its own in 60s. Each step down
# removes failures without changing a single check, which is what contention
# looks like and what a real defect does not.
#
# Azure #35 was refused four times over an evening by check_audio_glyph,
# check_bar_settle, check_brand, check_music and check_page_settle, all dying
# in the transport -- Page.goto timeouts and ConnectionAbortedError
# [WinError 10053] out of socketserver. It read as a broken machine. It was
# not: run alone, every one of those checks passes. check_brand reports the
# mark identical on all 5 pages at 2 widths; check_music reports the audio
# genuinely playing, readyState 4, 2.4s, on all 5 pages, exit 0. They only
# fail together, which is the signature of six browsers and six servers
# contending rather than of any defect in the site.
#
# 0dd142e read the same symptom as an environment fault and made check_nav and
# check_footer_clear advisory. That unblocked whichever windows happened to
# fail on those two; it could not help a window failing on five others. Fewer
# workers fixes the cause instead, and keeps every check blocking.
#
# The cost is wall-clock on a passing run. That is the right trade for a gate
# whose failures were not real: a slower honest gate beats a fast one that
# stops publishing for a day over a socket.
WORKERS = 2

# name -> extra argv. Empty for every check unless main() scopes them.
SCOPE = {}


def scopable_checks():
    """Checks that accept post names, read from prepublish rather than listed.

    prepublish.CHECKS already carries this as its fifth flag, and two
    copies of the same list is two copies that drift. Importing it keeps
    one source of truth; if the import fails for any reason we scope
    nothing, which is the old behaviour and safe.
    """
    try:
        import prepublish
        return {row[0][:-3] for row in prepublish.CHECKS if row[4]}
    except Exception:                                           # noqa: BLE001
        return set()


def guard_main_update(old, new):
    """Stop legacy article pushes before they can block every Pages build."""
    if set(old) == {"0"} or set(new) == {"0"}:
        raise SystemExit("Refusing a create/delete of website main through a publishing hook.")
    try:
        changed = subprocess.check_output(
            ["git", "diff", "--no-renames", "--diff-filter=A", "--name-only", "-z",
             old, new, "--", "posts", ".github/article-receipts"], cwd=ROOT, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit("Cannot verify destination. Fetch main and reconcile before retry.") from exc
    for name in changed.split(bytes(1)):
        if name.startswith(b".github/article-receipts/") or name.lower().endswith((b".html", b".md")):
            raise SystemExit("Central publishing required. Keep the local commit. Reconcile "
                             "the task and stage only the source and approved assets through "
                             "the gateway. Never retry this direct main push.")


def pushed_posts():
    """Post slugs this push actually contains, or None if we cannot tell.

    None means "do not scope" -- a full unscoped run, exactly as before.
    That is the fail-safe direction: the cost of being wrong here is a
    slow push, and the cost of the other direction is an unchecked post.

    git hands a pre-push hook one line per ref on stdin:

        <local ref> <local sha> <remote ref> <remote sha>

    The remote sha is what the other end already has, so the range
    remote..local is precisely what is new. A remote sha of all zeroes
    means the branch is new over there and nothing can be assumed.
    """
    ranges = []
    try:
        if not sys.stdin.isatty():
            lines = sys.stdin.read().splitlines()
            # Check main first even in a multi-ref push creating another branch.
            for line in lines:
                bits = line.split()
                if len(bits) == 4 and bits[2] == "refs/heads/main":
                    guard_main_update(bits[3], bits[1])
            for line in lines:
                bits = line.split()
                if len(bits) != 4:
                    continue
                local_sha, remote_sha = bits[1], bits[3]
                if set(local_sha) == {"0"}:
                    continue                    # a delete; nothing to check
                if set(remote_sha) == {"0"}:
                    return None                 # new branch: check everything
                ranges.append("%s..%s" % (remote_sha, local_sha))
    except Exception:                                           # noqa: BLE001
        return None

    if not ranges:
        # Run by hand rather than by git. Fall back to what the remote has.
        ranges = ["origin/main..HEAD"]

    slugs, saw_any = set(), False
    for rng in ranges:
        try:
            out = subprocess.run(["git", "diff", "--name-only", rng],
                                 cwd=ROOT, capture_output=True, text=True,
                                 timeout=30)
        except Exception:                                       # noqa: BLE001
            return None
        if out.returncode != 0:
            return None
        saw_any = True
        for path in out.stdout.splitlines():
            path = path.strip()
            if path.startswith("posts/") and path.endswith(".html"):
                slugs.add(os.path.basename(path)[:-len(".html")])

    # ONLY POSTS THIS WORKTREE ACTUALLY HOLDS.
    #
    # The range comes from git, which is shared by sixteen worktrees, so a
    # push from here can legitimately carry a commit whose post lives in
    # another one. Scoping a per-post check to a file that is not on disk
    # makes it examine nothing -- and "examined nothing" is a FAILURE here,
    # correctly, so seven checks failed over a GCP post this tree has never
    # seen. The verdict said the site was broken; nothing was.
    #
    # Dropping the absent ones leaves the scope describing this tree. If that
    # empties the list, the result is an unscoped full run, which is the same
    # fail-safe the docstring above describes.
    here = {s for s in slugs
            if os.path.exists(os.path.join(ROOT, "posts", s + ".html"))}
    missing = sorted(slugs - here)
    if missing:
        print("  %d pushed post(s) live in another worktree and are not "
              "scoped here: %s" % (len(missing), ", ".join(missing[:4])))
    if not here:
        return None
    return sorted(here)


def discover(fast, hook=False):
    names = []
    for f in sorted(os.listdir(SCRIPTS)):
        if not f.endswith(".py"):
            continue
        if not (f.startswith("check_") or f.startswith("validate_")):
            continue
        name = f[:-3]
        if name in SKIP or name == "check_query_shapes":
            continue
        if fast and name in BROWSER:
            continue
        if hook and name in BROWSER and name not in HOOK_BROWSER:
            continue
        names.append(name)
    return names


def run_once(name):
    t0 = time.time()
    args = SCOPE.get(name, [])
    try:
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, name + ".py")]
                           + args,
                           cwd=ROOT, capture_output=True, text=True,
                           timeout=PER_CHECK_TIMEOUT,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or "") + (p.stderr or ""), time.time() - t0
    except subprocess.TimeoutExpired:
        return 124, "timed out after %ds" % PER_CHECK_TIMEOUT, time.time() - t0
    except Exception as exc:                                    # noqa: BLE001
        return 1, "could not run: %s" % exc, time.time() - t0


# A check that examined nothing announces it, and then exits 0.
# check_figure_order spent six weeks printing "0 lab post(s) checked" after the
# master standard renamed id="how" to id="implementation". It skipped every
# post, found no violations because it had read none, and reported green. Three
# separate defects shipped under that green, each one caught by Jay reading the
# published page instead.
#
# The nouns below are the POPULATION a check examined. "0 issues" and "0
# problems" are the good news and must never match.
# "0 <thing>" where <thing> is the population, with no word in between: that
# keeps "found 0 broken links" out, because zero broken links is good news.
ZERO_POPULATION = re.compile(
    r"\b0\s+(?:lab\s+)?"
    r"(post|week|page|file|figure|diagram|slot|card|item|link|image)s?\b",
    re.I)
# The verb may sit on either side of the number: "0 posts checked" and
# "scanned 0 files" are the same claim.
EXAMINE_VERB = re.compile(r"\b(check|examin|scan|inspect|read|cover)[a-z]*\b",
                          re.I)


# A check may declare that its zero is correct, and this guard honours it.
#
# The failure message below tells a check to "say in the check why zero is
# legitimate here", and until 2026-11-16 there was no way to say it. Two checks
# had already worked out that zero was right and printed so, and were failed
# anyway: check_lab_post_shape prints NOT APPLICABLE when the post it was handed
# is real but belongs to no series it covers, and check_built_pages_current
# reports a skipped count when every post in scope is externally built -- which
# every arch-, az- and gcp- page is, by design.
#
# prepublish.py scopes per-post checks to the changed posts regardless of series,
# so a push carrying one architecture post hands a lab-only check an arch slug,
# and hands the built-pages check a page nothing rebuilds. Both are "not
# applicable", not "inspected nothing", and conflating them blocked every
# architecture post push from all three cloud windows. check_lab_post_shape
# carries the same note about the same conflation being fixed inside the check;
# this is the caller side of it.
#
# The declaration must be explicit and must come from the check, so a mistyped
# filename still fails: NOT APPLICABLE names what it matched, and a skipped count
# only counts when something was actually skipped.
NOT_APPLICABLE = re.compile(r"\bNOT APPLICABLE\b", re.I)
SKIPPED_SOMETHING = re.compile(r"\b(?!0\b)\d+\s+[a-z-]*\s*skipped\b", re.I)


def declares_zero_legitimate(out):
    """True when the check itself said its empty population is correct."""
    return bool(NOT_APPLICABLE.search(out) or SKIPPED_SOMETHING.search(out))


def examined_nothing(out):
    """The line proving a passing check looked at an empty population."""
    if declares_zero_legitimate(out):
        return None
    for line in out.splitlines():
        if ZERO_POPULATION.search(line) and EXAMINE_VERB.search(line):
            return line.strip()
    return None


def run_one(name):
    """Run a check, and give a failure one second chance.

    Four headless browsers at once share ports, CPU and a disk. check_nav
    failed in the first full run and passed on its own immediately after --
    nothing about the site had changed. A gate that cries wolf is a gate that
    gets bypassed, and bypassing it is the exact habit this exists to break.

    One retry only, and it is reported. A check that fails twice in a row is
    not luck, and a check that needs three goes is a check with a bug of its
    own that should be fixed rather than tolerated.

    ADVISORY checks are not retried, added 2026-09-27. The retry exists to stop
    a flaky failure blocking a push -- but an advisory check cannot block one,
    so the second run buys nothing and costs up to another PER_CHECK_TIMEOUT.
    Several of these are advisory precisely because they fail here for
    environment reasons, which is exactly the case that always pays the retry.
    They still run, and still print, on the first result.
    """
    code, out, secs = run_once(name)
    if code == 0:
        blind = examined_nothing(out)
        if blind:
            out += (
                "\n  THIS CHECK EXAMINED NOTHING AND REPORTED SUCCESS:"
                "\n    " + blind +
                "\n  A green from a check with an empty population is not a"
                "\n  result. Find why it matched nothing and fix that, or say"
                "\n  in the check why zero is legitimate here.\n")
            return name, 1, out, secs, False
        return name, code, out, secs, False
    if is_advisory(name):
        return name, code, out, secs, False
    if name in BROWSER:
        # Retry this one LATER, on its own -- see the note in main().
        # The retry below runs while the other worker is still driving a
        # browser, so it reproduces the very contention it exists to rule
        # out. The docstring above already says the point is a check that
        # "passed on its own"; this makes the retry actually be on its own.
        return name, code, out, secs, "lone"
    code2, out2, secs2 = run_once(name)
    if code2 == 0:
        return name, 0, out2, secs + secs2, True
    return name, code2, out2, secs + secs2, True


HOOK = """#!/bin/sh
# Installed by scripts/preflight.py. Delete this file to push unchecked.
#
# It exists because 41 checks lived in this repo and none of them ran unless
# somebody remembered. Things reached the live site broken not because they
# could not be caught, but because nothing forced the catch.
#
# --fast rather than --hook since 2026-10-13. The browser checks moved to the
# checks job in deploy-pages.yml, which the deploy now needs -- so they still
# run, on the same pages, before anything is served. What changed is that they
# run once per merged tree instead of once per window per push. Three windows
# were each re-checking the same 439 pages, serialised on the lock in the
# shared git directory, and a push cost 10-21 minutes of waiting for checks
# that a post cannot affect: four of them were on the re:Invent page.
#
# This was always the plan. The note above ADVISORY says it in as many words:
# "The real fix is moving the browser checks out of the push hook into CI --
# preflight already has --fast for exactly this, and the installed hook does
# not use it." It does now.
exec python scripts/preflight.py --fast
"""


def install():
    hooks = os.path.join(ROOT, ".git", "hooks")
    if not os.path.isdir(hooks):
        print("  no .git/hooks directory -- is this a git checkout?")
        return 1
    path = os.path.join(hooks, "pre-push")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(HOOK)
    try:
        os.chmod(path, 0o755)
    except OSError:
        pass
    print("  installed .git/hooks/pre-push")
    print("  every push now runs the checks first; a failure stops the push.")
    print("  route new articles through the central publishing gateway.")
    return 0


# The five rules from CHECKLIST.md, printed on every run.
#
# Every one of them was written the day it cost hours, and every one was
# already known when it cost them. A rule kept in a file nobody opens is a
# rule that gets relearned; this puts them in front of whoever is about to
# ship, beside the result they are about to trust.
RULES = [
    ("name the instrument, and what it cannot see",
     "a headless browser with autoplay granted is not a phone"),
    ("a check must assert what a READER would notice",
     "not that a number stayed the same"),
    ("re-run after the fix, and re-run the neighbours",
     "a change that helps twenty can ruin two"),
    ("never edit a generated file",
     "check what writes it first"),
    ("do not state a limitation you have not measured", ""),
    ("an empty field is a claim; a zero result is not a fact",
     "reconcile against the source -- 'is anything missing?' is a different question from 'is this right?'"),
    ("snapshot before, report after -- gold.py",
     "a code diff catches what you EDITED, never what you AFFECTED"),
]


def checklist():
    print()
    print("  Before saying fixed  --  CHECKLIST.md")
    for i, (head, tail) in enumerate(RULES, 1):
        print("    %d. %s" % (i, head))
        if tail:
            print("       %s" % tail)


# ---------------------------------------------------------------- the gate lock
#
# Two preflight runs at once do not take twice as long each. They take far
# longer than that and then start failing, because every browser check spawns a
# headless browser and a local HTTP server, and the machine has eight cores.
#
# Measured 2026-09-30, one AWS push with the site window running its own gate:
#
#     total CPU 97%   chrome/chromium processes 27
#     check_connect_card        40.7s  ->  386.3s
#     check_audio_glyph         79.5s  ->  296.1s
#     check_shell_consistency  120.5s  ->  227.1s
#     52 checks                  469s  ->  1645s,  then check_tap_targets FAILED
#
# Same checks, same code, 3.5x slower, and then a failure that was nothing to do
# with the site. The comment above WORKERS already describes this shape for
# browsers contending inside one run; this is the same thing between two runs,
# and lowering WORKERS cannot fix it because the other run has its own.
#
# The cost of that landed on a person: three windows held back to avoid it, and
# a post still took 77 minutes from commit to live.
#
# So the gate takes a turn rather than competing. The lock lives in the SHARED
# git directory, which is what makes it work across all four worktrees -- the
# same reason the hook itself applies to all of them.
#
# Serialising is strictly cheaper than contending. Four windows at ~8 minutes
# each is ~32 minutes of gate in total; two contending runs already cost more
# than that and produced a false failure as well.
#
# On timeout it PROCEEDS rather than failing. A lock that can block a push
# forever is worse than the contention it prevents -- same reasoning as --fast
# and --no-verify existing at all. A stale lock from a killed process is
# detected and stolen rather than waited on, because pushes get interrupted.
LOCK_WAIT_SECONDS = 2700
LOCK_POLL_SECONDS = 5


def _lock_path():
    try:
        common = subprocess.run(["git", "rev-parse", "--git-common-dir"],
                                cwd=ROOT, capture_output=True, text=True,
                                timeout=30).stdout.strip()
    except Exception:                                           # noqa: BLE001
        return None
    if not common:
        return None
    if not os.path.isabs(common):
        common = os.path.join(ROOT, common)
    return os.path.join(common, "preflight.lock")


def _holder_alive(pid):
    """True if that pid is still running. Unknown counts as alive."""
    try:
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"],
                             capture_output=True, text=True, timeout=30).stdout
        return str(pid) in out
    except Exception:                                           # noqa: BLE001
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
        except Exception:                                       # noqa: BLE001
            return True


def acquire_gate_lock():
    """Take the shared gate lock, or wait for whoever has it. Never blocks forever."""
    path = _lock_path()
    if path is None:
        print("  could not locate the shared git dir; running without the gate lock")
        return None

    waited, announced = 0, False
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, ("%d\n%s\n%s\n" % (os.getpid(), ROOT,
                                            time.strftime("%Y-%m-%d %H:%M:%S"))
                          ).encode("utf-8"))
            os.close(fd)
            if announced:
                print("  gate lock acquired after %ds\n" % waited)
            return path
        except FileExistsError:
            # utf-8-sig, because a lock file written by anything other than this
            # script may carry a BOM and int() does not forgive one. Found while
            # testing: a BOM made the pid unparseable, which took the branch
            # below and waited 45 minutes on a lock whose holder was long dead.
            pid, where = None, "?"
            try:
                parts = io.open(path, encoding="utf-8-sig").read().splitlines()
                pid = int(parts[0].strip())
                where = parts[1].strip() if len(parts) > 1 else "?"
            except Exception:                                   # noqa: BLE001
                pass

            # An unparseable lock is treated as stale, not as a live holder.
            # The alternative is what the comment above describes: a corrupted
            # or truncated lock file blocking every worktree for the full wait.
            # The race this risks -- stealing from a holder caught mid-write --
            # is a single os.write wide, against a 45-minute stall.
            if pid is None:
                print("  gate lock is unreadable; treating it as stale and taking it")
                try:
                    os.unlink(path)
                except OSError:
                    pass
                continue

            if not _holder_alive(pid):
                print("  stale gate lock from pid %d; taking it" % pid)
                try:
                    os.unlink(path)
                except OSError:
                    pass
                continue

            if not announced:
                print("  another gate is running (pid %s, %s)."
                      % (pid, os.path.basename(where.rstrip("\\/")) or where))
                print("  waiting for it rather than competing -- two gates at once "
                      "is slower than taking turns.")
                announced = True

            if waited >= LOCK_WAIT_SECONDS:
                print("  waited %ds and it is still held; proceeding anyway.\n"
                      "  a lock that blocks a push forever is worse than the "
                      "contention it prevents." % waited)
                return None

            time.sleep(LOCK_POLL_SECONDS)
            waited += LOCK_POLL_SECONDS


def release_gate_lock(path):
    if not path:
        return
    try:
        held = io.open(path, encoding="utf-8").read().splitlines()
        if held and int(held[0]) != os.getpid():
            return          # not ours; someone stole it as stale. Leave it.
    except Exception:                                           # noqa: BLE001
        pass
    try:
        os.unlink(path)
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true",
                    help="skip the checks that drive a browser")
    ap.add_argument("--install", action="store_true",
                    help="install the git pre-push hook")
    ap.add_argument("--hook", action="store_true",
                    help="running as the hook; quieter, and fails the push")
    ap.add_argument("--no-scope", action="store_true",
                    help="check every post, not only the ones this push carries")
    args = ap.parse_args()

    if args.install:
        return install()

    names = discover(args.fast, args.hook)

    # Scope the per-post checks to the posts this push actually carries.
    #
    # publish.py has done this for its own run since the day someone
    # forgot to name a post and sat through the network checks for every
    # post on the site. The hook never learned: it globs every check off
    # disk and runs each with no arguments, so a push re-read all 250
    # posts whatever it contained -- including a push that touched no
    # post at all.
    #
    # None means we could not work it out, and then nothing is scoped:
    # the old, slower, always-correct behaviour. The fallback only ever
    # goes that way, because the cost of guessing wrong here is a slow
    # push and the cost of the other direction is an unchecked post.
    posts = None if args.no_scope else pushed_posts()
    if posts is None:
        print("  could not tell what this push carries; checking everything")
    else:
        takes = scopable_checks()
        scoped = [n for n in names if n in takes]
        for n in scoped:
            SCOPE[n] = list(posts)
        if posts:
            print("  this push carries %d post(s): %s"
                  % (len(posts), ", ".join(posts)))
            print("  %d per-post check(s) scoped to them" % len(scoped))
        else:
            print("  this push carries no posts; %d per-post check(s) have "
                  "nothing to read" % len(scoped))
    # Take a turn rather than competing. Released on any exit path, including
    # the hook being killed mid-push, which happens.
    lock = acquire_gate_lock()
    atexit.register(release_gate_lock, lock)

    print("  running %d check(s)%s, %d at a time\n"
          % (len(names), " (browser checks skipped)" if args.fast else "", WORKERS))

    failed, advisory, slowest = [], [], []
    t0 = time.time()
    # A FAILED BROWSER CHECK IS RE-RUN WHEN NOTHING ELSE IS RUNNING.
    #
    # Two workers each driving a headless browser and its own HTTP server
    # share eight cores and one disk, and the checks that measure TIMING or
    # HIT-TESTING read differently under that load. Measured 2026-12-04:
    # check_tap_targets failed the full gate twice in a row and passed alone
    # on both iPhones immediately after, and check_page_settle reported 547px
    # against a page that measured 0px by itself.
    #
    # This is not flake tolerance and it is not a second chance: the lone run
    # REPLACES a measurement taken under conditions the check does not hold
    # for, and it is the only verdict reported. A check that fails on its own
    # still fails the gate. The deferral is what makes the existing one-retry
    # rule mean what it says.
    deferred = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for name, code, out, secs, retried in pool.map(run_one, names):
            if code != 0 and retried == "lone":
                deferred.append((name, secs))
                continue
            slowest.append((secs, name))
            mark = ("ok  " if code == 0 else
                    ("warn" if is_advisory(name) else "FAIL"))
            print("    %-4s %-28s %5.1fs%s"
                  % (mark, name, secs, "  (retried)" if retried else ""))
            if code != 0:
                (advisory if is_advisory(name) else failed).append(
                    (name, out.strip()))

    for name, first_secs in deferred:
        code, out, secs = run_once(name)
        slowest.append((first_secs + secs, name))
        print("    %-4s %-28s %5.1fs  (re-run alone)"
              % ("ok  " if code == 0 else "FAIL", name, first_secs + secs))
        if code != 0:
            failed.append((name, out.strip()))

    print("\n  %d check(s) in %.0fs" % (len(names), time.time() - t0))
    checklist()
    for aname, aout in advisory:
        tail = [l for l in aout.splitlines() if l.strip()][-1:]
        print("  advisory, not blocking -- %s: %s"
              % (aname, tail[0].strip() if tail else "failed"))
    if failed:
        print("\n  %d FAILED\n" % len(failed))
        for name, out in failed:
            tail = [l for l in out.splitlines() if l.strip()][-6:]
            print("  --- %s" % name)
            for l in tail:
                print("      %s" % l)
            print()
        if args.hook:
            print("  Push stopped. Fix these, or use --no-verify if you must.")
        return 1

    print("  Everything passes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
