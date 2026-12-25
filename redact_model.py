"""STEP 4. Blank out people's names in the saved model before it is committed.

    python redact_model.py

Some reviews name drivers or support staff, so those names become model "words".
data/private_names.txt (never committed) lists them, one per line. This is a
privacy step, not tuning: it stops if any test prediction would change.
"""
from pathlib import Path

import joblib
import pandas as pd

MODEL = Path("model/sentiment_model.joblib")


def main():
    names = set(Path("data/private_names.txt").read_text(encoding="utf-8").lower().split())
    df = pd.read_csv("data/processed/reviews.csv")
    texts = df.loc[df["split"] == "test", "review"].to_numpy(dtype=object)
    model = joblib.load(MODEL)
    before = model.predict(texts)
    vectorizer = dict(model.named_steps["features"].transformer_list)["tfidf"]
    # The placeholder can never match a real word, so the name is simply ignored.
    vectorizer.vocabulary_ = {
        f"<removed {i}>" if set(word.replace("'s", "").split()) & names else word: i
        for word, i in vectorizer.vocabulary_.items()
    }
    if (model.predict(texts) != before).any():
        raise SystemExit("Stopped: removing these names would change test predictions.")
    joblib.dump(model, MODEL)
    removed = sum(w.startswith("<removed") for w in vectorizer.vocabulary_)
    print(f"{removed} name words blanked. All {len(texts)} test predictions unchanged.")


if __name__ == "__main__":
    main()
