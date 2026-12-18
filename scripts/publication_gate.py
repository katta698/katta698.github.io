"""Enforce the article input boundary before Pages and subscriber jobs.

This is an operational guard, not cryptographic proof of a writer's identity.
The baseline is frozen at migration. Never regenerate it as part of sync.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = '.github/publication-baseline.json'
SLUG = re.compile(r'[a-z0-9][a-z0-9-]*')
ASSET = re.compile(r'blog/assets/(diagrams|images|screenshots)/([\w-]+/)*[\w-][\w.-]*\.(svg|png|jpe?g|webp|gif)')


def digest(root, name):
    path = root / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError('Unsafe publication input')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(root, job):
    slug = job['slug']
    if not SLUG.fullmatch(slug):
        raise ValueError('Invalid article slug')
    source = job['source']
    files = sorted(job['files'])
    if (source not in files or not re.fullmatch(r'posts/[\w.-]+\.html', source)
            or any(not ASSET.fullmatch(f) for f in files if f != source)):
        raise ValueError('Unexpected input in article receipt')
    return dict(slug=slug, source=source, files={f:digest(root,f) for f in files})


def verify(root=ROOT):
    baseline = json.loads((root / BASE).read_text(encoding='utf8'))
    cards = [row['slug'] for row in json.loads((root/'blog/cards.json').read_text(encoding='utf8'))]
    if len(set(cards)) != len(cards):
        raise ValueError('Duplicate card')
    sources = {p.relative_to(root).as_posix() for p in (root/'posts').iterdir()
               if p.suffix in ('.html','.md')} - set(baseline['sources'])
    pages = {p.parent.name for p in (root/'blog').glob('*/index.html')} - set(baseline['pages'])
    added = set(cards) - set(baseline['cards'])
    if pages - added:
        raise ValueError('Unregistered blog pages: '+str(sorted(pages-added)))
    for slug in sorted(added):
        if not SLUG.fullmatch(slug) or not (root/'blog'/slug/'index.html').is_file():
            raise ValueError('Missing or invalid article: '+slug)
        path = root/'.github/article-receipts'/(slug+'.json')
        if not path.is_file() or path.is_symlink():
            raise ValueError('Central publisher receipt required for '+slug)
        data = json.loads(path.read_text(encoding='utf8'))
        if data['slug'] != slug or data['source'] not in sources or data != receipt(root,data):
            raise ValueError('Input or receipt changed: '+slug)
        sources.remove(data['source'])
    if sources:
        raise ValueError('Unregistered sources: '+str(sorted(sources)))
    print('Verified',len(added),'new article packages and',len(cards),'unique cards')


if __name__ == '__main__':
    verify()
