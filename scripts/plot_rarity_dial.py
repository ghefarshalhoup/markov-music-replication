"""Draws results/rarity_dial/rarity_dial.png from results.json: practice needed, and the tipping point, by rarity.

    python scripts/plot_rarity_dial.py          # needs matplotlib
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullLocator  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results" / "rarity_dial"
BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e4e4e4"
LABELS = {"C5": (0, 9), "C6": (0, 9), "F3": (0, 9), "C#4": (0, 9), "Bb3": (-4, 9)}


def plain(x, _=None):
    return f"{x:,.0f}" if x >= 1 else f"{x:g}"


def panel(ax, rules, key, title, ylabel):
    x = np.array([r["tries"] for r in rules])
    y = np.array([r[key] for r in rules])
    ok = np.isfinite(y)
    b, a = np.polyfit(np.log10(x[ok]), np.log10(y[ok]), 1)
    grid = np.geomspace(x.min() * 0.85, x.max() * 1.15, 50)
    ax.plot(grid, 10 ** a * grid ** b, color=BLUE, lw=2, alpha=0.45, zorder=2)
    ax.scatter(x[ok], y[ok], s=62, color=BLUE, edgecolor="white", linewidth=1.6, zorder=3)
    for r in rules:
        if r["rule"] in LABELS and math.isfinite(r[key]):
            ax.annotate(r["rule"], (r["tries"], r[key]), textcoords="offset points", xytext=LABELS[r["rule"]],
                        ha="center", color=INK, fontsize=9.5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([10, 100, 1000, 10000])
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(FuncFormatter(plain))
        axis.set_minor_locator(NullLocator())
    ax.set_title(title, loc="left", fontsize=12.5, color=INK, pad=12, fontweight="bold")
    ax.set_xlabel("How rare: tries per good melody by luck", color=MUTED, fontsize=10)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=10)
    ax.grid(color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=0, labelsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    return a, b, grid


def main():
    data = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    rules = [r for r in data["rules"] if r["dial"] == "pitch" and r["ceiling"] == 0.9]
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5.4), facecolor="white")
    a, b, grid = panel(left, rules, "practice", "Practice needed to learn the rule", "Practice melodies")
    middle = 10 ** np.mean(np.log10(grid))
    left.plot(grid, 10 ** a * middle ** b * grid / middle, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=1)
    left.annotate("if practice grew as\nfast as sorting", (grid[-1], 10 ** a * middle ** b * grid[-1] / middle),
                  textcoords="offset points", xytext=(-8, 4), ha="right", va="bottom", color=MUTED, fontsize=9.5)
    panel(right, rules, "tipping point at the line", "Melodies wanted before training is cheaper", "Good melodies wanted")
    low, high = right.get_ylim()
    right.set_ylim(min(low, 1), max(high, 1000))
    fig.text(0.01, 0.01, "Each dot is one rule: \"end on exactly this note\". Median of 20 training runs, until the rule is followed 80% of the time.",
             color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=4)
    fig.savefig(OUT / "rarity_dial.png", dpi=200)


if __name__ == "__main__":
    main()
