"""Draws results/rarity_dial/rarity_dial.png: practice needed for the 37 last notes (results.json), and the
tipping point when only the luck of a note is changed (clean_dial.json).

    python scripts/plot_rarity_dial.py          # needs matplotlib
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullLocator  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results" / "rarity_dial"
BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e4e4e4"
LABELS = {"C5": (0, -16), "C6": (0, 9), "F3": (0, 9), "C#4": (0, 9), "Bb3": (-4, 9)}


def plain(x, _=None):
    return f"{x:,.0f}" if x >= 1 else f"{x:g}"


def dress(ax, title, ylabel):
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


def main():
    data = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    rules = [r for r in data["rules"] if r["dial"] == "pitch" and r["ceiling"] == 0.9]
    clean = json.loads((OUT / "clean_dial.json").read_text(encoding="utf-8"))["rows"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5.4), facecolor="white")

    x, y = np.array([r["tries"] for r in rules]), np.array([r["practice"] for r in rules])
    b, a = np.polyfit(np.log10(x), np.log10(y), 1)
    grid = np.geomspace(x.min() * 0.85, x.max() * 1.15, 50)
    middle = 10 ** np.mean(np.log10(grid))
    left.plot(grid, 10 ** a * grid ** b, color=BLUE, lw=2, alpha=0.45, zorder=2)
    left.plot(grid, 10 ** a * middle ** b * grid / middle, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=1)
    left.annotate("if practice grew as\nfast as sorting", (4200, 10 ** a * middle ** b * 4200 / middle), textcoords="offset points",
                  xytext=(-12, 4), ha="right", va="bottom", color=MUTED, fontsize=9.5)
    left.scatter(x, y, s=62, color=BLUE, edgecolor="white", linewidth=1.6, zorder=3)
    for r in rules:
        if r["rule"] in LABELS:
            left.annotate(r["rule"], (r["tries"], r["practice"]), textcoords="offset points", xytext=LABELS[r["rule"]],
                          ha="center", color=INK, fontsize=9.5)
    dress(left, "37 different last notes: practice needed", "Practice melodies")

    for name in dict.fromkeys(r["rule"] for r in clean):
        rows = [r for r in clean if r["rule"] == name]
        tries = [r["tries"] for r in rows]
        tip = [r["practice"] / (r["tries"] - 1 / 0.8) for r in rows]
        right.plot(tries, tip, color=BLUE, lw=2, marker="o", ms=7.5, mec="white", mew=1.4)
        right.annotate(name, (tries[0], tip[0]), textcoords="offset points", xytext=(-9, 0), ha="right", va="center", color=INK, fontsize=9.5)
    dress(right, "Only the luck changes: when training is cheaper", "Good melodies wanted")
    right.set_xlim(5, 14000)
    right.set_yticks([1, 10, 100, 1000])
    fig.text(0.01, 0.01, "Medians of 20 training runs, until the rule is followed 80% of the time. Right: one note's luck is turned down, everything else stays.",
             color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=4)
    fig.savefig(OUT / "rarity_dial.png", dpi=200)


if __name__ == "__main__":
    main()
