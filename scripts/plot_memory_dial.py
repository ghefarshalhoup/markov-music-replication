"""Draws results/memory_dial/memory_dial.png from results.json and early_points.json.

    python scripts/plot_memory_dial.py          # needs matplotlib
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullLocator  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results" / "memory_dial"
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
MAX = 3_000_000


def dress(ax, title, xlabel):
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=12, fontweight="bold")
    ax.set_xlabel(xlabel, color=MUTED, fontsize=10)
    ax.grid(color=GRID, lw=1, axis="y")
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    for s in ax.spines.values():
        s.set_visible(False)


def main():
    rows = json.loads((OUT / "results.json").read_text(encoding="utf-8"))["rows"]
    early = json.loads((OUT / "early_points.json").read_text(encoding="utf-8"))["rows"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5.6), facecolor="white", sharey=True)
    long = [r for r in rows if r["part"] == "how long"]
    for tries, color in ((300, ORANGE), (30, BLUE)):
        mine = sorted((r for r in long if r["asked"] == tries), key=lambda r: r["gap"])
        left.plot([r["gap"] for r in mine], [r["practice"] for r in mine], color=color, lw=2, marker="o", ms=8, mec="white", mew=1.4,
                  label=f"1 in {tries} by luck")
    left.set_xscale("log")
    left.set_xticks([1, 2, 4, 8, 16], ["1", "2", "4", "8", "16"])
    dress(left, "Same luck, longer memory", "The last note must repeat the note this many notes back")
    left.set_ylabel("Practice melodies", color=MUTED, fontsize=10)
    left.legend(frameon=False, fontsize=9.5, labelcolor=INK, loc="upper left")
    for i, name in enumerate(["within an octave", "opening rhythm returns"]):
        twins = [r["practice"] for r in rows if r["part"] == "twin" and r["twin of"] == name]
        first = i == 0
        right.scatter(np.full(len(twins), i - 0.22), twins, s=62, color=MUTED, edgecolor="white", linewidth=1.4, zorder=3,
                      label="Same luck, no memory (5 notes)" if first else None)
        soon = next(r for r in early if r["rule"] == name and r["memory"])
        right.scatter([i], [soon["practice"]], s=80, color=BLUE, edgecolor="white", linewidth=1.4, zorder=3,
                      label="Memory rule, points at once" if first else None)
        right.scatter([i + 0.22], [MAX], s=80, marker="^", color=ORANGE, edgecolor="white", linewidth=1.4, zorder=3,
                      label="Memory rule, points at the end: not learned by here" if first else None)
    right.set_xlim(-0.6, 1.6)
    dress(right, "Two real rules", "")
    right.set_xticks([0, 1], ["Stays within\nan octave", "Opening rhythm\nreturns"])
    right.legend(frameon=False, fontsize=9.5, labelcolor=INK, loc="upper left")
    right.set_ylim(100, 1.5e8)
    right.set_yticks([100, 1000, 10_000, 100_000, 1_000_000])
    fig.text(0.01, 0.01, "Medians of 20 training runs, until the rule is followed 80% of the time.", color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=3)
    fig.savefig(OUT / "memory_dial.png", dpi=180)


if __name__ == "__main__":
    main()
