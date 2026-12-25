"""Run with: python -m unittest discover tests"""
import unittest

import pandas as pd

import app as site
from ml.text import clean_text, rating_to_label, text_key
from prepare_data import remove_repeats


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()

    def test_pages_load(self):
        for url in ["/", "/dataset", "/model", "/results", "/analyze"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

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
        self.assertIn("verdict-card positive", ok.text)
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
