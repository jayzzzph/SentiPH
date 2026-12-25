import re
import tempfile
import unittest
from pathlib import Path

from check_publish import REVIEW_ID, ROOT, credits_problems, path_problems, site_problems
from export_static import export


class PublishTests(unittest.TestCase):
    def test_unfinished_or_missing_credits_are_refused(self):
        self.assertTrue(credits_problems("# Title\n\n## Credits\n\n- People: [FILL IN: names]\n"))
        self.assertTrue(credits_problems("# Title\n"))
        self.assertTrue(credits_problems("# Title\n\n## Credits\n\n---\n"))
        self.assertEqual(credits_problems("# Title\n\n## Credits\n\n- People: A and B\n\n---\n"), [])

    def test_private_files_are_refused(self):
        for name in ("data/raw/gcash.json", "data/private_names.txt", "reports/reviews.csv", "original.zip",
                     "sentiph.bundle", "SentiPH_private_backup/a.py", "notes.txt", ".env", "model/old.pkl"):
            self.assertTrue(path_problems([name]), name)
        self.assertEqual(path_problems(["app.py", "ml/text.py", "reports/themes.json", "requirements.txt"]), [])

    def test_review_ids_are_recognised(self):
        made_up = "-".join(["01234567", "89ab", "cdef", "0123", "456789abcdef"])  # in pieces, or this file is refused
        self.assertTrue(REVIEW_ID.search(f'"id": "{made_up}"'.encode()))

    def test_website_may_only_hold_the_expected_files(self):
        with tempfile.TemporaryDirectory() as folder:
            export(folder)
            self.assertEqual(site_problems(folder), [])
            (Path(folder) / "reviews.csv").write_text("x")
            (Path(folder) / "model.html").unlink()
            self.assertEqual(len(site_problems(folder)), 2)

    def test_workflow_tests_and_checks_before_it_publishes(self):
        text = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        steps = [text.index(s) for s in ("unittest discover tests", "python export_static.py",
                                         "python check_publish.py --site static_site",
                                         "actions/upload-pages-artifact", "needs: build", "actions/deploy-pages")]
        self.assertEqual(steps, sorted(steps))
        self.assertIsNone(re.search(r"continue-on-error|always\(\)|failure\(\)|\|\| true|secrets\.", text))


if __name__ == "__main__":
    unittest.main()
