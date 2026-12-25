"""The compiled learner is the module's learner: same random numbers in, same Q values out."""
import math
import random
from collections import Counter

import numpy as np
import pytest

from markov_music.fast_practice import FastPitchLearner, LastNoteRule, PitchTables, strength_for
from markov_music.mdp import SoftQLearner, gap_to_exact, notes_done, pitch_agent
from markov_music.models import HigherOrderMC

SONGS = [[60, 62, 64, 62, 60, 67, 60], [64, 62, 60, 62, 61, 62, 60], [67, 64, 60, 60, 67, 62, 64]]
COUNTS = Counter({4: 2, 6: 1, 9: 1})


class Replay(random.Random):
    def __init__(self, values):
        super().__init__(0)
        self.values = iter(values)

    def random(self):
        return next(self.values)


def model():
    return HigherOrderMC(1).fit(SONGS, final=False)


def reward_for(targets, strength):
    return lambda state, a: strength if state[1] == 1 and a in targets else 0.0


@pytest.mark.parametrize("targets", [{60}, {61}])
def test_same_learner_as_the_module(targets):
    m = model()
    tables = PitchTables(m)
    strength = strength_for(tables, COUNTS, targets, 0.9)
    rule = LastNoteRule(tables, COUNTS, targets, strength)
    rng = np.random.default_rng(1)
    notes = rng.choice(rule.lengths, size=3000, p=rule.share[rule.lengths])
    uniforms = rng.random(int(notes.sum()))
    fast = FastPitchLearner(rule)
    fast.practise(notes, uniforms)

    exact = pitch_agent(m, reward_for(targets, strength))
    slow, replay = SoftQLearner(exact), Replay(uniforms)
    for n in notes:
        slow.practise((m.initial_state(), int(n)), lambda s, a, i: (m.next_state(s[0], a), s[1] - 1), replay)
    contexts = [m.initial_state()] + sorted(c for c in m.table if c != m.initial_state())
    for (context, left), qs in slow.q.items():
        row = contexts.index(context)
        for a, value in qs.items():
            j = list(tables.pitch[row]).index(a)
            assert fast.q[left, row, j] == pytest.approx(value, abs=1e-9)
            assert fast.visits[left, row, j] == slow.visits[(context, left), a]

    gap = gap_to_exact(slow, exact, [((m.initial_state(), n), c) for n, c in COUNTS.items()], notes_done)
    assert rule.measure(fast.w)[1] == pytest.approx(gap["bits per piece"], abs=1e-9)


def test_strength_gives_the_asked_ceiling_and_luck_is_the_baseline():
    m = model()
    tables = PitchTables(m)
    for targets in ({60}, {61}, {60, 67}):
        s = strength_for(tables, COUNTS, targets, 0.9)
        assert LastNoteRule(tables, COUNTS, targets, s).ceiling() == pytest.approx(0.9, abs=1e-9)
    dist = Counter()                                  # by hand: all paths of the chain
    for n, c in COUNTS.items():
        here = {m.initial_state(): c / 4}
        for _ in range(n):
            new = Counter()
            for s, p in here.items():
                for a, q in m.dist(s).items():
                    new[m.next_state(s, a)] += p * q
            here = new
        for (a,), p in here.items():
            dist[a] += p
    assert math.isclose(LastNoteRule(tables, COUNTS, {61}, 0.0).luck(), dist[61], rel_tol=1e-9)
