"""How often does the plain baseline meet a musical rule by luck?

Generates many 8-bar melodies with the n = 1 baseline (no rule points, no training) and counts how many
meet each rule. 1 / rate is the price of rejection sampling: melodies made per melody kept.

The rules are fixed below, before counting. Three checks:
  - rules with an exact answer (end on C, long ending, white keys, octave) are also calculated exactly,
    and the pitch half of the two "opening returns" rules is;
  - the repository's own generator and a separate, plain version of every rule are run on fewer pieces;
  - the same plain rules are measured on real 8-bar excerpts of the training songs, for comparison.

    python -I scripts/count_rule_rarity.py [--pieces 10000000] [--check 40000] [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from markov_music.baseline import fit_chains, generate_melody  # noqa: E402
from markov_music.mdp import pitch_agent, rhythm_agent, visits, time_used  # noqa: E402
from markov_music.pop909 import (WINDOW_BARS, Vocabulary, bar_windows, draw_sample, load_pool, note_tokens,  # noqa: E402
                                 tonic_shift, token_length)
from markov_music.theory import BAR  # noqa: E402

OUT = ROOT / "results" / "rule_rarity"
TOTAL = WINDOW_BARS * BAR
WHITE = (0, 2, 4, 5, 7, 9, 11)
BATCH = 50_000
SEED = 20261223

RULES = {
    "end on C": "the last note is a C",
    "end on a long note": "the last thing heard is a note of at least half a bar",
    "one highest note": "the highest note is played only once",
    "room to breathe": "at least one rest in bars 1-4 and one in bars 5-8",
    "white keys only": "every note belongs to C major",
    "within an octave": "highest and lowest note are at most 12 semitones apart",
    "opening rhythm returns": "the rhythm of bar 1 (3+ notes) comes back exactly in a later bar",
    "one arch": "the average pitch of the bars rises to one peak, then falls; the peak is not the first or last bar",
    "opening bar returns": "bar 1 (3+ notes) comes back exactly, notes and rhythm, in a later bar",
    "opening two bars return": "bars 1-2 (3+ notes each) come back exactly at bar 3 or later",
    "singable ending": "within an octave, white keys only, and ending on a long C",
}
WHOLE_SONG = ("end on C", "end on a long note")    # an excerpt has no real ending, so real songs are used whole


# --- the rules, plainly: one melody as [(start, token, pitch or None)] ----------------------------------

def plain_rules(events: list[tuple]) -> dict[str, bool]:
    notes = [(t, tok, p) for t, tok, p in events if p is not None]
    pitches = [p for *_, p in notes]
    rests = [t // BAR for t, _, p in events if p is None]
    bars = [[(t % BAR, tok, p) for t, tok, p in events if t // BAR == b] for b in range(WINDOW_BARS)]
    rhythm = [[(t, tok) for t, tok, _ in bar] for bar in bars]
    sung = [[p for *_, p in bar if p is not None] for bar in bars]
    means = [sum(b) / len(b) for b in sung if b]
    top = means.index(max(means))
    arch = 0 < top < len(means) - 1 and all((b > a) if i < top else (b < a) for i, (a, b) in enumerate(zip(means, means[1:])))
    full = [len(b) >= 3 for b in sung]
    last = events[-1]
    r = {"end on C": pitches[-1] % 12 == 0,
         "end on a long note": last[2] is not None and token_length(last[1]) >= 8,
         "one highest note": pitches.count(max(pitches)) == 1,
         "room to breathe": any(b < 4 for b in rests) and any(b >= 4 for b in rests),
         "white keys only": all(p % 12 in WHITE for p in pitches),
         "within an octave": max(pitches) - min(pitches) <= 12,
         "opening rhythm returns": full[0] and rhythm[0] in rhythm[1:],
         "one arch": arch,
         "opening bar returns": full[0] and bars[0] in bars[1:],
         "opening two bars return": full[0] and full[1] and any(bars[k:k + 2] == bars[:2] for k in range(2, WINDOW_BARS - 1))}
    r["singable ending"] = all(r[k] for k in ("within an octave", "white keys only", "end on C", "end on a long note"))
    return r


def to_events(tokens: list[str], pitches: list[int], start: int = 0) -> list[tuple]:
    out, t, it = [], start, iter(pitches)
    for tok in tokens:
        out.append((t, tok, next(it) if tok[0] == "N" else None))
        t += token_length(tok)
    return out


# --- fast sampling: the baseline's exact policy as tables, many melodies at once ------------------------

class Table:
    """An agent's policy as cumulative probabilities: row = state, column = choice."""

    def __init__(self, agent, starts: list):
        self.ids, rows, todo = {}, [], list(starts)
        for s in starts:
            self.ids[s] = len(self.ids)
        k = 0
        while k < len(todo):
            s = todo[k]
            k += 1
            row = []
            if not agent.is_end(s):
                for a, p in agent.policy(s).items():
                    n = agent.moves(s, a)[0][1]
                    if n not in self.ids:
                        self.ids[n] = len(self.ids)
                        todo.append(n)
                    row.append((a, p, self.ids[n]))
            rows.append(row)
        self.symbols = sorted({a for r in rows for a, *_ in r}, key=str)
        code = {a: i for i, a in enumerate(self.symbols)}
        width = max(map(len, rows))
        self.cdf = np.ones((len(rows), width), dtype=np.float64)
        self.choice = np.zeros((len(rows), width), dtype=np.int16)
        self.next = np.zeros((len(rows), width), dtype=np.int32)
        for i, r in enumerate(rows):
            if r:
                c = np.cumsum([p for _, p, _ in r])
                self.cdf[i, :len(r)] = c / c[-1]
                self.cdf[i, len(r) - 1:] = 1.0
                self.choice[i, :len(r)] = [code[a] for a, *_ in r]
                self.next[i, :len(r)] = [n for *_, n in r]

    def step(self, state: np.ndarray, rng) -> tuple[np.ndarray, np.ndarray]:
        j = (rng.random(len(state))[:, None] >= self.cdf[state]).sum(axis=1)
        return self.choice[state, j], self.next[state, j]


