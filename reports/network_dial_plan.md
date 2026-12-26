# Network against table: plan, fixed before the run

**Question.** The table learns every state by heart. Does a small neural network, which can carry over what it learned from one state to similar ones, need less practice on rules that need memory?

Written and committed before any practice result of the network on these rules was seen, apart from tests on toy songs of 7 notes. Seen before: everything in the rarity and memory reports, and the network's speed.

## The bet

| Who | Bet | Wrong if |
|---|---|---|
| Claude | The network helps a lot with the returning rhythm (early points): at most 1/10 of the tuned table's practice | more than 1/3 |
| Claude | It helps less with the octave (early points) than with the rhythm | it helps as much or more |
| Claude | Late points still hurt the network: at least 3 times the practice of early points, for both rules | under 3 times for either |
| Claude | The climb with longer memory gets flatter: slope at least 0.3 lower than the tuned table's, averaged over the two lucks | under 0.1 lower |
| Allah | none given. Allah said "go" on 26 December 2026 without a bet | |

## What changes and what does not

- **Same:** songs, baseline, rules, luck, points, reward strength, information in the state, 80% line (first of three checks in a row), 3,000,000 melodies at most.
- **Changed:** the table becomes a network with two hidden layers of 64. It gets the table's state written as features and gives a value for each next note or length. It starts exactly at the baseline.
- **The network steers, it does not compose by itself:** the baseline chain stays underneath, so the best behaviour is still known.

## Fair tuning

The table used the module's settings until now. An untuned table against a tuned network would measure tuning, so **both get 9 settings, the same tuning rules and the same budget:**

| | Settings tried |
|---|---|
| Table | step 1 / visits^(0.5, 0.7, 0.9) x trace (0, 0.9, 1) |
| Network | Adam step size (0.0003, 0.001, 0.003) x trace (0, 0.9, 1) |

*Trace* says how a choice is judged: by the learned value of the next state (0), by what really followed (1), or mostly by what followed (0.9). Both learn a finished melody from its last note back, so points can reach the opening at once. The module's learner could not do that.

- **Tuning rules, not in the test:** repeat the note 6 back at 1 in 100; stay within 16 semitones with late points; the same with early points. 3 runs each, at most 300,000 melodies.
- **Choice:** the setting with the lowest mean log(practice); a run that does not get there counts as 600,000. One setting per learner for everything.
- Not tuned: network size, batch of 32 melodies.

## The test

1. **Clean memory test (matters most):** repeat the note 1, 2, 4, 8, 16 back, at 1 in 30 and 1 in 300.
2. **Two real rules:** octave and returning rhythm, points late and early.

10 runs per setting, for the tuned table and the tuned network. The untuned table's 20 runs from the memory dial are shown next to them.

## Costs

- **Practice melodies**, as before.
- **Computing time:** processor seconds spent on practice, checks left out. Then the tipping point in time: practice time / (time per good melody by sorting - time per good melody after training). Both learners are compiled and run on one core.

## Damage

For the octave, the returning rhythm (early points) and the note 16 back (1 in 30), 1,000 rule-following melodies from each of 5 runs, taken once the 80% line is held, against 1,000 from sorting, which are exactly right by construction:
- **Variety:** share of 4-note patterns that two random melodies have in common; share of unique melodies.
- **Copying:** longest stretch found in a training song, and share of 4-note patterns found there.

Pitch rules are measured on pitch steps, the rhythm rule on lengths, with the module's own functions.

## Amendment after tuning, before any test run

Tuning showed a hole in the 80% line. The network passed it on "within 16 semitones" after about 170 to 500 melodies by squeezing every melody into a few neighbouring notes: 94 to 100% within the rule, but up to 19 bits per piece from the best behaviour. It follows the rule and ruins the music. The table cannot do this so quickly, so the 80% line alone would flatter the network.

So there are now two finish lines, and each learner is tuned for each of them with the same 9 settings, rules and budget:

- **Rule line** (as planned): the rule is followed at least 80% of the time.
- **Clean line** (added): the same, *and* the learner is at most 1.5 bits per piece from the best behaviour, at three checks in a row. 1.5 is a round number just above what the table had at its 80% line on every memory-dial rule (0.7 to 1.45).

The bets are judged on the rule line, as written, and on the clean line next to it. The clean line is the fairer comparison. A tuning run that does not get there counts as 600,000, as before.

## Second amendment: a smaller test, before any test result

The first start of the test was stopped after 20 of 560 runs, without looking at them, because it would have taken over three hours: a melody costs the network about ten times the computing time. The test now has **6 runs per setting** instead of 10, and **at most 1,000,000 melodies** instead of 3,000,000, for both learners. A bet that needs a number beyond 1,000,000 can then only be judged as "at least".

A short trial of the reporting code (one run per rule, at most 3,000 melodies, partly other settings) did show that the network passes the rule line on the octave within 1,000 melodies. The bets were committed before that and are unchanged.
