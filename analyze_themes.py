"""PHASE 3, STEP 6. Count complaint themes in 1-2 star reviews.

    python analyze_themes.py

Themes are grouped by keyword rules and NOT checked by hand, so nobody has measured
how often the rules are right. Treat the counts as estimates.
Percentages are shares of each app's 1-2 star reviews. A review can have several themes.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from compare_apps import AFTER, APPS, BEFORE, N_BOOT, between, load, main_window
from ml.themes import PATTERNS, find_themes

METHOD = "Themes were grouped by keyword rules and not checked by hand."
NAMES = {
    "LOGIN": "Can't open the app or log in", "CRASH_BUG": "Crashes, errors and slowness",
    "UPDATE_DEVICE": "Update or phone problems", "VERIFY": "Registration and ID checks",
    "OTP_CODE": "One-time codes", "MISSING_MONEY": "Missing money or unapproved charges",
    "SCAM_ONLY": "\"Scam\" or theft claims with no details", "PAYMENT_FAIL": "Failed or late payments and transfers",
    "RESTRICTED": "Accounts blocked or on hold", "SUPPORT": "Customer support",
    "FEES_PRICES": "Fees and prices", "PROMO_REWARDS": "Promos, ads and notifications",
    "LOAN_CREDIT": "Loans and credit", "DRIVER_RIDER": "Driver or rider behaviour",
    "ORDER_BOOKING": "Orders, rides and maps",
}

# The frozen money theme also fires on words like "scam" alone. This split runs after the
# rules: a review is SCAM_ONLY if no money-loss pattern matched and it names no money,
# amount, charge or transaction.
LOSS = re.compile("|".join(f"(?:{p})" for p in PATTERNS["MISSING_MONEY"][1:]), re.S)
DETAIL = re.compile(
    r"\b(?:money|pera|kwarta|balance|funds?|cash|savings?|laman|pesos?|php|piso|wallet|refund\w*|transact\w*|"
    r"charg\w*|deduct\w*|paid|pay|payment|bayad\w*|transfer\w*|deposit\w*|debit\w*|credit card|uang|duit|tiền)\b"
    r"|\u20b1|\d{3,}|\b\d+ ?k\b")


def themes_of(review, app):
    codes = find_themes(review, app)
    text = str(review).lower().replace("\u2019", "'")
    if "MISSING_MONEY" in codes and not LOSS.search(text) and not DETAIL.search(text):
        codes[codes.index("MISSING_MONEY")] = "SCAM_ONLY"
    return codes


def tagged(df):
    low = df[df["stars"] <= 2].copy()
    low["themes"] = [themes_of(r, a) for r, a in zip(low["review"], low["app"])]
    return low


GETTING_IN = {"LOGIN", "VERIFY", "OTP_CODE", "RESTRICTED"}


def getting_in(low, app):
    """Share naming any problem with getting into the account."""
    return share_ci(low[low["app"] == app], GETTING_IN)


def getting_in_difference(low, seed=0, same_days=True):
    """Maya minus GCash, in points, tested directly.

    Two separate ranges can overlap even when the difference is real, so they can't
    answer this. As in compare_apps.difference, each resample uses the same days for
    both apps, so calendar effects they share cancel out.
    """
    days = np.sort(low[low["app"].isin(["GCash", "Maya"])]["day"].unique())
    shares, draws = {}, {}
    for i, app in enumerate(["GCash", "Maya"]):
        g = low[low["app"] == app]
        has = g["themes"].map(lambda t: bool(GETTING_IN & set(t)))
        hits = has.groupby(g["day"]).sum().reindex(days, fill_value=0).to_numpy()
        total = g.groupby("day").size().reindex(days, fill_value=0).to_numpy()
        rng = np.random.default_rng(seed if same_days else seed + 100 * i)
        pick = rng.integers(0, len(days), (N_BOOT, len(days)))
        shares[app], draws[app] = has.mean(), hits[pick].sum(1) / total[pick].sum(1)
    lo, hi = np.percentile(draws["Maya"] - draws["GCash"], [2.5, 97.5])
    return {"points": round(100 * float(shares["Maya"] - shares["GCash"]), 1),
            "low": round(100 * float(lo), 1), "high": round(100 * float(hi), 1),
            "range_excludes_zero": bool(lo > 0 or hi < 0)}


def share_ci(g, codes, seed=0, draws_only=False):
    has = g["themes"].map(lambda t: bool(codes & set(t)))
    days = np.sort(g["day"].unique())
    pick = np.random.default_rng(seed).integers(0, len(days), (N_BOOT, len(days)))
    hits = has.groupby(g["day"]).sum().reindex(days).to_numpy()
    total = g.groupby("day").size().reindex(days).to_numpy()
    draws = hits[pick].sum(1) / total[pick].sum(1)
    if draws_only:
        return float(has.mean()), draws
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"reviews": int(has.sum()), "pct": round(100 * float(has.mean()), 1),
            "low": round(100 * float(lo), 1), "high": round(100 * float(hi), 1)}


def restricted_change(low, app):
    """Blocked-account share before and after the missing dates. No cause is implied."""
    g = low[low["app"] == app]
    before, after = between(g, BEFORE), between(g, AFTER)
    (pb, db), (pa, da) = (share_ci(before, {"RESTRICTED"}, 1, True), share_ci(after, {"RESTRICTED"}, 2, True))
    lo, hi = np.percentile(da - db, [2.5, 97.5])
    return {"before": share_ci(before, {"RESTRICTED"}, 1), "after": share_ci(after, {"RESTRICTED"}, 2),
            "change_points": {"points": round(100 * (pa - pb), 1),
                              "low": round(100 * float(lo), 1), "high": round(100 * float(hi), 1)}}


def table(low, app):
    """Counts and shares with 95% intervals from resampling whole days."""
    g = low[low["app"] == app]
    days = np.sort(g["day"].unique())
    pick = np.random.default_rng(0).integers(0, len(days), (N_BOOT, len(days)))
    per_day = g.groupby("day").size().reindex(days).to_numpy()
    rows = []
    for code in NAMES:
        has = g["themes"].map(lambda t: code in t)
        if not has.any():
            continue
        hits = has.groupby(g["day"]).sum().reindex(days).to_numpy()
        lo, hi = np.percentile(hits[pick].sum(1) / per_day[pick].sum(1), [2.5, 97.5])
        rows.append({"theme": code, "name": NAMES[code], "reviews": int(has.sum()),
                     "pct": round(100 * float(has.mean()), 1),
                     "low": round(100 * float(lo), 1), "high": round(100 * float(hi), 1)})
    rows.sort(key=lambda r: -r["reviews"])
    none = g["themes"].map(len) == 0
    return {"low_star_reviews": len(g), "no_theme_found": int(none.sum()),
            "no_theme_pct": round(100 * float(none.mean()), 1), "themes": rows}


def main():
    df = load()
    a, b = tagged(main_window(df)), tagged(between(df, AFTER))
    examples = json.loads(Path("reports/theme_examples.json").read_text(encoding="utf-8")) \
        if Path("reports/theme_examples.json").exists() else {}
    out = {"method": METHOD, "examples_note": "Examples are reworded and shortened, so the writers can't be found.",
           "dates": "Oct 25 - Nov 21 and Dec 1 - 23, 2026", "apps": {}, "december_only_top5": {}}
    out["getting_in_maya_minus_gcash"] = {
        "method": "Direct 95% range for the difference, from resampling the same days for both apps.",
        "full_period": getting_in_difference(a), "december_only": getting_in_difference(b),
        "check_separate_days": getting_in_difference(a, same_days=False)}
    print("Maya minus GCash, getting in:", json.dumps(out["getting_in_maya_minus_gcash"], indent=1))
    for app in APPS:
        t = table(a, app)
        ranked = [r for r in t["themes"] if r["theme"] != "SCAM_ONLY"]
        for r in ranked[:5]:
            r["examples"] = examples.get(app, {}).get(r["theme"], [])
        t["top5"] = [r["theme"] for r in ranked[:5]]
        t["getting_in"] = getting_in(a, app)
        t["restricted_change"] = restricted_change(a, app)
        out["apps"][app] = t
        out["december_only_top5"][app] = [r["theme"] for r in table(b, app)["themes"] if r["theme"] != "SCAM_ONLY"][:5]
        print(f"\n{app}: {t['low_star_reviews']} low-star reviews, no theme found {t['no_theme_pct']}%")
        for r in t["themes"]:
            print(f"  {r['theme']:14s} {r['reviews']:5d} {r['pct']:5.1f}% ({r['low']}-{r['high']})")
        print("  Getting in:", t["getting_in"], "\n  Restricted:", t["restricted_change"])
        print("  Dec only top 5:", out["december_only_top5"][app])
    Path("reports/themes.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