TABLES: dict = {}


def fast_batch(seed: int) -> tuple[np.ndarray, int, np.ndarray]:
    """One batch: melodies meeting each rule, number of melodies, and returns of the opening's rhythm."""
    rng = np.random.default_rng([SEED, seed])
    R, P, r_start, p_starts = TABLES["R"], TABLES["P"], TABLES["r_start"], TABLES["p_starts"]
    size = np.array([token_length(s) for s in R.symbols])
    is_note = np.array([s[0] == "N" for s in R.symbols])
    values = np.array(P.symbols, dtype=np.int16)
    n = BATCH
    sym = np.full((n, TOTAL), -1, dtype=np.int16)          # the length or rest that starts at each sixteenth
    state, t, live = np.full(n, r_start), np.zeros(n, dtype=np.int64), np.arange(n)
    last = np.zeros(n, dtype=np.int16)
    while len(live):
        a, nxt = R.step(state[live], rng)
        sym[live, t[live]] = a
        last[live] = a
        state[live] = nxt
        t[live] += size[a]
        live = live[t[live] < TOTAL]
    note = (sym >= 0) & is_note[sym]
    keep = note.any(axis=1)
    sym, note, last = sym[keep], note[keep], last[keep]
    n = len(sym)
    count = note.sum(axis=1)
    pitch = np.zeros((n, TOTAL), dtype=np.int16)           # 0 = no note starts here
    state = p_starts[count]
    for s in range(TOTAL):
        who = np.flatnonzero(note[:, s])
        if len(who):
            a, nxt = P.step(state[who], rng)
            pitch[who, s] = values[a]
            state[who] = nxt
    met = fast_rules(sym, note, pitch, size[last], is_note[last])
    return np.array([int(met[k].sum()) for k in RULES]), n, rhythm_returns(sym, note)


