"""Save Home, Findings, Method and Model as plain web pages that need no server.

    python export_static.py
    python export_static.py --analyzer-url https://your-analyzer-address/analyze

The pages are the app's own pages. Only the links change, so they also work inside a
subfolder, as on GitHub Pages. The Analyzer needs Python, so it stays on its own host.
"""
import argparse
import re
import shutil
from pathlib import Path

from flask import render_template

from app import app

ROOT = Path(__file__).parent
OUT = ROOT / "static_site"
PAGES = {"/": "index.html", "/findings": "findings.html", "/method": "method.html", "/model": "model.html"}
PLACEHOLDER = "analyzer.html"
FILES = ["css/style.css", "js/main.js"]


def relative_links(page):
    """'/findings#grab' becomes 'findings.html#grab', and '/static/...' becomes 'static/...'."""
    def fix(match):
        attribute, path, anchor = match.groups()
        if path.startswith("/static/"):
            path = path[1:]
        elif path in PAGES:
            path = PAGES[path]
        else:
            raise ValueError(f"No exported page for the link {path}")
        return f'{attribute}="{path}{anchor}"'
    return re.sub(r'\b(href|src)="(/[^"#]*)((?:#[^"]*)?)"', fix, page)


def export(out=OUT, analyzer_url=None):
    if analyzer_url and not analyzer_url.startswith("https://"):
        raise ValueError("The analyzer address must start with https://")
    out = Path(out)
    app.jinja_env.globals["analyzer_url"] = analyzer_url or PLACEHOLDER
    try:
        client = app.test_client()
        pages = {}
        for url, name in PAGES.items():
            response = client.get(url)
            if response.status_code != 200:
                raise RuntimeError(f"{url} did not load")
            pages[name] = relative_links(response.text)
        if not analyzer_url:
            with app.test_request_context("/analyze"):
                pages[PLACEHOLDER] = relative_links(render_template("analyzer_placeholder.html"))
    finally:
        app.jinja_env.globals["analyzer_url"] = None
    out.mkdir(parents=True, exist_ok=True)
    (out / PLACEHOLDER).unlink(missing_ok=True)  # may be left from an earlier export
    for name, text in pages.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    for name in FILES:
        (out / "static" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "static" / name, out / "static" / name)
    (out / ".nojekyll").touch()  # tells GitHub Pages to publish the files as they are
    return sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--analyzer-url", help="the live Analyzer page; leave out for a placeholder")
    print("Wrote to static_site/:", *export(analyzer_url=parser.parse_args().analyzer_url), sep="\n  ")
