"""Pilot for a thesis idea: how much do real melodies repeat themselves, and what happens to the
baseline's melodies when bars are made to come back?

A bar counts as a repeat if it matches ANY earlier bar of the same 8-bar excerpt. Three strictnesses:
  same      same onsets, same pitches
  moved     same onsets, same steps between notes (includes "same")
  rhythm    same onsets (includes the other two)
Only bars with at least 3 notes count, as in the rule-rarity count.

Writes results/pilot_repetition/results.json. Needs POP909, see data/README.md.
    python -I scripts/pilot_repetition.py
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from markov_music.baseline import CopyIndex, fit_chains, generate_melody, piece_features, view  # noqa: E402
from markov_music.pop909 import WINDOW_BARS, Melody, Vocabulary, draw_sample, load_pool, to_events, token_length, tonic_shift  # noqa: E402
from markov_music.musicxml_io import write_midi  # noqa: E402
from markov_music.theory import BAR  # noqa: E402

OUT = ROOT / "results" / "pilot_repetition"
MIN_NOTES, PIECES, COPY_PIECES = 3, 1000, 200
KINDS = ("same", "moved", "rhythm")
FORMS = {0: {}, 1: {4: 0}, 2: {4: 0, 5: 1}, 3: {4: 0, 5: 1, 6: 2}, 4: {4: 0, 5: 1, 6: 2, 7: 3}}   # bar: copied from
FEATURES = ("notes", "distinct pitches", "pitch range", "mean step size", "rests", "silent sixteenths")


def signature(bar, kind):
    onsets = tuple(o for o, _ in bar)
    pitches = tuple(p for _, p in bar)
    if kind == "same":
        return onsets, pitches
    if kind == "moved":
        return onsets, tuple(b - a for a, b in zip(pitches, pitches[1:]))
    return onsets


def repeats(bars, kind):
    """(bars that could repeat, bars that do, distance back to the nearest match)"""
    could, did, lags = 0, 0, []
    for i, bar in enumerate(bars):
        if i == 0 or len(bar) < MIN_NOTES:
            continue
        could += 1
        back = [i - j for j in range(i) if len(bars[j]) >= MIN_NOTES and signature(bars[j], kind) == signature(bar, kind)]
        if back:
            did += 1
            lags.append(min(back))
    return could, did, lags


def melody_bars(m: Melody):
    bars, t, pitches = [[] for _ in range(WINDOW_BARS)], 0, iter(m.pitches)
    for token in m.tokens:
        if token[0] == "N":
            bars[t // BAR].append((t % BAR, next(pitches)))
        t += token_length(token)
    return bars


def repeat_summary(pieces):
    out = {}
    for kind in KINDS:
        rows = [repeats(b, kind) for b in pieces]
        lags = Counter(l for r in rows for l in r[2])
        out[kind] = {"share_of_bars": sum(r[1] for r in rows) / sum(r[0] for r in rows),
                     "pieces_with_any": mean(r[1] > 0 for r in rows),
                     "nearest_match_bars_back": {k: lags[k] / max(1, sum(lags.values())) for k in range(1, 8)}}
    return out


def windows(song):
    """The module's excerpts: (notes, start bar line)."""
    lines = song.bar_lines
    for a, b in zip(lines[::WINDOW_BARS], lines[WINDOW_BARS::WINDOW_BARS]):
        notes = [n for n in song.notes if a <= n[1] < b]
        if b - a == WINDOW_BARS * BAR and len(notes) >= 8:
            yield notes, a


