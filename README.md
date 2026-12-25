# SentiPH: What are GCash and Maya users complaining about?

A data analysis of Google Play reviews for two Philippine e-wallets, with a small website and a sentiment model.

**[View the live site](https://jayzzzph.github.io/SentiPH/)**

> **The complaint themes were grouped by keyword rules and not checked by hand.** Nobody has measured how accurate the rules are, so treat every theme count as an estimate.

![SentiPH home page: the main finding beside a chart of GCash and Maya complaints](docs/home.png)

<p>
  <img src="docs/phone-home.png" width="300" alt="Home page on a phone: the main finding, both buttons and the start of the complaints chart">
  <img src="docs/phone-analyzer.png" width="300" alt="Analyzer on a phone: the model answers Not sure for a mixed review and shows its three scores">
</p>

*The home page on a laptop and a phone, and the Analyzer saying "Not sure" about a mixed review.*

## Main findings

1. **About 4 in 10 low-star reviews mention trouble getting in:** logging in, ID checks, one-time codes or blocked accounts. It is 38.9% for GCash and 43.9% for Maya. Tested directly, Maya's share is 5.0 points higher (95% range 0.6 to 9.8), but December alone shows no clear difference. The gap is small and the themes were not checked by hand, so this doesn't show that one app is worse.
2. **GCash gets a larger share of low ratings, but the gap was smaller in December.** 48.7% of GCash reviews give 1 or 2 stars, against 32.0% for Maya. In December alone it was 47.0% against 38.8%.
3. **Exploratory: more Maya reviews mentioned blocked accounts in December,** up from 3.8% to 12.3% of its low-star reviews. I noticed this while exploring. The data doesn't show why, and it needs checking on new reviews.

**What I would do first**

- **GCash:** fix crashes and errors, then make failed ID and face checks say what went wrong.
- **Maya:** tell blocked users the reason, the next step and the expected wait, with a direct way to reach a person.

"Low-star" means 1 or 2 stars. Grab is also on the site, but separately: its reviews come from all countries, so it can't be compared fairly with the two wallets.

## How I did it

1. **Collected** 17,003 Google Play reviews from Oct 25 to Dec 23, 2026. Nov 22 to 30 is left out for every app because almost no Maya reviews are available for those dates.
2. **Compared star ratings directly**, not model guesses.
3. **Grouped complaints** with keyword rules in English, Tagalog and Taglish. The rules were frozen before counting.
4. **Measured uncertainty** by resampling whole days, because reviews written on the same day are often about the same problem.

### A mistake I found and fixed

The first version of this project had a step that changed 74 of 1,497 labels to agree with VADER, one of the models being tested. VADER was partly graded on its own answers. I threw those labels out, went back to the star ratings, and retrained every model.

## The model

It reads an English review and guesses negative, neutral or positive. It combines TF-IDF (which words matter), VADER (a ready-made word score) and logistic regression.

| On 6,902 newer reviews | Accuracy | Macro-F1 |
|---|---|---|
| **This model** | **79.6%** | **0.580** |
| Always guess "negative" | 60.6% | 0.252 |

- **Neutral doesn't work.** The model found only 31 of 387 neutral reviews. Macro-F1 counts all three groups equally, so it shows this failure and accuracy hides it.
- **It isn't clearly better than simpler models.** In the first comparison, its lead over Naive Bayes and plain logistic regression was within the margin of error.
- **The Analyzer page says "Not sure"** when similar guesses were right less than 70% of the time on the newer reviews.

## Limitations

- These are people who chose to write a review, not all users.
- The themes were not checked by hand. About a quarter of low-star reviews matched no theme.
- Maya's reviews are missing for Nov 22 to 30, and I don't know why.
- Google may not return every review.
- Star ratings are imperfect labels. Some people write a complaint and give five stars.
- The model was tested on English only.

## Run it yourself

You need Python 3.14. The website runs from the saved reports, so you don't need the raw reviews.

```
pip install -r requirements.txt
python -m flask --app app run --port 5050
```

Then open http://127.0.0.1:5050. To run the tests:

```
python -m unittest discover tests
```

### Project layout

| Path | What it does |
|---|---|
| `app.py`, `site_data.py`, `templates/`, `static/` | The website. Every number is read from the JSON reports. |
| `reports/`, `metrics.json` | Saved results |
| `export_static.py` | Saves Home, Findings, Method and Model as plain web pages |
| `check_publish.py`, `.github/workflows/pages.yml` | Test, check and publish those pages |
| `ml/` | Text cleaning, models, theme rules and the privacy filter |
| `prepare_data.py`, `select_model.py`, `evaluate.py`, `evaluate_newer.py` | Build and test the model |
| `make_preview.py` | Draws the image shown when the site is shared |
| `collect_reviews.py`, `compare_apps.py`, `analyze_themes.py` | Collect and analyze the reviews |

Collecting and analyzing reviews also needs `pip install -r requirements-collect.txt`. A new collection will return different reviews, so the results won't match exactly.

## Privacy

- The original dataset included usernames. They were removed before this version's analysis. The new collection never saved usernames or photos. No raw reviews are published.
- Example complaints on the site are paraphrased, so the writers can't be found.
- The Analyzer doesn't save or log what you type. Text is sent in the request body, never in the web address.

## Deploying

`render.yaml` has the settings for a free Render web service. It starts the site with `waitress`, using about 160 MB of memory. Free Render services sleep after 15 minutes without visitors, and the next visit takes about a minute to load.

To avoid that wait, the four reading pages are published separately on GitHub Pages as plain files that never sleep. On every push to `main`, `.github/workflows/pages.yml` runs the tests, builds the pages with `export_static.py` and runs `check_publish.py`. If any step fails, nothing is published.

The pages have no Analyzer links until the Analyzer is online. To turn them on, add a repository variable named `ANALYZER_URL` on GitHub, such as `https://your-analyzer-address/analyze`, and run the workflow again.

## Credits

- **People:** JC Legaspi, solo project.
- **Original app:** SentiPH began as my final project for CS191-2P / CS193-3P in 2026.
- **Reviews:** public Google Play reviews of GCash, Maya and Grab, collected with `google-play-scraper`
- **Tools:** Flask, scikit-learn, pandas, NumPy, VADER, langdetect and Matplotlib
- **AI help:** I used Claude Code to audit, rewrite and test this version, including the model, analysis, website and documentation. I set the goals, reviewed the results and approved each phase.

---

**Student project, not affiliated with GCash, Maya or Grab.** It began as a final project for CS191-2P and CS193-3P.
