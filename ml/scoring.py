"""Macro-F1, per-class F1 and bootstrap 95% confidence intervals."""
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support


def _macro_f1(cm):
    tp = np.diagonal(cm, axis1=-2, axis2=-1)
    total = cm.sum(-1) + cm.sum(-2)
    return np.where(total > 0, 2 * tp / np.maximum(total, 1), 0).mean(-1)


def bootstrap(y, pred_sets, labels, n=2000, seed=0):
    """Resample reviews with replacement n times. pred_sets: one or more sets of
    predictions for the same reviews (averaged). Returns macro-F1 and accuracy draws."""
    k = len(labels)
    idx = {label: i for i, label in enumerate(labels)}
    yi = np.array([idx[v] for v in y])
    codes = [yi * k + np.array([idx[v] for v in p]) for p in pred_sets]
    rng = np.random.default_rng(seed)  # same seed = same resamples, so models can be paired
    f1, acc = np.empty(n), np.empty(n)
    for b in range(n):
        s = rng.integers(0, len(yi), len(yi))
        cms = np.stack([np.bincount(c[s], minlength=k * k).reshape(k, k) for c in codes])
        f1[b] = _macro_f1(cms).mean()
        acc[b] = np.trace(cms, axis1=1, axis2=2).mean() / len(yi)
    return f1, acc


def ci(draws):
    return [round(float(v), 4) for v in np.percentile(draws, [2.5, 97.5])]


def report(y, pred, labels):
    f1_draws, acc_draws = bootstrap(y, [pred], labels)
    p, r, f, s = precision_recall_fscore_support(y, pred, labels=labels, zero_division=0)
    return {
        "macro_f1": round(float(f.mean()), 4),
        "macro_f1_ci95": ci(f1_draws),
        "accuracy": round(float(accuracy_score(y, pred)), 4),
        "accuracy_ci95": ci(acc_draws),
        "per_class": {
            label: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4),
                    "f1": round(float(f[i]), 4), "support": int(s[i])}
            for i, label in enumerate(labels)
        },
        "confusion_matrix": {"labels": labels, "rows_actual_cols_predicted":
                             confusion_matrix(y, pred, labels=labels).tolist()},
    }
