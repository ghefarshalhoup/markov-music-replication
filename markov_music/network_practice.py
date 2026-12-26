"""A small neural network in place of the table: same melodies, rules, points and information.

The table of markov_music.memory_practice keeps a separate number for every state. Here a network with two
hidden layers works the numbers out from a description of the state, so what it learns in one state changes what
it does in similar ones. It only steers the baseline: behaviour pi(a|s) ~ p(a|s) exp(Q(s, a)), and Q starts at 0.

What it sees is exactly what the table's state holds, written as features: the last value (which one, its pitch
and pitch class), the clock, and the memory (the note to repeat; the lowest and highest note; the opening's rhythm
as 16 sixteenths and whether this bar matches so far).

Learning: play a batch of pieces, work out each choice's target from the end back (the same targets as the
table's backward version), take one Adam step on the squared error. Written out by hand and compiled, because the
network is small and the pieces are short; tests/test_network_dial.py checks the gradient.
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit

from .memory_practice import (BROKEN, DONE, ECHO, NEVER, OCTAVE, OPENING, RHYTHM, World, _base, _met, _pick, _points,
                              _remember)
from .theory import BAR

VALUES, CLOCKS, CLASSES, HEIGHTS = 40, 32, 12, 48           # sizes of the feature blocks
FEATURES = VALUES + CLOCKS + CLASSES + 2 + 2 * HEIGHTS + 40
MOST = 32                                                    # features on at once, at most


@njit(cache=True)
def _features(kind, mem, s, clock, total, height, info, idx, val):
    """The state as (feature, value) pairs; returns how many."""
    n = 0
    idx[n], val[n] = s, 1.0
    n += 1
    at = VALUES
    if kind == RHYTHM:
        t = total - clock
        idx[n], val[n] = at + t % BAR, 1.0
        idx[n + 1], val[n + 1] = at + 16 + t // BAR, 1.0
        n += 2
    else:
        idx[n], val[n] = at + min(clock, CLOCKS) - 1, 1.0
        n += 1
    at += CLOCKS
    if kind != RHYTHM and s > 0:
        idx[n], val[n] = at + height[s] % 12, 1.0
        idx[n + 1], val[n + 1] = at + CLASSES, height[s] / 12 - 2
        n += 2
    at += CLASSES
    idx[n], val[n] = at + 1, clock / total
    n += 1
    at += 2
    if mem == 0:
        return n
    if kind == ECHO:
        idx[n], val[n] = at + mem - 1, 1.0
        idx[n + 1], val[n + 1] = at + 2 * HEIGHTS, 1.0
        n += 2
    elif kind == OCTAVE:
        if mem == BROKEN:
            idx[n], val[n] = at + 2 * HEIGHTS, 1.0
            return n + 1
        low, high = (mem - 1) // 64, (mem - 1) % 64
        idx[n], val[n] = at + low, 1.0
        idx[n + 1], val[n + 1] = at + HEIGHTS + high, 1.0
        idx[n + 2], val[n + 2] = at + 2 * HEIGHTS + 1, low / 12 - 2
        idx[n + 3], val[n + 3] = at + 2 * HEIGHTS + 2, high / 12 - 2
        n += 4
    elif kind == RHYTHM:
        at += 2 * HEIGHTS
        if mem == DONE or mem == NEVER:
            idx[n], val[n] = at + mem - 1, 1.0
            return n + 1
        node, flag = (mem - OPENING) // 3, (mem - OPENING) % 3
        idx[n], val[n] = at + 2 + flag, 1.0
        n += 1
        while node > 0:                                      # where notes and rests start in the opening
            is_note = info[node, 4] > info[info[node, 0], 4]
            idx[n], val[n] = at + 5 + info[node, 2] + (0 if is_note else 16), 1.0
            n += 1
            node = info[node, 0]
    return n


@njit(cache=True, fastmath=True)
def _hidden(W1, b1, W2, b2, idx, val, n, h1, h2):
    H = len(b1)
    h1[:] = b1
    for j in range(n):
        x, row = val[j], W1[idx[j]]
        for i in range(H):
            h1[i] += x * row[i]
    h2[:] = b2
    for i in range(H):
        if h1[i] <= 0:
            h1[i] = 0
            continue
        x, row = h1[i], W2[i]
        for j in range(H):
            h2[j] += x * row[j]
    for j in range(H):
        if h2[j] < 0:
            h2[j] = 0


@njit(cache=True, fastmath=True)
def _dot(a, b):
    t = np.float32(0)
    for i in range(len(a)):
        t += a[i] * b[i]
    return t


@njit(cache=True)
def _steer(kind, boost, mem, s, clock, size, probs, following, mark, W3, b3, h2, scale, base, q, w):
    """Behaviour in this state: fills base, q and w = base exp(q); returns the sum of w."""
    _base(kind, boost, mem, s, clock, size, probs, mark, base)
    total = 0.0
    for a in range(size[s]):
        if base[a] > 0:
            out = following[s, a]
            q[a] = scale * (_dot(W3[out], h2) + b3[out])
            w[a] = base[a] * math.exp(q[a])
            total += w[a]
        else:
            q[a] = w[a] = 0.0
    return total


@njit(cache=True, fastmath=True)
def _add_gradient(W2, W3, idx, val, n, h1, h2, out, error, gW1, gb1, gW2, gb2, gW3, gb3, d1, d2):
    H = len(h1)
    gb3[out] += error
    for j in range(H):
        gW3[out, j] += error * h2[j]
        d2[j] = error * W3[out, j] if h2[j] > 0 else 0
        gb2[j] += d2[j]
    for i in range(H):
        d1[i] = 0
        if h1[i] > 0:
            x, row, g, t = h1[i], W2[i], gW2[i], np.float32(0)
            for j in range(H):
                g[j] += x * d2[j]
                t += row[j] * d2[j]
            d1[i] = t
        gb1[i] += d1[i]
    for k in range(n):
        x, g = val[k], gW1[idx[k]]
        for i in range(H):
            g[i] += x * d1[i]


@njit(cache=True, fastmath=True)
def _adam(p, g, m, v, rate, t):
    c1, c2 = 1 - 0.9 ** t, 1 - 0.999 ** t
    for i in range(len(p)):
        m[i] = 0.9 * m[i] + 0.1 * g[i]
        v[i] = 0.999 * v[i] + 0.001 * g[i] * g[i]
        p[i] -= rate * (m[i] / c1) / (math.sqrt(v[i] / c2) + 1e-8)
        g[i] = 0


def _split(flat, H, outs):
    """Views of one flat array: W1, b1, W2, b2, W3, b3."""
    parts, at = [], 0
    for shape in ((FEATURES, H), (H,), (H, H), (H,), (outs, H), (outs,)):
        n = int(np.prod(shape))
        parts.append(flat[at:at + n].reshape(shape))
        at += n
    return tuple(parts)


@njit(cache=True)
def _practise(kind, gap, boost, size, probs, following, cost, mark, child, info, used, height, strength, early, trace,
              net, grad, notes, uniforms, new_targets, targets):
    """Plays these pieces and adds up the gradient of the mean squared error / 2. Returns the error.
    With new_targets the targets are worked out and stored; otherwise the stored ones are used (gradient test)."""
    W1, b1, W2, b2, W3, b3 = net
    gW1, gb1, gW2, gb2, gW3, gb3 = grad
    H, longest, width = len(b1), int(notes.max()) + 1, probs.shape[2]
    idx, val = np.zeros((longest, MOST), dtype=np.int64), np.zeros((longest, MOST), dtype=np.float32)
    h1, h2 = np.zeros((longest, H), dtype=np.float32), np.zeros((longest, H), dtype=np.float32)
    d1, d2 = np.zeros(H, dtype=np.float32), np.zeros(H, dtype=np.float32)
    base, q, w = np.zeros(width), np.zeros(width), np.zeros(width)
    count, outs = np.zeros(longest, dtype=np.int64), np.zeros(longest, dtype=np.int64)
    chosen, value, points = np.zeros(longest), np.zeros(longest), np.zeros(longest)
    k, first, loss = 0, 0, 0.0
    share = 1.0 / notes.sum()
    for total in notes:
        s, mem, clock, n = 0, 0, total, 0
        while clock > 0:
            count[n] = _features(kind, mem, s, clock, total, height, info, idx[n], val[n])
            _hidden(W1, b1, W2, b2, idx[n], val[n], count[n], h1[n], h2[n])
            t = _steer(kind, boost, mem, s, clock, size, probs, following, mark, W3, b3, h2[n], strength, base, q, w)
            a = _pick(w, size[s], uniforms[k] * t)
            k += 1
            mem2 = _remember(kind, gap, mem, s, a, clock, total, following, cost, mark, child, info, used)
            clock2 = clock - cost[s, a]
            chosen[n], value[n], outs[n] = q[a], math.log(t), following[s, a]
            points[n] = _points(kind, early, clock2 == 0, mem, mem2, s, a, mark, strength)
            n += 1
            s, mem, clock = following[s, a], mem2, clock2
        ahead = 0.0
        for i in range(n - 1, -1, -1):
            if new_targets:
                targets[first + i] = points[i] + ahead
            target = targets[first + i]
            ahead = (1 - trace) * value[i] + trace * (target - (chosen[i] - value[i]))
            error = (chosen[i] - target) / strength
            loss += error * error / 2 * share
            _add_gradient(W2, W3, idx[i], val[i], count[i], h1[i], h2[i], outs[i], np.float32(error * share),
                          gW1, gb1, gW2, gb2, gW3, gb3, d1, d2)
        first += n
    return loss


@njit(cache=True)
def _play(kind, gap, boost, size, probs, following, cost, mark, child, info, used, height, strength, net, notes, uniforms, pieces):
    """Pieces without learning: is the rule met, log(behaviour / baseline); pieces[i] gets the values played."""
    W1, b1, W2, b2, W3, b3 = net
    H, width = len(b1), probs.shape[2]
    idx, val = np.zeros(MOST, dtype=np.int64), np.zeros(MOST, dtype=np.float32)
    h1, h2 = np.zeros(H, dtype=np.float32), np.zeros(H, dtype=np.float32)
    base, q, w = np.zeros(width), np.zeros(width), np.zeros(width)
    met, moved = np.zeros(len(notes)), np.zeros(len(notes))
    k = 0
    for piece, total in enumerate(notes):
        s, mem, clock, n = 0, 0, total, 0
        while clock > 0:
            count = _features(kind, mem, s, clock, total, height, info, idx, val)
            _hidden(W1, b1, W2, b2, idx, val, count, h1, h2)
            t = _steer(kind, boost, mem, s, clock, size, probs, following, mark, W3, b3, h2, strength, base, q, w)
            a = _pick(w, size[s], uniforms[k] * t)
            k += 1
            moved[piece] += q[a] - math.log(t)
            mem2 = _remember(kind, gap, mem, s, a, clock, total, following, cost, mark, child, info, used)
            clock2 = clock - cost[s, a]
            if clock2 == 0 and _met(kind, mem, mem2, s, a, mark):
                met[piece] = 1.0
            s, mem, clock = following[s, a], mem2, clock2
            if pieces.shape[0] > 0:
                pieces[piece, n] = s
            n += 1
    return met, moved


class NetworkLearner:
    def __init__(self, world: World, strength: float, heights: np.ndarray, rate: float = 1e-3, trace: float = 0.0, early: bool = False,
                 hidden: int = 64, batch: int = 32, seed: int = 0, max_openings: int = 1_000_000):
        """heights[context]: semitones of each pitch (unused for rhythm)."""
        self.world, self.strength, self.rate, self.trace, self.early, self.batch = world, strength, rate, trace, early, batch
        outs, rng = len(world.size), np.random.default_rng(seed)
        assert outs <= VALUES
        parameters = FEATURES * hidden + hidden + hidden * hidden + hidden + outs * hidden + outs
        self.flat, self.grad, self.m, self.v = (np.zeros(parameters, dtype=np.float32) for _ in range(4))
        self.net, self.g = _split(self.flat, hidden, outs), _split(self.grad, hidden, outs)
        self.net[0][:] = rng.normal(0, 1 / math.sqrt(4), (FEATURES, hidden))      # about 4 to 8 features are on
        self.net[2][:] = rng.normal(0, math.sqrt(2 / hidden), (hidden, hidden))   # the last layer stays 0: the baseline
        openings = max_openings if world.kind == RHYTHM else 1
        self.child, self.info = np.zeros((openings, outs), dtype=np.int32), np.zeros((openings, 5), dtype=np.int64)
        self.used, self.steps, self.pieces = np.ones(1, dtype=np.int64), 0, 0
        w = world
        self.fixed = (w.kind, w.gap, w.boost, w.size, w.probs, w.following, w.cost, w.mark, self.child, self.info, self.used,
                      heights.astype(np.int64))

    def gradient(self, notes, uniforms, targets=None):
        """Adds the gradient for these pieces to self.grad; returns (error, targets)."""
        new = targets is None
        if new:
            targets = np.zeros(int(notes.sum()))
        return _practise(*self.fixed, self.strength, self.early, self.trace, self.net, self.g, notes, uniforms, new, targets), targets

    def practise_random(self, pieces: int, rng: np.random.Generator) -> bool:
        while pieces > 0:
            notes = rng.choice(self.world.starts, size=min(pieces, self.batch), p=self.world.share)
            self.gradient(notes, rng.random(int(notes.sum())))
            self.steps += 1
            _adam(self.flat, self.grad, self.m, self.v, self.rate, self.steps)
            pieces -= len(notes)
            self.pieces += len(notes)
        return True

    def play(self, notes, uniforms, keep: bool = False):
        pieces = np.zeros((len(notes), int(notes.max())) if keep else (0, 0), dtype=np.int64)
        met, moved = _play(*self.fixed, self.strength, self.net, notes, uniforms, pieces)
        return (met, moved, pieces) if keep else (met, moved)

    def measure(self, pieces: int, rng: np.random.Generator) -> tuple[float, float]:
        notes = rng.choice(self.world.starts, size=pieces, p=self.world.share)
        met, moved = self.play(notes, rng.random(int(notes.sum())))
        return float(met.mean()), float(moved.mean())
