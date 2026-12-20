"""Offline correction tests using tracked delivered packages in disposable repos."""
import base64
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

import submit_post as worker


class Corrections(unittest.TestCase):
    def exercise(self, slug):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()

        def copy(name):
            path = root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(sp.check_output(["git", "show", "HEAD:"+name], cwd=worker.ROOT))
            return path

        record = copy(".github/article-receipts/"+slug+".json")
        old = json.loads(record.read_bytes())
        page = copy("blog/"+slug+"/index.html")
        for name in old["files"]:
            copy(name)
        (root/"blog/cards.json").write_text(json.dumps([dict(slug=slug)]))
        (root/".github/publication-baseline.json").write_text('{"sources":[],"cards":[],"pages":[]}')
        worker.git("init", "-q", cwd=root)
        worker.git("add", ".", cwd=root)
        worker.git("-c","user.name=test","-c","user.email=test@example.org","commit","-qm","base",cwd=root)
        name = old["source"]
        data = (root/name).read_bytes()
        def job(raw):
            return dict(old, files={name:base64.b64encode(raw).decode()}, amend_base=old["files"][name])
        change = job(data+b"<p>Correction</p>")
        for bad in [job(data), job(data.replace(b"title:", b"title: changed #",1)),
                    dict(change, amend_base="0"*64), dict(change,files={**change["files"], "extra":""}), job(data.replace(slug.encode(), b"other"))]:
            with self.assertRaises(worker.Held):
                worker.apply(root,[bad])
        worker.apply(root,[change])
        with self.assertRaises(worker.Held):
            worker.guard_package(root,change)
        page.write_bytes(page.read_bytes()+b"<p>Correction</p>")
        worker.guard_package(root,change)
        updated = json.loads(record.read_bytes())
        self.assertEqual([k for k,v in old["files"].items() if updated["files"][k]!=v],[name])
        with self.assertRaises(worker.Held):
            worker.apply(root,[change])

    def test_147(self):
        self.exercise("aws-architecture-bedrock-invocation-paths")

    def test_148(self):
        self.exercise("aws-architecture-dms-batch-apply-validation")
