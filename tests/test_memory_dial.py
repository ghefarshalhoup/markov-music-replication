"""The learner with memory is the module's learner on a state that holds the memory, written out plainly here."""
import math
import random
from collections import Counter

import numpy as np
import pytest

from markov_music.fast_practice import FastPitchLearner, LastNoteRule, PitchTables
from markov_music.mdp import Agent, SoftQLearner, rhythm_agent
from markov_music.memory_practice import (ECHO, NOTE, OCTAVE, MemoryLearner, last_note_luck, pitch_world, rhythm_world,
                                          sampled_luck, strength_and_best)
from markov_music.models import HigherOrderMC
from markov_music.pop909 import token_length

SONGS = [[60, 62, 64, 62, 60, 67, 60], [64, 62, 60, 62, 61, 75, 60], [67, 64, 60, 60, 67, 62, 64]]
RHYTHMS = [["N4", "N4", "N8", "N4", "N4", "N8", "N8", "R4", "N4"], ["N8", "N4", "N4", "N4", "R4", "N4", "N4"], ["R4", "N4", "N8", "N8", "N8"]]
COUNTS = Counter({6: 2, 7: 1, 9: 1})


class Replay(random.Random):
    def __init__(self, values):
        super().__init__(0)
        self.values = iter(values)

    def random(self):
        return next(self.values)


def pitch_agent_with_history(m, met, boosted=lambda history, a: 1.0):
    """The state holds the whole piece so far; summary() below merges the states the learner merges."""
    def data(state):
        history, left = state
        p = m.dist((history[-1],) if history else m.initial_state())
        p = {a: x * (boosted(history, a) if left == 1 else 1.0) for a, x in p.items()}
        return {a: x / sum(p.values()) for a, x in p.items()}
    return Agent(data, lambda s, a: [(1, (s[0] + (a,), s[1] - 1))], lambda s: s[1] == 0,
                 lambda s, a: STRENGTH if s[1] == 1 and met(s[0] + (a,)) else 0.0)


STRENGTH = 2.5


class Merged(SoftQLearner):
    """Q, visits and values are looked up by summary(state)."""
    def __init__(self, agent, summary):
        super().__init__(agent)
        self.summary = summary

    def _terms(self, state):
        qs = self.q.get(self.summary(state), {})
        return [(a, lp + qs.get(a, 0.0)) for a, lp, _ in self.options(state)]

    def update(self, state, action, nxt):
        reward = next(r for a, _, r in self.options(state) if a == action)
        key = self.summary(state)
        n = self.visits[key, action] = self.visits.get((key, action), 0) + 1
        qs = self.q.setdefault(key, {})
        old = qs.get(action, 0.0)
        qs[action] = old + (reward + self.value(nxt) - old) / n ** self.power


def compare(world, slow, start, pieces=1500, early=False):
    rng = np.random.default_rng(3)
    notes = rng.choice(world.starts, size=pieces, p=world.share)
    uniforms = rng.random(int(notes.sum()))
    fast = MemoryLearner(world, STRENGTH, max_states=50_000, max_openings=5_000, early=early)
    assert fast.practise(notes, uniforms)
    replay = Replay(uniforms)
    for n in notes:
        slow.practise(start(int(n)), lambda s, a, i: slow.agent.moves(s, a)[0][1], replay)
    assert fast.states == len(slow.q)
    mine = sorted(fast.q[fast.visits > 0])
    assert len(mine) == len(slow.visits)
    assert mine == pytest.approx(sorted(x for qs in slow.q.values() for x in qs.values()), abs=1e-9)
    assert max(map(abs, mine)) > 1                                         # it did meet the rule


def tables():
    m = HigherOrderMC(1).fit(SONGS, final=False)
    return m, PitchTables(m)


