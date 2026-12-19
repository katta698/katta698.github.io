import unittest
import check_reader_facing as reader
import validate_arch_post as validator


class TestReferences(unittest.TestCase):
    def test_capture_pairs(self):
        for key, repo in [('awslab', 'AWS-Platform-Engineering-Lab'),
                          ('azlab', 'Azure-Platform-Engineering-Lab'),
                          ('gcplab', 'GCP-Platform-Engineering-Lab'),
                          ('datalab', 'DataPlatform')]:
            folder = 'labs/01-merge' if key == 'datalab' else 'week-32-redshift-serverless'
            path = 'a'*40 + '/' + folder + '/results/usage-limit.json'
            raw = f'https://raw.githubusercontent.com/katta698/{repo}/{path}'
            view = f'https://github.com/katta698/{repo}/blob/{path}'
            spec = validator.SERIES[key]
            note = 'Observed 2026-01-01: query returned zero'
            self.assertTrue(validator.lab_result_source(spec, raw, note))
            self.assertFalse(validator.lab_result_source(spec, view, note))
            self.assertFalse(validator.lab_result_source(spec, raw, None))
            link = f'<a href="{view}">Result</a>'
            self.assertTrue(validator.lab_result_linked(raw, link))
            rule = next(rx for name, rx, _ in reader.RULES if 'vendor' in name and 'endpoint' in name)
            self.assertIsNone(rule.search(link))
            self.assertIsNone(rule.search(link.replace(view, raw)))
            for unsafe in (raw.replace('a'*40, 'main'), raw.replace('a'*40, 'a'*39),
                           raw.replace('raw.githubusercontent.com', 'example.org'),
                           raw.replace('katta698', 'other'), raw.replace('/results/', '/other/'),
                           raw.replace('https:', 'http:'), raw+'?download=1'):
                with self.subTest(url=unsafe):
                    self.assertTrue(rule.search(link.replace(view, unsafe)))
            for bad in (link.replace(view, raw), link.replace(repo, 'other'),
                        link.replace('a'*40, 'main'), link.replace('a'*40, 'b'*40),
                        link.replace('usage-limit', 'other'), '<!--'+link+'-->',
                        link.replace('href=', 'data-href=')):
                self.assertFalse(validator.lab_result_linked(raw, bad))

    def test_render_legacy_source(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from sync_blog import clean_html
        raw = 'https://raw.githubusercontent.com/katta698/AWS-Platform-Engineering-Lab/' + 'a'*40 + '/week-32-redshift-serverless/results/usage-limit.json'
        link = f'<a href="{raw}">Evidence</a>'
        html = clean_html('<p>References</p>' + link)[0]
        self.assertTrue(validator.lab_result_linked(raw, html))
        self.assertNotIn(raw, html)
        with TemporaryDirectory() as root, patch.object(validator, 'BLOG', root):
            slug = 'week-32'
            page = Path(root, slug, 'index.html')
            page.parent.mkdir()
            def valid():
                return validator.capture_reference_ok(raw, link, slug, 'References')
            self.assertFalse(valid())
            for bad in (link, html.replace('a'*40, 'b'*40), html.replace('References', 'Other')):
                page.write_text(bad, encoding='utf8')
                self.assertFalse(valid())
            page.write_text(html, encoding='utf8')
            self.assertTrue(valid())
        branch = raw.replace('a'*40, 'main')
        self.assertIn(branch, clean_html(link.replace(raw, branch))[0])
