from pathlib import Path

import joblib
from flask import Flask, jsonify, render_template, request

from ml.models import vader_scores

app = Flask(__name__)

MODEL_PATH = Path(__file__).parent / 'model' / 'sentiment_model.joblib'
MAX_CHARS = 1000
NO_MODEL = 'The model file is missing, so reviews cannot be analyzed right now.'

try:
    model = joblib.load(MODEL_PATH)
except Exception as e:
    app.logger.error('Model not loaded: %s', e)
    model = None


# ── Helpers ───────────────────────────────────────────────────────────────────
def check_review(review):
    """Returns an error message for the user, or None if the review is usable."""
    if not isinstance(review, str) or not review.strip():
        return 'Please enter a review first.'
    if len(review) > MAX_CHARS:
        return f'Please keep the review under {MAX_CHARS} characters.'
    return None


def predict(review):
    """Plain Python types only, so the result can always be sent as JSON."""
    scores = [float(p) for p in model.predict_proba([review])[0]]
    probabilities = dict(zip([str(c) for c in model.classes_], scores))
    label = max(probabilities, key=probabilities.get)
    return {
        'label': label,
        'confidence': round(probabilities[label], 4),
        'probabilities': {k: round(v, 4) for k, v in probabilities.items()},
        'vader': vader_scores(review),
        'recommendation': get_recommendation(label),
    }


def get_recommendation(label):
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
    review = request.form.get('review', '').strip()
    app_name = request.form.get('app_name', 'Other')
    result, error, status = None, None, 200
    if model is None:
        error, status = NO_MODEL, 503
    elif request.method == 'POST':
        error = check_review(review)
        if error:
            status = 400
        else:
            result = predict(review)
    return render_template('analyze.html', result=result, error=error,
                           review=review, app_name=app_name), status


@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Send JSON like {"review": "...", "app_name": "GCash"}'}), 400
    review = data.get('review')
    error = check_review(review)
    if error:
        return jsonify({'error': error}), 400
    if model is None:
        return jsonify({'error': NO_MODEL}), 503
    return jsonify({**predict(review.strip()), 'app_name': data.get('app_name', 'Other')})


@app.route('/results')
def results():
    return render_template('results.html')

# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True)
