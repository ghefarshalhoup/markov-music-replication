"""Network against table, as fixed in reports/network_dial_plan.md. Writes results/network_dial/.

    python -I scripts/run_network_dial.py tune      # tuning.json
    python -I scripts/run_network_dial.py test      # results.json and summary.md
"""
from __future__ import annotations

import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_memory_dial as memory  # noqa: E402
import numpy as np  # noqa: E402
from fit_rule_strengths import ORDERS  # noqa: E402
from markov_music.baseline import CopyIndex, fit_chains, grams, steps  # noqa: E402
from markov_music.memory_practice import (OCTAVE, RHYTHM, MemoryLearner, last_note_luck, pitch_world, sampled_luck,  # noqa: E402
                                          strength_and_best)
from markov_music.network_practice import NetworkLearner  # noqa: E402
from markov_music.pop909 import Vocabulary, draw_sample, load_pool  # noqa: E402

dial = memory.dial
OUT = dial.ROOT / "results" / "network_dial"
SEED = dial.SEED + 3
TRACES = (0.0, 0.9, 1.0)
SETTINGS = {"table": [{"power": p, "trace": t} for p in (0.5, 0.7, 0.9) for t in TRACES],
            "network": [{"rate": r, "trace": t} for r in (3e-4, 1e-3, 3e-3) for t in TRACES]}
TUNING_MAX, TUNING_RUNS, RUNS, KEPT = 300_000, 3, 10, 1000
SAVE = {("note 16 back", 30, False), ("within an octave", 40, True), ("opening rhythm returns", 29, True)}
RULES: list = []                                    # (name, asked tries, early, world, strength, best score, tries)
SHARED: dict = {}


def songs_and_heights():
    songs = {s.id: s for s in load_pool()}
    train_ids, _, _ = draw_sample(list(songs))
    vocabulary = Vocabulary.fit([songs[i] for i in train_ids])
    train = [vocabulary.encode(songs[i]) for i in train_ids]
    lengths = fit_chains(train, ORDERS).models["length"]
    start = lengths.initial_state()
    SHARED["tokens"] = [None] + [c[0] for c in sorted(c for c in lengths.table if c != start)]
    SHARED["train"] = train


def add(name, asked, early, world, luck):
    strength, best = strength_and_best(luck, world.share, 0.9)
    RULES.append((name, asked, early, world, strength, best, float(1 / (luck * world.share).sum())))


def heights_of(tables):
    pitches = sorted(set(tables.pitch[tables.pitch >= 0].tolist()))
    SHARED["pitches"] = [None] + pitches
    SHARED["heights"] = np.array([0] + [p - pitches[0] for p in pitches])
    return pitches


def tuning_rules():
    tables, note_counts = dial.world()
    pitches = heights_of(tables)
    own_group = np.vectorize(lambda p: pitches.index(p) if p >= 0 else -1)(tables.pitch)
    world = memory.echo_world(tables, note_counts, own_group, 6, 100)
    add("note 6 back", 100, False, world, last_note_luck(world))
    world = pitch_world(tables, note_counts, OCTAVE, tables.pitch - pitches[0], gap=16)
    luck = sampled_luck(world, 200_000, np.random.default_rng(SEED))
    for early in (False, True):
        add("within 16 semitones", 0, early, world, luck)


def test_rules():
    tables, _ = dial.world()
    heights_of(tables)
    memory.build()
    for what, world, strength, best, use_memory in memory.RULES:
        if what["part"] == "how long":
            RULES.append((f"note {what['gap']} back", what["asked"], False, world, strength, best, what["tries"]))
        elif what["part"] == "real rule" and use_memory:
            for early in (False, True):
                RULES.append((what["rule"], round(what["tries"]), early, world, strength, best, what["tries"]))


def make(kind, setting, rule, seed):
    _, _, early, world, strength, _, _ = rule
    if kind == "table":
        return MemoryLearner(world, strength, early=early, max_states=8_000_000 if world.kind == RHYTHM else 4_000_000, **setting)
    return NetworkLearner(world, strength, SHARED["heights"], early=early, seed=seed, **setting)


