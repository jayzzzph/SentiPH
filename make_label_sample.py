"""PHASE 3, STEP 5. Pick 100 random 1-2 star reviews to label by hand.

    python make_label_sample.py pick     choose the reviews (done BEFORE writing theme rules)
    python make_label_sample.py write    write the blank CSV with personal details removed
    python make_label_sample.py subset   cut the work to 50 random reviews from the 100

NOT USED IN THE RESULTS: the hand labeling was skipped, so no agreement score exists.
"""
import sys
from pathlib import Path

import pandas as pd

from compare_apps import load, main_window

SEED = 2026
SIZES = {"GCash": 40, "Maya": 40, "Grab (all countries)": 20}
IDS = Path("data/labeling/sample_ids.csv")
SHEET = Path("data/labeling/reviews_to_label.csv")
SUBSET = Path("data/labeling/subset.csv")
SUBSET_SIZES = {"GCash": 20, "Maya": 20, "Grab (all countries)": 10}
PRACTICE = [1, 2]  # labeled while trying the page; shown, but not part of the 50


def low_star_reviews():
    df = main_window(load())
    return df[df["stars"] <= 2]


def pick():
    if IDS.exists():
        sys.exit("The sample already exists. Picking again would break the hold-out.")
    low = low_star_reviews()
    parts = [low[low["app"] == app].sample(n, random_state=SEED) for app, n in SIZES.items()]
    sample = pd.concat(parts).sample(frac=1, random_state=SEED)  # shuffle the apps together
    sample.insert(0, "number", range(1, len(sample) + 1))
    IDS.parent.mkdir(parents=True, exist_ok=True)
    sample[["number", "review_id"]].to_csv(IDS, index=False)
    print("Picked", len(sample), "from", low.groupby("app").size().to_dict())


def write():
    from ml.privacy import redact
    if SHEET.exists():
        sys.exit("The sheet already exists. Not overwriting it, in case it holds your labels.")
    sample = pd.read_csv(IDS).merge(low_star_reviews(), on="review_id", validate="one_to_one")
    sheet = pd.DataFrame({"number": sample["number"], "app": sample["app"],
                          "review": sample["review"].map(redact), "themes": "", "notes": ""})
    sheet.to_csv(SHEET, index=False, encoding="utf-8-sig")  # utf-8-sig: Excel shows emoji correctly
    print("Wrote", SHEET, len(sheet), "rows")


def subset():
    """Random draw by app and seed only. The theme rules are never loaded here."""
    if SUBSET.exists():
        sys.exit("The 50 are already picked. Drawing again would let someone choose the result.")
    sheet = pd.read_csv(SHEET, usecols=["number", "app"])
    pool = sheet[~sheet["number"].isin(PRACTICE)]
    picked = pd.concat([pool[pool["app"] == app].sample(n, random_state=SEED)
                        for app, n in SUBSET_SIZES.items()])
    numbers = sorted(picked["number"])
    pd.DataFrame({"number": PRACTICE + numbers,
                  "practice": ["yes"] * len(PRACTICE) + ["no"] * len(numbers)}).to_csv(SUBSET, index=False)
    print("Picked", len(numbers), picked["app"].value_counts().to_dict())


if __name__ == "__main__":
    {"pick": pick, "write": write, "subset": subset}[sys.argv[1]]()
