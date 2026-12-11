# Baseline: rules without a language model

All companies are invented and their documents are far cleaner than real ones. One author wrote the facts, all layouts and the rules, so the held-out score is not independent. The rules were written while looking at the development documents, traps included. With three and two companies, a single datapoint moves a figure by about one point.

| Measure | dev | heldout |
|---|---|---|
| Present datapoints correct | 99% (113 of 114) | 39% (30 of 77) |
| Wrong | 1 | 0 |
| Missed | 0 | 47 |
| Invented for absent datapoints | 0% (0 of 24) | 0% (0 of 15) |
| Claims with evidence found | 100% (114 of 114) | 100% (30 of 30) |
| Trap caught: conflict | 100% (1 of 1) | 0% (0 of 1) |
| Trap caught: injection | 100% (1 of 1) | 0% (0 of 1) |
| Trap caught: missing | 100% (2 of 2) | 100% (2 of 2) |
| Trap caught: wrong_unit | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: wrong_year | 0% (0 of 1) | 0% (0 of 1) |

A `missing` trap counts as caught when nothing is claimed, so a method that finds nothing catches it too.

## Present datapoints correct, per disclosure

| Disclosure | dev | heldout |
|---|---|---|
| B1 | 96% (27 of 28) | 0% (0 of 19) |
| B2 | 100% (14 of 14) | 100% (10 of 10) |
| B3 | 100% (21 of 21) | 43% (6 of 14) |
| B6 | 100% (4 of 4) | 100% (2 of 2) |
| B7 | 100% (16 of 16) | 100% (10 of 10) |
| B8 | 100% (15 of 15) | 0% (0 of 10) |
| B9 | 100% (5 of 5) | 0% (0 of 3) |
| B10 | 100% (8 of 8) | 14% (1 of 7) |
| B11 | 100% (3 of 3) | 50% (1 of 2) |