def rhythm_returns(sym, note) -> np.ndarray:
    """How often the opening's rhythm comes back, by [bars in the opening - 1, its notes, notes before the return]."""
    n = len(sym)
    bars = sym.reshape(n, WINDOW_BARS, BAR)
    per_bar = note.reshape(n, WINDOW_BARS, BAR).sum(axis=2)
    before = np.cumsum(per_bar, axis=1) - per_bar
    same, same2 = (bars == bars[:, :1]).all(axis=2), (bars == bars[:, 1:2]).all(axis=2)
    out = np.zeros((2, TOTAL + 1, TOTAL + 1), dtype=np.int64)
    for k in range(1, WINDOW_BARS):
        hit = same[:, k] & (per_bar[:, 0] >= 3)
        np.add.at(out[0], (per_bar[hit, 0], before[hit, k]), 1)
        if 2 <= k < WINDOW_BARS - 1:
            hit &= same2[:, k + 1] & (per_bar[:, 1] >= 3)
            np.add.at(out[1], (per_bar[hit, 0] + per_bar[hit, 1], before[hit, k]), 1)
    return out


def fast_rules(sym, note, pitch, last_size, last_is_note) -> dict[str, np.ndarray]:
    """The rules for many melodies at once. Each row is a melody, each column a sixteenth: sym is the length
    or rest that starts there (-1: none), note marks note starts, pitch is 0 where no note starts."""
    n = len(sym)
    final = pitch[np.arange(n), TOTAL - 1 - note[:, ::-1].argmax(axis=1)]
    high = pitch.max(axis=1)
    low = np.where(note, pitch, 999).min(axis=1)
    rest = (sym >= 0) & ~note
    half = TOTAL // 2
    bars_s, bars_p = sym.reshape(n, WINDOW_BARS, BAR), pitch.reshape(n, WINDOW_BARS, BAR)
    per_bar = note.reshape(n, WINDOW_BARS, BAR).sum(axis=2)
    same_r = (bars_s == bars_s[:, :1]).all(axis=2)
    same = same_r & (bars_p == bars_p[:, :1]).all(axis=2)                          # bar k equals bar 1
    same2 = ((bars_s == bars_s[:, 1:2]) & (bars_p == bars_p[:, 1:2])).all(axis=2)  # bar k equals bar 2
    full = per_bar >= 3
    total = bars_p.sum(axis=2, dtype=np.int64)
    phase = np.zeros(n, dtype=np.int8)                     # 0 nothing yet, 1 one bar, 2 rising, 3 falling, 9 broken
    ps, pc = np.zeros(n, dtype=np.int64), np.ones(n, dtype=np.int64)
    for b in range(WINDOW_BARS):                           # means compared as whole-number fractions
        has = per_bar[:, b] > 0
        diff = np.sign(total[:, b] * pc - ps * per_bar[:, b])
        new = np.where(phase == 0, 1, np.where((diff > 0) & (phase <= 2), 2, np.where((diff < 0) & ((phase == 2) | (phase == 3)), 3, 9)))
        phase = np.where(has, new, phase)
        ps, pc = np.where(has, total[:, b], ps), np.where(has, per_bar[:, b], pc)
    r = {"end on C": final % 12 == 0,
         "end on a long note": last_is_note & (last_size >= 8),
         "one highest note": (pitch == high[:, None]).sum(axis=1) == 1,
         "room to breathe": rest[:, :half].any(axis=1) & rest[:, half:].any(axis=1),
         "white keys only": (np.isin(pitch % 12, WHITE) | ~note).all(axis=1),
         "within an octave": high - low <= 12,
         "opening rhythm returns": full[:, 0] & same_r[:, 1:].any(axis=1),
         "one arch": phase == 3,
         "opening bar returns": full[:, 0] & same[:, 1:].any(axis=1),
         "opening two bars return": full[:, 0] & full[:, 1] & (same[:, 2:-1] & same2[:, 3:]).any(axis=1)}
    r["singable ending"] = r["within an octave"] & r["white keys only"] & r["end on C"] & r["end on a long note"]
    return r


