"""Run with: python -m unittest discover tests"""
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from analyze_themes import themes_of
from compare_apps import main_window, wilson
from ml.privacy import redact
from ml.themes import find_themes

GRAB = "Grab (all countries)"


class PrivacyTests(unittest.TestCase):
    def test_personal_details_are_removed(self):
        cases = {
            "call 0917 123 4567 now": "call [number] now",
            "text +63 917-123-4567": "text [number]",
            "mail me at a.b@mail.com": "mail me at [email]",
            "acct 1234567890": "acct [number]",
            "plate ABC 1234": "plate [plate]",
            "Support REF: 12 3456:7A89:012B34": "Support REF: [number]",
        }
        for text, expected in cases.items():
            self.assertEqual(redact(text), expected)

    def test_useful_numbers_stay(self):
        for text in ["lost 5000 pesos", "since Nov 5, 2026", "error 1119", "2.5% fee"]:
            self.assertEqual(redact(text), text)

    def test_listed_names_are_removed(self):
        with patch("ml.privacy.NAMES_FILE") as f:
            f.exists.return_value, f.read_text.return_value = True, "juan\ncruz"
            self.assertEqual(redact("Thanks Juan Cruz!"), "Thanks [name]!")


class ThemeTests(unittest.TestCase):
    def test_taglish_and_multiple_themes(self):
        self.assertIn("LOGIN", find_themes("hindi ko ma open yung gcash", "GCash"))
        both = find_themes("walang OTP kaya di ako maka log in", "Maya")
        self.assertTrue({"OTP_CODE", "LOGIN"} <= set(both))
        self.assertEqual(find_themes("bad app", "GCash"), [])

    def test_scam_without_details_is_separate(self):
        self.assertEqual(themes_of("scam app", "Maya"), ["SCAM_ONLY"])
        for text in ["scam, they took my 5000", "nawala ang pera ko", "unauthorized transaction"]:
            self.assertIn("MISSING_MONEY", themes_of(text, "GCash"))
            self.assertNotIn("SCAM_ONLY", themes_of(text, "GCash"))

    def test_ride_themes_are_grab_only(self):
        text = "driver cancelled after a long wait"
        self.assertIn("ORDER_BOOKING", find_themes(text, GRAB))
        self.assertNotIn("ORDER_BOOKING", find_themes(text, "Maya"))


class CompareTests(unittest.TestCase):
    def test_gap_is_removed(self):
        days = pd.to_datetime(["2026-11-21", "2026-11-22", "2026-11-30", "2026-12-01"])
        self.assertEqual(len(main_window(pd.DataFrame({"day": days}))), 2)

    def test_wilson_matches_known_value(self):
        _, low, high = wilson(10, 100)
        self.assertAlmostEqual(low, 0.0552, places=3)
        self.assertAlmostEqual(high, 0.1744, places=3)


if __name__ == "__main__":
    unittest.main()
