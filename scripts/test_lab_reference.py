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
            self.assertTrue(rule.search(link.replace(view, raw)))
            for bad in (link.replace(view, raw), link.replace(repo, 'other'),
                        link.replace('a'*40, 'main'), link.replace('a'*40, 'b'*40),
                        link.replace('usage-limit', 'other'), '<!--'+link+'-->',
                        link.replace('href=', 'data-href=')):
                self.assertFalse(validator.lab_result_linked(raw, bad))
