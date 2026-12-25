# Rarity dial: plan, fixed before the run

**Question.** When is it worth training a generator on a rule, instead of making many melodies and keeping the good ones ("sorting")? This first part asks: *how does the practice needed grow as a rule gets rarer, when the memory it needs stays the same?*

Written and committed before any rule on the dial was run. Seen before writing: the warm-up on "end on C" (below), the exact luck of every last note, and the earlier rarity counts.

## The bet

*This is a provisional bet by Claude. Allah's own bet had not been given when this was committed; it goes in the table with its time when it comes.*

Write practice needed as `practice ~ (1 / luck)^slope`. Sorting always has slope 1: twice as rare costs twice as many tries. So the slope says who gains as rules get rarer.

| Slope of practice | What it means | |
|---|---|---|
| well below 1 | practice grows slower than sorting: the rarer the rule, the sooner training pays | "clean line" |
| about 1 | both grow together: the tipping point hardly moves with rarity | |
| well above 1, or training never gets there | training fails on rare rules | "hill" |

**Claude's bet: slope 0.85.** The learner must stumble on the rule before it can learn from it, and that takes about 1 / luck pieces, just like sorting. The bet is **wrong if the slope is below 0.6 or above 1.1**.

| Who | Bet | When |
|---|---|---|
| Claude (provisional) | 0.85, wrong below 0.6 or above 1.1 | before the dial was run (this commit) |
| Allah | not given yet | |

## Warm-up

`scripts/practise_agents.py` must give the module's `results/mdp/practice.json` again. It did: every number agrees to 15 digits, apart from the timings.

The warm-up also showed that the module first looked after 10,000 pieces, so 10,000 is an upper limit on the practice "end on C" needs, not the amount. The dial therefore looks from piece 10 on.

## The dial

- **Rules.** "The last note is exactly this pitch", for all 37 pitches the chain can play. No pitch is left out. Luck runs from about 1 in 8 to 1 in 28,000. Each asks for the same memory: the last note and the number of notes left, which the module's pitch agent already sees.
- **Second dial.** "The last note is this pitch class", for all 12 (C is the module's rule).
- **Learner.** The module's soft Q-learning, unchanged: start from the data, step 1 / visits^0.7. No setting is tuned per rule. A compiled version is used; a test shows it gives the module's Q values from the same random numbers.
- **World.** The note counts of 5,000 rhythms from the plain baseline.
- **Reward strength.** With one fixed strength, rare rules would fail for a dull reason: at the module's 2.94 even *perfect* behaviour cannot reach 80% on a rule rarer than about 1 in 5. So each rule gets the strength at which the exact best behaviour follows it **90%** of the time. This makes the strength grow with rarity, so the dial measures rarity *with the reward raised to match*.
- **Repeats.** 20 training runs per rule, different seeds.
- **Budget.** At most 3,000,000 practice pieces per run. Not getting there is a result and is reported.

## What is measured

After 10 pieces and then every 10% more, exactly (no sampling): how often the learner's behaviour follows the rule, and its distance from the exact best behaviour.

1. **Practice needed (main):** pieces until the rule is followed at least 80% of the time, at three checks in a row (the first counts).
2. **Slope (main):** least squares of log(median practice) on log(1 / luck) over the 37 pitches; 95% interval by resampling the rules. If a rule's median run does not finish, it is reported and the slope is given as a lower limit.
3. **Tipping point:** the number of melodies wanted at which training becomes cheaper, `practice / (1 / luck - 1 / rate after training)`. Given for the 80% line, and for the best moment to stop (the smallest value over all checks, using the average of the 20 runs).
4. **Damage:** bits per piece from the exact best behaviour at the 80% line, and pieces until the module's own stopping rule (0.01 bits per choice). Sorting has no damage: its keepers are exact by construction.

**Robustness.** The same with best behaviour at 85% and 99%; the slope over rules rarer than 1 in 30 only; and the slope with the number of different notes that can come before the target added, because a note reached from only one other note may be harder for a reason other than rarity.

**Not counted.** The effort of choosing the strength, which uses the exact table; a real generator would not have one. Good melodies made during practice are thrown away, which counts slightly against training.

After this part the work pauses, so that Allah can look at the curve before memory is added.
