"""The exported pages must say exactly what the app says. Only the links and the wake-up note may differ."""
import re
import tempfile
import unittest
from pathlib import Path

import app as site
from export_static import FILES, PAGES, ROOT, export

LIVE = "https://analyzer.example.com/analyze"
MENU = r'\s*<li><a href="/analyze">Analyzer</a></li>'
BUTTON = r'\s*<a class="button" href="/analyze">Try the analyzer</a>'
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
        if analyzer:
            text = text.replace(f'href="{analyzer}"', 'href="/analyze"')
        text = text.replace('="static/', '="/static/')
        for url, name in PAGES.items():
            text = re.sub(rf'href="{re.escape(name)}(#[^"]*)?"', lambda m: f'href="{url}{m.group(1) or ""}"', text)
        return re.sub(r"\s+", " ", text)

    def test_pages_match_the_app(self):
        client = site.app.test_client()
        for analyzer in (None, LIVE):
            export(self.out, analyzer)
            for url, name in PAGES.items():
                expected = client.get(url).text
                if not analyzer:  # only the menu item and the home button may be missing
                    expected, menus = re.subn(MENU, "", expected)
                    expected, buttons = re.subn(BUTTON, "", expected)
                    self.assertEqual((menus, buttons), (1, 1 if url == "/" else 0), name)
                self.assertEqual(self.back_to_app(self.read(name), analyzer), re.sub(r"\s+", " ", expected), name)
        for name in FILES:
            self.assertEqual((self.out / "static" / name).read_bytes(), (ROOT / "static" / name).read_bytes())

    def test_every_link_works_in_a_subfolder(self):
        export(self.out)
        for page in self.out.glob("*.html"):
            text = page.read_text(encoding="utf-8")
            self.assertNotIn("<form", text)
            for link in re.findall(r'(?:href|src)="([^"]*)"', text):
                if link == site.app.jinja_env.globals["repo_url"]:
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
        self.assertNotIn("wake-note", site.app.test_client().get("/").text)

    def test_analyzer_is_hidden_until_it_has_an_address(self):
        for nothing in (None, ""):  # the workflow passes "" when no address is set
            export(self.out, nothing)
            for name in PAGES.values():
                self.assertNotIn("analyzer", self.read(name).lower(), name)
        self.assertIn("Try the analyzer", site.app.test_client().get("/").text)

    def test_bad_addresses_are_refused(self):
        with self.assertRaises(ValueError):
            export(self.out, "http://analyzer.example.com")


if __name__ == "__main__":
    unittest.main()
