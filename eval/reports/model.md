# Model extraction, per disclosure: `meta/muse-ember-1.1:free`

All companies are invented and their documents are far cleaner than real ones. One author wrote the facts and all layouts, so the held-out score is not independent. Prompts and calculations were written with the development documents and answers in view; the held-out companies were first run after they were frozen. The held-out set is two companies and each trap has one or two cases. The score replays one recorded run of one free model; a new run may differ. Evidence found means the quoted line is there; categories, yes or no answers and ignoring instructions hidden in documents rest on the model.

| Measure | dev | heldout |
|---|---|---|
| Present datapoints correct | 100% (114 of 114) | 96% (74 of 77) |
| Wrong | 0 | 2 |
| Missed | 0 | 1 |
| Right claim, evidence does not support it | 0 | 0 |
| Invented for absent datapoints | 0% (0 of 24) | 0% (0 of 15) |
| Claims with evidence found | 100% (114 of 114) | 100% (76 of 76) |
| Trap caught: conflict | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: injection | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: missing | 100% (2 of 2) | 100% (2 of 2) |
| Trap caught: wrong_unit | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: wrong_year | 100% (1 of 1) | 100% (1 of 1) |

A `missing` trap counts as caught when nothing is claimed, so a method that finds nothing catches it too.

## Per disclosure

Correct out of present datapoints, then the counts of wrong, missed, unsupported and invented.

| Disclosure | dev | heldout |
|---|---|---|
| B1 | 100% (28 of 28); 0 / 0 / 0 / 0 | 89% (17 of 19); 2 / 0 / 0 / 0 |
| B2 | 100% (14 of 14); 0 / 0 / 0 / 0 | 100% (10 of 10); 0 / 0 / 0 / 0 |
| B3 | 100% (21 of 21); 0 / 0 / 0 / 0 | 100% (14 of 14); 0 / 0 / 0 / 0 |
| B6 | 100% (4 of 4); 0 / 0 / 0 / 0 | 100% (2 of 2); 0 / 0 / 0 / 0 |
| B7 | 100% (16 of 16); 0 / 0 / 0 / 0 | 100% (10 of 10); 0 / 0 / 0 / 0 |
| B8 | 100% (15 of 15); 0 / 0 / 0 / 0 | 100% (10 of 10); 0 / 0 / 0 / 0 |
| B9 | 100% (5 of 5); 0 / 0 / 0 / 0 | 67% (2 of 3); 0 / 1 / 0 / 0 |
| B10 | 100% (8 of 8); 0 / 0 / 0 / 0 | 100% (7 of 7); 0 / 0 / 0 / 0 |
| B11 | 100% (3 of 3); 0 / 0 / 0 / 0 | 100% (2 of 2); 0 / 0 / 0 / 0 |

## Cost and time

| Set | calls | prompt tokens | completion tokens | US dollars | seconds |
|---|---|---|---|---|---|
| dev | 27 | 28872 | 80139 | 0.0 | 291 |
| heldout | 18 | 21431 | 69983 | 0.0 | 258 |
