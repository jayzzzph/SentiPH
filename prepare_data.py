"""STEP 1. Build the training and test files.

    python prepare_data.py "path/to/sentiment_output (4).zip"

- Usernames and developer replies are never written to this project.
- Labels come from the star rating only.
- Repeated texts are removed BEFORE splitting. If the copies disagree on the
  label, every copy is dropped.
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from ml.text import rating_to_label, text_key

SEED = 2026
KEEP = ["app", "rating", "review", "date"]


def remove_repeats(df):
    n_labels = df.groupby("key")["label"].transform("nunique")
    conflicting = df[n_labels > 1]
    df = df[n_labels == 1]
    unique = df.drop_duplicates("key")
    return unique, {
        "conflicting_rows_dropped": len(conflicting),
        "conflicting_texts": int(conflicting["key"].nunique()),
        "extra_copies_dropped": len(df) - len(unique),
    }


def split(df):
    train, test = train_test_split(df, test_size=0.2, random_state=SEED, stratify=df["label"])
    return pd.concat([train.assign(split="train"), test.assign(split="test")]).sort_index()


def main(source):
    with zipfile.ZipFile(source) as z:
        raw, cleaned = (
            pd.read_csv(io.BytesIO(z.read(f"data/{name}_reviews.csv")), usecols=KEEP)[KEEP]
            for name in ("raw", "cleaned")
        )
    for df in (raw, cleaned):
        df["label"] = df["rating"].map(rating_to_label)
        df["key"] = df["review"].map(text_key)

    main_df, main_log = remove_repeats(cleaned)

    # Separate check: the reviews of 1-2 words that the original cleaning removed.
    short = raw[raw["review"].str.split().str.len() < 3]
    has_words = short["key"] != ""
    already_used = short["key"].isin(cleaned["key"])
    short_df, short_log = remove_repeats(short[has_words & ~already_used])

    out = Path("data/processed")
    out.mkdir(parents=True, exist_ok=True)
    main_df, short_df = split(main_df), split(short_df)
    main_df.to_csv(out / "reviews.csv", index=False)
    short_df.to_csv(out / "short_reviews.csv", index=False)

    def counts(df):
        return {s: g["label"].value_counts().to_dict() for s, g in df.groupby("split")}

    log = {
        "raw_rows": len(raw),
        "after_original_cleaning": len(cleaned),
        **main_log,
        "final_rows": len(main_df),
        "split_counts": counts(main_df),
        "short_check": {
            "short_rows": len(short),
            "no_words_left_after_cleaning": int((~has_words).sum()),
            "already_in_main_data": int((has_words & already_used).sum()),
            **short_log,
            "short_rows_kept": len(short_df),
            "split_counts": counts(short_df),
        },
        "split_seed": SEED,
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/data_log.json").write_text(json.dumps(log, indent=2))
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
