"""PHASE 3, STEP 3. Compare apps using star ratings only (no model predictions).

    python compare_apps.py

Main comparison: GCash vs Maya. Grab is context only: its reviews come from every
country it serves, so it is never ranked against the other two.

Confidence intervals resample whole DAYS (5,000 times). Reviews on the same day are
often about the same event, so treating them as independent would look too certain.
Small groups (under 200 reviews) use the Wilson/Newcombe formula instead.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

APPS = ["GCash", "Maya", "Grab (all countries)"]
GAP = ("2026-11-22", "2026-11-30")
BEFORE, AFTER = ("2026-10-25", "2026-11-21"), ("2026-12-01", "2026-12-23")
WEEKS = [("2026-10-25", "2026-10-31"), ("2026-11-01", "2026-11-07"), ("2026-11-08", "2026-11-14"),
         ("2026-11-15", "2026-11-21"), None, ("2026-12-01", "2026-12-07"),
         ("2026-12-08", "2026-12-14"), ("2026-12-15", "2026-12-23")]
MEASURES = {"low_1_2_stars": [1, 2], "one_star": [1], "five_star": [5]}
N_BOOT = 5000
SMALL = 200


def load():
    df = pd.read_csv("data/raw/reviews_60d.csv", parse_dates=["date"])
    df["day"] = df["date"].dt.normalize()
    df["app"] = df["app"].replace({"Grab": "Grab (all countries)"})
    return df


def between(df, dates):
    return df[(df["day"] >= dates[0]) & (df["day"] <= dates[1])]


def main_window(df):
    """Option A: Nov 22-30 removed from every app."""
    return df[(df["day"] < GAP[0]) | (df["day"] > GAP[1])]


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    mid, half = p + z * z / (2 * n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return p, (mid - half) / d, (mid + half) / d


def day_draws(df, stars, days, seed=0):
    """Share of reviews with these stars, in N_BOOT resamples of days. The same seed
    picks the same days for each app, so shared calendar effects cancel in differences."""
    hit = df[df["stars"].isin(stars)].groupby("day").size().reindex(days, fill_value=0).to_numpy()
    n = df.groupby("day").size().reindex(days, fill_value=0).to_numpy()
    pick = np.random.default_rng(seed).integers(0, len(days), (N_BOOT, len(days)))
    return hit[pick].sum(1) / n[pick].sum(1)


def pct(*values):
    return [round(100 * float(v), 1) for v in values]


def share(df, stars):
    k, n = int(df["stars"].isin(stars).sum()), len(df)
    if n < SMALL:
        p, lo, hi = wilson(k, n)
    else:
        p = k / n
        lo, hi = np.percentile(day_draws(df, stars, np.sort(df["day"].unique())), [2.5, 97.5])
    return dict(zip(["pct", "low", "high"], pct(p, lo, hi)))


def difference(a, b, stars):
    """a minus b, in percentage points."""
    (ka, na), (kb, nb) = [(int(x["stars"].isin(stars).sum()), len(x)) for x in (a, b)]
    d = ka / na - kb / nb
    if min(na, nb) < SMALL:
        (pa, la, ua), (pb, lb, ub) = wilson(ka, na), wilson(kb, nb)
        lo = d - np.hypot(pa - la, ub - pb)
        hi = d + np.hypot(ua - pa, pb - lb)
    else:
        days = np.sort(pd.concat([a["day"], b["day"]]).unique())
        lo, hi = np.percentile(day_draws(a, stars, days) - day_draws(b, stars, days), [2.5, 97.5])
    return dict(zip(["points", "low", "high"], pct(d, lo, hi)))


def compare(df):
    out = {"apps": {}}
    for app in APPS:
        g = df[df["app"] == app]
        out["apps"][app] = {
            "reviews": len(g),
            "average_stars": round(float(g["stars"].mean()), 2) if len(g) else None,
            "star_counts": {str(s): int((g["stars"] == s).sum()) for s in range(1, 6)},
            **({m: share(g, s) for m, s in MEASURES.items()} if len(g) >= 20 else {"note": "too few reviews"}),
        }
    a, b = df[df["app"] == "GCash"], df[df["app"] == "Maya"]
    out["gcash_minus_maya"] = {m: difference(a, b, s) for m, s in MEASURES.items()}
    return out


def before_after(df, stars, trim=False):
    """Change after the gap for each app, and GCash's change taken away from Maya's."""
    b_end, a_start = ("2026-11-20", "2026-12-02") if trim else (BEFORE[1], AFTER[0])
    out, changes = {}, {}
    for app in APPS:
        g = df[df["app"] == app]
        b, a = between(g, (BEFORE[0], b_end)), between(g, (a_start, AFTER[1]))
        db = day_draws(b, stars, pd.date_range(BEFORE[0], b_end), seed=1)
        da = day_draws(a, stars, pd.date_range(a_start, AFTER[1]), seed=2)
        pb, pa = b["stars"].isin(stars).mean(), a["stars"].isin(stars).mean()
        changes[app] = (pa - pb, da - db)
        out[app] = {
            "before_pct": pct(pb)[0], "after_pct": pct(pa)[0],
            "change_points": dict(zip(["points", "low", "high"],
                                      pct(pa - pb, *np.percentile(da - db, [2.5, 97.5])))),
            "per_day_before": round(b["stars"].isin(stars).sum() / b["day"].nunique(), 1),
            "per_day_after": round(a["stars"].isin(stars).sum() / a["day"].nunique(), 1),
            "all_reviews_per_day_before": round(len(b) / b["day"].nunique(), 1),
            "all_reviews_per_day_after": round(len(a) / a["day"].nunique(), 1),
        }
    d = changes["Maya"][0] - changes["GCash"][0]
    draws = changes["Maya"][1] - changes["GCash"][1]
    out["maya_change_minus_gcash_change"] = dict(
        zip(["points", "low", "high"], pct(d, *np.percentile(draws, [2.5, 97.5]))))
    return out


def weekly(df):
    rows = []
    for week in WEEKS:
        if week is None:
            rows.append({"start": GAP[0], "end": GAP[1], "missing": True})
            continue
        w = between(df, week)
        rows.append({"start": week[0], "end": week[1], "missing": False, "apps": {
            app: {"reviews": int((w["app"] == app).sum()), **share(w[w["app"] == app], [1, 2])}
            for app in APPS}})
    return rows


def main():
    df = load()
    a, b = main_window(df), between(df, AFTER)
    result = {
        "option_a": {"dates": "Oct 25 - Nov 21 and Dec 1 - 23, 2026", "all": compare(a),
                     "English": compare(a[a["feed"] == "English"]),
                     "Filipino": compare(a[a["feed"] == "Filipino"])},
        "option_b": {"dates": "Dec 1 - 23, 2026", "all": compare(b),
                     "English": compare(b[b["feed"] == "English"]),
                     "Filipino": compare(b[b["feed"] == "Filipino"])},
        "one_star_before_after": before_after(df, [1]),
        "five_star_before_after": before_after(df, [5]),
        "one_star_before_after_without_partial_days": before_after(df, [1], trim=True),
        "weekly_low_rating_share": weekly(df),
    }
    Path("reports/comparison.json").write_text(json.dumps(result, indent=2))
    for name in ("option_a", "option_b"):
        for part in ("all", "English", "Filipino"):
            r = result[name][part]
            print(f"\n{name} / {part}")
            for app, v in r["apps"].items():
                print("  ", app, v)
            print("   GCash - Maya", r["gcash_minus_maya"])
    for k in ("one_star_before_after", "five_star_before_after", "one_star_before_after_without_partial_days"):
        print("\n" + k)
        for app, v in result[k].items():
            print("  ", app, v)
    print()
    for w in result["weekly_low_rating_share"]:
        print(w)


if __name__ == "__main__":
    main()
