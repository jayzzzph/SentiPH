"""CHECK THE THEME RULES BY HAND. 200 random 1-2 star reviews, labeled by a person.

    python theme_check.py make     write the blank sheet: 100 GCash and 100 Maya reviews
    python theme_check.py score    after labeling: precision and recall for each theme

"make" never loads the rules. "score" refuses to run until every row has a valid label,
so the rules' answers can't be seen while labeling. The rules stay frozen throughout.

Precision: when the rules found a theme, how often did the person agree?
Recall: of the reviews the person gave a theme, how many did the rules find?
"""
import io
import json
import re
import sys
from pathlib import Path

import pandas as pd

from compare_apps import wilson

SEED = 20261225
PER_APP = 100
FOLDER = Path("data/labeling")  # ignored by git, because it holds review text
IDS, SHEET = FOLDER / "theme_check_ids.csv", FOLDER / "theme_check_200.csv"
EARLIER = FOLDER / "sample_ids.csv"
DISAGREEMENTS = FOLDER / "theme_check_disagreements.csv"
REPORT = Path("reports/theme_check.json")
GUIDE = Path("docs/labeling_guide.md")
TOO_FEW = 10
GETTING_IN = {"LOGIN", "VERIFY", "OTP_CODE", "RESTRICTED"}
ALONE = {"OTHER", "NONE"}


def make():
    from make_label_sample import low_star_reviews
    from ml.privacy import redact
    if SHEET.exists() or IDS.exists():
        sys.exit("The sheet already exists. Not overwriting it, in case it holds your labels.")
    low = low_star_reviews()
    low = low[~low["review_id"].isin(pd.read_csv(EARLIER)["review_id"])]  # leave out ones already shown
    sample = pd.concat([low[low["app"] == a].sample(PER_APP, random_state=SEED) for a in ("GCash", "Maya")])
    sample = sample.sample(frac=1, random_state=SEED).reset_index(drop=True)  # mix the apps together
    sample.insert(0, "number", sample.index + 1)
    sample[["number", "review_id"]].to_csv(IDS, index=False)
    pd.DataFrame({"number": sample["number"], "app": sample["app"], "review": sample["review"].map(redact),
                  "themes": "", "notes": ""}).to_csv(SHEET, index=False, encoding="utf-8-sig")
    print("Wrote", SHEET, sample["app"].value_counts().to_dict())


def allowed_codes():
    rows = re.findall(r"^\| `(\w+)` \| (.+?) \|", GUIDE.read_text(encoding="utf-8"), re.M)
    return {code for code, meaning in rows if "**Grab only.**" not in meaning}


def read_labels(path):
    data = Path(path).read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:  # Excel can save a CSV in the older Windows encoding
        text = data.decode("cp1252", errors="replace")
    return pd.read_csv(io.StringIO(text), keep_default_na=False, dtype=str)


def parse(sheet, numbers, codes):
    """Returns (labels by review number, list of problems)."""
    problems, labels = [], {}
    for n, raw in zip(sheet["number"], sheet["themes"]):
        found = {c.strip().upper() for c in re.split(r"[,;]", raw) if c.strip()}
        if not found:
            problems.append(f"Review {n}: no label")
        elif found - codes:
            problems.append(f"Review {n}: unknown code {', '.join(sorted(found - codes))}")
        elif len(found) > 1 and found & ALONE:
            problems.append(f"Review {n}: OTHER and NONE must be used alone")
        labels[int(n)] = found
    if sorted(labels) != sorted(numbers) or len(sheet) != len(numbers):
        problems.append("Rows are missing, repeated or renumbered")
    return labels, problems


def rate(hits, total):
    if total < TOO_FEW:
        return {"right": hits, "of": total, "note": "too few to judge"}
    p, lo, hi = wilson(hits, total)
    return {"right": hits, "of": total, "pct": round(100 * p, 1),
            "low": round(100 * max(0.0, float(lo)), 1), "high": round(100 * min(1.0, float(hi)), 1)}


def compare(person, rules, themes):
    """person and rules are lists of sets, in the same order."""
    def one(codes):
        a, b = [bool(p & codes) for p in person], [bool(r & codes) for r in rules]
        both = sum(x and y for x, y in zip(a, b))
        return {"precision": rate(both, sum(b)), "recall": rate(both, sum(a))}
    same = sum(p - ALONE == r for p, r in zip(person, rules))
    return {"reviews": len(person), "exactly_the_same": rate(same, len(person)),
            "any_trouble_getting_in": one(GETTING_IN), "themes": {t: one({t}) for t in sorted(themes)}}


def score():
    if not SHEET.exists():
        sys.exit("There is no sheet yet. Run: python theme_check.py make")
    ids, codes = pd.read_csv(IDS), allowed_codes()
    sheet = read_labels(SHEET)
    labels, problems = parse(sheet, list(ids["number"]), codes)
    if problems:
        print(f"Not scored. {len(problems)} thing(s) to fix first:")
        sys.exit("\n".join(problems[:15] + (["..."] if len(problems) > 15 else [])))

    # Only now are the frozen rules loaded.
    from make_label_sample import low_star_reviews
    from ml.themes import find_themes
    df = ids.merge(low_star_reviews(), on="review_id", validate="one_to_one")
    df["person"] = [labels[n] for n in df["number"]]
    df["rules"] = [set(find_themes(r, a)) for r, a in zip(df["review"], df["app"])]
    themes = codes - ALONE
    report = {
        "note": "Precision and recall of the frozen keyword rules against one person's labels.",
        "sample": f"{PER_APP} random 1-2 star reviews per app. 'both' counts the apps equally, "
                  "although GCash has more low-star reviews.",
        "caution": "Some of these reviews may have been read while the rules were being written, "
                   "so the results may look slightly better than on new reviews.",
        "too_few": f"Fewer than {TOO_FEW} reviews: too few to judge",
        "both": compare(list(df["person"]), list(df["rules"]), themes),
        "by_app": {a: compare(list(g["person"]), list(g["rules"]), themes) for a, g in df.groupby("app")},
        "scam_only_notes": int(sheet["notes"].str.lower().str.contains("scam only").sum()),
    }
    REPORT.write_text(json.dumps(report, indent=2))
    text = dict(zip(sheet["number"].astype(int), sheet["review"]))  # the redacted text
    wrong = df[[p - ALONE != r for p, r in zip(df["person"], df["rules"])]]
    pd.DataFrame({"number": wrong["number"], "app": wrong["app"], "review": wrong["number"].map(text),
                  "you": wrong["person"].map(lambda s: ", ".join(sorted(s))),
                  "rules": wrong["rules"].map(lambda s: ", ".join(sorted(s)) or "(none)")}
                 ).to_csv(DISAGREEMENTS, index=False, encoding="utf-8-sig")

    def show(r):
        return f"{r['right']}/{r['of']} " + (r.get("note") or f"{r['pct']}% ({r['low']}-{r['high']})")
    for name, block in [("Both apps", report["both"]), *report["by_app"].items()]:
        print(f"\n{name}: {block['reviews']} reviews, exactly the same: {show(block['exactly_the_same'])}")
        for t, r in [("ANY GETTING IN", block["any_trouble_getting_in"]), *block["themes"].items()]:
            print(f"  {t:15s} precision {show(r['precision']):32s} recall {show(r['recall'])}")
    print(f"\n'scam only' notes: {report['scam_only_notes']}\nSaved {REPORT} and {DISAGREEMENTS}")


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1]]()
