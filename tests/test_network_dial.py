"""The network's gradient, its start at the baseline, and that table and network find the same best behaviour."""
import math
from collections import Counter

import numpy as np
import pytest

from markov_music.fast_practice import PitchTables
from markov_music.memory_practice import (ECHO, OCTAVE, RHYTHM, MemoryLearner, last_note_luck, pitch_world, rhythm_world,
                                          sampled_luck, strength_and_best)
from markov_music.models import HigherOrderMC
from markov_music.network_practice import NetworkLearner

SONGS = [[60, 62, 64, 62, 60, 67, 60], [64, 62, 60, 62, 61, 75, 60], [67, 64, 60, 60, 67, 62, 64]]
RHYTHMS = [["N4", "N4", "N8", "N4", "N4", "N8", "N8", "R4", "N4"], ["N8", "N4", "N4", "N4", "R4", "N4", "N4"], ["R4", "N4", "N8", "N8", "N8"]]
COUNTS = Counter({6: 2, 7: 1, 9: 1})


def worlds():
    t = PitchTables(HigherOrderMC(1).fit(SONGS, final=False))
    pitches = sorted(set(t.pitch[t.pitch >= 0].tolist()))
    heights = np.array([0] + [p - 60 for p in pitches])
    group = np.vectorize(lambda p: pitches.index(p) if p >= 0 else -1)(t.pitch)
    return {ECHO: (pitch_world(t, COUNTS, ECHO, group, 3), heights),
            OCTAVE: (pitch_world(t, COUNTS, OCTAVE, t.pitch - 60), heights),
            RHYTHM: (rhythm_world(HigherOrderMC(1).fit(RHYTHMS, final=False), 64), np.zeros(9))}


@pytest.mark.parametrize("kind", [ECHO, OCTAVE, RHYTHM])
def test_gradient(kind):
    world, heights = worlds()[kind]
    net = NetworkLearner(world, 3.0, heights, hidden=16, trace=0.5, early=kind != ECHO, max_openings=1000)
    rng = np.random.default_rng(0)
    assert net.measure(500, rng)[1] == pytest.approx(0, abs=1e-6)        # starts as the baseline
    net.net[4][:] = rng.normal(0, 0.1, net.net[4].shape)
    notes = rng.choice(world.starts, size=20, p=world.share)
    uniforms = rng.random(int(notes.sum()))
    _, targets = net.gradient(notes, uniforms)
    grad, played = net.grad.copy(), net.play(notes, uniforms, keep=True)[2]
    ratios = []
    for i in rng.permutation(np.flatnonzero(np.abs(grad) > 3e-3))[:150]:
        errors, same = [], True
        for nudge in (3e-3, -3e-3):
            before = net.flat[i]
            net.flat[i] = before + nudge
            errors.append(net.gradient(notes, uniforms, targets)[0])
            same &= np.array_equal(net.play(notes, uniforms, keep=True)[2], played)
            net.flat[i] = before
        if same:                                                        # else the nudge changed a choice
            ratios.append((errors[0] - errors[1]) / 6e-3 / grad[i])
    assert len(ratios) >= 15
    assert np.median(ratios) == pytest.approx(1, abs=0.01)
    assert np.mean(np.abs(np.array(ratios) - 1) < 0.05) > 0.85            # the rest cross a corner of a ReLU


@pytest.mark.parametrize("trace", [0.0, 0.9, 1.0])
def test_both_reach_the_best_score(trace):
    for kind, (world, heights) in worlds().items():
        rng = np.random.default_rng(1)
        luck = last_note_luck(world) if kind == ECHO else sampled_luck(world, 200_000, rng)
        strength, best = strength_and_best(luck, world.share, 0.9)
        for learner in (MemoryLearner(world, strength, trace=trace, max_states=50_000, max_openings=5000),
                        NetworkLearner(world, strength, heights, trace=trace, max_openings=5000)):
            assert learner.practise_random(60_000, rng)
            rate, moved = learner.measure(100_000, rng)
            short = (best - (strength * rate - moved)) / math.log(2)
            assert -0.03 < short < 0.25, (kind, type(learner).__name__, short, rate)
