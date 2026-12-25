"""The exported pages must say exactly what the app says. Only links and the wake-up note may differ."""
import re
import tempfile
import unittest
from pathlib import Path

import app as site
from export_static import FILES, PAGES, PLACEHOLDER, ROOT, export

LIVE = "https://analyzer.example.com/analyze"
NOTE = r'\s*<p class="note wake-note">.*?</p>'


class ExportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def read(self, name):
        return (self.out / name).read_text(encoding="utf-8")

    def back_to_app(self, text, analyzer):
        """Undo the only changes the export is allowed to make."""
        text = re.sub(NOTE, "", text, flags=re.S)
        text = text.replace(f'href="{analyzer}"', 'href="/analyze"').replace('="static/', '="/static/')
        for url, name in PAGES.items():
            text = re.sub(rf'href="{re.escape(name)}(#[^"]*)?"', lambda m: f'href="{url}{m.group(1) or ""}"', text)
        return re.sub(r"\s+", " ", text)

    def test_pages_match_the_app(self):
        client = site.app.test_client()
        for given, analyzer in ((None, PLACEHOLDER), (LIVE, LIVE)):
            export(self.out, given)
            for url, name in PAGES.items():
                self.assertEqual(self.back_to_app(self.read(name), analyzer),
                                 re.sub(r"\s+", " ", client.get(url).text), name)
        for name in FILES:
            self.assertEqual((self.out / "static" / name).read_bytes(), (ROOT / "static" / name).read_bytes())

    def test_every_link_works_in_a_subfolder(self):
        export(self.out)
        for page in self.out.glob("*.html"):
            text = page.read_text(encoding="utf-8")
            self.assertNotIn("<form", text)
            for link in re.findall(r'(?:href|src)="([^"]*)"', text):
                if link == "data:,":
                    continue
                self.assertFalse(link.startswith(("/", "http")), link)
                path, _, anchor = link.partition("#")
                target = self.out / path if path else page
                self.assertTrue(target.is_file(), f"{page.name}: {link}")
                if anchor:
                    self.assertIn(f'id="{anchor}"', target.read_text(encoding="utf-8"), link)

    def test_wake_up_note_is_by_the_button_and_only_in_the_export(self):
        export(self.out, LIVE)
        home = self.read("index.html")
        self.assertRegex(home, r'Try the analyzer</a>\s*</p>\s*<p class="note wake-note">'
                               r'The analyzer may take about a minute to wake up\.</p>')
        self.assertEqual(home.count(f'href="{LIVE}"'), 2)  # the menu and the button
        self.assertFalse((self.out / PLACEHOLDER).exists())
        self.assertNotIn("wake-note", site.app.test_client().get("/").text)

    def test_placeholder_is_honest_and_bad_addresses_are_refused(self):
        export(self.out)
        self.assertIn("isn't online yet", self.read(PLACEHOLDER))
        with self.assertRaises(ValueError):
            export(self.out, "http://analyzer.example.com")


if __name__ == "__main__":
    unittest.main()