# --- exact answers for the rules that have one ----------------------------------------------------------

def exact_rates(models: dict) -> dict[str, float]:
    """Rhythm: chance of the ending and of each number of notes. Pitch: chance that every note stays in an
    allowed set, averaged over the number of notes."""
    rhythm = rhythm_agent(models["length"])
    start = (models["length"].initial_state(), 0)
    long_end = 0.0
    by_count = {start: {0: 1.0}}                           # state -> {notes so far: probability}
    order = visits(rhythm, start, time_used)
    counts: dict[int, float] = {}
    for s in order:
        here = by_count.pop(s)
        if rhythm.is_end(s):
            for k, p in here.items():
                counts[k] = counts.get(k, 0.0) + p
            continue
        for a, q in rhythm.policy(s).items():
            nxt = rhythm.moves(s, a)[0][1]
            if a[0] == "N" and token_length(a) >= 8 and nxt[1] == TOTAL:
                long_end += q * sum(here.values())
            bucket = by_count.setdefault(nxt, {})
            for k, p in here.items():
                k2 = k + (a[0] == "N")
                bucket[k2] = bucket.get(k2, 0.0) + p * q
    none = counts.pop(0, 0.0)
    counts = {k: p / (1 - none) for k, p in counts.items()}
    model = models["pitch"]
    pitches = sorted({a for a in TABLES["P"].symbols})
    baseline = pitch_agent(model)
    init = model.initial_state()

    def stay(allowed, last=None) -> float:
        """P(every pitch in allowed, and the last one in `last`)."""
        memo = {}

        def w(state, left):
            if left == 0:
                return 1.0
            if (state, left) not in memo:
                memo[state, left] = sum(p * w(model.next_state(state, a), left - 1) for a, p in model.dist(state).items()
                                        if a in allowed and (left > 1 or last is None or a in last))
            return memo[state, left]
        return sum(p * w(init, k) / baseline.weight((init, k)) for k, p in counts.items())

    everything = set(pitches)
    lows = range(min(pitches), max(pitches) + 1)
    octave = sum(stay({p for p in pitches if lo <= p <= lo + 12}) - stay({p for p in pitches if lo < p <= lo + 12}) for lo in lows)
    return {"end on C": stay(everything, {p for p in pitches if p % 12 == 0}),
            "end on a long note": long_end / (1 - none),
            "white keys only": stay({p for p in pitches if p % 12 in WHITE}),
            "within an octave": octave}


def return_rates(model, returns: np.ndarray, n: int) -> dict[str, float]:
    """Expected returns of the opening per melody: rhythms counted, pitches calculated.

    m opening notes come back after j notes with chance  sum_{x, y} start(x) [Q^(m-1)](x, y) [T^(j-m+1)](y, x),
    where T holds the pitch chain's probabilities and Q their squares (the same steps are taken twice)."""
    pitches = TABLES["P"].symbols
    at = {p: i for i, p in enumerate(pitches)}
    init = model.initial_state()
    start, T = np.zeros(len(pitches)), np.zeros((len(pitches), len(pitches)))
    for a, p in model.dist(init).items():
        start[at[a]] = p
    seen, todo = {init}, [init]                            # n = 1: the state after a pitch depends on that pitch only
    while todo:
        s = todo.pop()
        for a in model.dist(s):
            nxt = model.next_state(s, a)
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
                for c, q in model.dist(nxt).items():
                    T[at[a], at[c]] = q
    assert np.allclose(T.sum(axis=1), 1) and np.isclose(start.sum(), 1)
    out = {}
    for i, name in enumerate(("opening bar returns", "opening two bars return")):
        total = 0.0
        for m, j in zip(*np.nonzero(returns[i])):
            again = np.linalg.matrix_power(T * T, m - 1) * np.linalg.matrix_power(T, j - m + 1).T
            total += returns[i, m, j] * float(start @ again.sum(axis=1))
        out[name] = total / n
    return out


