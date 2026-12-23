"""The fast and the plain version of every rule must agree, melody by melody, rare rules included."""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from count_rule_rarity import BAR, RULES, TOTAL, WINDOW_BARS, fast_rules, plain_rules, to_events  # noqa: E402

SYMBOLS = ["N1", "N2", "N4", "N6", "N8", "N16", "R2", "R4", "R8"]


def random_bar(rng):
    bar, t = [], 0
    while t < BAR:
        tok = rng.choice([s for s in SYMBOLS if t + int(s[1:]) <= BAR])
        bar.append((tok, rng.choice([60, 62, 64, 65, 66, 67, 72, 74]) if tok[0] == "N" else None))
        t += int(tok[1:])
    return bar


def planted_melody(rng):
    """Random bars; some melodies get bar 1, its rhythm, or bars 1-2 again later, an arch, or a long final C."""
    bars = [random_bar(rng) for _ in range(WINDOW_BARS)]
    kind = rng.randrange(6)
    if kind == 1:
        bars[rng.randrange(1, 8)] = list(bars[0])
    elif kind == 2:
        k = rng.randrange(1, 7)                    # k = 1 overlaps the opening, so it must not count by itself
        bars[k:k + 2] = [list(b) for b in bars[:2]]
    elif kind == 3:
        bars[rng.randrange(1, 8)] = [(tok, p and rng.choice([60, 62, 64])) for tok, p in bars[0]]
    elif kind == 4:
        peak = rng.randrange(8)
        bars = [[(tok, p and 70 - 2 * abs(i - peak)) for tok, p in b] for i, b in enumerate(bars)]
    elif kind == 5:
        bars[7] = [("N8", 62), ("N8", 60)]
    return [e for b in bars for e in b]


def test_fast_and_plain_rules_agree():
    rng = random.Random(1)
    melodies = [m for m in (planted_melody(rng) for _ in range(6000)) if any(p for _, p in m)]
    n = len(melodies)
    sym, pitch = np.full((n, TOTAL), -1, dtype=np.int16), np.zeros((n, TOTAL), dtype=np.int16)
    note = np.zeros((n, TOTAL), dtype=bool)
    expected = {k: [] for k in RULES}
    for i, m in enumerate(melodies):
        events = to_events([tok for tok, _ in m], [p for _, p in m if p is not None])
        for t, tok, p in events:
            sym[i, t], note[i, t], pitch[i, t] = SYMBOLS.index(tok), p is not None, p or 0
        for k, met in plain_rules(events).items():
            expected[k].append(met)
    last = [m[-1][0] for m in melodies]
    fast = fast_rules(sym, note, pitch, np.array([int(x[1:]) for x in last]), np.array([x[0] == "N" for x in last]))
    for k in RULES:
        assert fast[k].tolist() == expected[k], k
        assert k == "singable ending" or sum(expected[k]) > 50, f"{k} hardly occurs in this test"
