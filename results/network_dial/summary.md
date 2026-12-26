# Network against table

Plan: `reports/network_dial_plan.md`. Medians of 6 training runs, at most 1,000,000 melodies each (untuned table: 20).

Settings chosen by tuning: {'rule': {'table': {'power': 0.5, 'trace': 0.0}, 'network': {'rate': 0.003, 'trace': 1.0}}, 'clean': {'table': {'power': 0.5, 'trace': 0.0}, 'network': {'rate': 0.001, 'trace': 0.0}}}

| Slope of log(practice) on notes back (2 to 16) | Slope | 95% interval |
|---|---|---|
| rule line, table, 1 in 30 | 1.17 | 0.92 to 1.29 |
| rule line, network, 1 in 30 | 0.55 | 0.41 to 1.11 |
| clean line, table, 1 in 30 | 1.17 | 0.92 to 1.29 |
| clean line, network, 1 in 30 | 0.38 | 0.30 to 0.46 |
| rule line, table, 1 in 300 | 0.34 | 0.11 to 0.50 |
| clean line, table, 1 in 300 | 0.34 | 0.12 to 0.51 |

## Rule line

| Rule | Tries | Untuned table (rule line) | Tuned table | Network | Runs there (table, network) | Rate at the end (table, network) |
|---|---|---|---|---|---|---|
| note 1 back, 1 in 30 | 30 | 619 | 681 | 10,500 | 6, 6 | 0.83, 0.85 |
| note 2 back, 1 in 30 | 30 | 2,660 | 1,700 | 13,700 | 6, 6 | 0.83, 0.83 |
| note 4 back, 1 in 30 | 30 | 3,830 | 3,200 | 26,100 | 6, 6 | 0.83, 0.85 |
| note 8 back, 1 in 30 | 30 | 11,400 | 6,620 | 45,100 | 6, 6 | 0.85, 0.85 |
| note 16 back, 1 in 30 | 30 | 41,000 | 19,800 | 41,000 | 6, 6 | 0.85, 0.86 |
| note 1 back, 1 in 300 | 300 | 6,620 | 4,910 | 499,000 | 6, 5 | 0.83, 0.82 |
| note 2 back, 1 in 300 | 300 | 23,700 | 24,100 | 279,000 | 6, 5 | 0.84, 0.83 |
| note 4 back, 1 in 300 | 300 | 34,200 | 31,300 | not reached | 6, 1 | 0.83, 0.74 |
| note 8 back, 1 in 300 | 300 | 49,200 | 28,500 | not reached | 6, 1 | 0.83, 0.76 |
| note 16 back, 1 in 300 | 300 | 147,000 | 54,100 | not reached | 6, 0 | 0.84, 0.73 |
| within an octave, 1 in 40 | 40 | not reached | not reached | 550 | 0, 6 | 0.60, 0.86 |
| within an octave, 1 in 40, early points | 40 | 122,000 | 212,000 | 473 | 6, 6 | 0.85, 1.00 |
| opening rhythm returns, 1 in 29 | 29.2 | not reached | 632,000 | 194,000 | 6, 6 | 0.86, 0.83 |
| opening rhythm returns, 1 in 29, early points | 29.2 | 366,000 | 70,900 | 188,000 | 6, 6 | 0.83, 0.83 |

| Rule | Tipping point in melodies (table, network) | Practice seconds (table, network) | Tipping point in time (table, network) | Bits off at the line (table, network) |
|---|---|---|---|---|
| note 1 back, 1 in 30 | 23.7, 365 | 0.0232, 1.16 | 208, 22,500 | 1.15, 0.759 |
| note 2 back, 1 in 30 | 58.9, 477 | 0.0325, 1.49 | 291, 28,600 | 1.18, 0.836 |
| note 4 back, 1 in 30 | 111, 907 | 0.0484, 2.09 | 432, 37,200 | 1.13, 0.795 |
| note 8 back, 1 in 30 | 230, 1,570 | 0.0794, 4.7 | 714, 86,200 | 1.1, 0.669 |
| note 16 back, 1 in 30 | 688, 1,430 | 0.211, 4.44 | 1,850, 82,000 | 0.944, 0.755 |
| note 1 back, 1 in 300 | 16.4, 1,670 | 0.06, 42.6 | 50.8, 37,300 | 1.11, 0.831 |
| note 2 back, 1 in 300 | 80.8, 935 | 0.191, 26.5 | 162, 23,200 | 1.12, 0.939 |
| note 4 back, 1 in 300 | 105, not reached | 0.261, not reached | 221, not reached | 1.08, not reached |
| note 8 back, 1 in 300 | 95.3, not reached | 0.273, not reached | 231, not reached | 1.19, not reached |
| note 16 back, 1 in 300 | 181, not reached | 0.455, not reached | 384, not reached | 1.07, not reached |
| within an octave, 1 in 40 | not reached, 14.2 | not reached, 0.0479 | not reached, 456 | not reached, 7.49 |
| within an octave, 1 in 40, early points | 5,460, 12.2 | 2.37, 0.0432 | 15,900, 392 | 1.76, 32.1 |
| opening rhythm returns, 1 in 29 | 22,600, 6,940 | 8.76, 22.1 | 64,100, 266,000 | 1.03, 0.653 |
| opening rhythm returns, 1 in 29, early points | 2,540, 6,730 | 0.913, 17.2 | 6,700, 233,000 | 1.22, 0.691 |

## Clean line