# --- the slow check, and real songs ---------------------------------------------------------------------

def slow_batch(job: tuple[int, int]) -> np.ndarray:
    seed, n = job
    rng = random.Random(SEED + seed)
    counts = np.zeros(len(RULES), dtype=int)
    for i in range(n):
        m, _ = generate_melody(TABLES["chains"], rng, str(i))
        r = plain_rules(to_events(m.tokens, m.pitches))
        counts += [r[k] for k in RULES]
    return counts


def real_rates(songs: list, vocabulary: Vocabulary) -> tuple[dict, int]:
    """Training songs only: 8-bar excerpts, and whole songs for the two ending rules."""
    whole = [vocabulary.encode(s) for s in songs]
    ends = {"end on C": np.mean([m.pitches[-1] % 12 == 0 for m in whole]),
            "end on a long note": np.mean([token_length(m.tokens[-1]) >= 8 for m in whole])}
    found = []
    for s in songs:
        for notes in bar_windows(s):
            first = max(b for b in s.bar_lines[::WINDOW_BARS] if b <= notes[0][1])     # where bar_windows cut
            tokens = [vocabulary.snap(t) for t in note_tokens(notes)]
            starts = [n[1] - first for n in notes]
            shift, events, i = tonic_shift(s.keys[0][2]), [], 0
            for tok in tokens:                             # true start times, not sums of snapped lengths
                if tok[0] == "N":
                    events.append((starts[i], tok, notes[i][3] + shift))
                    end = starts[i] + notes[i][2] - notes[i][1]
                    i += 1
                else:
                    events.append((end, tok, None))
            found.append(plain_rules(events))
    rates = {k: float(np.mean([f[k] for f in found])) for k in RULES}
    rates.update({k: float(v) for k, v in ends.items()})
    del rates["singable ending"]                           # needs a real ending, which excerpts lack
    return rates, len(found)


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, mid - half), mid + half]


def tries(rate: float) -> str:
    x = 1 / rate
    return f"{x:.1f}" if x < 10 else f"{float(f'{x:.2g}'):,.0f}"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%" if x >= 0.01 else f"{100 * x:.2g}%"


def summary(r: dict) -> str:
    rows = sorted(RULES, key=lambda k: -r["rules"][k]["rate"])
    lines = ["# How rare are musical rules by luck?", "",
             f"{r['pieces']:,} melodies of 8 bars from the plain baseline (n = 1), with no training on any rule.",
             "\"Tries\" is the price of rejection sampling: melodies made for each one kept.", "",
             "| Rule | Met by luck | Tries per keeper (95% interval) | Real training songs |", "|---|---|---|---|"]
    for k in rows:
        x = r["rules"][k]
        real = f"{x['real']:.0%}" if x.get("real") is not None else "not measured"
        interval = f"{tries(x['ci95'][1])} to {tries(x['ci95'][0])}" if x["ci95"][0] > 0 else f"over {tries(x['ci95'][1])}"
        lines.append(f"| {k} | {pct(x['rate'])} | {tries(x['rate']) if x['rate'] else 'none found'} ({interval}) | {real} |")
    lines += ["", "## What each rule means", "", *[f"- **{k}**: {RULES[k]}." for k in rows], "",
              f"Real songs: {r['real_excerpts']} excerpts of 8 bars from the 80 training songs. The two ending rules use the ends of whole songs, "
              "because an excerpt has no real ending. Rests longer than the longest kept length are shortened, as in the baseline.", "",
              "## Checks", "", "| Rule | Fast count | Exact calculation | Repository's own generator "
              f"({r['check_pieces']:,} pieces) | Difference in standard errors |", "|---|---|---|---|---|"]
    for k in rows:
        x = r["rules"][k]
        exact = pct(x["exact"]) if "exact" in x else pct(x["calculated"]) + " *" if "calculated" in x else "-"
        lines.append(f"| {k} | {pct(x['rate'])} | {exact} | {pct(x['slow'])} | {x['z_slow']:+.1f} |")
    lines += ["", "\\* The rhythms are counted and the chance that the pitches repeat too is calculated, so rules too rare to count "
              "still get a number. For the two-bar rule this is the only estimate: about one melody in "
              f"{tries(r['rules']['opening two bars return']['calculated'])}.",
              "", "`tests/test_rule_rarity.py` also checks that the fast and the plain version of every rule agree melody by melody."]
    return "\n".join(lines) + "\n"


