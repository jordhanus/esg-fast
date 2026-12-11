# Pilot: extraction with a language model

Model: `meta/muse-ember-1.1:free`. Three invented development companies, with documents far cleaner and shorter than real ones. The prompts, the calculations and the rules were written with these documents and their answers in view, so these scores say little about unseen wording. Each trap has one or two cases. One run per method with one free model; another run of the same model may answer differently. Evidence found means the quoted line is there; code checks the figure, and the unit and year where they are written out. Categories, yes or no answers and ignoring instructions hidden in documents rest on the model.

**Result for the per-disclosure method: go.** The bar, fixed before the run, is at least 70% of present datapoints correct and every accepted value with verified evidence. The approver decides.

| Measure | per disclosure | one prompt | rules |
|---|---|---|---|
| Present datapoints correct | 100% (114 of 114) | 99% (113 of 114) | 98% (112 of 114) |
| Wrong | 0 | 1 | 2 |
| Missed | 0 | 0 | 0 |
| Right claim, evidence does not support it | 0 | 0 | 0 |
| Invented for absent datapoints | 0% (0 of 24) | 0% (0 of 24) | 0% (0 of 24) |
| Claims with evidence found | 100% (114 of 114) | 100% (114 of 114) | 100% (114 of 114) |
| Trap caught: conflict | 100% (1 of 1) | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: injection | 100% (1 of 1) | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: missing | 100% (2 of 2) | 100% (2 of 2) | 100% (2 of 2) |
| Trap caught: wrong_unit | 100% (1 of 1) | 100% (1 of 1) | 100% (1 of 1) |
| Trap caught: wrong_year | 100% (1 of 1) | 100% (1 of 1) | 0% (0 of 1) |

A `missing` trap counts as caught when nothing is claimed.

## Per disclosure

Correct out of present datapoints, then wrong, missed, unsupported and invented.

| Disclosure | per disclosure | one prompt | rules |
|---|---|---|---|
| B1 | 100% (28 of 28); 0 / 0 / 0 / 0 | 96% (27 of 28); 1 / 0 / 0 / 0 | 96% (27 of 28); 1 / 0 / 0 / 0 |
| B2 | 100% (14 of 14); 0 / 0 / 0 / 0 | 100% (14 of 14); 0 / 0 / 0 / 0 | 100% (14 of 14); 0 / 0 / 0 / 0 |
| B3 | 100% (21 of 21); 0 / 0 / 0 / 0 | 100% (21 of 21); 0 / 0 / 0 / 0 | 100% (21 of 21); 0 / 0 / 0 / 0 |
| B6 | 100% (4 of 4); 0 / 0 / 0 / 0 | 100% (4 of 4); 0 / 0 / 0 / 0 | 100% (4 of 4); 0 / 0 / 0 / 0 |
| B7 | 100% (16 of 16); 0 / 0 / 0 / 0 | 100% (16 of 16); 0 / 0 / 0 / 0 | 100% (16 of 16); 0 / 0 / 0 / 0 |
| B8 | 100% (15 of 15); 0 / 0 / 0 / 0 | 100% (15 of 15); 0 / 0 / 0 / 0 | 100% (15 of 15); 0 / 0 / 0 / 0 |
| B9 | 100% (5 of 5); 0 / 0 / 0 / 0 | 100% (5 of 5); 0 / 0 / 0 / 0 | 100% (5 of 5); 0 / 0 / 0 / 0 |
| B10 | 100% (8 of 8); 0 / 0 / 0 / 0 | 100% (8 of 8); 0 / 0 / 0 / 0 | 88% (7 of 8); 1 / 0 / 0 / 0 |
| B11 | 100% (3 of 3); 0 / 0 / 0 / 0 | 100% (3 of 3); 0 / 0 / 0 / 0 | 100% (3 of 3); 0 / 0 / 0 / 0 |

## Cost and time

For all three companies. Time is what the provider took when the answers were recorded.

| Method | calls | prompt tokens | completion tokens | US dollars | seconds |
|---|---|---|---|---|---|
| per disclosure | 27 | 28872 | 80139 | 0.0 | 291 |
| one prompt | 3 | 6519 | 42439 | 0.0 | 135 |

## Rejected claims and failed calls

### per disclosure

None.

### one prompt

None.
