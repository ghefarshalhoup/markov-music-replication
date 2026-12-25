# Rarity dial: report

Steps 1 to 4 of the experiment. Plan and bet, committed before the run: [`rarity_dial_plan.md`](rarity_dial_plan.md). All numbers: [`results/rarity_dial/summary.md`](../results/rarity_dial/summary.md).

## Answer

**When only the luck changes and the memory stays the same, practice grows more slowly than sorting. So the rarer the rule, the sooner training pays off.**

![Left: practice needed for 37 last notes. Right: the tipping point when only the luck of a note changes](../results/rarity_dial/rarity_dial.png)

| | "End on C" | A rare last note (C#4) |
|---|---|---|
| Tries per good melody by sorting | 4.7 | 9,500 |
| Practice until the rule is followed 80% of the time | 160 | 12,000 |
| Training is cheaper from | about 47 melodies | about 1 to 2 melodies |
| Practice until close to the perfect answer | 14,000 | 140,000 |
| Training is cheaper from, if you ask for that | about 3,900 melodies | about 15 melodies |

"Close to the perfect answer" is the module's own stopping rule, 0.01 bits per choice.

## The bet

Practice grows as (tries by sorting)^slope, and sorting has slope 1.

| Who | Bet | Result |
|---|---|---|
| Claude, before the run | 0.85, wrong below 0.6 or above 1.1 | **Wrong.** The slope is 0.50 (95% interval 0.39 to 0.63). The interval just touches 0.6, the estimate does not |

It stays at 0.49 and 0.61 when the best possible behaviour is set to 85% and 99%, and is 0.66 for the 12 pitch classes. All 2,460 runs reached the 80% line.

## Four things to know before trusting it

1. **Following the rule is not the same as doing it well.** At the 80% line the learner is still 1.3 bits per piece from the perfect answer on "end on C", and up to 6.5 on rare notes. Sorting has no such error. Getting close takes about 90 times more practice on "end on C".
2. **The first dial alone does not prove the answer.** Rare notes also have fewer notes leading to them (correlation -0.95 on log scales), so it turned two things at once. Among the 22 notes up to 1 in 530, practice grew as fast as sorting (slope 1.02). The gain came from the 15 rarer notes, which have at most 4 ways in. With the number of ways in added, the slope became 1.17 (0.87 to 1.48).
   So a second dial was **added after seeing these results**. It changes only the luck of one note and keeps all its ways in. The slope is 0.24 to 0.73 for five different notes, below 1 for each. The main answer rests on this dial.
3. **Rarity is not the whole story.** At the same luck, 1 in 10, training pays off after about 60 melodies for C5 and about 2,800 for C3. Which note it is matters as much as how rare it is. Why is not tested yet.
4. **It may level off.** For C5 the tipping point stops falling at about 9 melodies, from 1 in 1,000 on. A fixed cost plus a cost that grows with rarity would look like this. That is a guess.

Two limits on what this covers:
- The reward was raised for rarer rules, using the exact table, so that the best behaviour always reaches 90%. A real generator would need another way to choose it.
- These rules need almost no memory, and the learner is a small table, not a neural network.

## The earlier estimate of 2,900 melodies

It assumed 10,000 practice melodies for "end on C". The module only looked for the first time after 10,000, so that was an upper limit. The answer depends on what counts as learned: about 47 melodies for following the rule, about 3,900 for being close to perfect.

## Changes from the plan

- The clean dial was added (`scripts/run_clean_rarity_dial.py`).
- The "best moment to stop" measure is not used. It takes the best value of a noisy average of 20 runs, which makes it too low.
- The first attempt was cut off by a time limit before giving any result. The kernel was made faster and still passes the test against the module's learner.

## Checks

- The module's practice results come out again to 15 digits.
- The compiled learner gives the same values as the module's learner from the same random numbers (`tests/test_rarity_dial.py`).
