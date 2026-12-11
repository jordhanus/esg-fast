---
id: FEAT-001-02
type: feature
title: "Ingestion and evidence-backed extraction"
status: Draft
parent: EPIC-001
risk_class: low   # inherited
owner: "jordhanus"
created: 2026-12-11
last_reviewed: 2026-12-11
---

# FEAT-001-02: Ingestion and evidence-backed extraction

## 1. Goal

Turn a company's documents into predictions with verified evidence using a language model, and measure whether that approach is good enough to continue (the epic's go or no-go).

## 2. Behaviour

Documents are read into located passages. Per disclosure, a model reads the relevant passages and names values and the lines that state them. Code checks each quote, adds up the figures and builds predictions in the format of FEAT-001-01. A claim whose evidence does not check out is not accepted. The same run can be replayed without a key or network.

## 3. Requirements

| ID | Requirement | Acceptance criterion | Source |
|---|---|---|---|
| REQ-1 | Documents become located passages | Text PDF per page, CSV per row, XLSX per sheet row; a row passage carries its column headers; an unsupported or unreadable file is reported by name and the run continues | EPIC-001 section 5 |
| REQ-2 | Models sit behind one interface | Changing the model is a configuration change; no other code names a model or provider | Constitution, engineering |
| REQ-3 | Model answers are recorded and replayed | With recordings present, a run needs no key and no network and gives the same predictions; a missing recording fails the run and is never silently fetched in tests or CI | Constitution, engineering; EPIC-001 section 4 |
| REQ-4 | Extraction is per disclosure over the relevant passages | Each call covers one disclosure; the answer follows a fixed schema; an answer that does not fit is retried at most once and then counts as nothing found | EPIC-001 section 7, option (b) [TO CONFIRM: approver] |
| REQ-5 | Every accepted claim has verified evidence | A quote not found at the cited document and page or row rejects the claim; rejections are listed in the run log | Constitution, principle 3; EPIC-001 section 4 |
| REQ-6 | Code calculates, the model reads | Totals, differences, shares and unit conversions are tested code over quoted figures; no figure computed by a model is reported | Constitution, principle 4 |
| REQ-7 | Wrong year, wrong unit, conflicts and hidden instructions are handled | Each figure carries its period and unit as read; code excludes other years and converts units; two different values for one datapoint give status `conflict`; document text is passed as data, apart from the instructions | EPIC-001 sections 4 and 9 |
| REQ-8 | A one-prompt method exists for comparison | One call over all documents, same model, same checks, scored the same way | EPIC-001 section 7, option (a) |
| REQ-9 | Cost and time are logged per run | Calls, tokens, cost in US dollars and duration; a run stops before total recorded spend would exceed 2 US dollars | EPIC-001 sections 4 and 6 |
| REQ-10 | The pilot is run and reported | Report with both methods and the rule baseline on development data, per disclosure and per trap, with limits; states go or no-go against: at least 70% of present datapoints correct and every accepted value with verified evidence | EPIC-001 section 7 |
| REQ-11 | CI evaluates the model method from recordings | The gate fails on a score below the accepted one; recordings that no longer match the prompts or documents fail it | Constitution, flow and gates |

Details:
- Held-out companies are run once, after prompts are frozen, by a command whose output is scores only. Nothing is tuned on that result; if something is, the report says so.
- Epic targets (90% correct, 0 invented, 90% of traps) are reported against, but do not gate this feature.

## 4. Non-functional requirements

| Area | Requirement |
|---|---|
| Cost | Free models only; total spend at most 2 US dollars |
| Performance | Replayed evaluation in CI under 2 minutes. Live time per company: UNKNOWN, to be measured in the pilot (free models are rate-limited) |
| Security | Key read from `.env` or the environment; never logged or recorded |
| Privacy | Only synthetic documents are sent to a provider; the README says not to use real files |

## 5. Out of scope

Emission factors and Scope 1 and 2; the accident rate; applicability rules beyond what FEAT-001-01 answers require [TO CONFIRM: approver, see open question 2]; follow-up questions; API, screen, export; comparing several models (FEAT-001-05); OCR.

## 6. Data and privacy

Synthetic data only, sent to a model provider through OpenRouter. An agent developing extraction may see development data. It does not open held-out documents, answers or the recordings made from them.

## 7. Dependencies

FEAT-001-01 merged. An OpenRouter key from the owner. A free model that is available at the time of building.

## 8. Open questions

| # | Question | Owner | Due |
|---|---|---|---|
| 1 | The epic puts totals in FEAT-001-03, but 55 of 114 present development datapoints are calculated, so the 70% go or no-go cannot be met by reading alone. Proposal: sums, differences, shares and conversions come here; emissions, the accident rate, applicability and questions stay in 03. Agreed? | jordhanus | on approval |
| 2 | `not_applicable` answers: leave to FEAT-001-03? Until then a gap counts as correct for them in the scorer | jordhanus | on approval |
| 3 | Which free model? Proposal: the implementer picks one that returns structured output and records why | jordhanus | on approval |

## 9. Changes and decisions

| Date | What | By |
|---|---|---|
| 2026-12-11 | First draft | Claude, at the owner's request |
