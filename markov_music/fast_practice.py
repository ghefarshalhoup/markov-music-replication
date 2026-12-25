"""Soft Q-learning for the pitch agent, compiled, so that many rules can be practised millions of times.

The same learner as markov_music.mdp.SoftQLearner on pitch_agent, for rules about the last note:
Q starts at 0, behaviour pi(a|s) ~ p(a|s) exp(Q(s, a)), target reward + V(next), step 1 / visits^power.
Given the same random numbers it makes the same pieces and the same Q values (tests/test_rarity_dial.py).

The pitch chain has no dead ends (every pitch of the training songs is followed by another one somewhere),
so the learner's "no way to finish" case never arises; PitchTables checks this.

States are (row of the chain's table, notes left); row 0 is the start of a piece.
"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np
from numba import njit

from .models import HigherOrderMC


class PitchTables:
    """The n = 1 pitch chain as arrays: probs[row, option], pitch[row, option], following[row, option]."""

    def __init__(self, model: HigherOrderMC):
        assert model.order == 1
        start = model.initial_state()
        contexts = [start] + sorted(c for c in model.table if c != start)
        row = {c: i for i, c in enumerate(contexts)}
        width = max(len(d) for d in model.table.values())
        self.size = np.array([len(model.table[c]) for c in contexts])
        self.probs = np.zeros((len(contexts), width))
        self.pitch = np.full((len(contexts), width), -1)
        self.following = np.zeros((len(contexts), width), dtype=np.int64)
        for c, i in row.items():
            for j, (a, p) in enumerate(model.table[c].items()):
                self.probs[i, j], self.pitch[i, j] = p, a
                self.following[i, j] = row[model.next_state(c, a)]      # a KeyError here is a dead end

    def hits(self, targets: set[int]) -> np.ndarray:
        """Which options end the piece as the rule asks, if the piece ends there."""
        return np.isin(self.pitch, sorted(targets)) & (self.pitch >= 0)


@njit(cache=True)
def _practise(size, probs, following, hits, strength, steps, q, w, totals, v, visits, notes, uniforms):
    """One piece per entry of notes. q, w = p exp(q), totals = sum of w, v = log(totals) and visits are updated
    in place. steps[n] is the step size at the n-th visit."""
    k = 0
    for n in notes:
        s = 0
        for left in range(n, 0, -1):
            goal, reached, a = uniforms[k] * totals[left, s], 0.0, 0
            k += 1
            while a < size[s] - 1:
                reached += w[left, s, a]
                if reached > goal:
                    break
                a += 1
            s2 = following[s, a]
            target = (strength if hits[s, a] else 0.0) if left == 1 else v[left - 1, s2]
            visits[left, s, a] += 1
            q[left, s, a] += (target - q[left, s, a]) * steps[visits[left, s, a]]
            w[left, s, a] = probs[s, a] * math.exp(q[left, s, a])
            total = 0.0
            for b in range(size[s]):
                total += w[left, s, b]
            totals[left, s] = total
            v[left, s] = math.log(total)
            s = s2


@njit(cache=True)
def _measure(size, following, hits, w, w_exact, share):
    """Exactly, for pieces of n notes with chance share[n]: how often the behaviour w follows the rule, and
    KL(exact || w) in bits per piece over the states the exact behaviour visits."""
    S = len(size)
    here, exact = np.zeros(S), np.zeros(S)
    rate = bits = 0.0
    for left in range(len(share) - 1, 0, -1):
        here[0] += share[left]
        exact[0] += share[left]
        new, new_exact = np.zeros(S), np.zeros(S)
        for s in range(S):
            if here[s] == 0 and exact[s] == 0:
                continue
            total = total_exact = 0.0
            for a in range(size[s]):
                total += w[left, s, a]
                total_exact += w_exact[left, s, a]
            for a in range(size[s]):
                p, e = w[left, s, a] / total, w_exact[left, s, a] / total_exact
                if left == 1 and hits[s, a]:
                    rate += here[s] * p
                new[following[s, a]] += here[s] * p
                new_exact[following[s, a]] += exact[s] * e
                if exact[s] > 0 and e > 0:
                    bits += exact[s] * e * math.log2(e / p)
        here, exact = new, new_exact
    return rate, bits


class LastNoteRule:
    """A rule "end on one of these pitches" at one strength, with its exact best behaviour."""

    def __init__(self, tables: PitchTables, note_counts: Counter, targets: set[int], strength: float):
        self.tables, self.strength, self.hits = tables, strength, tables.hits(targets)
        self.lengths = np.array(sorted(note_counts))
        counts = np.array([note_counts[n] for n in self.lengths])
        self.share = np.zeros(self.lengths[-1] + 1)
        self.share[self.lengths] = counts / counts.sum()
        self.mean_notes = float((self.lengths * counts).sum() / counts.sum())
        self.start = np.tile(tables.probs, (len(self.share), 1, 1))              # Q = 0: the plain baseline
        self.exact = self.start.copy()
        self.exact[1] *= np.exp(strength * self.hits)
        for left in range(2, len(self.share)):
            future = self.exact[left - 1].sum(1)
            self.exact[left] *= future[tables.following]

    def measure(self, w: np.ndarray) -> tuple[float, float]:
        return _measure(self.tables.size, self.tables.following, self.hits, w, self.exact, self.share)

    def luck(self) -> float:
        return self.measure(self.start)[0]

    def ceiling(self) -> float:
        """How often the exact best behaviour follows the rule at this strength."""
        return self.measure(self.exact)[0]


class FastPitchLearner:
    def __init__(self, rule: LastNoteRule, power: float = 0.7):
        self.rule, self.power = rule, power
        self.w = rule.start.copy()
        self.q = np.zeros_like(self.w)
        self.visits = np.zeros(self.w.shape, dtype=np.int64)
        self.totals = self.w.sum(2)
        self.v = np.zeros(self.w.shape[:2])
        self.steps = np.zeros(1)

    def practise(self, notes: np.ndarray, uniforms: np.ndarray) -> None:
        t = self.rule.tables
        most = int(self.visits.max()) + len(notes) + 1            # a state is met at most once per piece
        if most > len(self.steps):
            self.steps = np.maximum(np.arange(2 * most), 1) ** -self.power
        assert len(uniforms) == notes.sum()
        _practise(t.size, t.probs, t.following, self.rule.hits, self.rule.strength, self.steps,
                  self.q, self.w, self.totals, self.v, self.visits, notes, uniforms)

    def practise_random(self, pieces: int, rng: np.random.Generator, chunk: int = 20_000) -> None:
        while pieces > 0:
            notes = rng.choice(self.rule.lengths, size=min(pieces, chunk), p=self.rule.share[self.rule.lengths])
            self.practise(notes, rng.random(int(notes.sum())))
            pieces -= len(notes)


def strength_for(tables: PitchTables, note_counts: Counter, targets: set[int], ceiling: float) -> float:
    """Strength at which the exact best behaviour follows the rule this often. For a rule on the finished
    piece the best behaviour is the baseline reweighted by exp(strength), so the odds are multiplied by it."""
    p = LastNoteRule(tables, note_counts, targets, 0.0).luck()
    strength = math.log(ceiling / (1 - ceiling) * (1 - p) / p)
    for _ in range(20):                      # exact per piece length; a few Newton steps for the mixture of lengths
        c = LastNoteRule(tables, note_counts, targets, strength).ceiling()
        strength += math.log(ceiling / (1 - ceiling) * (1 - c) / c)
    return strength
