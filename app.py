from pathlib import Path

import joblib
from flask import Flask, jsonify, redirect, render_template, request, url_for

import site_data
from ml.models import vader_scores

app = Flask(__name__)

MODEL_PATH = Path(__file__).parent / 'model' / 'sentiment_model.joblib'
MAX_CHARS = 1000
SURE_ENOUGH = 70  # below this tested hit rate (%), the page says "Not sure"
FAILED = 'Something went wrong while analyzing that. Please try different text.'
NO_MODEL = 'The model file is missing, so reviews cannot be analyzed right now.'
SITE = site_data.build()

try:
    model = joblib.load(MODEL_PATH)
except Exception as e:
    app.logger.error('Model not loaded: %s', e)
    model = None


# ── Template helpers ──────────────────────────────────────────────────────────
app.jinja_env.globals['site'] = SITE
app.jinja_env.globals['repo_url'] = 'https://github.com/jayzzzph/SentiPH'
app.jinja_env.globals['public_url'] = 'https://jayzzzph.github.io/SentiPH'  # link previews need full addresses
# Only export_static.py changes these two
app.jinja_env.globals['analyzer_url'] = None
app.jinja_env.globals['show_analyzer'] = True
app.jinja_env.filters['count'] = lambda n: f'{n:,}'
app.jinja_env.filters['pct'] = lambda share: f'{100 * share:.1f}%'      # 0.7959 -> 79.6%
app.jinja_env.filters['score'] = lambda value: f'{value:.3f}'           # 0.5798 -> 0.580
app.jinja_env.filters['rng'] = lambda s: f"{s['low']} to {s['high']}"   # 95% range


# ── Analyzer ──────────────────────────────────────────────────────────────────
def check_review(review):
    """Returns an error message for the user, or None if the review is usable."""
    if not isinstance(review, str) or not review.strip():
        return 'Please enter a review first.'
    if len(review) > MAX_CHARS:
        return f'Please keep the review under {MAX_CHARS} characters.'
    return None


def safe_predict(review):
    """Returns None on failure. Logs only the error type, because an error message or
    traceback could repeat what the person typed."""
    try:
        return predict(review)
    except Exception as e:
        app.logger.error('Analyzer failed: %s', type(e).__name__)
        return None


def predict(review):
    """Plain Python types only, so the result can always be sent as JSON."""
    scores = [float(p) for p in model.predict_proba([review])[0]]
    probabilities = dict(zip([str(c) for c in model.classes_], scores))
    label = max(probabilities, key=probabilities.get)
    tested = site_data.hit_rate(SITE, label, probabilities[label])
    return {
        'label': label,
        'confidence': round(probabilities[label], 4),
        'probabilities': {k: round(v, 4) for k, v in probabilities.items()},
        'vader': vader_scores(review),
        'sure_enough': tested['right_pct'] >= SURE_ENOUGH,
        'tested_right_pct': tested['right_pct'],
        'tested_on': tested['reviews'],
    }


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('home.html')


@app.route('/findings')
def findings():
    return render_template('findings.html')


@app.route('/method')
def method():
    return render_template('method.html')


@app.route('/model')
def model_page():
    return render_template('model.html')


@app.route('/results')
def old_results():
    return redirect(url_for('findings'), 301)


@app.route('/dataset')
def old_dataset():
    return redirect(url_for('method'), 301)


@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    review = request.form.get('review', '').strip()
    result, error, status = None, None, 200
    if model is None:
        error, status = NO_MODEL, 503
    elif request.method == 'POST':
        error = check_review(review)
        if error:
            status = 400
        else:
            result = safe_predict(review)
            if result is None:
                error, status = FAILED, 500
    return render_template('analyze.html', result=result, error=error, review=review,
                           max_chars=MAX_CHARS), status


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
    result = safe_predict(review.strip())
    if result is None:
        return jsonify({'error': FAILED}), 500
    return jsonify({**result, 'app_name': data.get('app_name', 'Other')})


@app.after_request
def keep_reviews_private(response):
    """What people type is never logged or saved here, and browsers are told not to cache it."""
    if request.path in ('/analyze', '/api/analyze'):
        response.headers['Cache-Control'] = 'no-store'
    return response


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run()
