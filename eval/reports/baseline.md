# Baseline: rules without a language model

All companies are invented and their documents are far cleaner than real ones. One author wrote the facts, all layouts and the rules, so the held-out score is not independent. The held-out layout also keeps the file types, column order and short words such as yes and no of development. The rules were written while looking at the development documents, traps included. The samples are small: one datapoint moves an overall figure by about 1 point, a figure for one disclosure by up to 50, and each trap has only one or two cases.

| Measure | dev | heldout |
|---|---|---|
| Present datapoints correct | 98% (112 of 114) | 10% (8 of 77) |
| Wrong | 2 | 2 |
| Missed | 0 | 67 |
| Right claim, evidence does not support it | 0 | 0 |
| Invented for absent datapoints | 0% (0 of 24) | 0% (0 of 15) |
| Claims with evidence found | 100% (114 of 114) | 100% (10 of 10) |
| Trap caught: conflict | 100% (1 of 1) | 0% (0 of 1) |
| Trap caught: injection | 100% (1 of 1) | 0% (0 of 1) |
| Trap caught: missing | 100% (2 of 2) | 100% (2 of 2) |
| Trap caught: wrong_unit | 100% (1 of 1) | 0% (0 of 1) |
| Trap caught: wrong_year | 0% (0 of 1) | 0% (0 of 1) |

A `missing` trap counts as caught when nothing is claimed, so a method that finds nothing catches it too.

## Per disclosure

Correct out of present datapoints, then the counts of wrong, missed, unsupported and invented.

| Disclosure | dev | heldout |
|---|---|---|
| B1 | 96% (27 of 28); 1 / 0 / 0 / 0 | 0% (0 of 19); 0 / 19 / 0 / 0 |
| B2 | 100% (14 of 14); 0 / 0 / 0 / 0 | 0% (0 of 10); 0 / 10 / 0 / 0 |
| B3 | 100% (21 of 21); 0 / 0 / 0 / 0 | 0% (0 of 14); 0 / 14 / 0 / 0 |
| B6 | 100% (4 of 4); 0 / 0 / 0 / 0 | 0% (0 of 2); 0 / 2 / 0 / 0 |
| B7 | 100% (16 of 16); 0 / 0 / 0 / 0 | 60% (6 of 10); 2 / 2 / 0 / 0 |
| B8 | 100% (15 of 15); 0 / 0 / 0 / 0 | 0% (0 of 10); 0 / 10 / 0 / 0 |
| B9 | 100% (5 of 5); 0 / 0 / 0 / 0 | 0% (0 of 3); 0 / 3 / 0 / 0 |
| B10 | 88% (7 of 8); 1 / 0 / 0 / 0 | 14% (1 of 7); 0 / 6 / 0 / 0 |
| B11 | 100% (3 of 3); 0 / 0 / 0 / 0 | 50% (1 of 2); 0 / 1 / 0 / 0 |
