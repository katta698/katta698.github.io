"""Exercise the deployment boundary with a real article without modifying Git."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from publication_gate import BASE, ROOT, receipt, verify


class Gate(unittest.TestCase):
    def test_input_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/'.github/article-receipts').mkdir(parents=True)
            (root/BASE).write_text('{"cards":[],"sources":[],"pages":[]}')
            (root/'posts').mkdir()
            (root/'blog').mkdir()
            cards = root/'blog/cards.json'
            cards.write_text('[]')
            verify(root)
            slug = 'aws-architecture-spot-instance-data-feed'
            files = ['posts/arch-146-spot-data-feed.html','blog/assets/diagrams/arch-146-spot-data-feed.svg']
            for f in files:
                (root/f).parent.mkdir(parents=True,exist_ok=True)
                (root/f).write_bytes(subprocess.check_output(['git','show','4c826a6ef5850e111f54ee484d4d7496f84a3b1b:'+f],cwd=ROOT))
            (root/'blog'/slug).mkdir()
            (root/'blog'/slug/'index.html').touch()
            cards.write_text(json.dumps([dict(slug=slug)]))
            with self.assertRaises(ValueError):
                verify(root)
            package = receipt(root,dict(slug=slug, source=files[0], files=files))
            (root/'.github/article-receipts'/(slug+'.json')).write_text(json.dumps(package))
            verify(root)
            for path in files:
                original = (root/path).read_bytes()
                (root/path).write_bytes(original+b'changed')
                with self.assertRaises(ValueError):
                    verify(root)
                (root/path).write_bytes(original)
            (root/'posts/other.html').touch()
            with self.assertRaises(ValueError):
                verify(root)


if __name__ == '__main__':
    unittest.main()
