"""Draw the bundled sample dashboards (an invented company; no real data or brand).

Numbers are consistent on purpose: 1,500 orders x AED 800 average = AED 1.2M, and the
four regions add up to AED 1.2M.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG, CARD, INK, MUTED, ACCENT = "#f4f6fb", "#ffffff", "#1d2433", "#6b7385", "#0f9d8a"
COLORS = [ACCENT, "#5b8def", "#9bb5f2", "#c9d6f7"]

SAMPLES = {
    "sample_dashboard": dict(
        title="Demo Retail Co.  |  Sales overview",
        subtitle="Jan - Dec 2024  ·  All channels  ·  Invented sample data",
        kpis=[("Total Sales", "AED 1.2M"), ("Orders", "1,500"), ("Avg Order Value", "AED 800"),
              ("Return Rate", "4.2%"), ("UAE Sales", "AED 640K")],
        bar=("Sales by region (AED K)", ["UAE", "KSA", "Qatar", "Other"], [640, 310, 150, 100], "K"),
        line=("Orders per month", [96, 104, 112, 118, 121, 126, 130, 128, 135, 142, 150, 138], 1500),
    ),
    "sample_saas": dict(
        title="Skyline Cloud  |  Subscription health",
        subtitle="Q4 2024  ·  Self-serve and enterprise  ·  Invented sample data",
        kpis=[("MRR", "AED 480K"), ("Active Customers", "320"), ("ARPA", "AED 1,500"),
              ("Monthly Churn", "2.1%"), ("Trial to Paid", "18%")],
        bar=("MRR by plan (AED K)", ["Starter", "Growth", "Scale", "Enterprise"], [60, 150, 150, 120], "K"),
        line=("New subscriptions per month", [21, 24, 22, 27, 26, 30, 29, 33, 31, 36, 39, 42], 360),
    ),
    "sample_logistics": dict(
        title="Gulfline Freight  |  Operations",
        subtitle="Year to date  ·  All lanes  ·  Invented sample data",
        kpis=[("Shipments", "12,400"), ("Freight Cost", "USD 3.1M"), ("Cost per Shipment", "USD 250"),
              ("On-time Rate", "93%"), ("Delayed Shipments", "870")],
        bar=("Shipments by mode (K)", ["Road", "Sea", "Air", "Rail"], [6.2, 3.1, 1.9, 1.2], "K"),
        line=("Shipments per month (K)", [0.9, 0.95, 1.0, 1.0, 1.05, 1.05, 1.1, 1.1, 1.05, 1.1, 1.0, 1.1], 12.4),
    ),
}


def draw(cfg, out):
    fig = plt.figure(figsize=(14, 8.6), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.6)
    ax.axis("off")
    ax.text(0.5, 8.0, cfg["title"], fontsize=21, fontweight="bold", color=INK)
    ax.text(0.5, 7.62, cfg["subtitle"], fontsize=11.5, color=MUTED)

    def card(x, y, w, h):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.12",
                                    fc=CARD, ec="#e3e7f0", lw=1.2))

    for i, (label, value) in enumerate(cfg["kpis"]):
        x = 0.5 + i * 2.62
        card(x, 5.85, 2.42, 1.35)
        ax.text(x + 0.2, 6.85, label, fontsize=11.5, color=MUTED)
        ax.text(x + 0.2, 6.2, value, fontsize=24 if len(value) < 10 else 20, fontweight="bold", color=INK)

    btitle, regions, vals, unit = cfg["bar"]
    card(0.5, 0.5, 6.6, 4.9)
    ax.text(0.75, 5.0, btitle, fontsize=13, fontweight="bold", color=INK)
    bar = fig.add_axes([0.08, 0.1, 0.40, 0.40], facecolor=CARD)
    bars = bar.bar(regions, vals, color=COLORS, width=0.6)
    for b, v in zip(bars, vals):
        bar.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.02, f"{v:g}{unit}", ha="center", fontsize=11, color=INK)
    for side in ("top", "right", "left"):
        bar.spines[side].set_visible(False)
    bar.spines["bottom"].set_color("#d7dce8")
    bar.set_yticks([])
    bar.tick_params(axis="x", colors=MUTED, labelsize=11, length=0)
    bar.set_ylim(0, max(vals) * 1.15)

    ltitle, series, total = cfg["line"]
    assert abs(sum(series) - total) < 1e-6, (ltitle, sum(series), total)
    card(7.4, 0.5, 6.1, 4.9)
    ax.text(7.65, 5.0, ltitle, fontsize=13, fontweight="bold", color=INK)
    line = fig.add_axes([0.56, 0.1, 0.38, 0.40], facecolor=CARD)
    line.plot(range(12), series, color=ACCENT, lw=2.6, marker="o", ms=5)
    line.fill_between(range(12), series, color=ACCENT, alpha=0.10)
    line.set_xticks(range(12), list("JFMAMJJASOND"))
    for side in ("top", "right", "left"):
        line.spines[side].set_visible(False)
    line.spines["bottom"].set_color("#d7dce8")
    line.set_yticks([])
    line.tick_params(axis="x", colors=MUTED, labelsize=11, length=0)
    line.set_ylim(0, max(series) * 1.25)
    fig.savefig(out, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "src/dash2pipe/samples")
    for name, cfg in SAMPLES.items():
        draw(cfg, folder / f"{name}.png")
        print("wrote", folder / f"{name}.png")
