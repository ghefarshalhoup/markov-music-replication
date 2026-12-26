# Memory dial: report

Step 5 of the experiment. Plan and bet, committed before the run: [`memory_dial_plan.md`](memory_dial_plan.md). All numbers: [`results/memory_dial/summary.md`](../results/memory_dial/summary.md).

> **Later correction:** a better tuned table did learn the returning rhythm with points at the end, after about 632,000 melodies. See [`network_dial_report.md`](network_dial_report.md).

## Answer

**Yes, memory makes training much harder, even when the luck is the same.** For the two real rules, *when the points arrive* matters at least as much: with points only at the end of the melody, neither was learned.

![Left: practice needed by length of memory. Right: two real rules against memory-free rules with the same luck](../results/memory_dial/memory_dial.png)

**One rule, only the memory changes** ("the last note repeats the note this many notes back"):

| | 1 note back (no extra memory) | 16 notes back | |
|---|---|---|---|
| Practice, 1 in 30 by luck | 620 | 41,000 | 66 times more |
| Practice, 1 in 300 by luck | 6,600 | 147,000 | 22 times more |

Making the rule 10 times rarer costs 4 to 11 times more practice.

**Two real rules:**

| | Stays within an octave | Opening rhythm returns |
|---|---|---|
| Tries per good melody by sorting | 40 | 29 |
| Practice, memory-free rules with the same luck (median of 5, range) | 2,700 (1,100 to 34,000) | 2,900 (900 to 29,000) |
| Practice, points at the end of the melody | not learned in 3,000,000 (reached 26%) | not learned in 3,000,000 (reached 69%) |
| Practice, points as soon as it is decided | 120,000 | 370,000 |
| Training is then cheaper from | about 3,200 melodies | about 13,000 melodies |
| Learner without memory, points as soon as decided | not learned (44%) | not learned (4%) |

So for these rules sorting wins unless you want thousands of melodies.

## The bets

| Who | Bet | Result |
|---|---|---|
| Claude | Both real rules need at least 10 times the practice of memory-free rules with the same luck | **Right.** Over 1,000 times with points at the end; 46 and 125 times with early points |
| Claude | *How much* to remember matters more than *how long* | **Wrong.** How long: slope 1.34 (1 in 30) and 0.84 (1 in 300). How much showed no rise at all, but that test was weak, see below |
| Allah | none given | |

## Know before trusting it

1. **The early points were added after seeing the first results.** The rules, the memory and the best possible behaviour stay the same; only the moment of the points moves. Every one of the 20 runs then reached 80%, for both rules. So the first failure was not caused by memory alone.
2. **"How much to remember" was not tested well.** With few groups the luck could not be set as planned: 2 groups gave 1 in 15 instead of 1 in 30 or 300, and 4 groups gave 1 in 69 instead of 1 in 300. Among the three settings that had the right luck (4, 8 and 37 groups at 1 in 30), practice fell as the number grew. Fewer groups also change which notes can lead to a match, so this says little about memory.
3. **"Not learned" means not within 3,000,000 melodies.** Both rules were still improving.
4. **The real rules differ from their twins in more than memory.** They depend on the whole melody, not only its ending. Memory alone is shown by the first table, not by the second.
5. **This learner is a table and cannot generalise.** What it learns about one opening says nothing about another. A neural network might need much less practice here. That is the most important open question for the thesis.
6. **The melodies are not yet perfect at the 80% line:** 0.7 to 1.4 bits per piece from the best behaviour. Sorting has no such error.

## Checks

The learner with memory gives the same values as the module's learner on a state that holds the memory, from the same random numbers, for all rules and both timings of the points (`tests/test_memory_dial.py`).
