"""Every number on the site comes from here, and this only reads the JSON reports.

If a report is missing, the app refuses to start instead of showing a wrong or blank number.
"""
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
WALLETS = ["GCash", "Maya"]
GRAB = "Grab (all countries)"
GETTING_IN = ["LOGIN", "VERIFY", "OTP_CODE", "RESTRICTED"]  # same group as analyze_themes.getting_in
RULES_NOTE = "Grouped by keyword rules, not checked by hand."
WORDS = "zero one two three four five six seven eight nine ten".split()


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def day(iso):
    d = date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def about_in_ten(shares):
    """'about 4 in 10', but only if every app rounds to the same number."""
    tenths = {round(s["pct"] / 10) for s in shares}
    if len(tenths) != 1:
        raise ValueError("The apps no longer round to the same 'x in 10', so the headline needs rewriting.")
    return f"about {tenths.pop()} in 10"


def theme_rows(themes, codes):
    """One chart row per theme, holding both wallets."""
    by_app = {a: {t["theme"]: t for t in themes["apps"][a]["themes"]} for a in WALLETS}
    rows = [{"name": by_app["GCash"][c]["name"], "values": {a: by_app[a][c] for a in WALLETS}} for c in codes]
    return sorted(rows, key=lambda r: -max(v["pct"] for v in r["values"].values()))


def trend_chart(weeks, apps, width, height, top=70):
    """Positions for the weekly line chart. A missing period ends the line, so nothing crosses it."""
    left, right, up, down = 40, 78, 12, 30
    first, last = date.fromisoformat(weeks[0]["start"]), date.fromisoformat(weeks[-1]["end"])

    def x(d):
        return round(left + (d - first).days / (last - first).days * (width - left - right), 1)

    def y(pct):
        return round(up + (1 - pct / top) * (height - up - down), 1)

    def middle(w):
        start, end = date.fromisoformat(w["start"]), date.fromisoformat(w["end"])
        return start + (end - start) / 2

    lines = []
    for app in apps:
        runs, run = [], []
        for w in weeks + [{"missing": True}]:
            if not w["missing"]:
                v = w["apps"][app]
                run.append({"x": x(middle(w)), "y": y(v["pct"]), "low": y(v["low"]), "high": y(v["high"]),
                            "tip": f"{app}, {day(w['start'])} to {day(w['end'])}: {v['pct']}% of {v['reviews']:,} "
                                   f"reviews (range {v['low']} to {v['high']}%)"})
            elif run:
                band = [(p["x"], p["high"]) for p in run] + [(p["x"], p["low"]) for p in reversed(run)]
                runs.append({"points": run, "line": " ".join(f"{p['x']},{p['y']}" for p in run),
                             "band": " ".join(f"{a},{b}" for a, b in band)})
                run = []
        lines.append({"app": app, "short": app.split(" (")[0], "runs": runs, "end": runs[-1]["points"][-1],
                      "last_pct": weeks[-1]["apps"][app]["pct"]})
    gap = next(w for w in weeks if w["missing"])
    return {
        "width": width, "height": height, "left": left, "right": width - right, "bottom": height - down, "top": up,
        "lines": lines, "grid": [{"y": y(v), "label": f"{v}%"} for v in range(0, top + 1, 20)],
        "ticks": [{"x": x(date.fromisoformat(w["start"])), "label": day(w["start"])}
                  for w in [w for w in weeks if not w["missing"]][::2]],
        "gap": {"x": x(date.fromisoformat(gap["start"])), "end": x(date.fromisoformat(gap["end"]))},
    }


def build():
    themes, comparison = read("reports/themes.json"), read("reports/comparison.json")
    metrics, newer = read("metrics.json"), read("reports/newer_reviews.json")
    weeks = comparison["weekly_low_rating_share"]
    apps = themes["apps"]
    top = {c for a in WALLETS for c in apps[a]["top5"]}
    gap = next(w for w in weeks if w["missing"])
    getting_in = {a: apps[a]["getting_in"] for a in WALLETS}
    used = {a: comparison["option_a"]["all"]["apps"][a]["reviews"] for a in apps}
    cv = metrics["three_class"]["cross_validation"]
    winner = metrics["three_class"]["winner_chosen_by_cv"]

    def low_stars(option):
        block = comparison[option]
        return {"dates": block["dates"],
                "apps": {a: block["all"]["apps"][a]["low_1_2_stars"] for a in WALLETS},
                "reviews": {a: block["all"]["apps"][a]["reviews"] for a in WALLETS},
                "gap": block["all"]["gcash_minus_maya"]["low_1_2_stars"]}

    return {
        "wallets": WALLETS, "grab_name": GRAB, "rules_note": RULES_NOTE, "dates": themes["dates"],
        "getting_in": getting_in,
        "getting_in_gap": themes["getting_in_maya_minus_gcash"],
        "getting_in_of_all": {a: round(100 * getting_in[a]["reviews"] / used[a], 1) for a in WALLETS},
        "getting_in_phrase": about_in_ten(getting_in.values()),
        "rows_getting_in": theme_rows(themes, GETTING_IN),
        "rows_other": theme_rows(themes, top - set(GETTING_IN)),
        "apps": {a: {**apps[a], "by_code": {t["theme"]: t for t in apps[a]["themes"]}} for a in apps},
        "full": low_stars("option_a"), "december": low_stars("option_b"),
        "grab_low": comparison["option_a"]["all"]["apps"][GRAB]["low_1_2_stars"],
        "used_reviews": used,
        "weeks": weeks, "gap_dates": f"{day(gap['start'])} to {day(gap['end'])}",
        "last_week": f"{day(weeks[-1]['start'])} to {day(weeks[-1]['end'])}",
        "trend": {"wide": trend_chart(weeks, WALLETS, 860, 360), "narrow": trend_chart(weeks, WALLETS, 360, 300)},
        "grab_trend": {"wide": trend_chart(weeks, [GRAB], 860, 300), "narrow": trend_chart(weeks, [GRAB], 360, 260)},
        "collection": read("reports/collection_log.json"), "prep": metrics["data"],
        "audit": read("reports/label_audit.json"),
        "cv": cv, "winner": winner, "test": metrics["three_class"]["test"], "n_train": metrics["three_class"]["n_train"],
        "tied": [m for m, r in cv.items() if m != winner and r["winner_minus_this_ci95"][0] <= 0],
        "newer": newer, "hybrid": newer["models"]["Frozen hybrid"], "baseline": newer["models"]["Majority class"],
        "vader": newer["models"]["VADER"], "n_newer": sum(newer["class_counts"].values()),
        "bands": read("reports/hit_rates.json")["bands"],
    }


def hit_rate(site, label, score):
    """How often this kind of prediction was right on the newer reviews."""
    if label == "neutral":
        n = sum(b["reviews"] for b in site["bands"] if b["label"] == "neutral")
        return {"right_pct": round(100 * site["hybrid"]["per_class"]["neutral"]["precision"], 1), "reviews": n}
    return next(b for b in site["bands"]
                if b["label"] == label and (b["score_from"] <= score < b["score_to"] or score >= 1 == b["score_to"]))
