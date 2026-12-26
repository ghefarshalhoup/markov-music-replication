"""Draws results/memory_dial/memory_dial.png from results.json.

    python scripts/plot_memory_dial.py          # needs matplotlib
"""
import json
import math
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
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), facecolor="white", sharey=True)
    long = [r for r in rows if r["part"] == "how long"]
    much = [r for r in rows if r["part"] == "how much"] + [r for r in long if r["gap"] == 8]
    for ax, part, key, title, xlabel in ((axes[0], long, "gap", "How long it must remember", "Notes back"),
                                         (axes[1], much, "groups", "How much it must remember", "Different things to remember")):
        for tries, color in ((30, BLUE), (300, ORANGE)):
            mine = sorted((r for r in part if r["asked"] == tries and math.isfinite(r["practice"])), key=lambda r: r[key])
            ax.plot([r[key] for r in mine], [r["practice"] for r in mine], color=color, lw=2, marker="o", ms=8, mec="white", mew=1.4,
                    label=f"1 in {tries} by luck")
        ax.set_xscale("log")
        ticks = sorted({r[key] for r in part})
        ax.set_xticks(ticks, [str(t) for t in ticks])
        dress(ax, title, xlabel)
    axes[0].set_ylabel("Practice melodies", color=MUTED, fontsize=10)
    axes[0].legend(frameon=False, fontsize=9.5, labelcolor=INK, loc="upper left")
    ax = axes[2]
    names = ["within an octave", "opening rhythm returns"]
    for i, name in enumerate(names):
        twins = [r["practice"] for r in rows if r["part"] == "twin" and r["twin of"] == name]
        ax.scatter(np.full(len(twins), i - 0.12), twins, s=62, color=MUTED, edgecolor="white", linewidth=1.4, zorder=3,
                   label="same luck, no memory (5 notes)" if i == 0 else None)
        real = next(r for r in rows if r["part"] == "real rule" and r["rule"] == name and r["memory"])
        if math.isfinite(real["practice"]):
            ax.scatter([i + 0.12], [real["practice"]], s=80, color=BLUE, edgecolor="white", linewidth=1.4, zorder=3,
                       label="the rule" if i == 0 else None)
        else:
            most = max(q["pieces made"] for q in real["runs"] if q["line"] is None)
            ax.scatter([i + 0.12], [most], s=80, marker="^", color=BLUE, edgecolor="white", linewidth=1.4, zorder=3)
            ax.annotate("not learned\nby here", (i + 0.12, most), textcoords="offset points", xytext=(0, 9), ha="center", color=INK, fontsize=9.5)
    ax.set_xlim(-0.6, 1.6)
    dress(ax, "Two real rules", "")
    ax.set_xticks([0, 1], ["Stays within\nan octave", "Opening rhythm\nreturns"])
    ax.legend(frameon=False, fontsize=9.5, labelcolor=INK, loc="upper left")
    ax.set_ylim(100, 2e7)
    fig.text(0.01, 0.01, "Medians of 20 training runs, until the rule is followed 80% of the time.", color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=2.5)
    fig.savefig(OUT / "memory_dial.png", dpi=170)


if __name__ == "__main__":
    main()