def main(pieces: int, check: int, workers: int) -> None:
    started = time.time()
    by_id = {s.id: s for s in load_pool()}
    train = [by_id[i] for i in draw_sample(list(by_id))[0]]
    vocabulary = Vocabulary.fit(train)
    chains = fit_chains([vocabulary.encode(s) for s in train], {"length": 1, "pitch": 1, "level": 1})
    r_start = (chains.models["length"].initial_state(), 0)
    starts = [(chains.models["pitch"].initial_state(), k) for k in range(1, TOTAL + 1)]
    R, P = Table(rhythm_agent(chains.models["length"]), [r_start]), Table(pitch_agent(chains.models["pitch"]), starts)
    p_starts = np.array([0] + [P.ids[s] for s in starts])
    TABLES.update(R=R, P=P, r_start=R.ids[r_start], p_starts=p_starts, chains=chains)
    real, n_real = real_rates(train, vocabulary)
    exact = exact_rates(chains.models)
    print(f"ready after {time.time() - started:.0f}s", flush=True)
    jobs = [(i, check // (4 * workers)) for i in range(4 * workers)]
    with Pool(workers) as pool:                            # forked workers share the tables
        fast = pool.imap_unordered(fast_batch, range(math.ceil(pieces / BATCH)))
        counts, n, returns = map(sum, zip(*fast))
        n_fast_done = time.time() - started
        slow = sum(pool.imap_unordered(slow_batch, jobs))
    n_slow = sum(k for _, k in jobs)
    calculated = return_rates(chains.models["pitch"], returns, n)
    rules = {}
    for i, k in enumerate(RULES):
        rate, s = counts[i] / n, slow[i] / n_slow
        se = math.sqrt(max(rate, 1 / n) * (1 - rate) / n_slow)
        rules[k] = {"meaning": RULES[k], "hits": int(counts[i]), "rate": float(rate), "ci95": wilson(int(counts[i]), n),
                    "slow": float(s), "z_slow": float((s - rate) / se), "real": real.get(k)}
        if k in exact:
            rules[k]["exact"] = exact[k]
            rules[k]["z_exact"] = float((rate - exact[k]) / math.sqrt(exact[k] * (1 - exact[k]) / n))
        if k in calculated:
            rules[k]["calculated"] = calculated[k]
    out = {"pieces": int(n), "check_pieces": n_slow, "real_excerpts": n_real, "seed": SEED, "rules": rules}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    (OUT / "summary.md").write_text(summary(out), encoding="utf-8")
    print(summary(out))
    print({k: round(v["hits"] / n / v["calculated"], 2) for k, v in rules.items() if "calculated" in v}, returns.sum(axis=(1, 2)))
    print({k: round(v["z_exact"], 1) for k, v in rules.items() if "z_exact" in v})
    print(f"counted by {n_fast_done:.0f}s, done in {time.time() - started:.0f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", type=int, default=10_000_000)
    ap.add_argument("--check", type=int, default=40_000)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    main(a.pieces, a.check, a.workers)