@pytest.mark.parametrize("gap", [1, 2, 4])
def test_echo(gap):
    m, t = tables()
    group = {60: 0, 61: 0, 62: 1, 64: 1, 67: 2, 75: 2}
    mark = np.vectorize(lambda p: group.get(p, -1))(t.pitch)
    world = pitch_world(t, COUNTS, ECHO, mark, gap, boost=0.3)
    agent = pitch_agent_with_history(m, lambda h: group[h[-1]] == group[h[-1 - gap]],
                                     lambda h, a: 0.3 if group[a] == group[h[-gap]] else 1.0)
    compare(world, Merged(agent, lambda s: (s[0][-1:], s[1], group[s[0][s[1] - gap - 1]] if s[1] <= gap else None)), lambda n: ((), n))
    assert last_note_luck(world) == pytest.approx(sampled_luck(world, 200_000, np.random.default_rng(0)), abs=0.006)


@pytest.mark.parametrize("early", [False, True])
def test_octave(early):
    m, t = tables()
    world = pitch_world(t, COUNTS, OCTAVE, t.pitch - 60)

    def summary(s):
        h = s[0]
        return h[-1:], s[1], ("broken" if h and max(h) - min(h) > 12 else (min(h), max(h)) if h else None)
    def narrow(h):
        return not h or max(h) - min(h) <= 12
    agent = pitch_agent_with_history(m, narrow)
    if early:
        agent.reward = lambda s, a: -STRENGTH if narrow(s[0]) and not narrow(s[0] + (a,)) else 0.0
    compare(world, Merged(agent, summary), lambda n: ((), n), early=early)


def bars_of(tokens):
    bars, t = [[]], 0
    for x in tokens:
        bars[-1].append(x)
        t += token_length(x)
        if t % 16 == 0:
            bars.append([])
    return bars


@pytest.mark.parametrize("early", [False, True])
def test_opening_rhythm(early):
    m = HigherOrderMC(1).fit(RHYTHMS, final=False)
    total = 64
    base = rhythm_agent(m, total=total)

    def returned(tokens):
        bars = bars_of(tokens)
        return sum(x[0] == "N" for x in bars[0]) >= 3 and bars[0] in bars[1:-1]

    def data(s):
        return base.policy(((s[0][-1],) if s[0] else m.initial_state(), s[1]))

    def summary(s):
        bars, last = bars_of(s[0]), s[0][-1:]
        if len(bars) == 1:
            return last, s[1], tuple(bars[0])
        if sum(x[0] == "N" for x in bars[0]) < 3:
            return last, s[1], "never"
        if bars[0] in bars[1:-1]:
            return last, s[1], "done"
        return last, s[1], tuple(bars[0]), bars[-1] == bars[0][:len(bars[-1])]
    def reward(s, a):
        now = returned(s[0] + (a,)) and (not returned(s[0]) if early else s[1] + token_length(a) == total)
        return STRENGTH if now else 0.0
    agent = Agent(data, lambda s, a: [(1, (s[0] + (a,), s[1] + token_length(a)))], lambda s: s[1] == total, reward)
    compare(rhythm_world(m, total), Merged(agent, summary), lambda n: ((), 0), pieces=800, early=early)


def test_without_memory_it_is_the_first_dial_and_the_best_score_is_right():
    m, t = tables()
    rule = LastNoteRule(t, COUNTS, {61}, 4.0)
    world = pitch_world(t, COUNTS, NOTE, rule.hits)
    rng = np.random.default_rng(5)
    notes = rng.choice(world.starts, size=20_000, p=world.share)
    uniforms = rng.random(int(notes.sum()))
    old, new = FastPitchLearner(rule), MemoryLearner(world, 4.0, max_states=5_000)
    old.practise(notes, uniforms)
    new.practise(notes, uniforms)
    assert sorted(new.q[new.visits > 0]) == pytest.approx(sorted(old.q[old.visits > 0]), abs=1e-9)
    luck = last_note_luck(world)
    assert (luck * world.share).sum() == pytest.approx(rule.luck(), abs=1e-12)
    # after long practice, rule points minus the distance moved comes close to the best score, never above it
    rate, moved = new.measure(200_000, rng)
    best = float((world.share * np.log(1 - luck + luck * math.exp(4.0))).sum())
    assert -0.01 < best - (4.0 * rate - moved) < 0.1
    strength, _ = strength_and_best(luck, world.share, rule.ceiling())
    assert strength == pytest.approx(4.0, abs=1e-6)
