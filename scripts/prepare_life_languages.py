"""Print the English units, or produce front matter for one translated Life draft."""
import argparse
import json
from pathlib import Path
import sys

import markdown
import yaml
from bs4 import BeautifulSoup

from sync_blog import _parse_front_matter, clean_html, MD_EXTENSIONS
from life_languages import LANGS, digest, source, validate


def prepare(path, translations=None):
    fields, raw = _parse_front_matter(path.read_text(encoding="utf8"))
    if path.suffix == ".md":
        raw = markdown.markdown(raw, extensions=MD_EXTENSIONS)
    body, title, description = clean_html(raw, fields["title"])
    units = source(title or fields["title"], description, body)
    images = BeautifulSoup(body, "html.parser").select("img")
    if not translations:
        return json.dumps({"en": units, "alt": [img.get("alt", "") for img in images]},
                          indent=2, ensure_ascii=False)
    pack = {"source": digest(units), "alt": {}}
    for lang in LANGS:
        doc = json.loads((translations / (lang + ".json")).read_text(encoding="utf8"))
        pack[lang] = doc[lang]
        pack["alt"][lang] = doc.get("alt", [])
    validate(path.name, pack, units, images)
    result = yaml.safe_dump({"life_languages": pack}, allow_unicode=True, sort_keys=False, width=100000)
    if "---" in result:
        raise ValueError("Avoid front matter delimiter sequences inside translations")
    return result.rstrip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", type=Path)
    parser.add_argument("--translations", type=Path)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf8")
    print(prepare(args.article, args.translations))