| Rule | Tries | Untuned table (rule line) | Tuned table | Network | Runs there (table, network) | Rate at the end (table, network) |
|---|---|---|---|---|---|---|
| note 1 back, 1 in 30 | 30 | 619 | 681 | 6,070 | 6, 6 | 0.83, 0.86 |
| note 2 back, 1 in 30 | 30 | 2,660 | 1,700 | 11,400 | 6, 6 | 0.83, 0.86 |
| note 4 back, 1 in 30 | 30 | 3,830 | 3,200 | 16,500 | 6, 6 | 0.83, 0.86 |
| note 8 back, 1 in 30 | 30 | 11,400 | 6,620 | 19,800 | 6, 6 | 0.85, 0.85 |
| note 16 back, 1 in 30 | 30 | 41,000 | 19,800 | 26,100 | 6, 6 | 0.85, 0.85 |
| note 1 back, 1 in 300 | 300 | 6,620 | 4,910 | 21,800 | 6, 6 | 0.83, 0.83 |
| note 2 back, 1 in 300 | 300 | 23,700 | 24,100 | 65,000 | 6, 6 | 0.84, 0.85 |
| note 4 back, 1 in 300 | 300 | 34,200 | 31,300 | 112,000 | 6, 6 | 0.83, 0.85 |
| note 8 back, 1 in 300 | 300 | 49,200 | 28,500 | 125,000 | 6, 6 | 0.83, 0.83 |
| note 16 back, 1 in 300 | 300 | 147,000 | 54,100 | not reached | 6, 3 | 0.84, 0.81 |
| within an octave, 1 in 40 | 40 | not reached | not reached | 31,300 | 0, 6 | 0.60, 0.84 |
| within an octave, 1 in 40, early points | 40 | 122,000 | 527,000 | 18,100 | 6, 6 | 0.87, 0.89 |
| opening rhythm returns, 1 in 29 | 29.2 | not reached | 632,000 | 279,000 | 6, 6 | 0.86, 0.84 |
| opening rhythm returns, 1 in 29, early points | 29.2 | 366,000 | 70,900 | 212,000 | 6, 6 | 0.83, 0.83 |

| Rule | Tipping point in melodies (table, network) | Practice seconds (table, network) | Tipping point in time (table, network) | Bits off at the line (table, network) |
|---|---|---|---|---|
| note 1 back, 1 in 30 | 23.7, 211 | 0.0226, 0.418 | 201, 5,500 | 1.15, 0.529 |
| note 2 back, 1 in 30 | 58.9, 398 | 0.0282, 0.781 | 247, 10,300 | 1.18, 0.55 |
| note 4 back, 1 in 30 | 111, 573 | 0.038, 1.12 | 333, 14,700 | 1.13, 0.472 |
| note 8 back, 1 in 30 | 230, 688 | 0.0625, 1.53 | 549, 20,500 | 1.1, 0.48 |
| note 16 back, 1 in 30 | 688, 908 | 0.156, 1.9 | 1,330, 24,300 | 0.944, 0.469 |
| note 1 back, 1 in 300 | 16.4, 72.8 | 0.0623, 1.85 | 52.7, 1,620 | 1.11, 0.897 |
| note 2 back, 1 in 300 | 80.8, 217 | 0.164, 4.64 | 139, 4,060 | 1.12, 0.867 |
| note 4 back, 1 in 300 | 105, 376 | 0.242, 8.62 | 204, 7,530 | 1.08, 0.782 |
| note 8 back, 1 in 300 | 95.3, 417 | 0.222, 9.09 | 187, 8,020 | 1.19, 0.85 |
| note 16 back, 1 in 300 | 181, not reached | 0.369, not reached | 311, not reached | 1.07, not reached |
| within an octave, 1 in 40 | not reached, 809 | not reached, 2.92 | not reached, 26,900 | not reached, 0.62 |
| within an octave, 1 in 40, early points | 13,600, 466 | 7.56, 1.65 | 49,700, 14,100 | 1.46, 1.45 |
| opening rhythm returns, 1 in 29 | 22,600, 9,990 | 8.9, 21.4 | 65,400, 213,000 | 1.03, 0.479 |
| opening rhythm returns, 1 in 29, early points | 2,540, 7,550 | 0.89, 18.2 | 6,540, 185,000 | 1.22, 0.406 |

## Damage

| Damage | Who | patterns shared by two melodies | unique melodies | longest stretch from a training song | patterns found in training songs |
|---|---|---|---|---|---|
| note 16 back | sorting | 0.017 | 1.000 | 7.164 | 0.708 |
| note 16 back | table, rule line | 0.021 | 1.000 | 7.307 | 0.741 |
| note 16 back | network, rule line | 0.017 | 1.000 | 7.163 | 0.707 |
| note 16 back | table, clean line | 0.021 | 1.000 | 7.307 | 0.741 |
| note 16 back | network, clean line | 0.017 | 1.000 | 7.161 | 0.714 |
| within an octave | sorting | 0.025 | 1.000 | 7.343 | 0.796 |
| within an octave | table, rule line | 0.025 | 1.000 | 7.404 | 0.786 |
| within an octave | network, rule line | 0.277 | 0.807 | 11.305 | 0.914 |
| within an octave | table, clean line | 0.026 | 1.000 | 7.463 | 0.793 |
| within an octave | network, clean line | 0.025 | 1.000 | 7.418 | 0.793 |
| opening rhythm returns | sorting | 0.168 | 1.000 | 14.167 | 0.951 |
| opening rhythm returns | table, rule line | 0.172 | 1.000 | 15.348 | 0.956 |
| opening rhythm returns | network, rule line | 0.175 | 1.000 | 14.755 | 0.955 |
| opening rhythm returns | table, clean line | 0.172 | 1.000 | 15.348 | 0.956 |
| opening rhythm returns | network, clean line | 0.172 | 1.000 | 14.401 | 0.953 |

"not reached" for a tipping point in time also means: a good melody costs more time from the learner than from sorting.
