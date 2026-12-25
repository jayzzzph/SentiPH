"""Draw static/img/preview.png, the image shown when the site is shared. Numbers come from the reports.

Needs: pip install -r requirements-collect.txt
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app import SITE

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
INK, MUTED, ACCENT = "#1c1917", "#57534e", "#b5401a"
fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor="white")


def write(x, y, text, size, color=INK, weight="bold"):
    return fig.text(x / 1200, 1 - y / 630, text, fontsize=size * .72, color=color, weight=weight, va="baseline")


fig.add_artist(plt.Rectangle((0, 0), 1, 14 / 630, color=ACCENT, transform=fig.transFigure))
senti = write(70, 98, "Senti", 38)
end = senti.get_window_extent(fig.canvas.get_renderer()).x1
write(end, 98, "PH", 38, ACCENT)
write(70, 196, "What are GCash and Maya", 66)
write(70, 274, "users complaining about?", 66)
write(70, 346, f"{SITE['getting_in_phrase'].capitalize()} of the 1-2 star reviews mention trouble getting in.", 32, weight="normal")
for x, (app, color) in zip((70, 370), (("GCash", "#1f4e9c"), ("Maya", "#1d9a86"))):
    fig.add_artist(plt.Rectangle((x / 1200, 1 - 418 / 630), 20 / 1200, 20 / 630, color=color, transform=fig.transFigure))
    write(x + 32, 418, app, 28)
    write(x, 492, f"{SITE['getting_in'][app]['pct']}%", 70)
write(70, 562, "By JC Legaspi. Student project, not affiliated with these apps. " + SITE["rules_note"], 22, MUTED, "normal")
fig.savefig(Path(__file__).parent / "static/img/preview.png")
