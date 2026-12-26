"""Soft Q-learning with memory: rules that a (last value, clock) state cannot follow.

The learner is the one in markov_music.fast_practice, with one more part in its state: what it must remember.
    note      nothing            the last note is one of the targets (the rarity dial's rules)
    echo      one earlier note   the last note is in the same group as the note `gap` notes before it
    octave    lowest and highest highest and lowest note at most 12 semitones apart (or `gap`, if given)
    rhythm    the first bar      the rhythm of bar 1 (3+ notes) comes back exactly in a later bar
States are met one by one and kept in a hash table, because most of them are never visited.

The pitch agent starts from the chain. The rhythm agent starts from the baseline's bar-aware sampler (its
exact behaviour without rules), so that practice is spent on the rule and not on learning to fill bars.
Points are given at the end of the piece only, unless early is set: then the octave rule costs its points at the
moment the range gets too wide, and the rhythm rule gives them at the moment the opening has come back. This does
not change which behaviour is best (for the octave rule every piece's score drops by the same amount).
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np
from numba import njit

from .fast_practice import PitchTables
from .mdp import rhythm_agent, time_used, visits
from .models import HigherOrderMC
from .pop909 import token_length
from .theory import BAR

NOTE, ECHO, OCTAVE, RHYTHM = range(4)
BROKEN = 1 + 64 * 64                      # octave: the range is already too wide
DONE, NEVER, OPENING = 1, 2, 3            # rhythm: it has come back; the opening has under 3 notes; 3 + 3 * node + flag


@dataclass
class World:
    """The baseline as arrays. probs[clock or 0, context, option]; the clock counts down to 0."""
    kind: int
    size: np.ndarray
    probs: np.ndarray
    following: np.ndarray
    cost: np.ndarray                      # how far each option moves the clock
    mark: np.ndarray                      # note: is a target; echo: group; octave: semitones; rhythm: is a note
    starts: np.ndarray                    # possible lengths (clock at the start) ...
    share: np.ndarray                     # ... and how often each occurs
    gap: int = 0
    boost: float = 1.0                    # echo: scales the matching options at the last note, to set the luck


def pitch_world(tables: PitchTables, note_counts: Counter, kind: int, mark: np.ndarray, gap: int = 0, boost: float = 1.0) -> World:
    starts = np.array(sorted(note_counts))
    counts = np.array([note_counts[n] for n in starts], dtype=float)
    return World(kind, tables.size, tables.probs[None], tables.following, np.ones_like(tables.following), mark.astype(np.int64),
                 starts, counts / counts.sum(), gap, boost)


def rhythm_world(model: HigherOrderMC, total: int) -> World:
    agent = rhythm_agent(model, total=total)
    start = model.initial_state()
    contexts = [start] + sorted(c for c in model.table if c != start)
    row = {c: i for i, c in enumerate(contexts)}
    options = {c: [a for a in model.table[c] if (a,) in row] for c in contexts}
    width = max(map(len, options.values()))
    shape = (len(contexts), width)
    size = np.array([len(options[c]) for c in contexts])
    probs = np.zeros((total + 1, *shape))
    following, cost, mark = np.zeros(shape, dtype=np.int64), np.ones(shape, dtype=np.int64), np.zeros(shape, dtype=np.int64)
    for c in contexts:
        for j, a in enumerate(options[c]):
            following[row[c], j], cost[row[c], j], mark[row[c], j] = row[(a,)], token_length(a), a[0] == "N"
    for state in visits(agent, (start, 0), time_used):
        if not agent.is_end(state):
            policy = agent.policy(state)
            for j, a in enumerate(options[state[0]]):
                probs[total - state[1], row[state[0]], j] = policy.get(a, 0.0)
            assert abs(probs[total - state[1], row[state[0]]].sum() - 1) < 1e-9
    return World(RHYTHM, size, probs, following, cost, mark, np.array([total]), np.ones(1))


# --- what the learner remembers --------------------------------------------------------------------------

@njit(cache=True)
def _grow(node, tok, length, is_note, child, info, used):
    """The opening's rhythm as a path in a tree: node -> node with one more note or rest."""
    if child[node, tok] == 0:
        new = used[0]
        assert new < len(info)
        used[0] += 1
        child[node, tok] = new
        info[new, 0], info[new, 1], info[new, 2] = node, tok, info[node, 3]              # parent, token, start
        info[new, 3], info[new, 4] = info[node, 3] + length, info[node, 4] + is_note     # end, notes so far
    return child[node, tok]


