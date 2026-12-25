"""STEP 3. Fit the chosen settings and score the test set ONCE.

    python evaluate.py

Refuses to run if metrics.json exists, so nobody (me included) can keep peeking
at the test set while changing the model.
"""
import json
import sys
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from ml.models import build, old_recipe
from ml.scoring import bootstrap, ci, report
from ml.text import LABELS

TASKS = {
    "three_class": "MAIN RESULT: negative / neutral / positive",
    "binary": "SECONDARY RESULT: positive vs negative only, neutral reviews left out",
    "with_short_reviews": "CHECK: training data also includes the 1-2 word reviews",
}


def xy(df):
    return df["review"].to_numpy(dtype=object), df["label"].to_numpy(dtype=object)


def score(selection, train, tests, labels):
    """Fit every model on train, score each test set. Returns results and fitted models."""
    X, y = xy(train)
    models = {n: build(n, m["settings"]).fit(X, y) for n, m in selection["models"].items()}
    if len(labels) == 3:
        models["Original Naive Bayes recipe"] = old_recipe().fit(X, y)
    results = {}
    for test_name, test in tests.items():
        Xt, yt = xy(test)
        preds = {n: m.predict(Xt) for n, m in models.items()}
        draws = {n: bootstrap(yt, [p], labels)[0] for n, p in preds.items()}
        winner = selection["winner"]
        results[test_name] = {"n_test": len(yt), "models": {
            n: {**report(yt, p, labels), "winner_minus_this_ci95": ci(draws[winner] - draws[n])}
            for n, p in preds.items()
        }}
    return results, models


def main():
    if Path("metrics.json").exists():
        sys.exit("metrics.json already exists: the test set has been scored. "
                 "Do not tune against it. Delete the file only to reproduce the same run.")
    main_df = pd.read_csv("data/processed/reviews.csv")
    short = pd.read_csv("data/processed/short_reviews.csv")
    both = pd.concat([main_df, short])
    polar = main_df[main_df["label"] != "neutral"]

    def part(df, name):
        return df[df["split"] == name]

    setups = {
        "three_class": (part(main_df, "train"), {"test": part(main_df, "test")}, LABELS),
        "binary": (part(polar, "train"), {"test": part(polar, "test")}, ["negative", "positive"]),
        "with_short_reviews": (part(both, "train"), {
            "same_test_as_main": part(main_df, "test"),
            "test_plus_short_reviews": part(both, "test"),
        }, LABELS),
    }
    metrics = {
        "created": date.today().isoformat(),
        "scikit_learn": sklearn.__version__,
        "data": json.loads(Path("reports/data_log.json").read_text()),
    }
    for task, (train, tests, labels) in setups.items():
        selection = json.loads(Path(f"reports/selection_{task}.json").read_text())
        results, models = score(selection, train, tests, labels)
        metrics[task] = {"note": TASKS[task], "n_train": len(train),
                         "winner_chosen_by_cv": selection["winner"],
                         "cross_validation": selection["models"], **results}
        if task == "three_class":
            Path("model").mkdir(exist_ok=True)
            joblib.dump(models[selection["winner"]], "model/sentiment_model.joblib")
        for test_name, r in results.items():
            print(f"\n{task} / {test_name}: {len(train)} train, {r['n_test']} test, "
                  f"CV winner = {selection['winner']}")
            for n, m in r["models"].items():
                f1s = " ".join(f"{k[:3]} {v['f1']:.3f}" for k, v in m["per_class"].items())
                print(f"  {n:28s} macro-F1 {m['macro_f1']:.4f} {m['macro_f1_ci95']}  "
                      f"acc {m['accuracy']:.4f} {m['accuracy_ci95']}  {f1s}  "
                      f"winner-this {m['winner_minus_this_ci95']}")
    print("\nConfusion matrix:", metrics["three_class"]["test"]["models"][
        metrics["three_class"]["winner_chosen_by_cv"]]["confusion_matrix"])
    Path("metrics.json").write_text(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
