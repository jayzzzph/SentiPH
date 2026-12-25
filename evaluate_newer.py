"""PHASE 3, STEP 7. Score the frozen Phase 2 model on newer English reviews.

    python evaluate_newer.py

Nothing is trained or tuned here, and metrics.json is not touched. The reviews are
prepared like the Phase 2 data: 3+ words, English, repeated texts removed. Any text
that also appears in the old data is left out.

It also saves how often the model was right at each score level, so the Analyzer can
show a tested hit rate next to the model's own score.
"""
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from langdetect import DetectorFactory, LangDetectException, detect

from compare_apps import load, main_window
from ml.models import build
from ml.scoring import bootstrap, ci, report
from ml.text import LABELS, clean_text, rating_to_label, text_key
from prepare_data import remove_repeats

DetectorFactory.seed = 0  # langdetect is random without this
MODEL = Path("model/sentiment_model.joblib")


def is_english(text):
    try:
        return detect(clean_text(text)) == "en"
    except LangDetectException:
        return False


BANDS = [0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0001]


def hit_rates(y, probabilities, classes):
    """How often a prediction was right, by predicted label and by the model's score."""
    pred, top = classes[probabilities.argmax(1)], probabilities.max(1)
    rows = []
    for label in classes:
        for low, high in zip(BANDS, BANDS[1:]):
            here = (pred == label) & (top >= low) & (top < high)
            if here.any():
                rows.append({"label": str(label), "score_from": low, "score_to": min(high, 1),
                             "reviews": int(here.sum()), "right_pct": round(100 * float((y[here] == label).mean()), 1)})
    return rows


def main():
    df = main_window(load())
    df = df[df["feed"] == "English"]
    steps = {"english_feed_reviews": len(df)}
    df = df[df["review"].str.split().str.len() >= 3]
    steps["three_words_or_more"] = len(df)
    df = df[df["review"].map(is_english)].copy()
    steps["detected_as_english"] = len(df)
    df["label"], df["key"] = df["stars"].map(rating_to_label), df["review"].map(text_key)
    old = pd.concat([pd.read_csv(f"data/processed/{f}.csv")["key"] for f in ("reviews", "short_reviews")])
    df = df[~df["key"].isin(set(old))]
    steps["not_in_old_data"] = len(df)
    df, repeats = remove_repeats(df)
    steps["repeated_texts_removed"] = len(df)

    X, y = df["review"].to_numpy(dtype=object), df["label"].to_numpy(dtype=object)
    vader = json.loads(Path("reports/selection_three_class.json").read_text())["models"]["VADER"]["settings"]
    model = joblib.load(MODEL)
    probabilities = model.predict_proba(X)
    preds = {
        "Majority class": np.full(len(y), "negative", dtype=object),
        "VADER": build("VADER", vader).fit(X, y).predict(X),
        "Frozen hybrid": model.predict(X),
    }
    draws = {n: bootstrap(y, [p], LABELS)[0] for n, p in preds.items()}
    polar = y != "neutral"
    out = {
        "note": "NEWER REVIEWS: Phase 2 model, not retrained. Separate from metrics.json.",
        "dates": "Oct 25 - Nov 21 and Dec 1 - 23, 2026",
        "model_sha256": hashlib.sha256(MODEL.read_bytes()).hexdigest(),
        "steps": steps, **repeats,
        "class_counts": pd.Series(y).value_counts().to_dict(),
        "models": {n: {**report(y, p, LABELS), "hybrid_minus_this_ci95": ci(draws["Frozen hybrid"] - draws[n])}
                   for n, p in preds.items()},
        "neutral_reviews_scored_as": pd.Series(preds["Frozen hybrid"][~polar]).value_counts().to_dict(),
    }
    Path("reports/newer_reviews.json").write_text(json.dumps(out, indent=2))
    rates = hit_rates(y, probabilities, model.classes_)
    Path("reports/hit_rates.json").write_text(json.dumps(
        {"note": "Share of predictions that matched the star rating, on the newer English reviews.",
         "bands": rates}, indent=2))
    for r in rates:
        print(r)
    print(json.dumps({k: v for k, v in out.items() if k != "models"}, indent=1))
    for n, m in out["models"].items():
        print(n, m["macro_f1"], m["macro_f1_ci95"], m["accuracy"], m["accuracy_ci95"],
              {k: (v["precision"], v["recall"], v["f1"], v["support"]) for k, v in m["per_class"].items()},
              m["hybrid_minus_this_ci95"])
    print(out["models"]["Frozen hybrid"]["confusion_matrix"])


if __name__ == "__main__":
    main()
