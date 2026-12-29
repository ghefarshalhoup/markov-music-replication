# A different thesis idea: how much must a melody repeat itself?

29 December 2026. A proposal with a small pilot, not a finished study.

## The question

**How much repetition, and which kind, makes a machine-made melody sound like a person wrote it?**

- **Turned knob 1, amount:** 0, 1, 2, 3 or 4 of the last four bars bring back an earlier bar.
- **Turned knob 2, kind:** the exact bar returns, only its shape returns (moved up or down), or only its rhythm returns.
- **Kept the same:** songs, generator, sound, tempo, length.
- **Measured:** three listener questions (do you like it, does it sound like one piece, person or computer) and the module's copying and range measures.
- **Can fail:** more repetition may not help, or may only help up to a point and then bore people.

## Why it follows from the module

The module gave the melody an ending. It still has no memory of its own beginning. The pilot measured this on the module's songs and generator (`scripts/pilot_repetition.py`, `results/pilot_repetition/results.json`).

| Bars that bring back an earlier bar of the same 8 bars | Real songs (662 excerpts) | Module's generator (1,000 melodies) | Real bars shuffled between songs |
|---|---|---|---|
| Same rhythm | 23% | 2% | 4% |
| Same rhythm and notes | 5% | about 0% | 0.4% |

The last column is the chance level: every bar is replaced by a bar with equally many notes from any training song. All 335 usable songs give the same picture as the 80 training songs (23% and 6%).

**What bringing bars back does to the melodies** (four bars returned, 1,000 melodies each):

| | Real songs | No returns | Rhythm returns | Shape returns | Exact return |
|---|---|---|---|---|---|
| Pitch range (semitones) | 13.2 | 23.0 | 22.8 | 23.1 | **17.3** |
| Different pitches | 7.4 | 12.2 | 12.1 | 13.7 | **8.7** |
| Longest stretch copied from a training song | not measured here | 9.6% | 9.5% | 9.0% | 8.8% |

So exact returns close more than half of the module's range gap, without any rule about range and without more copying from the training songs. Part of this is simple arithmetic: a melody with four free bars has less room to wander than one with eight. Whether people like it more is the open question.

## What exists already

| Work | What it did | What it leaves open |
|---|---|---|
| [Margulis 2013](https://collaborate.princeton.edu/en/publications/aesthetic-responses-to-repetition-in-unfamiliar-music/) | Added repeats to modern classical pieces. Listeners found them more enjoyable, interesting and artistic | Machine-made melodies, how much, which kind |
| [Margulis and Simchy-Gross 2016](https://collaborate.princeton.edu/en/publications/repetition-enhances-the-musicality-of-randomly-generated-tone-seq/) | Looped random tone sequences six times. They then sounded more musical, a small effect | Repeats inside a melody |
| [Dai et al. 2022](https://arxiv.org/pdf/2209.00182) | Showed on POP909 that generated music repeats differently from real songs | No listening test. They say it needs research whether listeners care |
| [MELONS 2021](https://arxiv.org/pdf/2110.05020) | A generator that plans repeated bars, rated by 12 musicians | Amount of repetition was not varied |
| [Pachet et al. 2017](https://archives.ismir.net/ismir2017/paper/000050.pdf) | Markov method that makes closer or looser variations | No listeners |
| [Popescu and Holman 2026](https://journals.sagepub.com/doi/full/10.1177/10298649261419790) | **Closest rival.** Experiment on five types of repetition inside songs | I could only see the start of the abstract. **Read it in full before deciding** |

In the chair's list of 61 master's theses, Bhardwaj (June 2025) made music with Markov chains and measured self-similarity. A listening study that changes repetition on purpose is not described there. That list comes from invitations, not from the theses.

## A plan

1. Read Popescu and Holman, and ask to see Bhardwaj's thesis.
2. Learn from real songs *where* bars return, and let the generator plan its returns the same way.
3. Make the melodies: amount by kind, plus real songs as the reference.
4. Repeat with a small neural network as a second generator. This keeps it an AI thesis, not only a psychology one.
5. Run the listening test in the existing app. The three questions and the clips need changing.

**Main risk:** it needs listeners. The module planned 20 to 30, which will only show clear effects. So the test should compare about four versions, not all thirteen.

## Two other directions

**How little music does a machine need to learn a style?** Train the Markov chain and a small neural network on 10, 30, 100, 300 and more melodies, first on pop, then on Turkish makam, whose scales have steps between the piano keys. [SymbTr](https://github.com/MTG/SymbTr) has 2,200 pieces in text form, free for non-commercial use. [A 2025 study](https://arxiv.org/pdf/2502.07328) tuned large audio models to makam and got no clear gain. I found no small-data comparison on written makam melodies, after one search. Risks: the module's 12-notes-per-octave code must change, and judging makam needs listeners who know it.

**Can a computer spot a machine-made melody, also from a generator it has never seen?** This sits closest to the chair's deepfake theses. [One 2025 study](https://www.informatica.si/index.php/informatica/article/view/8781) reports 99% on Bach-style files, with no test on unseen generators or edited files. Risk: it may be too easy. In the pilot, pitch range alone tells the module's melodies from real ones 94% of the time (when shown one of each). It would need better generators to be interesting.

## Limits

- "Bring back" means exactly the same start times inside the bar, so slightly changed rhythms are not counted.
- Excerpts are 8 bars. Songs also repeat over longer distances.
- In the pilot the returned bars are simply bars 1 to 4 placed in bars 5 to 8. Exact returns make a slightly bigger jump at the bar line (3.1 against 2.4 semitones).
- About fifteen searches, not a systematic review.
- Nobody has rated the example melodies.
