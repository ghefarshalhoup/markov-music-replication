# How rare are musical rules by luck?

10,000,000 melodies of 8 bars from the plain baseline (n = 1), with no training on any rule.
"Tries" is the price of rejection sampling: melodies made for each one kept.

| Rule | Met by luck | Tries per keeper (95% interval) | Real training songs |
|---|---|---|---|
| white keys only | 88.9% | 1.1 (1.1 to 1.1) | 94% |
| one highest note | 51.6% | 1.9 (1.9 to 1.9) | 40% |
| end on C | 21.4% | 4.7 (4.7 to 4.7) | 84% |
| room to breathe | 16.9% | 5.9 (5.9 to 5.9) | 22% |
| end on a long note | 6.4% | 16 (16 to 16) | 79% |
| one arch | 4.4% | 23 (23 to 23) | 5% |
| opening rhythm returns | 3.4% | 29 (29 to 29) | 19% |
| within an octave | 2.5% | 40 (40 to 40) | 48% |
| singable ending | 0.042% | 2,400 (2,300 to 2,400) | not measured |
| opening bar returns | 0.00096% | 100,000 (85,000 to 130,000) | 7% |
| opening two bars return | 0% | none found (over 2,600,000) | 1% |

## What each rule means

- **white keys only**: every note belongs to C major.
- **one highest note**: the highest note is played only once.
- **end on C**: the last note is a C.
- **room to breathe**: at least one rest in bars 1-4 and one in bars 5-8.
- **end on a long note**: the last thing heard is a note of at least half a bar.
- **one arch**: the average pitch of the bars rises to one peak, then falls; the peak is not the first or last bar.
- **opening rhythm returns**: the rhythm of bar 1 (3+ notes) comes back exactly in a later bar.
- **within an octave**: highest and lowest note are at most 12 semitones apart.
- **singable ending**: within an octave, white keys only, and ending on a long C.
- **opening bar returns**: bar 1 (3+ notes) comes back exactly, notes and rhythm, in a later bar.
- **opening two bars return**: bars 1-2 (3+ notes each) come back exactly at bar 3 or later.

Real songs: 662 excerpts of 8 bars from the 80 training songs. The two ending rules use the ends of whole songs, because an excerpt has no real ending. Rests longer than the longest kept length are shortened, as in the baseline.

## Checks

| Rule | Fast count | Exact calculation | Repository's own generator (40,000 pieces) | Difference in standard errors |
|---|---|---|---|---|
| white keys only | 88.9% | 88.9% | 89.0% | +0.1 |
| one highest note | 51.6% | - | 51.7% | +0.2 |
| end on C | 21.4% | 21.5% | 21.6% | +0.9 |
| room to breathe | 16.9% | - | 16.8% | -0.4 |
| end on a long note | 6.4% | 6.4% | 6.4% | +0.4 |
| one arch | 4.4% | - | 4.5% | +1.3 |
| opening rhythm returns | 3.4% | - | 3.4% | +0.2 |
| within an octave | 2.5% | 2.5% | 2.4% | -1.8 |
| singable ending | 0.042% | - | 0.03% | -1.2 |
| opening bar returns | 0.00096% | 0.00088% * | 0.005% | +2.6 |
| opening two bars return | 0% | 3e-09% * | 0% | +0.0 |

\* The rhythms are counted and the chance that the pitches repeat too is calculated, so rules too rare to count still get a number. For the two-bar rule this is the only estimate: about one melody in 33,000,000,000.

`tests/test_rule_rarity.py` also checks that the fast and the plain version of every rule agree melody by melody.