def one_run(job):
    index, kind, setting, repeat, most, stage = job
    rule = RULES[index]
    world, strength, best = rule[3:6]
    seeds = [SEED, stage, index, repeat]
    rng, play_rng = (np.random.default_rng(seeds + [k]) for k in (0, 1))
    learner = make(kind, setting, rule, repeat)
    warm = make(kind, setting, rule, 0)                              # compile before the clock starts
    warm.practise_random(64, np.random.default_rng(0))
    warm.measure(10, np.random.default_rng(0))
    del warm
    out = {"line": None, "rates": [], "seconds": []}
    done, seconds, bits = 0, 0.0, []
    for pieces in [c for c in memory.CHECKS if c < most] + [most]:
        began = time.process_time()
        fits = learner.practise_random(pieces - done, rng)
        seconds += time.process_time() - began
        if not fits:
            out["full"] = True
            break
        done = pieces
        rate, moved = learner.measure(memory.PLAYED, play_rng)
        out["rates"].append(rate)
        out["seconds"].append(seconds)
        bits.append((best - (strength * rate - moved)) / math.log(2))
        line = dial.first_held(out["rates"])
        if line is not None:
            out |= {"line": memory.CHECKS[line], "rate at line": out["rates"][line], "bits at line": bits[line],
                    "seconds at line": out["seconds"][line]}
            break
    out |= {"pieces made": done, "last rate": out["rates"][-1], "last bits": bits[-1]}
    notes = play_rng.choice(world.starts, size=5000, p=world.share)
    uniforms = play_rng.random(int(notes.sum()))
    began = time.process_time()
    met, _, pieces = learner.play(notes, uniforms, keep=True)
    out["seconds per melody"] = (time.process_time() - began) / 5000
    if stage == 1 and (rule[0], rule[1], rule[2]) in SAVE and repeat < 5 and out["line"] is not None:
        good = np.flatnonzero(met)[:KEPT]
        out["kept"] = [pieces[i][pieces[i] > 0].tolist() for i in good]
    return index, kind, setting, out


def run_all(jobs):
    """Rhythm tables need about 5 GB each, so at most two at a time; the rest four at a time."""
    big = [j for j in jobs if j[1] == "table" and RULES[j[0]][3].kind == RHYTHM]
    began, results = time.time(), []
    for part, workers in (([j for j in jobs if j not in big], 4), (big, 2)):
        with Pool(workers, maxtasksperchild=1 if part is big else 10) as pool:
            for n, result in enumerate(pool.imap_unordered(one_run, part), 1):
                results.append(result)
                if n % 20 == 0:
                    print(n, "of", len(part), round(time.time() - began), "s", flush=True)
    return results