def token_bars(m):
    bars, t = [[] for _ in range(WINDOW_BARS)], 0
    for token in m.tokens:
        bars[t // BAR].append(token)
        t += token_length(token)
        assert (t - 1) // BAR == (t - token_length(token)) // BAR      # nothing crosses a bar line
    return bars


def with_repeats(m, form, kind, step, rng):
    """The same rhythm material, with some bars brought back. Free bars walk the baseline's pitch chain on
    from the note before them."""
    rhythm = token_bars(m)
    tokens, pitches, by_bar, seams = [], [], [], []
    for i in range(WINDOW_BARS):
        source = form.get(i)
        toks = rhythm[i] if source is None else rhythm[source]
        rhythm[i] = toks
        n = sum(t[0] == "N" for t in toks)
        if source is not None and kind == "same":
            new = list(by_bar[source])
        else:
            new = []
            while len(new) < n:
                last = new[-1] if new else (pitches[-1] if pitches else None)
                if last is None:
                    new.append(m.pitches[0])
                else:
                    options = {p: c for p, c in step[last].items() if step.get(p)}      # never into a dead end
                    if source is not None and kind == "moved" and not new:              # stay on known pitches
                        moves = [p - by_bar[source][0] for p in by_bar[source]]
                        options = {p: c for p, c in options.items() if all(step.get(p + x) for x in moves)}
                        if not options:
                            new = list(by_bar[source])
                            break
                    new.append(rng.choices(list(options), list(options.values()))[0])
                if source is not None and kind == "moved" and len(new) == 1:
                    new = [new[0] + p - by_bar[source][0] for p in by_bar[source]]
        if pitches and new:
            seams.append(abs(new[0] - pitches[-1]))
        tokens += toks
        pitches += new
        by_bar.append(new)
    return Melody(m.name, tokens, pitches, [0] * len(pitches), m.tempo), seams


def auc(a, b):
    """How well one number separates two groups: 0.5 = not at all, 1 = perfectly (direction ignored)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    x = (a[:, None] > b).mean() + 0.5 * (a[:, None] == b).mean()
    return float(max(x, 1 - x))


def main():
    songs = {s.id: s for s in load_pool()}
    train_ids, _, test_ids = draw_sample(list(songs))
    vocabulary = Vocabulary.fit([songs[i] for i in train_ids])
    train = [vocabulary.encode(songs[i]) for i in train_ids]
    index = CopyIndex([view(m, "melody") for m in train])
    step = defaultdict(Counter)
    for m in train:
        for a, b in zip(m.pitches, m.pitches[1:]):
            step[a][b] += 1

    real_bars, real_melodies, per_song = {}, {}, {}
    for name, ids in (("training", train_ids), ("test", test_ids), ("all_335", list(songs))):
        real_bars[name], real_melodies[name] = [], []
        for i in ids:
            shift = tonic_shift(songs[i].keys[0][2])
            mine = []
            for notes, a in windows(songs[i]):
                bars = [[] for _ in range(WINDOW_BARS)]
                for n in notes:
                    bars[(n[1] - a) // BAR].append(((n[1] - a) % BAR, n[3] + shift))
                mine.append(bars)
                real_melodies[name].append(vocabulary.encode(songs[i], notes))
            real_bars[name] += mine
            if mine and name == "all_335":
                per_song[i] = repeat_summary(mine)["rhythm"]["share_of_bars"]

    # Chance level: each bar swapped for a random bar with as many notes from any training song.
    pool, shuffler = defaultdict(list), random.Random(1)
    for bars in real_bars["training"]:
        for bar in bars:
            pool[len(bar)].append(bar)
    shuffled = [[shuffler.choice(pool[len(bar)]) for bar in bars] for bars in real_bars["training"]]

    chains, rng = fit_chains(train, {"length": 1, "pitch": 1, "level": 1}), random.Random(20261229)
    base = []
    while len(base) < PIECES:
        m, _ = generate_melody(chains, rng, f"b{len(base)}")
        if m:
            base.append(m)

    out = {"real": {k: {"excerpts": len(v), **repeat_summary(v)} for k, v in real_bars.items()},
           "real_bars_shuffled_between_songs": repeat_summary(shuffled),
           "real_songs_rhythm_share_quartiles": [float(x) for x in np.percentile(list(per_song.values()), [5, 25, 50, 75, 95])],
           "baseline": {"pieces": len(base), **repeat_summary([melody_bars(m) for m in base])}, "conditions": {}}
    reference = [piece_features(m) for m in real_melodies["training"]]
    out["real"]["features"] = {f: mean(r[f] for r in reference) for f in FEATURES}

    def describe(pieces):
        rows = [piece_features(m) for m in pieces]
        return {"features": {f: mean(r[f] for r in rows) for f in FEATURES},
                "auc_vs_real": {f: auc([r[f] for r in rows], [r[f] for r in reference]) for f in FEATURES},
                "copied_share": mean(index.longest_run(view(m, "melody")) / max(1, len(m.pitches) - 1) for m in pieces[:COPY_PIECES]),
                "repeats": {k: v["share_of_bars"] for k, v in repeat_summary([melody_bars(m) for m in pieces]).items()}}

    out["conditions"]["module_baseline"] = describe(base)
    for dose, form in FORMS.items():
        for kind in KINDS if dose else ("same",):
            made = [with_repeats(m, form, kind, step, rng) for m in base]
            out["conditions"][f"{dose}_{kind}" if dose else "0"] = {
                **describe([m for m, _ in made]), "bar_line_step": mean(s for _, seams in made for s in seams)}
    OUT.mkdir(parents=True, exist_ok=True)
    # Listening examples: the first melody of the run, not picked by ear, in four versions.
    for name, (dose, kind) in {"1_no_repeats": (0, "same"), "2_rhythm_returns": (4, "rhythm"),
                               "3_shape_returns": (4, "moved"), "4_exact_return": (4, "same")}.items():
        m, _ = with_repeats(base[0], FORMS[dose], kind, step, random.Random(1))
        write_midi(OUT / f"{name}.mid", 90, {"Melody": to_events(m, vocabulary)})
    (OUT / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


main()
