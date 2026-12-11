# ADR 0002: the model points at lines, code checks and calculates

Date: 2026-12-11. Status: proposed with FEAT-001-02, to be settled by the pilot.

## Context

A reported value needs a source passage or a calculation over such values. A model that returns totals gives neither, and its arithmetic cannot be tested.

## Decision

One call per disclosure. The model returns claims about single lines: the line, the figure as written, its unit and year. Code rejects a claim whose line or figure is not there, parses the figure, drops other years, converts, adds up and detects conflicts. When one line of a sum is rejected, the whole sum is withheld.

A document goes into a call when it mentions the subject; if none does, all go in. There is no search index: the test documents are tiny.

The comparison method is one call over everything, with the same checks.

## Consequences

- Every figure can be traced, and the arithmetic has tests.
- A line the model skips makes a total too low without any warning. The checks cannot see this.
- Answers grow with the number of lines, so large registers need a different route (reading columns in code).
- Yes or no answers and categories (gender, hazardous, treatment) rest on the model's reading; only the quote is checked.
- The choice of documents relies on a word list, which unseen wording may escape.
