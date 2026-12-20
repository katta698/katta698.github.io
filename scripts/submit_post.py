"""Independent post submissions for trusted worktrees on this computer.

A request is an immutable copy of specific inputs. Only the elected publisher
touches origin/main, in a disposable sibling checkout. No local hook is skipped.
"""

import argparse
import base64
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

import yaml

ROOT = Path(__file__).resolve().parents[1]
ARCH = re.compile(r"^(arch|az|gcp)-(\d+)-")
MAIN = "refs/remotes/origin/main"


class Held(Exception):
    """A failed build, validation or source collision."""


def git(*args, cwd=ROOT):
    return subprocess.check_output(
        ["git", *args], cwd=cwd, text=True, encoding="utf8"
    ).strip()


def connect():
    common = (ROOT / git("rev-parse", "--git-common-dir")).resolve()
    folder = common / "article-queue"
    folder.mkdir(exist_ok=True)
    db = sqlite3.connect(folder / "requests.sqlite", isolation_level=None, timeout=30)
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, name TEXT, state TEXT, payload TEXT, detail TEXT)""")
    return db, folder


@contextlib.contextmanager
def leader(folder, wait=False):
    # Kernel lock released on process exit, including a crash.
    with (folder / "worker.lock").open("a+b") as f:
        announced = False
        while True:
            try:
                acquire(f)
                break
            except (BlockingIOError, PermissionError):
                if not wait:
                    raise
                if not announced:
                    print(
                        "Worker active. Your request is saved. Follow it with status.",
                        flush=True,
                    )
                    announced = True
                time.sleep(1)
        yield


def acquire(f):
    if os.name == "nt":
        import msvcrt

        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)


def metadata(data):
    parts = data.decode("utf-8-sig").split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError("Expected YAML front matter")
    fm = yaml.safe_load(parts[1])
    if not isinstance(fm, dict) or not fm.get("title") or not fm.get("date"):
        raise ValueError("Missing title or date")
    if not re.fullmatch(
        "[a-z0-9][a-z0-9-]*", str(fm.get("slug", ""))
    ) or not isinstance(fm.get("slug"), str):
        raise ValueError("Give this article an explicit lowercase slug")
    if fm.get("draft"):
        raise ValueError(
            "Draft cannot be submitted. Remove draft flag only when ready."
        )
    return fm["slug"]


def snapshot(paths):
    paths = [Path(p).as_posix() for p in paths]
    files = {}
    for i, path in enumerate(paths):
        p = (ROOT / path).resolve()
        rel = p.relative_to(ROOT).as_posix()
        pattern = (
            r"posts/[a-zA-Z0-9][\w.-]*\.html"
            if not i
            else r"blog/assets/(?:diagrams|images|screenshots)/[\w./-]+\.(?:svg|png|jpg|jpeg|webp|gif)"
        )
        if not re.fullmatch(pattern, rel) or rel in files:
            raise ValueError(
                "Expected one post followed by unique article images: " + rel
            )
        raw = p.read_bytes()
        if not i:
            slug = metadata(raw)
            # Include newly drawn local diagrams referenced by this article.
            for image in re.findall(
                r"/(blog/assets/(?:diagrams|images|screenshots)/[\w./-]+\.(?:svg|png|jpg|jpeg|webp|gif))",
                raw.decode(),
            ):
                if image not in paths and not git("ls-files", "--", image):
                    paths.append(image)
        files[rel] = base64.b64encode(raw).decode()
    return dict(source=next(iter(files)), slug=slug, files=files)


def enqueue(db, job):
    payload = json.dumps(job, sort_keys=True)
    key = hashlib.sha256(payload.encode()).hexdigest()[:16]
    db.execute(
        "INSERT OR IGNORE INTO jobs VALUES(?,?,'queued',?,'')",
        (key, job["source"], payload),
    )
    print("Request", key, job["source"], flush=True)
    return key


def amend(root, job):
    """Compare the active receipt on every rebuild, including push races."""
    from publication_gate import receipt
    name, slug = job["source"], job["slug"]
    base = job["amend_base"]
    if not re.fullmatch(r"[0-9a-f]{64}", base) or set(job["files"]) != {name}:
        raise Held("Expected one source and its released SHA-256")
    if not re.fullmatch(r"posts/[a-zA-Z0-9][\w.-]*[.]html", name):
        raise Held("Invalid article source")
    path = root / ".github/article-receipts" / (slug + ".json")
    if not path.is_file() or path.resolve() != path or not (root/"blog"/slug/"index.html").is_file():
        raise Held("Missing prior delivery")
    old = json.loads(path.read_text(encoding="utf8"))
    if (old["source"] != name or old["slug"] != slug or old != receipt(root, old)
            or old["files"].get(name) != base):
        raise Held("Stale correction or changed receipt. Reconcile the latest release.")
    previous = (root/name).read_bytes()
    data = base64.b64decode(job["files"][name], validate=True)
    if previous == data or metadata(previous) != slug or metadata(data) != slug:
        raise Held("No correction or changed slug")
    def identity(raw):
        fields = yaml.safe_load(raw.decode("utf-8-sig").split("---", 2)[1])
        return {k:v for k,v in fields.items() if k not in {
            "verified_claims", "verified", "problem", "description", "excerpt", "summary"}}
    if identity(previous) != identity(data):
        raise Held("Preserve title, slug, publication date, series and other identity fields")
    (root/name).write_bytes(data)


def apply(root, jobs):
    existing = {
        x["slug"]
        for x in json.loads((root / "blog/cards.json").read_text(encoding="utf8"))
    }
    for job in jobs:
        slug = job["slug"]
        if metadata(base64.b64decode(job["files"][job["source"]])) != slug:
            raise Held("Invalid snapshot")
        if "amend_base" in job:
            if len(jobs) != 1 or slug not in existing:
                raise Held("Amend exactly one delivered article")
            amend(root, job)
            continue
        source = Path(job["source"])
        dest = root / source
        if slug in existing or (root / "blog" / slug).exists() or dest.exists():
            raise Held("Duplicate slug or source: " + slug)
        existing.add(slug)
        match = ARCH.match(source.name)
        if match:
            series, num = match.groups()
            if any(
                re.match(rf"^{series}-0*{int(num)}-", p.name)
                for p in (root / "posts").glob(series + "-*.html")
            ):
                raise Held("Series number already taken: " + source.name)
        lab = re.match(r"week-0*(\d+)-", slug)
        if lab:
            data = base64.b64decode(job["files"][job["source"]])
            labels = yaml.safe_load(data.decode("utf-8-sig").split("---", 2)[1]).get(
                "labels", []
            )
            clouds = {
                "AWS Weekly Lab",
                "Azure Weekly Lab",
                "GCP Weekly Lab",
            }.intersection(labels)
            for old in (root / "posts").glob("week-*.html"):
                if not clouds or not re.match(rf"week-0*{int(lab[1])}-", old.name):
                    continue
                raw = old.read_text(encoding="utf-8-sig")
                if raw.startswith("---") and clouds.intersection(
                    yaml.safe_load(raw.split("---", 2)[1]).get("labels", [])
                ):
                    raise Held("Lab week already exists in this cloud: " + old.name)
        for name, data in job["files"].items():
            path = root / name
            if (
                not path.resolve().is_relative_to(root.resolve())
                or path.exists()
                or path.is_symlink()
            ):
                raise Held("New inputs only, path already exists or unsafe: " + name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(base64.b64decode(data))


def run(root, log, *cmd):
    start = time.monotonic()
    print(">", *cmd, file=log, flush=True)
    env = os.environ.copy()
    if len(cmd) >= 2 and cmd[1] == "scripts/sync_blog.py":
        cache = (
            (root / git("rev-parse", "--git-common-dir", cwd=root)).resolve()
            / "article-queue"
            / "build-cache"
        )
        cache.mkdir(parents=True, exist_ok=True)
        env["JK_BUILD_CACHE"] = str(cache)
    rc = subprocess.call(cmd, cwd=root, stdout=log, stderr=subprocess.STDOUT, env=env)
    print(
        "elapsed %.1fs, exit %s" % (time.monotonic() - start, rc), file=log, flush=True
    )
    return rc


def build(root, jobs, log, reuse=False):
    def check(script, *args):
        if run(root, log, sys.executable, "scripts/" + script + ".py", *args):
            raise Held(script + " failed")

    for job in jobs:
        if Path(job["source"]).name.startswith("data-"):
            check("check_data_route", job["source"], job["slug"])
    architecture = [
        job["source"] for job in jobs if ARCH.match(Path(job["source"]).name)
    ]
    if architecture:
        check("build_arch_post", "--batch", *architecture)
    check("sync_blog")
    check("fix_series_nav")
    check("check_widget_totals")
    if reuse:
        check("prepublish", "--sitewide-only")
    else:
        check("prepublish", *(Path(j["source"]).stem for j in jobs))
    cards = json.loads((root / "blog/cards.json").read_text(encoding="utf8"))
    for job in jobs:
        slug = job["slug"]
        if (
            sum(x["slug"] == slug for x in cards) != 1
            or not (root / "blog" / slug / "index.html").is_file()
        ):
            raise Held("Missing or repeated article: " + slug)


@contextlib.contextmanager
def checkout(base):
    # Sibling, so repository-relative private lab validation still works.
    with tempfile.TemporaryDirectory(dir=ROOT.parent, prefix="jk-") as parent:
        path = Path(parent)
        git("worktree", "add", "--quiet", "--detach", str(path), base)
        try:
            yield path
        finally:
            git("worktree", "remove", "--force", str(path))


def fetch():
    # Never treat a failed fetch as an up-to-date remote.
    for delay in (1, 3, None):
        try:
            git("fetch", "--quiet", "origin", "refs/heads/main:" + MAIN)
            return git("rev-parse", MAIN)
        except subprocess.CalledProcessError:
            if delay is None:
                raise
            time.sleep(delay)


def guard_package(root, job):
    from publication_gate import receipt, verify
    payload = receipt(root, job)
    path = root / ".github/article-receipts" / (job["slug"] + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "x"
    if "amend_base" in job:
        # Retain the complete asset inventory. The builder can't rewrite inputs.
        if path.resolve() != path:
            raise Held("Unsafe receipt")
        old = json.loads(git("show", "HEAD:" + path.relative_to(root).as_posix(), cwd=root))
        name = job["source"]
        if old["files"][name] != job["amend_base"]:
            raise Held("Stale parent")
        payload = receipt(root, old)
        expected = hashlib.sha256(base64.b64decode(job["files"][name])).hexdigest()
        if payload["files"] != {**old["files"], name: expected}:
            raise Held("Build changed correction inputs")
        page = "blog/" + job["slug"] + "/index.html"
        if not git("diff", "HEAD", "--name-only", "--", page, cwd=root):
            raise Held("Correction did not change the rendered page")
        mode = "w"
    with path.open(mode, encoding="utf8") as stream:
        json.dump(payload, stream, sort_keys=True, indent=2)
        stream.write("\n")
    verify(root)
    git("add", "--", path.relative_to(root).as_posix(), cwd=root)


def stage_outputs(root, jobs, release=False):
    """Use the same output boundary in the disposable preview and release trees."""
    if (root / ".github/publication-baseline.json").is_file():
        if len(jobs) != 1:
            raise Held("One article per release required")
        if release and not (os.environ.get("GITHUB_ACTIONS") == "true"
                            and os.environ.get("GITHUB_REPOSITORY") == "katta698/engineering-agents"
                            and re.fullmatch("[a-f0-9]{40}", os.environ.get("ARTICLE_RELEASE_REVISION",""))):
            raise Held("Use the private central publisher. No local release fallback.")
        try:
            guard_package(root, jobs[0])
        except (OSError, ValueError, KeyError) as exc:
            raise Held("Receipt validation failed: " + str(exc)) from exc
    for job in jobs:
        git("add", "--", *job["files"], cwd=root)
    # Restrict output to known generated paths, never a blanket git add.
    git(
        "add",
        "-u",
        "--",
        "blog",
        "sitemap.xml",
        "how-this-was-made",
        "sw.js",
        "index.html",
        "resume.html",
        "now.html",
        cwd=root,
    )
    for job in jobs:
        git("add", "--", "blog/" + job["slug"] + "/index.html", cwd=root)
    git("add", "--", "blog/page", cwd=root)
    extra = git("diff", "--name-only", cwd=root) or git(
        "ls-files", "--others", "--exclude-standard", cwd=root
    )
    if extra:
        raise Held("Unexpected output: " + extra[:300] + "\nCheck shared asset versions in a separate maintenance checkout. Do not stage unrelated files.")


def publish(rows, folder):
    jobs = [json.loads(row[1]) for row in rows]
    keys = [row[0] for row in rows]
    marker = "Article-Queue: " + ",".join(keys)
    logfile = folder / (keys[0] + ".log")
    print("Building", ", ".join(j["slug"] for j in jobs), "log", logfile, flush=True)
    with logfile.open("a", encoding="utf8") as log:
        validated = None
        # Four independent authors can consume four rounds even without
        # background feed commits. Bound retries while leaving room for both.
        for attempt in range(8):
            base = fetch()
            print("Attempt", attempt + 1, "Base", base, marker, file=log, flush=True)
            with checkout(base) as root:
                try:
                    apply(root, jobs)
                    # Reuse only this batch's successful article checks when
                    # the intervening commits exclusively refreshed status data.
                    changes = (
                        git("diff", "--name-only", validated, base).splitlines()
                        if validated
                        else []
                    )
                    reuse = bool(changes) and all(
                        re.fullmatch(
                            r"intelligence/(?:status(?:-history|-runs)?[.]json|status/(?:index[.]html|regions[.]json|feed(?:-aws|-azure|-gcp)?[.]xml)|clouds/index[.]html|(?:alerted|gcp-history|postmortems|timeline-index)[.]json)",
                            f,
                        )
                        for f in changes
                    )
                    build(root, jobs, log, reuse)
                    validated = base
                except Held:
                    if fetch() != base:
                        continue
                    raise
                stage_outputs(root, jobs, release=True)
                git(
                    "commit",
                    "-qm",
                    ("Amend " if "amend_base" in jobs[0] else "Publish ") + ", ".join(j["slug"] for j in jobs),
                    "-m",
                    marker,
                    cwd=root,
                )
                commit = git("rev-parse", "HEAD", cwd=root)
                if (folder / "paused").exists():
                    raise RuntimeError("Paused before push. Requests retained.")
                if fetch() != base:
                    continue
                # Capture rejection type. A hook failure must stay held even
                # when a scheduled writer advances main at the same instant.
                pushed = subprocess.run(
                    ["git", "push", "--porcelain", "origin", "HEAD:refs/heads/main"],
                    cwd=root, capture_output=True, text=True, errors="replace",
                    env=dict(os.environ, LC_ALL="C"))
                print(pushed.stdout, pushed.stderr, file=log, flush=True)
                tip = fetch()
                if git("merge-base", commit, tip) == commit:
                    return commit
                race = any(reason in pushed.stdout for reason in (
                    "[rejected] (fetch first)", "[rejected] (non-fast-forward)",
                    "[remote rejected] (incorrect old value provided)",
                    "[remote rejected] (failed to update ref)",
                    "[remote rejected] (cannot lock ref 'refs/heads/main': is at"))
                if tip == base or not pushed.returncode or not race:
                    raise Held("Push or hook failed. Inspect log before retrying.")
                print("Concurrent update, rebuilding from current main", file=log, flush=True)
                time.sleep(min(2 ** attempt, 8))
    raise RuntimeError("Main moved repeatedly. Submissions retained for drain.")


def process(db, folder, rows):
    try:
        result = publish(rows, folder)
        state = "published"
    except Held as exc:
        if len(rows) > 1 and not str(exc).startswith("Push or hook"):
            cut = len(rows) // 2
            process(db, folder, rows[:cut])
            process(db, folder, rows[cut:])
            return
        state, result = "held", str(exc) + " (log " + rows[0][0] + ".log)"
    for key, _ in rows:
        db.execute("UPDATE jobs SET state=?,detail=? WHERE id=?", (state, result, key))
        print(key, state, result, flush=True)


def drain(db, folder):
    with leader(folder, wait=True):
        if (folder / "paused").exists():
            raise RuntimeError("Queue paused")
        while not (folder / "paused").exists():
            rows = db.execute(
                "SELECT id,payload FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1"
            ).fetchall()
            if not rows:
                return
            # Recover after a successful push followed by an interrupted receipt.
            tip = fetch()
            history = git("log", "--format=%H%n%b", "--grep=^Article-Queue: ", tip)
            for key, _ in rows:
                if re.search(r"^Article-Queue: .*\b" + key + r"\b", history, re.M):
                    db.execute(
                        "UPDATE jobs SET state='published',detail='Recovered from git log' WHERE id=?",
                        (key,),
                    )
            rows = [
                r
                for r in rows
                if db.execute("SELECT state FROM jobs WHERE id=?", (r[0],)).fetchone()[
                    0
                ]
                == "queued"
            ]
            if rows:
                process(db, folder, rows)


def refresh(job):
    # Only fast-forward an author workspace when its inputs are byte-for-byte
    # the approved snapshot and the index contains no unrelated staged work.
    tip = fetch()
    paths = list(job["files"])
    if git("diff", "--cached", "--name-only") or git("merge-base", "HEAD", tip) != git(
        "rev-parse", "HEAD"
    ):
        raise ValueError(
            "Local commits or staged work. Keep this checkout for manual review."
        )
    for name, data in job["files"].items():
        if (ROOT / name).read_bytes() != base64.b64decode(data):
            raise ValueError("Local edits preserved: " + name)
        if git("hash-object", "--", name) != git("rev-parse", tip + ":" + name):
            raise ValueError("Remote contents differ: " + name)
    if git("diff", "--name-only") or git("ls-files", "--unmerged"):
        raise ValueError("Uncommitted edits preserved. Refresh after saving them.")
    git("add", "--", *paths)
    try:
        git("merge", "--ff-only", tip)
    finally:
        git("restore", "--staged", "--", *paths)


def verify(job):
    url = "https://jayanthkatta.com/blog/"
    with urllib.request.urlopen(url + "cards.json", timeout=20) as resp:
        if not any(c["slug"] == job["slug"] for c in json.load(resp)):
            raise RuntimeError("Article missing from live index")
    link = url + job["slug"] + "/"
    with urllib.request.urlopen(link, timeout=20) as resp:
        if link not in resp.read().decode():
            raise RuntimeError("Expected article URL missing from deployed page")
    print("Live index and article URL verified", link)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "submit",
            "queue",
            "status",
            "drain",
            "pause",
            "resume",
            "retry",
            "cancel",
            "refresh",
            "verify",
            "preview",
        ],
    )
    parser.add_argument("args", nargs="*")
    parser.add_argument("--amend-base", help="SHA-256 of previously released article")
    opts = parser.parse_args()
    def request():
        job = snapshot(opts.args)
        if opts.amend_base is not None:
            job["amend_base"] = opts.amend_base
        return job
    if opts.amend_base is not None and opts.action not in ("preview", "submit"):
        parser.error("Amend only through preview or submit")
    db, folder = connect()
    action = opts.action
    if action in ("pause", "resume"):
        if action == "pause":
            (folder / "paused").touch()
        else:
            (folder / "paused").unlink(missing_ok=True)
        return
    if action == "status":
        print(folder, "paused" if (folder / "paused").exists() else "enabled")
        for row in db.execute(
            "SELECT id,state,name,detail FROM jobs ORDER BY rowid DESC"
        ):
            print(*row)
        return
    if action in ("refresh", "verify"):
        if len(opts.args) != 1:
            parser.error("Supply one request ID")
        row = db.execute(
            "SELECT payload FROM jobs WHERE id=? AND state='published'", opts.args
        ).fetchone()
        if not row:
            parser.error("No published receipt for this request")
        (refresh if action == "refresh" else verify)(json.loads(row[0]))
        return
    if action == "preview":
        if not opts.args:
            parser.error("Supply a source path and any new images")
        jobs = [request()]
        # A review branch may include new builders absent from main.
        base = fetch()
        head = git("rev-parse", "HEAD")
        if git("merge-base", base, head) == base:
            base = head
        with checkout(base) as root:
            apply(root, jobs)
            build(root, jobs, sys.stdout)
            stage_outputs(root, jobs)
        return
    if action in ("cancel", "retry"):
        if len(opts.args) != 1:
            parser.error("Supply one request ID")
        with leader(folder):
            state = "queued" if action == "retry" else "cancelled"
            if not db.execute(
                "UPDATE jobs SET state=?,detail='' WHERE id=? AND state!='published'",
                (state, opts.args[0]),
            ).rowcount:
                parser.error("Unknown or already published request")
        return
    if action in ("queue", "submit"):
        if (folder / "paused").exists():
            parser.error("Queue paused. No request added.")
        if not opts.args:
            parser.error("Supply posts/file.html and any new images")
        job = request()
        key = enqueue(db, job)
        if action == "queue":
            return
    try:
        drain(db, folder)
    except (BlockingIOError, PermissionError) as exc:
        print("Check worker status and logs:", exc)
        return 2
    if action == "submit":
        state = db.execute("SELECT state FROM jobs WHERE id=?", (key,)).fetchone()[0]
        print(key, state)
        if state == "published":
            try:
                refresh(job)
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                print("Published. Author checkout needs review:", exc)
        return int(state != "published")
    return int(bool(db.execute("SELECT 1 FROM jobs WHERE state='held'").fetchone()))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        Held,
        ValueError,
        RuntimeError,
        OSError,
        yaml.YAMLError,
        subprocess.CalledProcessError,
    ) as err:
        sys.exit("Publication stopped: " + str(err))
