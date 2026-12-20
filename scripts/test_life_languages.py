"""Local tests for Life draft preparation, validation and escaping."""
import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import yaml
from bs4 import BeautifulSoup

from life_languages import language_tools, digest, source
from prepare_life_languages import prepare


class LifeLanguages(unittest.TestCase):
    def setUp(self):
        self.post = dict(slug="future-life-test", display_title="A new day", description="",
                         tags=["Life"], body_html="<p>A <strong>new</strong> morning.</p>",
                         date=date(2026, 1, 3), read_time=1)
        self.pack = {
            "source": digest(source("A new day", "", self.post["body_html"])),
            "hi": ["एक नया दिन", "एक *नई* सुबह।"],
            "te": ["కొత్త రోజు", "*కొత్త* ఉదయం."],
            "es": ["Otro día", "Una *nueva* mañana."],
        }

    def test_unrelated(self):
        for tag in ["AWS", "GCP", "Tech", "Observability Series"]:
            self.assertEqual(language_tools(dict(self.post, tags=[tag])), ("", ""))

    def test_future(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            draft = folder / "future.html"
            draft.write_text("---\ntitle: A new day\nlabels: [Life]\n---\n" + self.post["body_html"], encoding="utf8")
            self.assertEqual(json.loads(prepare(draft))["en"], ["A new day", "A *new* morning."])
            for code in ("te", "hi", "es"):
                (folder / (code + ".json")).write_text(json.dumps({code: self.pack[code]}), encoding="utf8")
            fields = yaml.safe_load(prepare(draft, folder))
            for tag in ["Health", "Life", "Career"]:
                head, bar = language_tools(dict(self.post, tags=[tag], **fields))
                self.assertIn("life-languages.css", head)
                self.assertEqual(len(BeautifulSoup(bar, "html.parser").select("button")), 4)

    def test_missing_and_stale(self):
        self.assertEqual(language_tools(dict(self.post, draft=True)), ("", ""))
        with self.assertRaises(ValueError):
            language_tools(self.post)
        for change in (dict(source="old"), dict(te=[]), dict(es=["Otro día", "Una mañana."])):
            with self.assertRaises(ValueError):
                language_tools(dict(self.post, life_languages=dict(self.pack, **change)))

    def test_escape(self):
        self.pack["es"][0] = "</script><img src=x>"
        _, bar = language_tools(dict(self.post, life_languages=self.pack))
        self.assertNotIn("<img", bar)
        self.assertEqual(json.loads(BeautifulSoup(bar, "html.parser").select_one("#life-copy").string)["es"], self.pack["es"])


if __name__ == "__main__":
    unittest.main()
