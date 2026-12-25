"""The candidate models and the settings each one may try."""
from functools import lru_cache

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from ml.text import clean_text

_vader = SentimentIntensityAnalyzer()

# Keeps "can't" whole and skips numbers of 5+ digits (could be phone or account numbers).
TOKEN = r"\b(?!\d{5,})[a-z0-9][a-z0-9']*\b"


@lru_cache(maxsize=20000)
def vader_scores(text):
    return _vader.polarity_scores(text)


class VaderClassifier(ClassifierMixin, BaseEstimator):
    """VADER with its standard +/-0.05 cut-offs. It learns nothing from the data."""

    def __init__(self, clean=False):
        self.clean = clean

    def fit(self, X, y):
        self.classes_ = np.unique(y)
        return self

    def predict(self, X):
        out = []
        for text in X:
            c = vader_scores(clean_text(text) if self.clean else str(text))["compound"]
            if "neutral" in self.classes_:
                out.append("positive" if c >= 0.05 else "negative" if c <= -0.05 else "neutral")
            else:
                out.append("positive" if c > 0 else "negative")
        return np.array(out)


class VaderFeatures(TransformerMixin, BaseEstimator):
    """VADER's four scores as extra model inputs (used by the hybrid only)."""

    def fit(self, X, y=None):
        self.n_features_out_ = 4
        return self

    def transform(self, X):
        rows = [vader_scores(str(t)) for t in X]
        return np.array([[r["compound"], r["pos"], r["neu"], r["neg"]] for r in rows])


def tfidf():
    return TfidfVectorizer(preprocessor=clean_text, token_pattern=TOKEN)


def candidates():
    """name -> (pipeline, settings to try). The settings never see the test set."""
    words = {
        "tfidf__ngram_range": [(1, 1), (1, 2)],
        "tfidf__min_df": [1, 2],
        "tfidf__sublinear_tf": [False, True],
    }
    lr = LogisticRegression(max_iter=3000)
    hybrid_words = {k.replace("tfidf__", "features__tfidf__"): v for k, v in words.items()}
    return {
        "Majority class": (Pipeline([("clf", DummyClassifier(strategy="most_frequent"))]), {}),
        "VADER": (Pipeline([("clf", VaderClassifier())]), {"clf__clean": [False, True]}),
        "Naive Bayes": (
            Pipeline([("tfidf", tfidf()), ("clf", MultinomialNB())]),
            # ComplementNB and fit_prior=False are Naive Bayes' ways to handle imbalance.
            [
                {**words, "clf": [MultinomialNB()], "clf__alpha": [0.03, 0.1, 0.3, 1.0],
                 "clf__fit_prior": [True, False]},
                {**words, "clf": [ComplementNB()], "clf__alpha": [0.03, 0.1, 0.3, 1.0]},
            ],
        ),
        "Logistic Regression": (
            Pipeline([("tfidf", tfidf()), ("clf", lr)]),
            {**words, "clf__C": [0.3, 1, 3, 10], "clf__class_weight": [None, "balanced"]},
        ),
        "Linear SVM": (
            Pipeline([("tfidf", tfidf()), ("clf", LinearSVC(max_iter=5000))]),
            {**words, "clf__C": [0.03, 0.1, 0.3, 1], "clf__class_weight": [None, "balanced"]},
        ),
        "Hybrid (TF-IDF + VADER)": (
            Pipeline([
                ("features", FeatureUnion([("tfidf", tfidf()), ("vader", VaderFeatures())])),
                ("clf", lr),
            ]),
            {**hybrid_words, "clf__C": [0.3, 1, 3, 10], "clf__class_weight": [None, "balanced"]},
        ),
    }


def old_recipe():
    """The original Naive Bayes settings, retrained here for a fair before/after."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=clean_text, max_features=10000, ngram_range=(1, 2))),
        ("clf", MultinomialNB(alpha=0.1)),
    ])


NB_TYPES = {"MultinomialNB": MultinomialNB, "ComplementNB": ComplementNB}


def to_json(settings):
    """Settings in a form that JSON can store."""
    return {k: type(v).__name__ if k == "clf" else list(v) if isinstance(v, tuple) else v
            for k, v in settings.items()}


def build(name, settings):
    """Rebuild an unfitted model from its saved settings."""
    params = {k: NB_TYPES[v]() if k == "clf" else tuple(v) if isinstance(v, list) else v
              for k, v in settings.items()}
    return candidates()[name][0].set_params(**params)
