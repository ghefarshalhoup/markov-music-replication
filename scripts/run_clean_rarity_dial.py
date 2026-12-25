"""Added after the results of run_rarity_dial.py: a dial on which only the luck changes.

In the chain, rare notes also have fewer notes leading to them ("ways in"), so the first dial turns two things
at once. Here one target note keeps all its ways in, and its probability is scaled in every one of them (the
other options share the rest in their old proportions) until luck has the wanted value. Same learner, finish
line and 90% best behaviour. Writes results/rarity_dial/clean_dial.json.

    python -I scripts/run_clean_rarity_dial.py
"""
from __future__ import annotations

import copy
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_rarity_dial as dial  # noqa: E402
import numpy as np  # noqa: E402
from markov_music.fast_practice import FastPitchLearner, LastNoteRule, strength_for  # noqa: E402

TARGETS = {"C5": 72, "C4": 60, "F5": 77, "C3": 48, "C#4": 61}      # 15, 13, 9, 4 and 1 ways in
TRIES = (10, 30, 100, 300, 1000, 3000, 10000)
REPEATS = 20
WORLD = {}


def scaled(tables, target, factor):
    t = copy.copy(tables)
    t.probs = tables.probs.copy()
    t.probs[tables.pitch == target] *= factor
    t.probs /= t.probs.sum(1, keepdims=True)
    return t


def with_tries(tables, note_counts, target, tries):
    low, high = -20.0, 20.0
    for _ in range(60):
        mid = (low + high) / 2
        t = scaled(tables, target, math.exp(mid))
        low, high = (mid, high) if LastNoteRule(t, note_counts, {target}, 0.0).luck() < 1 / tries else (low, mid)
    return t if abs(LastNoteRule(t, note_counts, {target}, 0.0).luck() * tries - 1) < 1e-6 else None


def one_run(job):
    name, tries, repeat, tables, strength = job
    rule = LastNoteRule(tables, WORLD["note_counts"], {TARGETS[name]}, strength)
    learner, rng = FastPitchLearner(rule), np.random.default_rng([dial.SEED + 1, TARGETS[name], tries, repeat])
    rates, done = [], 0
    for pieces in dial.CHECKS:
        learner.practise_random(pieces - done, rng)
        done = pieces
        rates.append(rule.measure(learner.w)[0])
        if dial.first_held(rates) is not None:
            return name, tries, dial.CHECKS[dial.first_held(rates)]
    return name, tries, None


def main():
    began = time.time()
    tables, note_counts = dial.world()
    WORLD["note_counts"] = note_counts
    jobs, rows = [], {}
    for name, target in TARGETS.items():
        for tries in TRIES:
            t = with_tries(tables, note_counts, target, tries)
            if t is None:                              # a note with few ways in cannot be made this common
                continue
            strength = strength_for(t, note_counts, {target}, 0.9)
            jobs += [(name, tries, k, t, strength) for k in range(REPEATS)]
            rows[name, tries] = {"rule": name, "tries": tries, "ways in": int(tables.hits({target}).any(1)[1:].sum()), "runs": []}
    jobs.sort(key=lambda j: -j[1])
    with Pool(4) as pool:
        for name, tries, line in pool.imap_unordered(one_run, jobs):
            rows[name, tries]["runs"].append(line)
    slopes = {}
    for name in TARGETS:
        mine = [r for (n, _), r in rows.items() if n == name]
        for r in mine:
            r["practice"] = dial.median(r["runs"])
        ok = [r for r in mine if math.isfinite(r["practice"])]
        x = [r["tries"] for r in ok]
        rng = np.random.default_rng(dial.SEED)         # resampling the runs of each setting
        boot = [dial.slope(x, [max(np.median(rng.choice([math.inf if v is None else v for v in r["runs"]], REPEATS)), 1) for r in ok])
                for _ in range(2000)]
        slopes[name] = {"slope": dial.slope(x, [r["practice"] for r in ok]), "ways in": mine[0]["ways in"],
                        "interval": [float(np.percentile(boot, q)) for q in (2.5, 97.5)], "settings": len(ok)}
        print(name, slopes[name], {r["tries"]: r["practice"] for r in mine}, flush=True)
    (dial.OUT / "clean_dial.json").write_text(json.dumps({"slopes": slopes, "rows": list(rows.values())}, indent=1), encoding="utf-8")
    print(round(time.time() - began), "s")


if __name__ == "__main__":
    main()
