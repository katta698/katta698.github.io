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


class Draft(unittest.TestCase):
    """A draft builds a page but is kept out of cards.json on purpose.

    The non-draft case is the one that matters: a fix that simply skipped the
    pages-must-be-cards rule would still pass the draft test.
    """
    def scaffold(self, root, slug, draft):
        (root/'.github/article-receipts').mkdir(parents=True)
        (root/BASE).write_text('{"cards":[],"sources":[],"pages":[]}')
        (root/'posts').mkdir()
        (root/'blog').mkdir()
        (root/'blog/cards.json').write_text('[]')
        source = 'posts/%s.html' % slug
        (root/source).write_text('slug: %s\n%s' % (slug, 'draft: true\n' if draft else ''))
        (root/'blog'/slug).mkdir()
        (root/'blog'/slug/'index.html').touch()
        return source

    def test_draft_page_without_a_card_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = self.scaffold(root, 'wip-post', draft=True)
            package = receipt(root, dict(slug='wip-post', source=source, files=[source]))
            (root/'.github/article-receipts/wip-post.json').write_text(json.dumps(package))
            verify(root)

    def test_non_draft_page_without_a_card_still_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = self.scaffold(root, 'live-post', draft=False)
            package = receipt(root, dict(slug='live-post', source=source, files=[source]))
            (root/'.github/article-receipts/live-post.json').write_text(json.dumps(package))
            with self.assertRaises(ValueError) as e:
                verify(root)
            self.assertIn('Unregistered blog pages', str(e.exception))

    def test_draft_still_needs_a_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            self.scaffold(root, 'wip-post', draft=True)
            with self.assertRaises(ValueError) as e:
                verify(root)
            self.assertIn('receipt required', str(e.exception))

    def test_draft_receipt_must_still_match_the_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = self.scaffold(root, 'wip-post', draft=True)
            package = receipt(root, dict(slug='wip-post', source=source, files=[source]))
            (root/'.github/article-receipts/wip-post.json').write_text(json.dumps(package))
            (root/source).write_text('slug: wip-post\ndraft: true\ntampered\n')
            with self.assertRaises(ValueError) as e:
                verify(root)
            self.assertIn('Input or receipt changed', str(e.exception))


if __name__ == '__main__':
    unittest.main()
