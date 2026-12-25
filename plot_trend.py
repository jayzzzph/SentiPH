"""PHASE 3, STEP 4. Weekly trend of 1-2 star reviews, with the missing dates left blank.

    python plot_trend.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

INK, MUTED, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
COLORS = {"GCash": "#257de0", "Maya": "#f47230", "Grab (all countries)": "#666666"}


def draw(ax, weeks, app):
    color, run = COLORS[app], []
    for w in weeks + [{"missing": True}]:
        if not w["missing"]:
            start, end = pd.Timestamp(w["start"]), pd.Timestamp(w["end"])
            run.append((start + (end - start) / 2, w["apps"][app]))
        elif run:  # a missing period ends the line, so nothing is drawn across it
            x = [r[0] for r in run]
            ax.fill_between(x, [r[1]["low"] for r in run], [r[1]["high"] for r in run],
                            color=color, alpha=0.14, linewidth=0)
            ax.plot(x, [r[1]["pct"] for r in run], color=color, linewidth=2, marker="o",
                    markersize=8, markeredgecolor=SURFACE, markeredgewidth=2)
            last, run = run[-1], []
    ax.annotate(f"{app.split(' (')[0]} {last[1]['pct']:.0f}%", (last[0], last[1]["pct"]),
                xytext=(10, 0), textcoords="offset points", va="center", color=INK, fontweight="bold")


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, color=INK, fontweight="bold")
    ax.set_facecolor(SURFACE)
    ax.axvspan(pd.Timestamp("2026-11-22"), pd.Timestamp("2026-12-01"), color="#f0efec", zorder=0)
    ax.text(pd.Timestamp("2026-11-26 12:00"), 3, "Nov 22-30\nexcluded: Maya\ndata missing", ha="center", va="bottom",
            fontsize=8.5, color=MUTED)
    ax.set_ylim(0, 70)
    ax.set_xlim(pd.Timestamp("2026-10-25"), pd.Timestamp("2026-12-30"))
    ax.yaxis.set_major_formatter("{x:.0f}%")
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0)
    for side in ax.spines.values():
        side.set_visible(False)


def main():
    weeks = json.loads(Path("reports/comparison.json").read_text())["weekly_low_rating_share"]
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10})
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5), width_ratios=[3, 2], sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for app in ("GCash", "Maya"):
        draw(left, weeks, app)
    draw(right, weeks, "Grab (all countries)")
    style(left, "GCash vs Maya")
    style(right, "Context only: Grab (all countries)")
    fig.suptitle("Share of written reviews that give 1 or 2 stars, by week", x=0.045, ha="left",
                 fontsize=14, fontweight="bold", color=INK)
    fig.text(0.045, 0.02, "Google Play, Oct 25 - Dec 23, 2026. Shaded bands are 95% confidence intervals. "
             "The last point covers 9 days (Dec 15-23).", color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0.03, 0.05, 1, 0.97))
    fig.savefig("reports/weekly_trend.png", dpi=150, facecolor=SURFACE)


if __name__ == "__main__":
    main()
