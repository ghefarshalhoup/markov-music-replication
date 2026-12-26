"""Draws results/network_dial/network_dial.png from results.json.

    python scripts/plot_network_dial.py          # needs matplotlib
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plot_memory_dial import BLUE, INK, MUTED, ORANGE, dress  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results" / "network_dial"
MAX = 1_000_000
WHO = (("table", BLUE, "Learns by heart (table)"), ("network", ORANGE, "Neural network"))


def main():
    rows = json.loads((OUT / "results.json").read_text(encoding="utf-8"))["rows"]
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.6), facecolor="white", sharey=True, width_ratios=(1, 1, 1.25))
    for ax, asked in zip(axes, (30, 300)):
        mine = [r for r in rows if r["name"].startswith("note") and r["asked"] == asked]
        x = [int(r["name"].split()[1]) for r in mine]
        for kind, color, label in WHO:
            y = [r["clean"][kind]["practice"] for r in mine]
            there = [(a, b) for a, b in zip(x, y) if math.isfinite(b)]
            ax.plot(*zip(*there), color=color, lw=2, marker="o", ms=8, mec="white", mew=1.4, label=label)
            for a, b in zip(x, y):
                if not math.isfinite(b):
                    ax.scatter([a], [MAX], marker="^", s=80, color=color, edgecolor="white", linewidth=1.4, zorder=3)
        ax.set_xscale("log")
        ax.set_xticks([1, 2, 4, 8, 16], ["1", "2", "4", "8", "16"])
        dress(ax, f"Repeat an earlier note, 1 in {asked} by luck", "Notes back")
    axes[0].set_ylabel("Practice melodies", color=MUTED, fontsize=10)
    axes[0].legend(frameon=False, fontsize=9.5, labelcolor=INK, loc="upper left")
    ax, real = axes[2], [r for r in rows if not r["name"].startswith("note")]
    for i, r in enumerate(real):
        for (kind, color, _), shift in zip(WHO, (-0.13, 0.13)):
            y = r["clean"][kind]["practice"]
            ax.scatter([i + shift], [min(y, MAX)], marker="o" if math.isfinite(y) else "^", s=80, color=color, edgecolor="white", linewidth=1.4, zorder=3)
    ax.set_xlim(-0.6, len(real) - 0.4)
    dress(ax, "Two real rules", "")
    short = {"within an octave": "Octave", "opening rhythm returns": "Rhythm\\nreturns".replace("\\n", " ")}
    ax.set_xticks(range(len(real)), [f"{short[r['name']]},\npoints {'at once' if r['early'] else 'at the end'}" for r in real])
    ax.tick_params(axis="x", labelsize=9)
    ax.set_ylim(300, 1.2e7)
    ax.set_yticks([1000, 10_000, 100_000, 1_000_000])
    fig.text(0.01, 0.01, "Medians of 6 training runs, until the rule is followed 80% of the time and the melodies stay close to the best possible. "
             "Triangle: not there after 1,000,000.", color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=2.5)
    fig.savefig(OUT / "network_dial.png", dpi=170)


if __name__ == "__main__":
    main()
