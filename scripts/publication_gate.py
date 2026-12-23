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


DRAFT = re.compile(r'^draft:\s*true\s*$', re.M)


def draft_slugs(root):
    """Slugs whose source post is marked draft: true."""
    out = set()
    for p in (root/'posts').iterdir():
        if p.suffix not in ('.html', '.md'):
            continue
        head = p.read_text(encoding='utf8', errors='replace')[:4000]
        m = re.search(r'^slug:\s*["\']?([^"\'\s]+)', head, re.M)
        if m and DRAFT.search(head):
            out.add(m.group(1))
    return out


def verify(root=ROOT):
    baseline = json.loads((root / BASE).read_text(encoding='utf8'))
    cards = [row['slug'] for row in json.loads((root/'blog/cards.json').read_text(encoding='utf8'))]
    if len(set(cards)) != len(cards):
        raise ValueError('Duplicate card')
    # A post that existed as a DRAFT when the baseline was frozen has its source
    # in baseline['sources'] but its slug absent from baseline['cards'].
    # Publishing it puts that slug in `added` while its source was subtracted
    # out of `sources`, so the per-slug check below rejected a package that was
    # entirely legitimate. Keep the frozen set rather than discarding it, so a
    # baseline source can still be recognised as the source of a new card.
    baseline_sources = set(baseline['sources'])
    sources = {p.relative_to(root).as_posix() for p in (root/'posts').iterdir()
               if p.suffix in ('.html','.md')} - baseline_sources
    pages = {p.parent.name for p in (root/'blog').glob('*/index.html')} - set(baseline['pages'])
    added = set(cards) - set(baseline['cards'])
    # A draft builds a page but is deliberately kept out of cards.json, so it can
    # never satisfy "every new page is a new card". Exempt only pages whose
    # source declares draft: true; they still go through every check below,
    # including the receipt, so this does not loosen the guard for anything else.
    drafts = {s for s in pages if s in draft_slugs(root)}
    if pages - added - drafts:
        raise ValueError('Unregistered blog pages: '+str(sorted(pages-added-drafts)))
    for slug in sorted(added | drafts):
        if not SLUG.fullmatch(slug) or not (root/'blog'/slug/'index.html').is_file():
            raise ValueError('Missing or invalid article: '+slug)
        path = root/'.github/article-receipts'/(slug+'.json')
        if not path.is_file() or path.is_symlink():
            raise ValueError('Central publisher receipt required for '+slug)
        data = json.loads(path.read_text(encoding='utf8'))
        # The source must be one this checkout actually holds: either new since
        # the baseline, or a baseline source now appearing as a new card. Every
        # other control is unchanged -- the receipt still has to exist, not be a
        # symlink, and match receipt() byte for byte, so the SHA-256 of the post
        # and each asset is still verified.
        if (data['slug'] != slug
                or (data['source'] not in sources
                    and data['source'] not in baseline_sources)
                or data != receipt(root,data)):
            raise ValueError('Input or receipt changed: '+slug)
        # discard, not remove: a baseline source was never in `sources`. The
        # `if sources:` check below still catches a genuinely new source that
        # no receipt claims.
        sources.discard(data['source'])
    if sources:
        raise ValueError('Unregistered sources: '+str(sorted(sources)))
    print('Verified',len(added),'new article packages and',len(cards),'unique cards')


if __name__ == '__main__':
    verify()
