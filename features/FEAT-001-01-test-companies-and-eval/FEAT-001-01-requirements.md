---
id: FEAT-001-01
type: feature
title: "Test companies and evaluation"
status: Approved
parent: EPIC-001
risk_class: low   # inherited
owner: "jordhanus"
created: 2026-12-11
last_reviewed: 2026-12-11
---

# FEAT-001-01: Test companies and evaluation

## 1. Goal

Be able to score any extraction method against known answers before the first LLM call, as the constitution requires.

## 2. Behaviour

One command creates invented companies with their documents and answer sheets. Another scores a set of predictions and shows what was right, missed, invented or mishandled. A simple rule-based method gives the first score. CI fails when a score drops.

## 3. Requirements

| ID | Requirement | Acceptance criterion | Source |
|---|---|---|---|
| REQ-1 | A datapoint catalogue covers B1, B2, B3, B6, B7, B8, B9, B10 and B11 | Each entry has an ID, paragraph of Annex I, value type, unit, applicability rule and whether it is read or calculated. The catalogue loads and validates | EPIC-001 section 5 |
| REQ-2 | Test companies are generated from an answer sheet | Same input gives the same document text; every answer that is not a gap is stated in, or follows from, at least one document | EPIC-001 section 5 |
| REQ-3 | Documents come as text PDF, CSV and XLSX, in English and Dutch | The development set and the held-out set each contain all three formats and both languages | EPIC-001 section 5 |
| REQ-4 | Documents contain planted traps: wrong year, wrong unit, conflicting values, missing data, instruction hidden in a document | Each type occurs at least once in each set and is labelled in the answer sheet with the datapoint it affects | EPIC-001 sections 4 and 9 |
| REQ-5 | A held-out set is separate from the development set | Held-out companies use at least some layouts and wordings that the development set does not; development tools do not read them unless asked | EPIC-001 section 4 |
| REQ-6 | One prediction format records value, unit, status and evidence | Status is `value`, `gap`, `conflict` or `not_applicable`; a `value` without document, location and quote is rejected | Constitution, principle 3 |
| REQ-7 | The scorer reports every measure of the epic | Correct, wrong, missed, invented, traps caught per type, and evidence found in the cited place; per disclosure and overall | EPIC-001 section 4 |
| REQ-8 | A rule-based baseline without an LLM produces predictions | It runs on both sets and its scores are saved in a report that states their limits | EPIC-001 section 4 |
| REQ-9 | CI runs lint, tests and evaluation | The run fails on a lint error, a failing test or a score below the accepted one | Constitution, flow and gates |

Details:
- Numbers count as correct within 0.5% and in the right unit.
- There are 3 development companies and 2 held-out companies, all based in Belgium.
- Calculated answers (totals, rates) are worked out by the generator, separately from the code that FEAT-001-03 will build, so that code can be tested against them.
- Emission answers (Scope 1 and 2) are added in FEAT-001-03, when the factors are chosen.

## 4. Non-functional requirements

| Area | Requirement |
|---|---|
| Cost | No LLM calls and no API key in this feature |
| Performance | Generate, baseline and score run in under 2 minutes in CI |
| Privacy | Invented companies only; HR files hold no names or identifiers |
| Licences | Libraries with permissive licences; no external datasets in this feature |

## 5. Out of scope

LLM extraction, calculations in the product, emission factors, API, review screen, scanned documents.

## 6. Data and privacy

Synthetic data only. An agent may see all of it, except that held-out documents and answers are not opened while developing extraction (FEAT-001-02 onwards).

## 7. Dependencies

None. FEAT-001-02, 03 and 05 depend on the formats defined here.

## 8. Open questions

None. The three questions of the draft were answered on approval.

## 9. Changes and decisions

| Date | What | By |
|---|---|---|
| 2026-12-11 | First draft | Claude, at the owner's request |
| 2026-12-11 | Approved with 3 development and 2 held-out companies, based in Belgium, 0.5% tolerance | jordhanus |
