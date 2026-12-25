"""Text cleaning and labels. Training and the live app both import this file,
so a review is always cleaned the same way in both places."""
import re

LABELS = ["negative", "neutral", "positive"]


def rating_to_label(stars):
    """1-2 stars = negative, 3 = neutral, 4-5 = positive. No other rule."""
    if stars <= 2:
        return "negative"
    return "neutral" if stars == 3 else "positive"


def clean_text(text):
    text = str(text).lower().replace("\u2019", "'")
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"[^a-z0-9\s!?.,']", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def text_key(text):
    """Words only. Two reviews with the same key look identical to the model."""
    return " ".join(re.findall(r"[a-z0-9']+", clean_text(text)))
