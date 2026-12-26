"""The memory dial of reports/memory_dial_plan.md. Writes results/memory_dial/results.json and summary.md.

    python -I scripts/run_memory_dial.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_rarity_dial as dial  # noqa: E402
import numpy as np  # noqa: E402
from fit_rule_strengths import ORDERS  # noqa: E402
from markov_music.baseline import fit_chains  # noqa: E402
from markov_music.fast_practice import PitchTables  # noqa: E402
from markov_music.memory_practice import (ECHO, NOTE, OCTAVE, RHYTHM, MemoryLearner, last_note_luck, pitch_world,  # noqa: E402
                                          rhythm_world, sampled_luck, strength_and_best)
from markov_music.pop909 import WINDOW_BARS, Vocabulary, draw_sample, load_pool  # noqa: E402
from markov_music.theory import BAR  # noqa: E402
from run_clean_rarity_dial import TARGETS, with_tries  # noqa: E402

OUT = dial.ROOT / "results" / "memory_dial"
MAX = 3_000_000
CHECKS = sorted({round(100 * 1.2 ** i) for i in range(100) if 100 * 1.2 ** i < MAX} | {MAX})
PLAYED = 5000
REPEATS = 20
SEED = dial.SEED + 2
RULES: list = []                                 # (description, world, strength, best score, use memory)


def groups(tables: PitchTables, share: dict[int, float], k: int | None) -> np.ndarray:
    """Every pitch its own group, or k groups from low to high, about equally common."""
    pitches = sorted(share)
    below, group = 0.0, {}
    for p in pitches:
        group[p] = pitches.index(p) if k is None else min(int((below + share[p] / 2) * k), k - 1)
        below += share[p]
    return np.vectorize(lambda p: group.get(p, -1))(tables.pitch)


def echo_world(tables, note_counts, mark, gap, tries):
    low, high = -20.0, 20.0
    for _ in range(60):
        mid = (low + high) / 2
        world = pitch_world(tables, note_counts, ECHO, mark, gap, math.exp(mid))
        low, high = (mid, high) if (last_note_luck(world) * world.share).sum() < 1 / tries else (low, mid)
    return world


def build() -> None:
    tables, note_counts = dial.world()
    songs = {s.id: s for s in load_pool()}
    train_ids, _, _ = draw_sample(list(songs))
    vocabulary = Vocabulary.fit([songs[i] for i in train_ids])
    lengths = fit_chains([vocabulary.encode(songs[i]) for i in train_ids], ORDERS).models["length"]
    pitches = sorted(set(tables.pitch[tables.pitch >= 0].tolist()))
    share = {}
    for p in pitches:
        w = pitch_world(tables, note_counts, NOTE, tables.hits({p}))
        share[p] = float((last_note_luck(w) * w.share).sum())

    def add(what, world, luck, use_memory=True):
        strength, best = strength_and_best(luck, world.share, 0.9)
        tries = float(1 / (luck * world.share).sum())
        RULES.append(({**what, "tries": tries, "strength": strength, "memory": use_memory}, world, strength, best, use_memory))

    for tries in (30, 300):
        for gap in (1, 2, 4, 8, 16):
            world = echo_world(tables, note_counts, groups(tables, share, None), gap, tries)
            add({"part": "how long", "gap": gap, "groups": len(pitches), "asked": tries}, world, last_note_luck(world))
        for k in (2, 4, 8):
            world = echo_world(tables, note_counts, groups(tables, share, k), 8, tries)
            add({"part": "how much", "gap": 8, "groups": k, "asked": tries}, world, last_note_luck(world))
    rng = np.random.default_rng(SEED)
    octave = pitch_world(tables, note_counts, OCTAVE, tables.pitch - min(pitches))
    rhythm = rhythm_world(lengths, WINDOW_BARS * BAR)
    for name, world, pieces in (("within an octave", octave, 200_000), ("opening rhythm returns", rhythm, 4_000_000)):
        luck = sampled_luck(world, pieces, rng)
        for use_memory in (True, False):
            add({"part": "real rule", "rule": name}, world, luck, use_memory)
        tries = float(1 / (luck * world.share).sum())
        for note, target in TARGETS.items():
            t = with_tries(tables, note_counts, target, tries)
            if t is None:
                print("no twin:", note, tries)
                continue
            twin = pitch_world(t, note_counts, NOTE, t.hits({target}))
            add({"part": "twin", "rule": note, "twin of": name}, twin, last_note_luck(twin))


def one_run(job: tuple[int, int]) -> tuple:
    index, repeat = job
    what, world, strength, best, use_memory = RULES[index]
    learner = MemoryLearner(world, strength, use_memory=use_memory, max_states=8_000_000 if world.kind == RHYTHM else 4_000_000)
    rng, play_rng = (np.random.default_rng([SEED, index, repeat, k]) for k in (0, 1))
    rates, bits, done, full = [], [], 0, False
    for pieces in CHECKS:
        if not learner.practise_random(pieces - done, rng):
            full = True
            break
        done = pieces
        rate, moved = learner.measure(PLAYED, play_rng)
        rates.append(rate)
        bits.append((best - (strength * rate - moved)) / math.log(2))
        line = dial.first_held(rates)
        if line is not None:
            return index, {"line": CHECKS[line], "rate at line": rates[line], "bits at line": bits[line], "states": learner.states,
                           "rates": rates}
    return index, {"line": None, "full": full, "pieces made": learner.pieces, "states": learner.states, "rates": rates,
                   "last rate": rates[-1], "last bits": bits[-1]}


def fitted(rows: list[dict], x_key: str) -> dict | None:
    rows = [r for r in rows if math.isfinite(r["practice"])]
    if len(rows) < 2:
        return None
    x, rng = [r[x_key] for r in rows], np.random.default_rng(SEED)
    boot = []
    for _ in range(2000):
        y = [np.median(rng.choice([math.inf if q["line"] is None else q["line"] for q in r["runs"]], REPEATS)) for r in rows]
        if np.isfinite(y).all():
            boot.append(dial.slope(x, y))
    return {"slope": dial.slope(x, [r["practice"] for r in rows]), "interval": [float(np.percentile(boot, q)) for q in (2.5, 97.5)],
            "settings": len(rows)}


def main() -> None:
    began = time.time()
    build()
    runs: dict[int, list] = {i: [] for i in range(len(RULES))}
    big = [i for i, r in enumerate(RULES) if r[1].kind == RHYTHM and r[4]]
    small = [i for i in range(len(RULES)) if i not in big]
    for indexes, workers in ((small, 4), (big, 2)):                # the rhythm rule's tables need about 5 GB each
        with Pool(workers, maxtasksperchild=1 if indexes is big else 20) as pool:
            jobs = [(i, k) for k in range(REPEATS) for i in indexes]
            for n, (i, run) in enumerate(pool.imap_unordered(one_run, jobs), 1):
                runs[i].append(run)
                if n % 50 == 0 or indexes is big:
                    print(n, "of", len(jobs), round(time.time() - began), "s", flush=True)
    rows = []
    for i, (what, *_rest) in enumerate(RULES):
        rs = runs[i]
        row = dict(what, practice=dial.median([r["line"] for r in rs]), reached=sum(r["line"] is not None for r in rs),
                   states=float(np.median([r["states"] for r in rs])), runs=[{k: v for k, v in r.items() if k != "rates"} for r in rs])
        row["tipping point"] = dial.median([None if r["line"] is None else r["line"] / (what["tries"] - 1 / r["rate at line"]) for r in rs])
        row["bits at line"] = dial.median([r.get("bits at line") for r in rs])
        shortest = min(len(r["rates"]) for r in rs)
        row["mean rates"] = np.mean([r["rates"][:shortest] for r in rs], axis=0).tolist()
        rows.append(row)
    slopes = {}
    for tries in (30, 300):
        long = [r for r in rows if r["part"] == "how long" and r["asked"] == tries]
        much = [r for r in rows if r["part"] == "how much" and r["asked"] == tries] + [r for r in long if r["gap"] == 8]
        slopes[f"how long, gap 2 to 16, 1 in {tries}"] = fitted([r for r in long if r["gap"] > 1], "gap")
        slopes[f"how much, 2 to 37 groups, 1 in {tries}"] = fitted(much, "groups")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({"checks": CHECKS, "slopes": slopes, "rows": rows}, indent=1), encoding="utf-8")

    def show(x):
        return "not reached" if math.isinf(x) else f"{float(f'{x:.3g}'):,.0f}" if x >= 10 else f"{x:.1f}"
    lines = ["# Memory dial", "", "Plan: `reports/memory_dial_plan.md`. Medians of 20 training runs.", "",
             '**Two caveats.** The "how much" settings with 2 groups, and with 4 and 8 groups at 1 in 300, did not get the luck they were meant to have (see their tries), so their slopes above are not valid. The real rules were run again with earlier points: `early_points.json` and the report.', "",
             "| Slope of log(practice) | Slope | 95% interval | Settings |", "|---|---|---|---|"]
    lines += [f"| {k} | {s['slope']:.2f} | {s['interval'][0]:.2f} to {s['interval'][1]:.2f} | {s['settings']} |" if s else f"| {k} | - | - | - |"
              for k, s in slopes.items()]
    lines += ["", "| Rule | Tries by sorting | Practice to 80% | Runs there | Tipping point | Bits off at 80% | States |", "|" + "---|" * 7]
    for r in rows:
        name = {"how long": f"repeat the note {r.get('gap')} back", "how much": f"same group as the note 8 back, {r.get('groups')} groups",
                "twin": f"twin of \"{r.get('twin of')}\": end on {r.get('rule')}",
                "real rule": f"{r.get('rule')}{'' if r['memory'] else ', learner without memory'}"}[r["part"]]
        lines.append(f"| {name} | {show(r['tries'])} | {show(r['practice'])} | {r['reached']}/{REPEATS} | {show(r['tipping point'])} | "
                     f"{'-' if math.isinf(r['bits at line']) else format(r['bits at line'], '.2f')} | {show(r['states'])} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(round(time.time() - began), "s")


if __name__ == "__main__":
    main()
