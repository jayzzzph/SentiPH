"""The scoring script, tested with made-up labels. Real labels only ever come from a person."""
import unittest

import pandas as pd

from theme_check import allowed_codes, compare, parse, rate


class ThemeCheckTests(unittest.TestCase):
    def test_codes_come_from_the_guide(self):
        codes = allowed_codes()
        self.assertEqual(len(codes), 14)
        self.assertTrue({"LOGIN", "OTHER", "NONE"} <= codes)
        self.assertFalse({"DRIVER_RIDER", "ORDER_BOOKING"} & codes)

    def test_bad_sheets_are_refused(self):
        def problems(*themes, numbers=(1, 2)):
            sheet = pd.DataFrame({"number": ["1", "2"][:len(themes)], "themes": themes})
            return parse(sheet, list(numbers), allowed_codes())[1]
        self.assertEqual(problems("login, Support", "NONE"), [])
        self.assertIn("no label", problems("", "NONE")[0])
        self.assertIn("unknown code LOGON", problems("LOGON", "NONE")[0])
        self.assertIn("alone", problems("NONE, LOGIN", "OTHER")[0])
        self.assertIn("missing", problems("LOGIN")[0])

    def test_precision_and_recall(self):
        person = [{"LOGIN"}] * 12 + [{"SUPPORT"}] * 4 + [{"NONE"}] * 4
        rules = [{"LOGIN"}] * 9 + [set()] * 3 + [{"LOGIN"}] * 1 + [{"SUPPORT"}] * 3 + [set()] * 4
        out = compare(person, rules, {"LOGIN", "SUPPORT"})
        login = out["themes"]["LOGIN"]
        self.assertEqual((login["precision"]["right"], login["precision"]["of"], login["precision"]["pct"]), (9, 10, 90.0))
        self.assertEqual((login["recall"]["right"], login["recall"]["of"], login["recall"]["pct"]), (9, 12, 75.0))
        self.assertEqual(out["themes"]["SUPPORT"]["recall"]["note"], "too few to judge")
        self.assertEqual(out["exactly_the_same"]["right"], 16)  # NONE matches "no theme found"

    def test_small_groups_get_no_percentage(self):
        self.assertNotIn("pct", rate(9, 9))
        self.assertIn("pct", rate(9, 10))


if __name__ == "__main__":
    unittest.main()
