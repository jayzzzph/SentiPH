"""Run with: python -m unittest discover tests"""
import html
import re
import unittest
from pathlib import Path

import pandas as pd

import app as site
from ml.text import clean_text, rating_to_label, text_key
from prepare_data import remove_repeats


ROOT = Path(__file__).parent.parent
PAGES = ["/", "/findings", "/method", "/model", "/analyze"]


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()

    def test_pages_load(self):
        for url in PAGES:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_old_links_still_work(self):
        self.assertTrue(self.client.get("/results").location.endswith("/findings"))
        self.assertTrue(self.client.get("/dataset").location.endswith("/method"))

    def test_api_returns_json_result(self):
        r = self.client.post("/api/analyze", json={"review": "It keeps crashing, worst app", "app_name": "Maya"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json["label"], "negative")
        self.assertEqual(r.json["app_name"], "Maya")
        self.assertAlmostEqual(sum(r.json["probabilities"].values()), 1, places=2)

    def test_api_rejects_bad_input_clearly(self):
        bad = [{}, {"review": "  "}, {"review": None}, {"review": 5}, {"review": "a" * 1001}, ["x"]]
        for body in bad:
            r = self.client.post("/api/analyze", json=body)
            self.assertEqual(r.status_code, 400, body)
            self.assertIn("error", r.json)
        r = self.client.post("/api/analyze", data="not json", content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_form_shows_result_or_error(self):
        ok = self.client.post("/analyze", data={"review": "great app <b>", "app_name": "Grab"})
        self.assertIn('data-label="positive"', ok.text)
        self.assertNotIn("great app <b>", ok.text)
        empty = self.client.post("/analyze", data={"review": " "})
        self.assertEqual(empty.status_code, 400)
        self.assertIn('role="alert"', empty.text)

    def test_missing_model_is_not_silent(self):
        saved, site.model = site.model, None
        try:
            page = self.client.post("/analyze", data={"review": "bad app"})
            self.assertEqual(page.status_code, 503)
            self.assertIn("model file is missing", page.text)
            self.assertEqual(self.client.post("/api/analyze", json={"review": "bad"}).status_code, 503)
        finally:
            site.model = saved

    def test_typed_reviews_are_not_stored(self):
        marker = "zzmarker crash crash"
        before = {p: p.stat().st_mtime_ns for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts
                  and "__pycache__" not in p.parts}
        page = self.client.post("/analyze", data={"review": marker})
        self.assertEqual(page.headers["Cache-Control"], "no-store")
        self.assertNotIn("Set-Cookie", page.headers)
        after = {p: p.stat().st_mtime_ns for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts
                 and "__pycache__" not in p.parts}
        self.assertEqual(before, after)
        self.assertNotIn(marker, self.client.get("/analyze").text)

    def test_review_text_stays_out_of_urls_and_logs(self):
        page = self.client.get("/analyze?review=zzsecret").text
        self.assertIn('<form method="POST" action="/analyze"', page)
        self.assertNotIn("zzsecret", page)  # a review in the URL is ignored
        real = site.model
        class Broken:
            def predict_proba(self, texts): raise ValueError(texts[0])  # worst case: the error repeats the text
        try:
            site.model = Broken()
            with self.assertLogs(site.app.logger, "ERROR") as logs:
                form = self.client.post("/analyze", data={"review": "zzsecret words"})
                api = self.client.post("/api/analyze", json={"review": "zzsecret words"})
        finally:
            site.model = real
        self.assertEqual((form.status_code, api.status_code), (500, 500))
        self.assertIsNone(form.location)
        self.assertNotIn("zzsecret", " ".join(logs.output) + api.text)

    def test_unsure_guesses_say_so(self):
        real = site.model
        class Fake:
            classes_ = real.classes_
            def __init__(self, scores): self.scores = scores
            def predict_proba(self, _): return [self.scores]
        try:
            for scores, words in [([.1, .8, .1], "neutral is unreliable"), ([.3, .15, .55], "It leans positive"),
                                  ([1.0, 0.0, 0.0], "Probably negative")]:
                site.model = Fake(scores)
                self.assertIn(words, self.client.post("/analyze", data={"review": "ok app"}).text)
        finally:
            site.model = real


class ContentTests(unittest.TestCase):
    """The pages may only show numbers that come from the JSON reports."""

    def setUp(self):
        client = site.app.test_client()
        self.pages = {url: re.sub(r"\s+", " ", html.unescape(client.get(url).text)) for url in PAGES}
        self.templates = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "templates").glob("*.html")}

    def test_templates_have_no_typed_in_statistics(self):
        for name, text in self.templates.items():
            text = re.sub(r"{%.*?%}|{{.*?}}|{#.*?#}|<[^>]*>", " ", text, flags=re.S)
            for ok in ("95%", "100%"):  # the range level, and "scores add up to 100%"
                text = text.replace(ok, "")
            self.assertEqual(re.findall(r"\d+(?:\.\d+)?\s?%|\d+\.\d+|\d,\d{3}|\b\d{3,}\b", text), [], name)

    def test_old_figures_claims_and_emoji_are_gone(self):
        for name, text in {**self.pages, **self.templates}.items():
            for old in ("81.33", "68.67", "0.6293", "Filipinos", "Filipino app", "Kappa", "googleapis", "cdn"):
                self.assertNotIn(old, text, name)
            self.assertIsNone(re.search("[\u2600-\u27bf\U0001f000-\U0001faff]", text), name)

    def test_home_shows_the_main_numbers(self):
        for n in ("About 4 in 10", "38.9%", "43.9%", "48.7%", "32.0%", "16.7-point", "8.2-point"):
            self.assertIn(n, self.pages["/"])

    def test_model_page_leads_with_the_newer_test(self):
        page = self.pages["/model"]
        self.assertLess(page.index("79.6%"), page.index("82.6%"))
        for n in ("60.6%", "0.580", "31 of 387", "Neutral doesn't work"):
            self.assertIn(n, page)

    def test_required_notes(self):
        for url in ("/", "/findings", "/method"):
            self.assertIn("Grouped by keyword rules, not checked by hand.", self.pages[url])
        for url, page in self.pages.items():
            self.assertIn("Student project, not affiliated with GCash, Maya or Grab.", page, url)
            self.assertGreater(page.index("CS191-2P"), page.index("<footer"), url)
            self.assertIn('Made by JC Legaspi. <a href="https://github.com/jayzzzph/sentiph">View the code on GitHub</a>',
                          page[page.index("<footer"):], url)
            self.assertIn("SentiPH began as a final project for CS191-2P and CS193-3P.", page, url)
        self.assertIn("paraphrased", self.pages["/findings"])
        self.assertIn("Exploratory", self.pages["/findings"])

    def test_home_names_the_author_and_explains_low_star(self):
        home = self.pages["/"]
        self.assertIn("By JC Legaspi</p>", home)
        self.assertIn("4 in 10 of the 1-2 star reviews", home)
        self.assertIn('labeling mistake in the original project. <a href="/method#labeling-mistake">See how.</a>', home)
        self.assertIn('id="labeling-mistake"', self.pages["/method"])

    def test_every_bar_is_named(self):
        for url in ("/", "/findings"):
            self.assertEqual(self.pages[url].count('class="bar '), self.pages[url].count('class="bar-app"'), url)
        self.assertIn('class="bar-app">GCash', self.pages["/"])

    def test_link_preview_and_icon(self):
        for url, page in self.pages.items():
            title = re.search("<title>(.*?)</title>", page).group(1)
            self.assertIn(f'property="og:title" content="{title}"', page)
            self.assertRegex(page, 'property="og:description" content="[^"]{40,}"')
            self.assertIn('property="og:image" content="https://jayzzzph.github.io/sentiph/static/img/preview.png"', page)
            self.assertIn('href="/static/img/favicon.svg"', page)
        png = (ROOT / "static/img/preview.png").read_bytes()
        self.assertEqual((int.from_bytes(png[16:20]), int.from_bytes(png[20:24])), (1200, 630))

    def test_written_claims_still_match_the_data(self):
        s = site.SITE
        gap = s["getting_in_gap"]
        self.assertTrue(gap["full_period"]["low"] > 0 and gap["full_period"]["range_excludes_zero"])
        self.assertTrue(gap["december_only"]["low"] < 0 < gap["december_only"]["high"])
        self.assertGreater(s["full"]["gap"]["points"], s["december"]["gap"]["points"])
        g = s["apps"]["GCash"]["restricted_change"]["change_points"]
        self.assertTrue(g["low"] < 0 < g["high"])
        self.assertEqual(s["tied"], ["Naive Bayes", "Logistic Regression"])
        low, high = s["test"]["models"][s["winner"]]["macro_f1_ci95"]
        self.assertTrue(low < s["hybrid"]["macro_f1"] < high)

    def test_gap_is_tested_directly_not_by_overlap(self):
        for name, text in {**self.pages, **self.templates}.items():
            self.assertNotIn("ranges overlap,", text, name)
            self.assertNotIn("ranges overlap (", text, name)
        for url in ("/", "/findings"):
            self.assertIn("Maya's share is 5.0 points higher (95% range 0.6 to 9.8), "
                          "but December alone shows no clear difference.", self.pages[url])

    def test_readme_matches_the_data(self):
        readme, s = (ROOT / "README.md").read_text(encoding="utf-8"), site.SITE
        g, d = s["getting_in"], s["getting_in_gap"]["full_period"]
        m, a, h, b = s["apps"]["Maya"]["restricted_change"], s["audit"], s["hybrid"], s["baseline"]
        neutral = h["per_class"]["neutral"]["support"]
        for text in (
            f"{g['GCash']['pct']}% for GCash and {g['Maya']['pct']}% for Maya",
            f"{d['points']} points higher (95% range {d['low']} to {d['high']})",
            f"{s['full']['apps']['GCash']['pct']}% of GCash reviews give 1 or 2 stars, against {s['full']['apps']['Maya']['pct']}%",
            f"{s['december']['apps']['GCash']['pct']}% against {s['december']['apps']['Maya']['pct']}%",
            f"from {m['before']['pct']}% to {m['after']['pct']}%", f"{s['collection']['final_reviews']:,} Google Play",
            f"{a['labels_changed']} of {a['reviews']:,} labels", f"On {s['n_newer']:,} newer reviews",
            f"**{100 * h['accuracy']:.1f}%** | **{h['macro_f1']:.3f}**",
            f"{100 * b['accuracy']:.1f}% | {b['macro_f1']:.3f}",
            f"{h['confusion_matrix']['rows_actual_cols_predicted'][1][1]} of {neutral} neutral",
            f"less than {site.SURE_ENOUGH}% of the time",
        ):
            self.assertIn(text, readme)
        if not (ROOT / "reports" / "theme_check.json").exists():
            self.assertIn("grouped by keyword rules and not checked by hand", readme)

    def test_missing_weeks_break_the_line(self):
        for line in site.SITE["trend"]["wide"]["lines"]:
            self.assertEqual([len(r["points"]) for r in line["runs"]], [4, 3])

    def test_accessible_basics(self):
        for url, page in self.pages.items():
            self.assertEqual(page.count("<h1"), 1, url)
            self.assertIn('lang="en"', page)
            self.assertIn('href="#content"', page)
            self.assertEqual(page.count('aria-current="page"'), 1, url)
            self.assertEqual(page.count("<figure"), page.count('role="img"'), url)


class DataTests(unittest.TestCase):
    def test_labels_come_from_stars_only(self):
        self.assertEqual([rating_to_label(s) for s in range(1, 6)],
                         ["negative", "negative", "neutral", "positive", "positive"])

    def test_cleaning(self):
        self.assertEqual(clean_text("CAN\u2019T open 😡 http://x.co"), "can't open")
        self.assertEqual(text_key("Good app!!"), text_key("good  app"))

    def test_repeats(self):
        df = pd.DataFrame({"key": ["a", "a", "b", "b", "c"],
                           "label": ["positive", "positive", "positive", "negative", "neutral"]})
        kept, log = remove_repeats(df)
        self.assertEqual(list(kept["key"]), ["a", "c"])
        self.assertEqual((log["extra_copies_dropped"], log["conflicting_rows_dropped"]), (1, 2))


if __name__ == "__main__":
    unittest.main()