def tune():
    songs_and_heights()
    tuning_rules()
    jobs = [(i, kind, s, k, TUNING_MAX, 0) for k in range(TUNING_RUNS) for i in range(len(RULES)) for kind in SETTINGS for s in SETTINGS[kind]]
    results = run_all(jobs)
    table = {}
    for kind, settings in SETTINGS.items():
        table[kind] = []
        for s in settings:
            practice = [[o["line"] for i, k, t, o in results if i == rule and k == kind and t == s] for rule in range(len(RULES))]
            score = float(np.mean([math.log10(p or 2 * TUNING_MAX) for ps in practice for p in ps]))
            table[kind].append({**s, "score": score, "practice": practice})
        table[kind].sort(key=lambda r: r["score"])
        for r in table[kind]:
            print(kind, r)
    best = {kind: {k: rows[0][k] for k in SETTINGS[kind][0]} for kind, rows in table.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tuning.json").write_text(json.dumps({"rules": [r[:3] for r in RULES], "best": best, "tried": table}, indent=1), encoding="utf-8")
    print(best)


def damage(name, sequences):
    """Variety and copying of melodies, on pitch steps or (rhythm rule) on lengths."""
    rng = np.random.default_rng(SEED)
    rhythm = name == "opening rhythm returns"
    names = SHARED["tokens"] if rhythm else SHARED["pitches"]
    seqs = [[names[s] for s in q] for q in sequences]
    index = SHARED["index", rhythm]
    unique = len({tuple(q) for q in seqs}) / len(seqs)
    if not rhythm:
        seqs = [steps(q) for q in seqs]
    sets = [set(grams(q, 4)) for q in seqs]
    pairs = [rng.choice(len(sets), 2, replace=False) for _ in range(2000)]
    return {"patterns shared by two melodies": float(np.mean([len(sets[a] & sets[b]) / max(len(sets[a] | sets[b]), 1) for a, b in pairs])),
            "unique melodies": unique,
            "longest stretch from a training song": float(np.mean([index.longest_run(q) for q in seqs])),
            "patterns found in training songs": float(np.mean([np.mean([g in index.grams for g in grams(q, 4)]) for q in seqs]))}


def sorted_melodies(world, n):
    learner, rng, kept = MemoryLearner(world, 0.0, max_states=2), np.random.default_rng(SEED + 9), []
    seconds = made = 0
    while len(kept) < n:
        notes = rng.choice(world.starts, size=20_000, p=world.share)
        uniforms = rng.random(int(notes.sum()))
        began = time.process_time()
        met, _, pieces = learner.play(notes, uniforms, keep=True)
        seconds, made = seconds + time.process_time() - began, made + 20_000
        kept += [pieces[i][pieces[i] > 0].tolist() for i in np.flatnonzero(met)]
    return kept[:n], seconds / made


def test():
    songs_and_heights()
    test_rules()
    best = json.loads((OUT / "tuning.json").read_text(encoding="utf-8"))["best"]
    jobs = [(i, kind, best[kind], k, memory.MAX, 1) for k in range(RUNS) for i in range(len(RULES)) for kind in SETTINGS]
    results = run_all(jobs)
    for rhythm in (False, True):
        SHARED["index", rhythm] = CopyIndex([m.tokens if rhythm else steps(m.pitches) for m in SHARED["train"]])
    old = json.loads((memory.OUT / "results.json").read_text(encoding="utf-8"))["rows"]
    old_early = json.loads((memory.OUT / "early_points.json").read_text(encoding="utf-8"))["rows"]
    rows, damages = [], []
    for i, (name, asked, early, world, strength, _, tries) in enumerate(RULES):
        melodies, sort_seconds = sorted_melodies(world, KEPT)
        row = {"rule": name, "asked": asked, "early": early, "tries": tries, "seconds per melody, baseline": sort_seconds}
        source = old_early if early else old
        row["untuned table"] = next(r["practice"] for r in source if r["memory"] and (
            r.get("rule") == name or (r["part"] == "how long" and f"note {r['gap']} back" == name and r["asked"] == asked)))
        saved = {}
        for kind in SETTINGS:
            outs = [o for j, k, _, o in results if j == i and k == kind]
            play = float(np.median([o["seconds per melody"] for o in outs]))
            tip = [None if o["line"] is None else o["line"] / (tries - 1 / o["rate at line"]) for o in outs]
            time_tip = []
            for o in outs:
                saves = tries * sort_seconds - play / o.get("rate at line", 0.8)
                time_tip.append(None if o["line"] is None or saves <= 0 else o["seconds at line"] / saves)
            row[kind] = {"practice": dial.median([o["line"] for o in outs]), "reached": sum(o["line"] is not None for o in outs),
                         "lines": [o["line"] for o in outs], "tipping point": dial.median(tip), "seconds": dial.median([o.get("seconds at line") for o in outs]),
                         "tipping point in time": dial.median(time_tip), "seconds per melody": play,
                         "bits at line": dial.median([o.get("bits at line") for o in outs]), "last rate": float(np.median([o["last rate"] for o in outs])),
                         "most pieces": max(o["pieces made"] for o in outs)}
            saved[kind] = [o["kept"] for o in outs if "kept" in o]
        rows.append(row)
        if (name, asked, early) in SAVE:
            damages.append({"rule": name, "who": "sorting", **damage(name, melodies)})
            for kind, runs in saved.items():
                if runs:
                    each = [damage(name, r) for r in runs]
                    damages.append({"rule": name, "who": kind, "runs": len(runs), "melodies per run": min(map(len, runs)),
                                    **{k: float(np.mean([e[k] for e in each])) for k in each[0]}})
    slopes, rng = {}, np.random.default_rng(SEED)
    for asked in (30, 300):
        mine = [r for r in rows if r["asked"] == asked and r["rule"].startswith("note") and r["rule"] != "note 1 back"]
        x = [int(r["rule"].split()[1]) for r in mine]
        for kind in SETTINGS:
            lines = [[math.inf if v is None else v for v in r[kind]["lines"]] for r in mine]
            y = [np.median(v) for v in lines]
            if np.isfinite(y).all():
                boot = [dial.slope(x, ys) for ys in ([np.median(rng.choice(v, RUNS)) for v in lines] for _ in range(2000)) if np.isfinite(ys).all()]
                slopes[f"{kind}, 1 in {asked}"] = {"slope": dial.slope(x, y), "interval": [float(np.percentile(boot, q)) for q in (2.5, 97.5)]}
    (OUT / "results.json").write_text(json.dumps({"settings": best, "slopes": slopes, "rows": rows, "damage": damages}, indent=1), encoding="utf-8")

    def show(v):
        return "not reached" if math.isinf(v) else f"{float(f'{v:.3g}'):,.0f}" if v >= 100 else f"{v:.3g}"
    text = ["# Network against table", "", "Plan: `reports/network_dial_plan.md`. Medians of 10 training runs (untuned table: 20).", "",
            f"Settings chosen by tuning: {best}", "", "| Slope of log(practice) on notes back (2 to 16) | Slope | 95% interval |", "|---|---|---|"]
    text += [f"| {k} | {s['slope']:.2f} | {s['interval'][0]:.2f} to {s['interval'][1]:.2f} |" for k, s in slopes.items()]
    text += ["", "| Rule | Tries | Untuned table | Tuned table | Network | Runs there (table, network) | Rate at the end (table, network) |", "|" + "---|" * 7]
    label = {id(r): f"{r['rule']}, 1 in {r['asked']}" + (", early points" if r["early"] else "") for r in rows}
    text += [f"| {label[id(r)]} | {show(r['tries'])} | {show(r['untuned table'])} | {show(r['table']['practice'])} | {show(r['network']['practice'])} | "
             f"{r['table']['reached']}, {r['network']['reached']} | {r['table']['last rate']:.2f}, {r['network']['last rate']:.2f} |" for r in rows]
    text += ["", "| Rule | Tipping point in melodies (table, network) | Practice seconds (table, network) | Tipping point in time (table, network) | "
             "Bits off at the line (table, network) |", "|" + "---|" * 5]
    text += [f"| {label[id(r)]} | " + " | ".join(", ".join(show(r[k][key]) for k in SETTINGS) for key in
                                                  ("tipping point", "seconds", "tipping point in time", "bits at line")) + " |" for r in rows]
    keys = [k for k in damages[0] if k not in ("rule", "who")]
    text += ["", "| Damage | Who | " + " | ".join(keys) + " |", "|" + "---|" * (2 + len(keys))]
    text += [f"| {d['rule']} | {d['who']} | " + " | ".join(f"{d[k]:.3f}" for k in keys) + " |" for d in damages]
    text += ["", "\"not reached\" for a tipping point in time also means: a good melody costs more time from the learner than from sorting."]
    (OUT / "summary.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    {"tune": tune, "test": test}[sys.argv[1]]()
