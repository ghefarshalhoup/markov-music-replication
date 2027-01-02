# Teaching a melody where to end

**A Markov model writes a tune one note at a time, so it never knows where it is going. I gave it a goal with reinforcement learning, and its pieces began to end like real songs.**

[![Tests](https://github.com/ghefarshalhoup/markov-music-replication/actions/workflows/tests.yml/badge.svg)](https://github.com/ghefarshalhoup/markov-music-replication/actions/workflows/tests.yml)

![With goals, 82% of pieces end on the home note, up from 18%. Real songs do so 84% of the time. For long final notes: 76%, up from 4%, against 79% in real songs.](docs/endings.png)

A research module in the M.Sc. Artificial Intelligence at BTU Cottbus-Senftenberg.

## Three steps

1. **Rebuild a published system.** I reimplemented the music generator from [Schulze and van der Merwe (2011)](https://doi.org/10.1109/MMUL.2010.44) in Python and checked it against the paper, claim by claim. Its worked examples come out exactly, apart from one symbol that turned out to be a typo in the paper.
2. **Learn from real pop songs.** Simple models of rhythm, pitch and loudness learn from 80 songs in the [POP909](https://github.com/music-x-lab/POP909-Dataset) collection.
3. **Add goals.** The model now earns points for ending on the home note, ending on a long note, and playing strong beats louder.

## What I found

- **It plans ahead.** The melody starts heading home a note or two before the end. It doesn't just swap the last note.
- **Little else changes.** The other musical statistics stay where they were, inside the range of real songs.
- **A longer memory can mean copying.** One of the paper's two model types copies a training piece every time it remembers six or more notes. The other type stays original.
- **Some weaknesses remain.** The melodies still wander over too wide a range and leave too little silence.

## The decision that shaped it

**Goals on a leash.** A model that only collects points will break the music to get them. So each choice also costs points when it moves away from what the model learned from real songs.

Without that leash the rules are still met, but the melody drifts towards random notes. With goals four times stronger, the loudness turns mechanical. The leash means that some pieces miss their goal, and real songs do too.

## Listen

[Example pieces](results/mdp/examples/) are MIDI files that open in any music program. `baseline_*` has no goals, `mdp_*` has them, and `no_leash_*` shows what happens when the leash is removed.

A listening test with people is planned, because statistics can't say whether the music sounds better. [The plan](reports/listening_test_plan.md) and [the test app](listening_test/README.md) are ready.

## Run it

You need Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest
python scripts/demo_ending.py                         # the main idea in a few seconds
python scripts/run_replication.py --attempts 200      # about 5 minutes
```

The later steps need the POP909 songs. See [the data guide](data/README.md) and [every command in order](docs/details.md#run-it).

## Read more

| | |
|---|---|
| [Replication report](reports/replication_report.md) | The paper, claim by claim |
| [Baseline report](reports/baseline_report.md) | Learning from pop songs |
| [Goals report](reports/mdp_report.md) | Reinforcement learning, the leash and its limits |
| [All findings and the project layout](docs/details.md) | The longer summary |

Built with Python, NumPy and mido. The learning algorithms are written from scratch.

## About

Made by [Ghefar Shalhoup](https://github.com/ghefarshalhoup), with Claude as a coding assistant.

Code: [MIT](LICENSE). The music in `data/raw/` keeps its [original licence](data/README.md).
