"""The rarity dial of reports/rarity_dial_plan.md: practice needed for "end on this note", from common to rare.

Writes results/rarity_dial/results.json and summary.md.

    python -I scripts/run_rarity_dial.py [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.setrecursionlimit(10_000)

from fit_rule_strengths import ORDERS, RHYTHMS, SEED, sample_rhythms  # noqa: E402
from markov_music.baseline import fit_chains  # noqa: E402
from markov_music.fast_practice import FastPitchLearner, LastNoteRule, PitchTables, strength_for  # noqa: E402
from markov_music.mdp import rhythm_agent  # noqa: E402
from markov_music.pop909 import Vocabulary, draw_sample, load_pool  # noqa: E402

OUT = ROOT / "results" / "rarity_dial"
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
CEILINGS = (0.90, 0.85, 0.99)             # the first is the main one
LINE = 0.80
GAP = 0.01                                # bits per choice, the module's stopping rule
REPEATS = 20
MAX = 3_000_000
CHECKS = sorted({round(10 * 1.1 ** i) for i in range(200) if 10 * 1.1 ** i < MAX} | {MAX})
WORLD = {}                                # filled once per worker


def world() -> tuple[PitchTables, Counter]:
    songs = {s.id: s for s in load_pool()}
    train_ids, _, _ = draw_sample(list(songs))
    vocabulary = Vocabulary.fit([songs[i] for i in train_ids])
    models = fit_chains([vocabulary.encode(songs[i]) for i in train_ids], ORDERS).models
    rhythms = sample_rhythms(rhythm_agent(models["length"]), models["length"], RHYTHMS, SEED)
    return PitchTables(models["pitch"]), Counter(sum(t[0] == "N" for t in r) for r in rhythms)


def start_worker(tables, note_counts):
    WORLD.update(tables=tables, note_counts=note_counts)


def first_held(rates: list[float]) -> int | None:
    """Index of the first of three checks in a row at or above the line."""
    for i in range(len(rates) - 2):
        if min(rates[i:i + 3]) >= LINE:
            return i
    return None


def one_run(job: tuple) -> tuple:
    index, repeat, targets, strength = job
    rule = LastNoteRule(WORLD["tables"], WORLD["note_counts"], set(targets), strength)
    learner = FastPitchLearner(rule)
    rng = np.random.default_rng([SEED, index, repeat])
    rates, bits, done, line, gap = [], [], 0, None, None
    for pieces in CHECKS:
        learner.practise_random(pieces - done, rng)
        done = pieces
        rate, gap_bits = rule.measure(learner.w)
        rates.append(rate)
        bits.append(gap_bits)
        if line is None:
            line = first_held(rates)
        if gap is None and gap_bits / rule.mean_notes <= GAP:
            gap = pieces
        if line is not None and gap is not None and pieces >= 3 * CHECKS[line]:
            break
    return index, repeat, {"line": None if line is None else CHECKS[line],
                           "rate at line": None if line is None else rates[line],
                           "bits at line": None if line is None else bits[line],
                           "gap": gap, "rates": rates}


def median(values: list) -> float:
    """Median where None means "more than MAX"."""
    m = float(np.median([math.inf if v is None else v for v in values]))
    return m


def slope(x, y, extra=None) -> float:
    columns = [np.ones(len(x)), np.log10(x)] + ([] if extra is None else [np.log10(extra)])
    return float(np.linalg.lstsq(np.column_stack(columns), np.log10(y), rcond=None)[0][1])


def slope_with_interval(rows: list[dict], key="practice", controlled=False) -> dict:
    rows = [r for r in rows if math.isfinite(r[key])]
    x, y = (np.array([r[k] for r in rows], dtype=float) for k in ("tries", key))
    c = np.array([r["ways in"] for r in rows], dtype=float) if controlled else None
    rng, boot = np.random.default_rng(SEED), []
    while len(boot) < 2000:
        i = rng.integers(0, len(rows), len(rows))
        if len(set(x[i])) > 2 and (c is None or len(set(c[i])) > 1):
            boot.append(slope(x[i], y[i], None if c is None else c[i]))
    return {"slope": slope(x, y, c), "interval": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
            "rules": len(rows)}


def tipping(rule: dict, runs: list[dict]) -> dict:
    tries = rule["tries"]
    at_line = [None if r["line"] is None else r["line"] / (tries - 1 / r["rate at line"]) for r in runs]
    n = min(len(r["rates"]) for r in runs)
    cost = np.mean([[1 / x for x in r["rates"][:n]] for r in runs], axis=0)            # tries per keeper after training
    best = [(CHECKS[i] / (tries - c), CHECKS[i], 1 / c) for i, c in enumerate(cost) if c < tries]
    top = min(best)
    return {"tipping point at the line": median(at_line), "best tipping point": top[0], "best stop": top[1],
            "rate at best stop": top[2], "best stop is the last check": top[1] == CHECKS[n - 1]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    began = time.time()
    tables, note_counts = world()

    pitches = sorted(set(tables.pitch[tables.pitch >= 0].tolist()))
    dials = {"pitch": {f"{NAMES[p % 12]}{p // 12 - 1}": [p] for p in pitches},
             "pitch class": {NAMES[c]: [p for p in pitches if p % 12 == c] for c in {p % 12 for p in pitches}}}
    rules, jobs = [], []
    for ceiling in CEILINGS:
        for dial, members in dials.items():
            if dial == "pitch class" and ceiling != CEILINGS[0]:
                continue
            for name, targets in members.items():
                strength = strength_for(tables, note_counts, set(targets), ceiling)
                luck = LastNoteRule(tables, note_counts, set(targets), strength).luck()
                ways_in = int(tables.hits(set(targets)).any(1)[1:].sum())
                jobs += [(len(rules), k, targets, strength) for k in range(REPEATS)]
                rules.append({"rule": name, "dial": dial, "ceiling": ceiling, "luck": luck, "tries": 1 / luck,
                              "strength": strength, "ways in": ways_in})
    jobs.sort(key=lambda j: -rules[j[0]]["tries"])
    runs: dict[int, list] = {i: [None] * REPEATS for i in range(len(rules))}
    with Pool(args.workers, start_worker, (tables, note_counts)) as pool:
        for n, (i, k, run) in enumerate(pool.imap_unordered(one_run, jobs), 1):
            runs[i][k] = run
            if n % 200 == 0:
                print(n, "of", len(jobs), "runs", round(time.time() - began), "s", flush=True)

    for i, rule in enumerate(rules):
        rule["practice"] = median([r["line"] for r in runs[i]])
        rule["practice, middle half"] = [float(np.percentile([math.inf if r["line"] is None else r["line"] for r in runs[i]], q))
                                         for q in (25, 75)]
        rule["runs that reached the line"] = sum(r["line"] is not None for r in runs[i])
        rule["bits from the exact answer at the line"] = median([r["bits at line"] for r in runs[i]])
        rule["practice to 0.01 bits per choice"] = median([r["gap"] for r in runs[i]])
        rule.update(tipping(rule, runs[i]))
        rule["runs"] = [{k: v for k, v in r.items() if k != "rates"} for r in runs[i]]

    def pick(dial, ceiling):
        return sorted((r for r in rules if r["dial"] == dial and r["ceiling"] == ceiling), key=lambda r: r["tries"])
    main_rules = pick("pitch", CEILINGS[0])
    slopes = {"main: 37 pitches, best behaviour 90%": slope_with_interval(main_rules),
              "rarer than 1 in 30 only": slope_with_interval([r for r in main_rules if r["tries"] > 30]),
              "with the number of ways in added": slope_with_interval(main_rules, controlled=True),
              "12 pitch classes": slope_with_interval(pick("pitch class", CEILINGS[0])),
              "best behaviour 85%": slope_with_interval(pick("pitch", 0.85)),
              "best behaviour 99%": slope_with_interval(pick("pitch", 0.99)),
              "practice to 0.01 bits per choice": slope_with_interval(main_rules, "practice to 0.01 bits per choice"),
              "tipping point at the 80% line": slope_with_interval(main_rules, "tipping point at the line"),
              "tipping point, best stop": slope_with_interval(main_rules, "best tipping point")}
    OUT.mkdir(parents=True, exist_ok=True)
    result = {"settings": {"line": LINE, "repeats": REPEATS, "max pieces": MAX, "seed": SEED},
              "slopes": slopes, "rules": rules}
    (OUT / "results.json").write_text(json.dumps(result, indent=1), encoding="utf-8")

    def show(x):
        return "over 3,000,000" if math.isinf(x) else f"{float(f'{x:.2g}'):,.0f}" if x >= 10 else f"{x:.1f}"
    lines = ["# Rarity dial: practice needed as a rule gets rarer", "",
             "Plan: `reports/rarity_dial_plan.md`. Medians of 20 training runs.", "",
             '"Best tipping point" is not reliable: it picks the best moment from an average of only 20 runs, so lucky runs pull it down (values below 1 are impossible in the long run). Do not quote it.', "",
             "| Slope of log(cost) on log(tries by sorting) | Slope | 95% interval | Rules |", "|---|---|---|---|"]
    lines += [f"| {k} | {s['slope']:.2f} | {s['interval'][0]:.2f} to {s['interval'][1]:.2f} | {s['rules']} |" for k, s in slopes.items()]
    for title, dial, ceiling in (("End on this pitch", "pitch", 0.9), ("End on this pitch class", "pitch class", 0.9)):
        lines += ["", f"## {title} (best behaviour {ceiling:.0%})", "",
                  "| Last note | Tries by sorting | Ways in | Practice to 80% | Runs there | Tipping point at 80% | "
                  "Best tipping point | Bits off at 80% | Practice to 0.01 bits per choice |", "|" + "---|" * 9]
        lines += [f"| {r['rule']} | {show(r['tries'])} | {r['ways in']} | {show(r['practice'])} | {r['runs that reached the line']}/{REPEATS} | "
                  f"{show(r['tipping point at the line'])} | {show(r['best tipping point'])} | "
                  f"{r['bits from the exact answer at the line']:.2f} | {show(r['practice to 0.01 bits per choice'])} |"
                  for r in pick(dial, ceiling)]
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(round(time.time() - began), "s")


if __name__ == "__main__":
    main()
