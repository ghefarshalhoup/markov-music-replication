# Memory dial: plan, fixed before the run

Step 5 of the experiment. **Question:** does a rule that needs memory take more practice than an equally rare rule that needs none?

Written and committed before any practice result on a memory rule was seen. Seen before: the rarity dial, the luck of each rule, and the learner's speed and number of states.

## The bet

| Who | Bet | When |
|---|---|---|
| Claude | Yes. Both the octave and the returning-rhythm rule need **at least 10 times** the practice of memory-free rules with the same luck. Wrong if either needs less than 3 times | before the run (this commit) |
| Claude | *How much* must be remembered matters more than *how long*: slope of log(practice) at least 0.6 on the number of things to remember, at most 0.4 on how long. Wrong if the order is the other way round | before the run |
| Allah | none given. Allah said "start" on 26 December 2026 without a bet | |

**Why.** The learner is a table with no way to generalise. What it learns with "I remember a C" says nothing about "I remember a D", so each memory must be learned on its own.

## Part 1: the memory dial (only the memory changes)

The octave rule and the returning-rhythm rule differ in much more than memory, so comparing those two cannot isolate it. The rarity dial had the same trap. So the main test is one family of rules: **the last note repeats the note `gap` notes before it.**

- **How long:** gap 1, 2, 4, 8, 16. Gap 1 needs no extra memory, because the learner already sees the last note. It is the control.
- **How much:** at gap 8, the last note only has to be in the same *group* as the earlier note: 2, 4 or 8 groups from low to high (about equally common), or every pitch its own group.
- **Same luck everywhere:** the chance of the matching notes at the last step is scaled so that luck is exactly 1 in 30, and again 1 in 300.

## Part 2: two real rules

| Rule | Tries by luck | Must remember |
|---|---|---|
| Stays within an octave | 40 | lowest and highest note so far |
| Opening rhythm returns | 28 | the whole rhythm of bar 1, and whether this bar matches so far |

- **Memory-free twins:** the rarity dial's five notes (C5, C4, F5, C3, C#4), each scaled to exactly the same luck as the rule. Compared with the median of the five, and with their full range, because notes differ a lot.
- **Without the memory:** the same two rules, but the learner only sees what the module's agents see.
- **Rhythm** starts from the baseline's finished bar-aware sampler, so that practice is not spent on learning to fill bars.

These twins match in luck only. A difference in part 2 shows what real memory rules cost; part 1 shows whether memory is the cause.

## Same as on the rarity dial

Soft Q-learning with the module's settings; reward raised so the best behaviour follows the rule 90% of the time; practice needed is the first of three checks in a row at 80% or more; 20 runs per setting; at most 3,000,000 practice melodies.

## Different

- **Checks** come every 20% more practice, from 100 melodies on, and play 5,000 melodies without learning, because the exact calculation is too large with memory. Each rate has a standard error of about 0.6 points.
- **Distance from the best behaviour** is measured in the other direction, KL(learned || best), because it can be calculated from played melodies: best score minus the learner's score.
- **State limit:** 8,000,000 states per run for the rhythm rule and 4,000,000 for the others (computer memory). A run that fills this up counts as not reaching the line.
- **Tipping point:** practice / (tries by sorting - tries after training), as before.

Slopes are least squares on logs, with 95% intervals from resampling the runs of each setting. A setting whose median run does not reach the line is reported and left out of the slope, which is then a lower limit.
