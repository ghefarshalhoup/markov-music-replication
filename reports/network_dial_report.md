# Network against table: report

Plan, bets and two amendments: [`network_dial_plan.md`](network_dial_plan.md). All numbers: [`results/network_dial/summary.md`](../results/network_dial/summary.md).

## Answer

**It depends on the rule. The network needs about 30 times less practice for "stay within an octave", but about 3 times more for "bring the opening rhythm back" when the points come at once, and it was never faster on "repeat an earlier note".** So learning by heart was the wall for one rule, not for memory in general.

![Practice needed by table and network](../results/network_dial/network_dial.png)

Practice melodies until the rule is followed 80% of the time *and* the melodies stay close to the best possible (the clean line):

| Rule | Table | Network | |
|---|---|---|---|
| Octave, points at once | 527,000 | 18,000 | network 29 times less |
| Octave, points at the end | not there after 1,000,000 | 31,000 | network at least 32 times less |
| Rhythm returns, points at once | 71,000 | 212,000 | network 3 times more |
| Rhythm returns, points at the end | 632,000 | 279,000 | network 2.3 times less |
| Repeat the note 1 back, 1 in 30 | 680 | 6,100 | network 9 times more |
| Repeat the note 16 back, 1 in 30 | 19,800 | 26,100 | network 1.3 times more |
| Repeat the note 16 back, 1 in 300 | 54,000 | 3 of 6 runs there by 1,000,000 | network much more |

**A guess at why, not tested:** the octave rule is about nearness. What holds for one low note nearly holds for its neighbour, so carrying over helps. Repeating a note or a rhythm is about an exact match, and nearly right is wrong.

## The network cheats if you let it

With only "follow the rule 80% of the time" as the goal, the network finished the octave rule after about **500 melodies**, by squeezing every melody into a few notes. This showed up in tuning, so a second finish line that checks quality was added before the test.

| Octave rule, points at once | Sorting | Network, rule only | Network, clean line |
|---|---|---|---|
| Patterns two melodies share | 2.5% | **28%** | 2.5% |
| Melodies that are unique | 100% | **81%** | 100% |
| Longest stretch from a training song (in steps between notes) | 7.3 | **11.3** | 7.4 |

At the clean line, variety and copying are close to those of sorting for both learners and all three rules measured. The table is slightly less varied on "16 notes back" (2.1% shared patterns against 1.7%) and copies slightly longer stretches on the rhythm rule (15.3 against 14.2).

## Computing time

A practice melody costs the network about 70 to 90 millionths of a second, the table mostly 7 to 17. In seconds the network wins only on the octave rule (1.7 against 7.6 with points at once). Counted in time, training pays off much later than counted in melodies: for the network on the octave rule with points at once, after about 14,000 melodies instead of 470. Making a melody with the plain chain is very cheap here; with a large music model as the base this would look different.

## The bets

All judged on both lines, against the tuned table.

| Claude's bet | Result |
|---|---|
| Rhythm (points at once): network needs at most 1/10 | **Wrong.** It needs about 3 times more |
| It helps less with the octave than with the rhythm | **Wrong.** The other way round |
| Late points still cost the network at least 3 times more | **Wrong.** 1.7 times (octave) and 1.3 times (rhythm) on the clean line, about 1 on the rule line |
| The climb with longer memory gets flatter | **Not decided.** Yes at 1 in 30 (slope 0.38 against 1.17). At 1 in 300 the network did not reach 80% at 16 notes back, so it has no slope there |

Allah gave no bet.

## A correction to the memory dial

There, the table did not learn the returning rhythm in 3,000,000 melodies with points at the end. The tuned table did in **632,000**. It learns a melody from its last note back, so points reach the opening faster. Part of that failure came from how the table learned, not from the rule. The octave rule with late points still fails.

## Know before trusting it

1. **6 runs per setting, at most 1,000,000 melodies.** Reduced from 10 and 3,000,000 before any test result, because the network is slow.
2. **Each learner got 9 settings on the same 3 tuning rules.** Two of those are octave-like (within 16 semitones) and none is about rhythm. That may favour the octave for both. The setting chosen for the table is worse on the octave with early points than the module's (212,000 against 122,000 on the rule line). Against 122,000 the network is still about 7 times better.
3. **One small network.** Its size and the way it sees the music were not tuned. A network built to compare notes might do much better on exact matches.
4. **The network only steers the chain.** This is not a neural composer.
5. **Copying was compared with sorting, not with real songs' own overlap.**

## Checks

The gradient is checked against small nudges, the network starts exactly at the baseline, and on toy songs both learners come within 0.25 bits of the known best score for all three kinds of rule (`tests/test_network_dial.py`).
