"""STEP 2. Choose settings and the winning model using TRAINING rows only.

    python select_model.py                 (all three tasks, a few minutes)
    python select_model.py three_class     (one task)

Rule, fixed before looking at any score: the highest cross-validated macro-F1
wins. The hybrid is kept only if it beats every single model on that measure.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import (GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold,
                                     cross_val_predict)

from ml.models import candidates, to_json
from ml.scoring import bootstrap, ci
from ml.text import LABELS

warnings.filterwarnings("ignore", category=FutureWarning)
JOBS = 4


def load_train():
    main = pd.read_csv("data/processed/reviews.csv")
    short = pd.read_csv("data/processed/short_reviews.csv")
    main, short = main[main["split"] == "train"], short[short["split"] == "train"]
    return {
        "three_class": (main, LABELS),
        "binary": (main[main["label"] != "neutral"], ["negative", "positive"]),
        "with_short_reviews": (pd.concat([main, short]), LABELS),
    }


def run_task(df, labels):
    X, y = df["review"].to_numpy(dtype=object), df["label"].to_numpy(dtype=object)
    tune = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=1)
    compare = [StratifiedKFold(5, shuffle=True, random_state=100 + r) for r in range(5)]
    table, draws = {}, {}
    for name, (pipe, grid) in candidates().items():
        search = GridSearchCV(pipe, grid, scoring="f1_macro", cv=tune, n_jobs=JOBS, refit=False)
        search.fit(X, y)
        best = clone(pipe).set_params(**search.best_params_)
        # Fresh folds, so the comparison does not reuse the folds used for tuning.
        preds = [cross_val_predict(best, X, y, cv=cv, n_jobs=JOBS) for cv in compare]
        draws[name], _ = bootstrap(y, preds, labels)
        per_class = np.mean([f1_score(y, p, labels=labels, average=None, zero_division=0)
                             for p in preds], axis=0)
        table[name] = {
            "settings": to_json(search.best_params_),
            "cv_macro_f1": round(float(per_class.mean()), 4),
            "cv_macro_f1_ci95": ci(draws[name]),
            "cv_accuracy": round(float(np.mean([accuracy_score(y, p) for p in preds])), 4),
            "cv_f1_per_class": {k: round(float(v), 4) for k, v in zip(labels, per_class)},
        }
        print(f"  {name:25s} macro-F1 {table[name]['cv_macro_f1']:.4f} "
              f"{table[name]['cv_macro_f1_ci95']}  acc {table[name]['cv_accuracy']:.4f}  "
              f"{table[name]['cv_f1_per_class']}  {table[name]['settings']}", flush=True)
    winner = max(table, key=lambda n: table[n]["cv_macro_f1"])
    for name in table:  # paired: same resampled reviews for both models
        table[name]["winner_minus_this_ci95"] = ci(draws[winner] - draws[name])
    print("  WINNER:", winner)
    return {"n_train": len(y), "winner": winner, "models": table}


if __name__ == "__main__":
    tasks = load_train()
    for task in sys.argv[1:] or tasks:
        df, labels = tasks[task]
        print(f"\n{task} ({len(df)} training reviews)", flush=True)
        result = run_task(df, labels)
        Path(f"reports/selection_{task}.json").write_text(json.dumps(result, indent=2))
