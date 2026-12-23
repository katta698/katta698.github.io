"""Flag changes to the AWS guidance behind the portfolio policy warnings."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from bs4 import BeautifulSoup

checks = {
    'best-practices': 'least privilege',
    'reference_policies_elements_notaction': 'applicable',
    'reference_policies_elements_notresource': 'Allow',
}
baseline = Path(__file__).with_name('portfolio-iam.json')
expected = json.loads(baseline.read_text())
actual = {}
for page, phrase in checks.items():
    url = f'https://docs.aws.amazon.com/IAM/latest/UserGuide/{page}.html'
    with urlopen(url, timeout=40) as response:
        doc = BeautifulSoup(response.read(), 'html.parser')
    paragraphs = [' '.join(p.get_text().split()) for p in doc.select('p')]
    matches = [p for p in paragraphs if phrase in p]
    if not matches:
        raise ValueError(url)
    actual[page] = hashlib.sha256('\n'.join(matches).encode()).hexdigest()
    if actual[page] != expected.get(page):
        print('Review guidance:', url, actual[page])
if actual != expected:
    raise SystemExit('Review IAM warnings against current AWS guidance')
