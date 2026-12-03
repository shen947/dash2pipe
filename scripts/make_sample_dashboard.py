"""Draw the bundled sample dashboard (an invented company; no real data or brand).

Numbers are consistent on purpose: 1,500 orders x AED 800 average = AED 1.2M, and the
four regions add up to AED 1.2M.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

out = Path(sys.argv[1] if len(sys.argv) > 1 else "src/dash2pipe/samples/sample_dashboard.png")
BG, CARD, INK, MUTED, ACCENT = "#f4f6fb", "#ffffff", "#1d2433", "#6b7385", "#0f9d8a"

fig = plt.figure(figsize=(14, 8.6), dpi=100, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 14)
ax.set_ylim(0, 8.6)
ax.axis("off")

ax.text(0.5, 8.0, "Demo Retail Co.  |  Sales overview", fontsize=21, fontweight="bold", color=INK)
ax.text(0.5, 7.62, "Jan - Dec 2024  ·  All channels  ·  Invented sample data", fontsize=11.5, color=MUTED)


def card(x, y, w, h):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.12",
                                fc=CARD, ec="#e3e7f0", lw=1.2))


kpis = [("Total Sales", "AED 1.2M"), ("Orders", "1,500"), ("Avg Order Value", "AED 800"),
        ("Return Rate", "4.2%"), ("UAE Sales", "AED 640K")]
for i, (label, value) in enumerate(kpis):
    x = 0.5 + i * 2.62
    card(x, 5.85, 2.42, 1.35)
    ax.text(x + 0.2, 6.85, label, fontsize=11.5, color=MUTED)
    ax.text(x + 0.2, 6.2, value, fontsize=24, fontweight="bold", color=INK)

card(0.5, 0.5, 6.6, 4.9)
ax.text(0.75, 5.0, "Sales by region (AED K)", fontsize=13, fontweight="bold", color=INK)
bar = fig.add_axes([0.08, 0.1, 0.40, 0.40], facecolor=CARD)
regions, vals = ["UAE", "KSA", "Qatar", "Other"], [640, 310, 150, 100]
bars = bar.bar(regions, vals, color=[ACCENT, "#5b8def", "#9bb5f2", "#c9d6f7"], width=0.6)
for b, v in zip(bars, vals):
    bar.text(b.get_x() + b.get_width() / 2, v + 12, f"{v}K", ha="center", fontsize=11, color=INK)
for side in ("top", "right", "left"):
    bar.spines[side].set_visible(False)
bar.spines["bottom"].set_color("#d7dce8")
bar.set_yticks([])
bar.tick_params(axis="x", colors=MUTED, labelsize=11, length=0)
bar.set_ylim(0, 740)

card(7.4, 0.5, 6.1, 4.9)
ax.text(7.65, 5.0, "Orders per month", fontsize=13, fontweight="bold", color=INK)
line = fig.add_axes([0.56, 0.1, 0.38, 0.40], facecolor=CARD)
months = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
orders = [96, 104, 112, 118, 121, 126, 130, 128, 135, 142, 150, 138]
assert sum(orders) == 1500, sum(orders)
line.plot(range(12), orders, color=ACCENT, lw=2.6, marker="o", ms=5)
line.fill_between(range(12), orders, color=ACCENT, alpha=0.10)
line.set_xticks(range(12), months)
for side in ("top", "right", "left"):
    line.spines[side].set_visible(False)
line.spines["bottom"].set_color("#d7dce8")
line.set_yticks([])
line.tick_params(axis="x", colors=MUTED, labelsize=11, length=0)
line.set_ylim(0, 175)

fig.savefig(out, facecolor=BG)
print("wrote", out)
