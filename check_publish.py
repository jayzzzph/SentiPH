"""Refuse to publish while the credits are unfinished or a private file is in the repository.

    python check_publish.py                      run this before pushing
    python check_publish.py --site static_site   also check the built website

It looks at every file name in the whole history, because old commits are published too.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

from export_static import FILES, PAGES

ROOT = Path(__file__).parent
FOLDERS = {".github", "docs", "ml", "model", "reports", "static", "templates", "tests"}
TYPES = {".py", ".html", ".css", ".js", ".json", ".png", ".svg", ".md", ".yml", ".yaml"}
EXACT = {".gitignore", ".python-version", "requirements.txt", "requirements-collect.txt",
         "model/sentiment_model.joblib"}
SITE_FILES = {".nojekyll", *PAGES.values(), *(f"static/{name}" for name in FILES)}
REVIEW_ID = re.compile(rb"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b")  # Google Play's format


def credits_problems(readme):
    section = re.search(r"^## Credits\s*\n(.*?)(?=^## |^---|\Z)", readme, re.M | re.S)
    if not section or not section.group(1).strip():
        return ["README.md needs a Credits section"]
    if "[fill in" in readme.lower():
        return ["README.md still has [FILL IN] placeholders in Credits"]
    return []


def path_problems(paths):
    """Only known folders and file types are allowed, so data/, CSV, zip and backup files are refused."""
    problems = []
    for name in sorted(set(paths)):
        path = PurePosixPath(name)
        known = len(path.parts) == 1 or path.parts[0] in FOLDERS
        if name not in EXACT and not (known and path.suffix in TYPES):
            problems.append(f"This file shouldn't be in the repository: {name}")
    return problems


def site_problems(folder):
    found = {p.relative_to(folder).as_posix() for p in Path(folder).rglob("*") if p.is_file()}
    return ([f"Unexpected file in the website: {name}" for name in sorted(found - SITE_FILES)]
            + [f"Missing from the website: {name}" for name in sorted(SITE_FILES - found)])


def git(*args):
    run = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True, check=True)
    return run.stdout.decode("utf-8")


def all_problems(site=None):
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        return ["The full history is needed for this check"]
    tracked = [name for name in git("ls-files", "-z").split("\0") if name]
    past = [name.strip("\n") for name in git("log", "--all", "-m", "--name-only", "--format=", "-z").split("\0")]
    problems = credits_problems((ROOT / "README.md").read_text(encoding="utf-8"))
    problems += path_problems(tracked + [name for name in past if name])
    problems += [f"This file contains a review ID: {name}" for name in tracked
                 if (ROOT / name).is_file() and REVIEW_ID.search((ROOT / name).read_bytes())]
    return problems + (site_problems(site) if site else [])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", help="the built website folder")
    found = all_problems(parser.parse_args().site)
    if found:
        sys.exit("NOT ready to publish:\n  " + "\n  ".join(found))
    print("Ready to publish: credits are filled in and no private files were found.")