@njit(cache=True)
def _remember(kind, gap, mem, s, a, clock, total, following, cost, mark, child, info, used):
    if kind == NOTE:
        return 0
    if kind == ECHO:
        return 1 + mark[s, a] if clock == gap + 1 else mem
    if kind == OCTAVE:
        x = mark[s, a]
        if mem == BROKEN:
            return mem
        low, high = (x, x) if mem == 0 else ((mem - 1) // 64, (mem - 1) % 64)
        low, high = min(low, x), max(high, x)
        return BROKEN if high - low > (gap or 12) else 1 + 64 * low + high
    if mem == DONE or mem == NEVER:
        return mem
    if mem == 0:
        mem = OPENING
    node, flag = (mem - OPENING) // 3, (mem - OPENING) % 3        # flag after bar 1: 1 = this bar matches so far, 2 = not
    t = total - clock
    after, tok = t + cost[s, a], following[s, a]
    if t < BAR:
        node = _grow(node, tok, cost[s, a], mark[s, a], child, info, used)
        if after == BAR:
            return OPENING + 3 * node + 1 if info[node, 4] >= 3 else NEVER
        return OPENING + 3 * node
    if flag == 1:
        x = node
        while info[x, 2] > t % BAR:
            x = info[x, 0]
        if info[x, 2] != t % BAR or info[x, 1] != tok:
            flag = 2
    if after % BAR == 0:
        if flag == 1:
            return DONE
        flag = 1
    return OPENING + 3 * node + flag


@njit(cache=True)
def _met(kind, mem_before, mem_after, s, a, mark):
    if kind == NOTE:
        return mark[s, a] == 1
    if kind == ECHO:
        return mem_before == 1 + mark[s, a]
    if kind == OCTAVE:
        return mem_after != BROKEN
    return mem_after == DONE


@njit(cache=True)
def _points(kind, early, last, mem, mem2, s, a, mark, strength):
    if early and kind == OCTAVE:
        return -strength if mem2 == BROKEN and mem != BROKEN else 0.0
    if early and kind == RHYTHM:
        return strength if mem2 == DONE and mem != DONE else 0.0
    return strength if last and _met(kind, mem, mem2, s, a, mark) else 0.0


@njit(cache=True)
def _base(kind, boost, mem, s, clock, size, probs, mark, out):
    """The baseline's probabilities in this state."""
    total = 0.0
    row = clock if len(probs) > 1 else 0
    for a in range(size[s]):
        p = probs[row, s, a]
        if kind == ECHO and clock == 1 and mark[s, a] == mem - 1:
            p *= boost
        out[a] = p
        total += p
    for a in range(size[s]):
        out[a] /= total


@njit(cache=True)
def _find(key, slots, rows):
    """Row of a state, or -1 - (free slot)."""
    mask = len(slots) - 1
    i = ((key * 0x9E3779B97F4A7C1) ^ (key >> 13)) & mask
    while slots[i] != 0:
        if slots[i] == key + 1:
            return rows[i]
        i = (i + 1) & mask
    return -1 - i


@njit(cache=True)
def _pick(weights, n, goal):
    reached = 0.0
    last = 0
    for a in range(n):
        if weights[a] > 0:
            last = a
            reached += weights[a]
            if reached > goal:
                return a
    return last


@njit(cache=True)
def _practise(kind, gap, boost, use_memory, size, probs, following, cost, mark, child, info, used, slots, rows, filled,
              strength, early, steps, q, w, totals, v, visits, notes, uniforms):
    """One piece per entry of notes. Returns the pieces made; fewer than asked if the state table is full."""
    base = np.zeros(w.shape[1])
    contexts, k = len(size), 0
    for piece, total in enumerate(notes):
        if filled[0] + total + 1 > len(w):
            return piece
        s, mem, clock = 0, 0, total
        while clock > 0:
            key = ((mem if use_memory else 0) * contexts + s) * 256 + clock
            r = _find(key, slots, rows)
            _base(kind, boost, mem, s, clock, size, probs, mark, base)
            if r < 0:
                i, r = -1 - r, filled[0]
                filled[0] += 1
                slots[i], rows[i] = key + 1, r
                for a in range(size[s]):
                    w[r, a] = base[a]
                    totals[r] += base[a]
            a = _pick(w[r], size[s], uniforms[k] * totals[r])
            k += 1
            mem2 = _remember(kind, gap, mem, s, a, clock, total, following, cost, mark, child, info, used)
            s2, clock2 = following[s, a], clock - cost[s, a]
            target = _points(kind, early, clock2 == 0, mem, mem2, s, a, mark, strength)
            if clock2 > 0:
                r2 = _find(((mem2 if use_memory else 0) * contexts + s2) * 256 + clock2, slots, rows)
                target += v[r2] if r2 >= 0 else 0.0               # never visited: worth nothing extra, as Q = 0 says
            visits[r, a] += 1
            q[r, a] += (target - q[r, a]) * steps[visits[r, a]]
            w[r, a] = base[a] * math.exp(q[r, a])
            t = 0.0
            for b in range(size[s]):
                t += w[r, b]
            totals[r] = t
            v[r] = math.log(t)
            s, mem, clock = s2, mem2, clock2
    return len(notes)


@njit(cache=True)
def _practise_backward(kind, gap, boost, use_memory, size, probs, following, cost, mark, child, info, used, slots, rows, filled,
                       strength, early, steps, q, w, totals, v, visits, notes, uniforms, trace):
    """As _practise, but a piece is played first and then learned from its last note back to its first, so that
    points reach the opening within one piece. The target mixes the value of the next state with what really
    followed (trace = 0: only the value; trace = 1: only what followed, points minus the distance moved)."""
    base = np.zeros(w.shape[1])
    longest = int(notes.max()) + 1
    path, points = np.zeros((longest, 3), dtype=np.int64), np.zeros(longest)
    contexts, k = len(size), 0
    for piece, total in enumerate(notes):
        if filled[0] + total + 1 > len(w):
            return piece
        s, mem, clock, n = 0, 0, total, 0
        while clock > 0:
            key = ((mem if use_memory else 0) * contexts + s) * 256 + clock
            r = _find(key, slots, rows)
            if r < 0:
                _base(kind, boost, mem, s, clock, size, probs, mark, base)
                i, r = -1 - r, filled[0]
                filled[0] += 1
                slots[i], rows[i] = key + 1, r
                for a in range(size[s]):
                    w[r, a] = base[a]
                    totals[r] += base[a]
            a = _pick(w[r], size[s], uniforms[k] * totals[r])
            k += 1
            mem2 = _remember(kind, gap, mem, s, a, clock, total, following, cost, mark, child, info, used)
            clock2 = clock - cost[s, a]
            path[n, 0], path[n, 1], path[n, 2] = r, a, s
            points[n] = _points(kind, early, clock2 == 0, mem, mem2, s, a, mark, strength)
            n += 1
            s, mem, clock = following[s, a], mem2, clock2
        ahead = 0.0                                                # worth of what follows this choice
        for i in range(n - 1, -1, -1):
            r, a, s = path[i]
            target = points[i] + ahead
            before = q[r, a]
            moved = before - v[r]                                  # log(behaviour / baseline) when it was played
            visits[r, a] += 1
            q[r, a] += (target - before) * steps[visits[r, a]]
            w[r, a] *= math.exp(q[r, a] - before)
            t = 0.0
            for b in range(size[s]):
                t += w[r, b]
            totals[r] = t
            v[r] = math.log(t)
            ahead = (1 - trace) * v[r] + trace * (target - moved)
    return len(notes)


@njit(cache=True)
def _play(kind, gap, boost, use_memory, size, probs, following, cost, mark, child, info, used, slots, rows, w, totals,
          notes, uniforms, pieces):
    """Pieces with the present behaviour, without learning: is the rule met, and log(behaviour / baseline).
    pieces[i], if there is room, gets the values played."""
    base = np.zeros(w.shape[1])
    met, moved = np.zeros(len(notes)), np.zeros(len(notes))
    contexts, k = len(size), 0
    for piece, total in enumerate(notes):
        s, mem, clock, n = 0, 0, total, 0
        while clock > 0:
            r = _find(((mem if use_memory else 0) * contexts + s) * 256 + clock, slots, rows)
            _base(kind, boost, mem, s, clock, size, probs, mark, base)
            if r < 0:
                a = _pick(base, size[s], uniforms[k])
            else:
                a = _pick(w[r], size[s], uniforms[k] * totals[r])
                moved[piece] += math.log(w[r, a] / totals[r] / base[a])
            k += 1
            mem2 = _remember(kind, gap, mem, s, a, clock, total, following, cost, mark, child, info, used)
            s2, clock2 = following[s, a], clock - cost[s, a]
            if clock2 == 0 and _met(kind, mem, mem2, s, a, mark):
                met[piece] = 1.0
            if pieces.shape[0] > 0:
                pieces[piece, n] = s2
            n += 1
            s, mem, clock = s2, mem2, clock2
    return met, moved


class MemoryLearner:
    def __init__(self, world: World, strength: float, power: float = 0.7, use_memory: bool = True, early: bool = False,
                 trace: float | None = None,
                 max_states: int = 4_000_000, max_openings: int = 1_000_000):
        self.world, self.strength, self.power, self.early, self.trace = world, strength, power, early, trace
        width = world.probs.shape[2]
        # np.zeros takes real memory only for the rows that get used
        self.q, self.w = np.zeros((max_states, width)), np.zeros((max_states, width))
        self.visits = np.zeros((max_states, width), dtype=np.int32)
        self.totals, self.v = np.zeros(max_states), np.zeros(max_states)
        slots = 2 ** math.ceil(math.log2(2 * max_states))
        self.slots, self.rows, self.filled = np.zeros(slots, dtype=np.int64), np.zeros(slots, dtype=np.int32), np.zeros(1, dtype=np.int64)
        openings = max_openings if world.kind == RHYTHM else 1
        self.child = np.zeros((openings, len(world.size)), dtype=np.int32)
        self.info = np.zeros((openings, 5), dtype=np.int64)
        self.used = np.ones(1, dtype=np.int64)
        self.steps, self.pieces = np.zeros(1), 0
        w = world
        self.fixed = (w.kind, w.gap, w.boost, use_memory, w.size, w.probs, w.following, w.cost, w.mark,
                      self.child, self.info, self.used, self.slots, self.rows)

    @property
    def states(self) -> int:
        return int(self.filled[0])

    def practise(self, notes: np.ndarray, uniforms: np.ndarray) -> bool:
        """False if the state table is full."""
        self.pieces += len(notes)
        if self.pieces >= len(self.steps):                        # a state is met at most once per piece
            self.steps = np.maximum(np.arange(2 * self.pieces + 1), 1) ** -self.power
        learn = (*self.fixed, self.filled, self.strength, self.early, self.steps, self.q, self.w, self.totals, self.v,
                 self.visits, notes, uniforms)
        done = _practise(*learn) if self.trace is None else _practise_backward(*learn, self.trace)
        return done == len(notes)

    def practise_random(self, pieces: int, rng: np.random.Generator, chunk: int = 20_000) -> bool:
        while pieces > 0:
            notes = rng.choice(self.world.starts, size=min(pieces, chunk), p=self.world.share)
            if not self.practise(notes, rng.random(int(notes.sum()))):
                return False
            pieces -= len(notes)
        return True

    def play(self, notes: np.ndarray, uniforms: np.ndarray, keep: bool = False) -> tuple:
        """Rule met, log(behaviour / baseline) and, with keep, the values played (as rows of the baseline's table)."""
        pieces = np.zeros((len(notes), int(notes.max())) if keep else (0, 0), dtype=np.int64)
        met, moved = _play(*self.fixed, self.w, self.totals, notes, uniforms, pieces)
        return (met, moved, pieces) if keep else (met, moved)

    def measure(self, pieces: int, rng: np.random.Generator) -> tuple[float, float]:
        """Share of pieces that follow the rule, and mean log(behaviour / baseline) in nats per piece."""
        notes = rng.choice(self.world.starts, size=pieces, p=self.world.share)
        met, moved = self.play(notes, rng.random(int(notes.sum())))
        return float(met.mean()), float(moved.mean())


# --- luck, strength and the best possible score ------------------------------------------------------------

def sampled_luck(world: World, pieces: int, rng: np.random.Generator) -> np.ndarray:
    """Luck at each length in world.starts, by playing the baseline."""
    learner = MemoryLearner(world, 0.0, max_states=2)
    out = []
    for n in world.starts:
        hits = 0
        for _ in range(0, pieces, 20_000):
            notes = np.full(20_000, n)
            hits += learner.play(notes, rng.random(int(notes.sum())))[0].sum()
        out.append(hits / len(range(0, pieces, 20_000)) / 20_000)
    return np.array(out)


def last_note_luck(world: World) -> np.ndarray:
    """Exact luck at each length for the note and echo rules."""
    S = len(world.size)
    step = np.zeros((S, S))
    for s in range(S):
        for a in range(world.size[s]):
            step[s, world.following[s, a]] += world.probs[0, s, a]
    out = []
    for n in world.starts:
        here = np.zeros(S)
        here[0] = 1.0
        if world.kind == NOTE:
            here = here @ np.linalg.matrix_power(step, n - 1)
            out.append(sum(here[s] * world.probs[0, s, a] for s in range(S) for a in range(world.size[s]) if world.mark[s, a] == 1))
            continue
        here = here @ np.linalg.matrix_power(step, n - world.gap - 1)
        groups = world.mark.max() + 1
        joint = np.zeros((groups, S))                              # group to repeat, note just played
        for s in range(S):
            for a in range(world.size[s]):
                joint[world.mark[s, a], world.following[s, a]] += here[s] * world.probs[0, s, a]
        joint = joint @ np.linalg.matrix_power(step, world.gap - 1)
        same = np.zeros((groups, S))
        for s in range(S):
            for a in range(world.size[s]):
                same[world.mark[s, a], s] += world.probs[0, s, a]
        out.append((joint * world.boost * same / (world.boost * same + 1 - same)).sum())
    return np.array(out)


def strength_and_best(luck: np.ndarray, share: np.ndarray, ceiling: float) -> tuple[float, float]:
    """Strength at which the best behaviour follows the rule this often, and the best score (rule points minus
    KL from the baseline, nats per piece). The best behaviour is the baseline reweighted by exp(strength)."""
    low, high = 0.0, 60.0
    for _ in range(100):
        s = (low + high) / 2
        lifted = luck * math.exp(s)
        low, high = (s, high) if (share * lifted / (lifted + 1 - luck)).sum() < ceiling else (low, s)
    return s, float((share * np.log(1 - luck + luck * math.exp(s))).sum())
