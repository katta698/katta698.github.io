"""Build first-party language packs only for personal blog posts."""
from hashlib import sha256
import json
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "_translations" / "life"
TOPICS = {"life", "health", "career", "personal growth", "financial thinking"}
NAMES = {"en": "English", "te": "తెలుగు", "hi": "हिन्दी", "es": "Español",
         "ta": "தமிழ்", "kn": "ಕನ್ನಡ", "ml": "മലയാളം", "fr": "Français",
         "de": "Deutsch", "zh": "中文"}
LANGS = tuple(code for code in NAMES if code != "en")


def source(title, description, body):
    """One translator unit per block. Keep inline emphasis and deliberate breaks."""
    soup = BeautifulSoup(body, "html.parser")
    units = [title]
    if description:
        units.append(description)
    for element in soup.select("p,h2,h3,h4,li,span,figcaption"):
        if not element.get_text(strip=True):
            continue
        if element.name == "li" and element.select_one("p"):
            continue
        if element.name == "span" and (element.find_parent(["p","li","h2","h3","h4","figcaption"]) or element.select_one("span")):
            continue
        element = BeautifulSoup(str(element), "html.parser")
        if element.select_one("img,video,iframe,button,input,a,code,svg"):
            raise ValueError("Keep media, links and controls outside translated text blocks")
        for br in element.select("br"):
            br.replace_with(" / ")
        for strong in element.select("strong,b"):
            if strong.get_text(strip=True):
                strong.replace_with("*" + " ".join(strong.get_text().split()) + "*")
        units.append(" ".join(element.get_text().split()).strip("/ "))
    # Do not silently drop visible text in a future layout we cannot segment.
    visible = "".join(soup.stripped_strings)
    normalized = lambda text: "".join(text.split()).replace("*", "").replace("/", "")
    if normalized(visible) != normalized("".join(units[2 if description else 1:])):
        raise ValueError("Unmapped Life prose. Use paragraph, heading or list blocks")
    return units


def digest(units):
    return sha256(json.dumps(units, ensure_ascii=False).encode()).hexdigest()


def validate(slug, pack, units, images):
    if not isinstance(pack, dict):
        raise ValueError(f"{slug}: expected a mapping for life_languages")
    if pack.get("source") != digest(units):
        raise ValueError(f"{slug}: English changed. Review the Life translations.")
    for code in LANGS:
        lines = pack.get(code)
        if not isinstance(lines, list) or len(lines) != len(units) or not all(
            isinstance(line, str) and line.strip() and line.count("*") % 2 == 0 for line in lines
        ):
            raise ValueError(f"{slug}: incomplete {code} translation")
        for n, (original, translated) in enumerate(zip(units, lines), 1):
            if any(original.count(token) != translated.count(token) for token in ("*", " / ")):
                raise ValueError(f"{slug}: check emphasis or breaks in {code} unit {n}")
        if lines == units:
            raise ValueError(f"{slug}: English copied into {code}")
        alts = pack.get("alt", {}).get(code, [])
        if not isinstance(alts, list) or len(alts) > len(images) or not all(isinstance(alt, str) for alt in alts):
            raise ValueError(f"{slug}: invalid {code} alternative text")
        for i, image in enumerate(images):
            if image.get("alt", "").strip() and (i >= len(alts) or not alts[i].strip()):
                raise ValueError(f"{slug}: missing {code} alternative text for image {i+1}")


def language_tools(post):
    if not TOPICS.intersection(tag.lower() for tag in post["tags"]) and not post.get("life_languages"):
        return "", ""
    slug = post["slug"]
    path = PACKS / (slug + ".json")
    inline = post.get("life_languages")
    if post.get("draft") and not inline and not path.exists():
        return "", ""
    if not inline and not path.is_file():
        raise ValueError(f"{slug}: supply {_relative(path)} before release. See _translations/life/README.md")
    units = source(post["display_title"], post["description"], post["body_html"])
    pack = inline or json.loads(path.read_text(encoding="utf8"))
    validate(slug, pack, units, BeautifulSoup(post["body_html"], "html.parser").select("img"))
    data = {key: pack[key] for key in LANGS}
    data.update(date=post["date"].strftime("%Y-%m-%d"), minutes=post["read_time"],
                alt=pack.get("alt", {}))
    # Never interpret translations as markup, including script end tags.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    def asset(ext):
        path = "blog/assets/life-languages." + ext
        version = sha256((ROOT / path).read_text(encoding="utf8").encode()).hexdigest()[:12]
        return f"/{path}?v={version}"
    head = f'<link rel="stylesheet" href="{asset("css")}"/>'
    options = "\n".join(
        f'<button type="button" lang="{code}" aria-pressed="{str(code == "en").lower()}">{name}</button>'
        for code, name in NAMES.items()
    )
    tools = f"""<div id="life-languages" hidden>
      <button type="button" id="life-trigger" aria-expanded="false" aria-controls="life-choices">
        <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/><path d="M2 12h20"/></svg>
        <span>English</span>
        <svg width="12" height="12" viewBox="0 0 16 16" aria-hidden="true"><path d="m3 6 5 5 5-5"/></svg>
      </button>
      <div id="life-choices" hidden role="group" aria-label="Read in">
        {options}
      </div>
    </div>
    <script type="application/json" id="life-copy">{payload}</script>
    <script>document.getElementById("life-languages").dataset.requested = new URLSearchParams(location.search).get("lang") || "";</script>
    <script defer src="{asset("js")}"></script>"""
    return head, tools


def _relative(path):
    return path.relative_to(ROOT).as_posix()
