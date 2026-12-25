"""PHASE 3, STEP 2. Is the data even enough to compare the apps?

    python check_coverage.py

Rules, fixed before seeing any counts. Coverage is UNEVEN if, for any app:
  1. the English feed does not reach the start date,
  2. any day has no reviews,
  3. any full week has less than half, or more than double, that app's median week,
  4. any full week has fewer than 100 reviews.
"""
import json
from pathlib import Path

import pandas as pd


def main():
    log = json.loads(Path("reports/collection_log.json").read_text())
    df = pd.read_csv("data/raw/reviews_60d.csv", parse_dates=["date"])
    start = pd.Timestamp(log["window"][0])
    days = pd.date_range(*log["window"])
    df["day"] = df["date"].dt.normalize()
    df["week"] = (df["day"] - start).dt.days // 7 + 1
    week = pd.crosstab(df["week"], df["app"])
    week.index = [f"{w}: {start + pd.Timedelta(days=7 * w - 7):%b %d}" for w in week.index]
    print("Reviews per week (the last one has only 4 days)\n", week, "\n")
    print("Reviews per star\n", pd.crosstab(df["app"], df["stars"], margins=True), "\n")
    print("Reviews per phone-language feed\n", pd.crosstab(df["app"], df["feed"]), "\n")
    problems = []
    for f in log["feeds"]:
        if f["feed"] == "English" and f["oldest_seen"] > log["window"][0]:
            problems.append(f"{f['app']}: English feed only reaches {f['oldest_seen']}")
    for app, g in df.groupby("app"):
        empty = [d for d in days if d not in set(g["day"])]
        if empty:
            problems.append(f"{app}: {len(empty)} days with no reviews")
        full = week[app].iloc[:len(days) // 7]
        for w, n in full.items():
            if n < full.median() / 2 or n > full.median() * 2:
                problems.append(f"{app}: week {w} has {n}, its median week has {full.median():.0f}")
            if n < 100:
                problems.append(f"{app}: week {w} has only {n}")
    print("COVERAGE:", "UNEVEN" if problems else "EVEN")
    print("\n".join(problems))


if __name__ == "__main__":
    main()
