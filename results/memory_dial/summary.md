# Memory dial

Plan: `reports/memory_dial_plan.md`. Medians of 20 training runs.

**Two caveats.** The "how much" settings with 2 groups, and with 4 and 8 groups at 1 in 300, did not get the luck they were meant to have (see their tries), so their slopes above are not valid. The real rules were run again with earlier points: `early_points.json` and the report.

| Slope of log(practice) | Slope | 95% interval | Settings |
|---|---|---|---|
| how long, gap 2 to 16, 1 in 30 | 1.34 | 1.32 to 1.50 | 4 |
| how much, 2 to 37 groups, 1 in 30 | -0.04 | -0.09 to -0.03 | 4 |
| how long, gap 2 to 16, 1 in 300 | 0.84 | 0.67 to 0.87 | 4 |
| how much, 2 to 37 groups, 1 in 300 | 0.49 | 0.40 to 0.49 | 4 |

| Rule | Tries by sorting | Practice to 80% | Runs there | Tipping point | Bits off at 80% | States |
|---|---|---|---|---|---|---|
| repeat the note 1 back | 30 | 619 | 20/20 | 22 | 1.00 | 1,470 |
| repeat the note 2 back | 30 | 2,660 | 20/20 | 92 | 1.03 | 2,000 |
| repeat the note 4 back | 30 | 3,830 | 20/20 | 133 | 1.00 | 2,630 |
| repeat the note 8 back | 30 | 11,400 | 20/20 | 398 | 0.85 | 4,820 |
| repeat the note 16 back | 30 | 41,000 | 20/20 | 1,430 | 0.71 | 11,400 |
| same group as the note 8 back, 2 groups | 15 | 9,540 | 20/20 | 689 | 0.77 | 2,320 |
| same group as the note 8 back, 4 groups | 30 | 28,500 | 20/20 | 990 | 0.80 | 2,810 |
| same group as the note 8 back, 8 groups | 30 | 19,800 | 20/20 | 688 | 0.89 | 3,330 |
| repeat the note 1 back | 300 | 6,620 | 20/20 | 22 | 1.07 | 2,080 |
| repeat the note 2 back | 300 | 23,700 | 20/20 | 80 | 1.05 | 2,540 |
| repeat the note 4 back | 300 | 34,200 | 20/20 | 114 | 1.06 | 3,380 |
| repeat the note 8 back | 300 | 49,200 | 20/20 | 165 | 0.96 | 5,790 |
| repeat the note 16 back | 300 | 147,000 | 20/20 | 492 | 0.72 | 13,400 |
| same group as the note 8 back, 2 groups | 15 | 9,540 | 20/20 | 689 | 0.80 | 2,310 |
| same group as the note 8 back, 4 groups | 69 | 41,000 | 20/20 | 603 | 0.81 | 2,890 |
| same group as the note 8 back, 8 groups | 288 | 147,000 | 20/20 | 512 | 0.75 | 3,780 |
| within an octave | 40 | not reached | 0/20 | not reached | - | 59,900 |
| within an octave, learner without memory | 40 | not reached | 0/20 | not reached | - | 2,610 |
| twin of "within an octave": end on C5 | 40 | 1,070 | 20/20 | 28 | 0.97 | 1,660 |
| twin of "within an octave": end on C4 | 40 | 4,600 | 20/20 | 119 | 0.84 | 2,020 |
| twin of "within an octave": end on F5 | 40 | 2,030 | 20/20 | 52 | 0.79 | 1,790 |
| twin of "within an octave": end on C3 | 40 | 34,200 | 20/20 | 882 | 0.72 | 2,340 |
| twin of "within an octave": end on C#4 | 40 | 2,660 | 20/20 | 69 | 0.74 | 1,940 |
| opening rhythm returns | 29 | not reached | 0/20 | not reached | - | 7,800,000 |
| opening rhythm returns, learner without memory | 29 | not reached | 0/20 | not reached | - | 1,680 |
| twin of "opening rhythm returns": end on C5 | 29 | 892 | 20/20 | 32 | 0.94 | 1,610 |
| twin of "opening rhythm returns": end on C4 | 29 | 4,600 | 20/20 | 165 | 0.84 | 1,990 |
| twin of "opening rhythm returns": end on F5 | 29 | 1,540 | 20/20 | 55 | 0.77 | 1,760 |
| twin of "opening rhythm returns": end on C3 | 29 | 28,500 | 20/20 | 1,020 | 0.76 | 2,330 |
| twin of "opening rhythm returns": end on C#4 | 29 | 2,930 | 20/20 | 105 | 0.79 | 1,970 |
