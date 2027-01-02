"""A live demo of the main idea in a few seconds: a melody that learns where to end.

Uses the project's own model and agents (markov_music.models, markov_music.mdp) on five nursery
tunes typed in below, so it needs no download. It shows the pitch agent only. The numbers are NOT
the study's results: those come from 80 pop songs and are in results/mdp/summary.md.

    python scripts/demo_ending.py            # all steps
    python scripts/demo_ending.py --pause    # wait for Enter between steps, for presenting
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from markov_music.mdp import SoftQLearner, end_on_c, gap_to_exact, notes_done, pitch_agent, visits  # noqa: E402
from markov_music.models import HigherOrderMC  # noqa: E402
from markov_music.musicxml_io import Event, write_midi  # noqa: E402

PITCH = {"G3": 55, "C": 60, "D": 62, "E": 64, "F": 65, "G": 67, "A": 69}
NAME = {v: k for k, v in PITCH.items()}
# Traditional tunes and Beethoven, in C major, pitches only. Every one of them ends on C.
TUNES = {
    "Ode to Joy": "E E F G G F E D C C D E D C C",
    "Twinkle, Twinkle": "C C G G A A G F F E E D D C",
    "Mary Had a Little Lamb": "E D C D E E E D D D E G G E D C D E E E E D D E D C",
    "Frere Jacques": "C D E C C D E C E F G E F G G A G F E C G A G F E C C G3 C C G3 C",
    "Au clair de la lune": "C C C D E D C E D D C",
}
N_NOTES = 16
PIECES = 1000
STRENGTH = 2.94          # the pitch rule's strength in the study (results/mdp/strengths.json)
SEED = 3


def make(agent, model, rng: random.Random) -> list[int]:
    """One melody: ask the agent for a note, move to the next state, repeat."""
    state, notes = (model.initial_state(), N_NOTES), []
    while not agent.is_end(state):
        note = agent.choose(state, rng)
        notes.append(note)
        state = agent.moves(state, note)[0][1]
    return notes


def chance_of_c(agent, start) -> list[float]:
    """Exact chance that each note of the melody is a C."""
    out = [0.0] * N_NOTES
    for state, p in visits(agent, start, notes_done).items():
        if not agent.is_end(state):
            out[N_NOTES - state[1]] += p * sum(q for a, q in agent.policy(state).items() if a % 12 == 0)
    return out


def bar(share: float, width: int = 30) -> str:
    return ("#" * round(share * width)).ljust(width) + f" {share:4.0%}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pause", action="store_true", help="wait for Enter between steps")
    args = parser.parse_args()

    def step(title: str) -> None:
        if args.pause:
            input("\n[Enter] ")
        print(f"\n=== {title}")

    songs = [[PITCH[n] for n in tune.split()] for tune in TUNES.values()]

    step("1. Learn: count which note follows which")
    model = HigherOrderMC(1).fit(songs, final=False)
    for note in ("D", "G"):
        row = sorted(model.dist((PITCH[note],)).items(), key=lambda x: -x[1])
        print(f"after {note}:  " + "   ".join(f"{NAME[a]} {p:.0%}" for a, p in row))

    start = (model.initial_state(), N_NOTES)
    plain = pitch_agent(model)
    goal = pitch_agent(model, end_on_c(STRENGTH))

    examples = {}
    for title, label, agent in (("2. Generate without a goal", "plain", plain),
                                ("3. Same model, plus points for ending on C", "goal", goal)):
        step(title)
        rng = random.Random(SEED)
        pieces = [make(agent, model, rng) for _ in range(PIECES)]
        examples[label] = pieces
        for piece in pieces[:4]:
            print("  ".join(NAME[p].ljust(2) for p in piece))
        print(f"ends on C: {sum(p[-1] % 12 == 0 for p in pieces) / PIECES:.0%} of {PIECES} melodies")

    step("4. Does it plan ahead? Chance of a C on each of the last notes")
    before, after = chance_of_c(plain, start), chance_of_c(goal, start)
    for back in (4, 3, 2, 1):
        where = "last note" if back == 1 else f"{back - 1} before"
        print(f"{where:>10}  plain {bar(before[-back])}\n{'':>10}  goal  {bar(after[-back])}")

    step("5. Learn the same behaviour by practice, and check it against the exact answer")
    learner, rng, done = SoftQLearner(goal), random.Random(SEED), 0
    for target in (0, 100, 1000, 10_000):
        while done < target:
            learner.practise(start, lambda s, a, i: goal.moves(s, a)[0][1], rng)
            done += 1
        gap = gap_to_exact(learner, goal, [(start, 1)], notes_done)["bits per piece"]
        print(f"after {done:>6} practice melodies: {gap:.3f} bits per melody from the exact answer")

    folder = ROOT / "demo_output"
    folder.mkdir(exist_ok=True)
    # the first melody that misses C without the goal and reaches it with the goal
    pick = next(i for i in range(PIECES) if examples["plain"][i][-1] % 12 and examples["goal"][i][-1] % 12 == 0)
    for label, pieces in examples.items():
        notes = pieces[pick]
        write_midi(folder / f"{label}.mid", 100, {"Melody": [Event(4 * i, 4, (p,)) for i, p in enumerate(notes)]})
    print(f"\nTo listen: {folder.name}/plain.mid and {folder.name}/goal.mid (melody {pick + 1} of each list)")


if __name__ == "__main__":
    main()
