"""PHASE 3, STEP 1. Collect every written review in one fixed window.

    python collect_reviews.py

- Pages back until the start date; there is no fixed review count.
- Removes duplicates by review ID only. Same text from two people stays.
- Usernames and photos are dropped in memory and never written to disk.
- Google Play keeps one feed per phone language, so the English and Filipino
  feeds are both collected. The country setting has no effect on the results.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from google_play_scraper import Sort, reviews

APPS = {"GCash": "com.globe.gcash.android", "Maya": "com.paymaya", "Grab": "com.grabtaxi.passenger"}
FEEDS = {"English": "en", "Filipino": "fil"}
END = date(2026, 12, 23)  # last complete day when this was run
START = END - timedelta(days=59)  # 60 days, both ends included
MANILA = timezone(timedelta(hours=8))
COLUMNS = {"reviewId": "review_id", "at": "date", "score": "stars", "content": "review",
           "appVersion": "app_version"}
OUT = Path("data/raw/reviews_60d.csv")


def manila(at):
    """The scraper gives this computer's local time. Convert it to Philippine time."""
    return datetime.fromtimestamp(at.timestamp(), MANILA)


def collect(job):
    app, feed = job
    rows, token, pages, empty_tries, oldest, reason = [], None, 0, 0, None, ""
    while True:
        batch, next_token = reviews(APPS[app], lang=FEEDS[feed], country="ph",
                                    sort=Sort.NEWEST, count=200, continuation_token=token)
        if not batch:
            empty_tries += 1  # an empty page can be a temporary hiccup, so retry first
            if empty_tries == 4:
                reason = "feed returned no more reviews"
                break
            time.sleep(3 * empty_tries)
            continue
        empty_tries, pages, token = 0, pages + 1, next_token
        for r in batch:
            row = {new: r[old] for old, new in COLUMNS.items()}
            row["date"] = manila(r["at"])
            rows.append({"app": app, "feed": feed, **row})
        oldest = min(manila(r["at"]) for r in batch)
        if oldest.date() < START:
            reason = "reached start date"
            break
        if token is None or token.token is None:
            reason = "end of feed"
            break
        time.sleep(0.4)
    print(f"{app:6s} {feed:9s} {pages:3d} pages, back to {oldest:%Y-%m-%d}: {reason}", flush=True)
    return rows, {"app": app, "feed": feed, "pages": pages, "oldest_seen": f"{oldest:%Y-%m-%d}",
                  "stopped_because": reason}


def main():
    jobs = [(app, feed) for app in APPS for feed in FEEDS]
    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(collect, jobs))
    df = pd.DataFrame([row for rows, _ in done for row in rows])
    df = df[df["date"].map(lambda d: START <= d.date() <= END)]
    in_window = len(df)
    df = df.drop_duplicates("review_id")
    unique = len(df)
    df = df[df["review"].fillna("").str.strip() != ""].sort_values(["app", "date"])
    df["date"] = df["date"].map(lambda d: d.strftime("%Y-%m-%d %H:%M:%S"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    log = {"window": [str(START), str(END)], "timezone": "Philippine time",
           "collected_on": str(date.today()), "feeds": [f for _, f in done],
           "rows_in_window": in_window, "duplicate_ids_removed": in_window - unique,
           "without_text_removed": unique - len(df), "final_reviews": len(df),
           "same_text_kept": int(df.duplicated(["app", "review"]).sum())}
    Path("reports/collection_log.json").write_text(json.dumps(log, indent=2))
    print(json.dumps({k: v for k, v in log.items() if k != "feeds"}, indent=2))


if __name__ == "__main__":
    main()
