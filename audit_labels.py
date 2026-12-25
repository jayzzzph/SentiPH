"""PHASE 1 AUDIT, SAVED AS NUMBERS. How many labels did the original "fix" step change?

    python audit_labels.py "path/to/sentiment_output (4).zip"

The original project relabeled some reviews to match VADER, then graded VADER on those
labels. This only counts the changes. No review text or username is read or saved.
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from ml.text import rating_to_label


def main(source):
    with zipfile.ZipFile(source) as z:
        df = pd.read_csv(io.BytesIO(z.read("data/cleaned_reviews_fixed.csv")), usecols=["rating", "label"])
    stars = df["rating"].map(rating_to_label)
    changed = stars != df["label"]
    # the original notebook's split, rebuilt with its own settings
    _, test = train_test_split(df.index, test_size=0.2, random_state=42, stratify=df["label"])
    moves = (stars + " to " + df["label"])[changed].value_counts().to_dict()
    log = {"reviews": len(df), "labels_changed": int(changed.sum()), "changes": moves,
           "original_test_reviews": len(test), "changed_in_original_test": int(changed[test].sum())}
    Path("reports/label_audit.json").write_text(json.dumps(log, indent=2))
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
