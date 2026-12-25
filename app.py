from flask import Flask, render_template, request, jsonify
import pickle
import os
import re
import json
import numpy as np
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

app = Flask(__name__)

# ── Load model files ──────────────────────────────────────────────────────────
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'model')

def load_models():
    with open(os.path.join(MODEL_DIR, 'nb_model.pkl'), 'rb') as f:
        nb = pickle.load(f)
    with open(os.path.join(MODEL_DIR, 'tfidf_vectorizer.pkl'), 'rb') as f:
        tfidf = pickle.load(f)
    with open(os.path.join(MODEL_DIR, 'label_encoder.pkl'), 'rb') as f:
        le = pickle.load(f)
    with open(os.path.join(MODEL_DIR, 'hybrid_weights.pkl'), 'rb') as f:
        weights = pickle.load(f)
    return nb, tfidf, le, weights

try:
    nb_model, tfidf_vec, label_enc, hybrid_weights = load_models()
    MODEL_LOADED = True
except Exception as e:
    print(f"[WARNING] Model not loaded: {e}")
    MODEL_LOADED = False

analyzer = SentimentIntensityAnalyzer()

# ── Helpers ───────────────────────────────────────────────────────────────────
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'http\S+|www\S+', '', text)
    text = re.sub(r"[^a-z0-9\s!?.,']", ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def vader_score_to_label(compound):
    if compound >= 0.05:   return 2  # positive
    elif compound <= -0.05: return 0  # negative
    else:                   return 1  # neutral

def hybrid_predict_single(text):
    cleaned = clean_text(text)

    # VADER
    scores   = analyzer.polarity_scores(cleaned)
    compound = scores['compound']
    v_label  = vader_score_to_label(compound)

    # Naive Bayes
    tfidf_feat = tfidf_vec.transform([cleaned])
    nb_label   = nb_model.predict(tfidf_feat)[0]
    nb_proba   = nb_model.predict_proba(tfidf_feat)[0]

    w_vader = hybrid_weights['vader']
    w_nb    = hybrid_weights['nb']

    if v_label == nb_label:
        final_label = v_label
    else:
        final_label = v_label if w_vader >= w_nb else nb_label

    label_name = label_enc.inverse_transform([final_label])[0]
    classes    = list(label_enc.classes_)

    return {
        'label':      label_name,
        'vader': {
            'compound': round(compound, 4),
            'pos':      round(scores['pos'], 4),
            'neu':      round(scores['neu'], 4),
            'neg':      round(scores['neg'], 4),
            'label':    label_enc.inverse_transform([v_label])[0],
        },
        'naive_bayes': {
            'label':       label_enc.inverse_transform([nb_label])[0],
            'probabilities': {
                classes[i]: round(float(nb_proba[i]), 4) for i in range(len(classes))
            }
        },
        'weights': {
            'vader': round(w_vader, 4),
            'nb':    round(w_nb, 4),
        },
        'agreed': v_label == nb_label,
        'confidence': round(float(max(nb_proba)), 4),
    }

def get_recommendation(label, app_name=None):
    recs = {
        'positive': {
            'decision':       'Satisfied user — app is performing well.',
            'recommendation': 'Highlight this feedback in the app store response. Consider featuring these users in testimonials or referral programs.',
            'icon': '✅'
        },
        'neutral': {
            'decision':       'Mixed or indifferent experience.',
            'recommendation': 'Engage this user with a follow-up prompt or improvement survey. Neutral users are easiest to convert to promoters.',
            'icon': '⚠️'
        },
        'negative': {
            'decision':       'Dissatisfied user — action required.',
            'recommendation': 'Escalate to support team immediately. Address common pain points in the next app update cycle.',
            'icon': '🔴'
        },
    }
    return recs.get(label, recs['neutral'])

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/dataset')
def dataset():
    return render_template('dataset.html')

@app.route('/model')
def model_page():
    return render_template('model.html')

@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    result = None
    if request.method == 'POST':
        review_text = request.form.get('review', '').strip()
        app_name    = request.form.get('app_name', 'Unknown')
        if review_text and MODEL_LOADED:
            result              = hybrid_predict_single(review_text)
            result['review']    = review_text
            result['app_name']  = app_name
            result['recommendation'] = get_recommendation(result['label'], app_name)
    return render_template('analyze.html', result=result, model_loaded=MODEL_LOADED)

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    data        = request.get_json()
    review_text = data.get('review', '').strip()
    app_name    = data.get('app_name', 'Unknown')
    if not review_text:
        return jsonify({'error': 'No review text provided'}), 400
    if not MODEL_LOADED:
        return jsonify({'error': 'Model not loaded'}), 500
    result             = hybrid_predict_single(review_text)
    result['app_name'] = app_name
    result['recommendation'] = get_recommendation(result['label'])
    return jsonify(result)

@app.route('/results')
def results():
    return render_template('results.html')

# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True)
