"""Use a private bare remote, real Git and small deterministic build fixtures."""

import concurrent.futures
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("submit_post.py")


def run(root, *cmd):
    return subprocess.check_output(
        cmd, cwd=root, text=True, stderr=subprocess.STDOUT
    ).strip()


def git(root, *args):
    return run(root, "git", *args)


def agent(root, *args):
    return run(root, sys.executable, "scripts/submit_post.py", *args)


def article(root, name):
    path = "posts/" + name + ".html"
    (root / path).write_text(
        f"---\ntitle: Example\ndate: 2026-12-11\nslug: {name}\n---\nExample"
    )
    return path


class TestQueue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = r = base / "site"
        r.mkdir()
        git(base, "init", "--bare", "-b", "main", "origin")
        git(r, "init", "-b", "main")
        git(r, "config", "user.name", "Test")
        git(r, "config", "user.email", "test@example.org")
        git(r, "remote", "add", "origin", str(base / "origin"))
        for name in ("blog/page", "posts", "how-this-was-made", "scripts"):
            (r / name).mkdir(parents=True)
        for name in (
            "blog/page/test",
            "posts/README",
            "sitemap.xml",
            "how-this-was-made/index.html",
            "index.html",
            "now.html",
            "resume.html",
            "sw.js",
        ):
            (r / name).touch()
        (r / "blog/cards.json").write_text("[]")
        shutil.copy(SCRIPT, r / "scripts")
        for script in ("build_arch_post", "fix_series_nav", "check_widget_totals"):
            (r / f"scripts/{script}.py").touch()
        (r / "scripts/prepublish.py").write_text(
            "import sys; sys.exit(int('bad' in sys.argv))"
        )
        (r / "scripts/sync_blog.py").write_text("""
from pathlib import Path
import json
cards = []
for f in Path('posts').glob('*.html'):
    cards.append(dict(slug=f.stem))
    p=Path('blog')/f.stem
    p.mkdir(exist_ok=True)
    (p/'index.html').write_text(f.stem)
Path('blog/cards.json').write_text(json.dumps(cards))
""")
        git(r, "add", ".")
        git(r, "commit", "-m", "baseline")
        git(r, "push", "origin", "main")

    def test_four_independent_clones(self):
        # No shared .git directory, cache, SQLite queue or lock.
        root = self.root
        slugs = ["arch-143-aws", "az-123-azure", "gcp-123-disk", "week-17-lab"]
        clones = []
        for slug in slugs:
            clone = root.parent / slug
            git(root, "clone", "-q", str(root.parent / "origin"), str(clone))
            git(clone, "config", "user.name", "Test")
            git(clone, "config", "user.email", "test@example.org")
            clones.append(clone)

        def submit(clone):
            return agent(clone, "submit", article(clone, clone.name))

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for result in pool.map(submit, clones):
                self.assertIn("published", result)
        git(root, "fetch", "origin")
        cards = json.loads(git(root, "show", "origin/main:blog/cards.json"))
        self.assertCountEqual([c["slug"] for c in cards], slugs)
        for slug in slugs:
            self.assertEqual(git(root, "show", f"origin/main:blog/{slug}/index.html"), slug)

    def test_parallel(self):
        r = self.root
        roots = [r.parent / n for n in ("aws", "azure", "gcp")]
        for w in roots:
            git(r, "worktree", "add", "-b", w.name, str(w))

        def submit(w):
            return agent(w, "submit", article(w, w.name))

        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            responses = list(pool.map(submit, roots))
        for w, response in zip(roots, responses):
            self.assertIn("published", response)
            self.assertEqual(git(w, "status", "--porcelain"), "", response)
        self.assertEqual(git(r, "rev-list", "--count", "main..origin/main"), "3")
        self.assertEqual(
            len(json.loads(git(r, "show", "origin/main:blog/cards.json"))), 3
        )
        git(r, "merge", "--ff-only", "origin/main")
        git(r, "revert", "--no-edit", "HEAD~3..HEAD")
        self.assertEqual(git(r, "diff", "HEAD~6", "HEAD"), "")

    def test_preview_and_release_reject_unrelated_output(self):
        r = self.root
        with (r / "scripts/sync_blog.py").open("a") as script:
            script.write("\nPath('unrelated.html').write_text('unrelated')\n")
        git(r, "commit", "-am", "fixture")
        git(r, "push", "origin", "main")
        source = article(r, "unexpected")
        for action in ("preview", "submit"):
            with self.assertRaises(subprocess.CalledProcessError):
                agent(r, action, source)
        self.assertIn("Unexpected output", agent(r, "status"))
        self.assertEqual(git(r, "rev-parse", "origin/main"), git(r, "rev-parse", "main"))

    def test_hold_recover(self):
        r = self.root
        agent(r, "queue", article(r, "bad"))
        agent(r, "queue", article(r, "good"))
        agent(r, "pause")
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "drain")
        agent(r, "resume")
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "drain")
        self.assertIn("held posts/bad", agent(r, "status"))
        self.assertIn("published posts/good", agent(r, "status"))
        self.assertEqual(
            json.loads(git(r, "show", "origin/main:blog/cards.json")),
            [{"slug": "good"}],
        )
        import sqlite3

        db = sqlite3.connect(r / ".git/article-queue/requests.sqlite")
        db.execute("UPDATE jobs SET state='queued' WHERE state='published'")
        db.commit()
        db.close()
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "drain")
        self.assertIn("Recovered from git log", agent(r, "status"))
        self.assertEqual(git(r, "rev-list", "--count", "main..origin/main"), "1")

    def test_inputs_and_lab_identity(self):
        r = self.root
        (r / "blog/assets/diagrams").mkdir(parents=True)
        (r / "blog/assets/diagrams/sample.svg").write_text("<svg/>")
        name = article(r, "week-17-azure")
        f = r / name
        f.write_text(
            f.read_text().replace(
                "title: Example", "labels: [Azure Weekly Lab]\ntitle: Example"
            )
            + '<img src="/blog/assets/diagrams/sample.svg">'
        )
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "queue", name, "index.html")
        original = f.read_text()
        f.write_text(original.replace("title: Example", "draft: true\ntitle: Example"))
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "queue", name)
        f.write_text(original)
        agent(r, "queue", name)
        for slug, cloud in [("week-17-gcp", "GCP"), ("week-17-repeat", "Azure")]:
            source = article(r, slug)
            f = r / source
            f.write_text(
                f.read_text().replace(
                    "title: Example", f"labels: [{cloud} Weekly Lab]\ntitle: Example"
                )
            )
            agent(r, "queue", source)
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "drain")
        self.assertIn("Lab week already exists", agent(r, "status"))
        self.assertEqual(
            git(r, "show", "origin/main:blog/assets/diagrams/sample.svg"), "<svg/>"
        )
        self.assertEqual(
            len(json.loads(git(r, "show", "origin/main:blog/cards.json"))), 2
        )

    def test_status_race_and_duplicates(self):
        r = self.root
        # Simulate a background writer after validation, before the final fetch.
        other = r.parent / "status"
        git(r, "worktree", "add", "-b", "status", str(other))
        (other / "intelligence").mkdir()
        (other / "intelligence/status.json").write_text("{}")
        git(other, "add", ".")
        git(other, "commit", "-m", "Cloud status")
        (r / "scripts/prepublish.py").write_text(f"""
import subprocess, pathlib
other = pathlib.Path({str(other)!r})
if not (other/'marker').exists():
    subprocess.run(['git','push','origin','HEAD:main'],cwd=other,check=True)
    (other/'marker').touch()
""")
        git(r, "add", "scripts/prepublish.py")
        git(r, "commit", "-m", "fixture")
        git(r, "push", "origin", "main")
        git(other, "rebase", "main")
        agent(r, "submit", article(r, "arch-001-example"))
        self.assertEqual(git(r, "show", "origin/main:intelligence/status.json"), "{}")
        self.assertIn(
            "--sitewide-only",
            next((r / ".git/article-queue").glob("*.log")).read_text(),
        )
        name = article(r, "arch-001-another")
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "submit", name)
        self.assertIn("Series number already taken", agent(r, "status"))
        self.assertTrue((r / name).exists())
        othername = article(r, "different")
        (r / othername).write_text(
            (r / othername)
            .read_text()
            .replace("slug: different", "slug: arch-001-example")
        )
        with self.assertRaises(subprocess.CalledProcessError):
            agent(r, "submit", othername)
        self.assertIn("Duplicate slug", agent(r, "status"))


if __name__ == "__main__":
    unittest.main()
