---
id: EPIC-001
type: business
title: "Draft a voluntary sustainability report where every figure can be traced"
status: Approved
risk_class: low   # confirmed by the approver, 2026-12-11
owner: "jordhanus"
approver: "jordhanus"
level: project
parent: ""
project: "esg-fast"
inherits: "0.1.0"
created: 2026-12-11
last_reviewed: 2026-12-11
---

# EPIC-001: Evidence-first report drafting

## 1. Summary

A company uploads its documents and gets a draft sustainability report in which every figure links to its source, plus a list of what is missing or contradictory. This is a demo built on synthetic data.

## 2. Problem or opportunity

The EU voluntary standard, Delegated Regulation (EU) 2026/1560 (published 21 September 2026), asks smaller companies for disclosures B1 to B11 in its Basic Module [SOURCE: Annex I, paragraph 24]. Its primary function is to inform business counterparties [SOURCE: Annex I, paragraph 20]. The input for these disclosures typically sits in invoices, HR exports and policy documents [TO CONFIRM: owner, no user research done].

A drafting tool that invents or silently picks a figure is worse than none, because the report goes to customers and banks [TO CONFIRM: owner].

## 3. Target group and stakeholders

| Who | Role | |
|---|---|---|
| Sustainability or finance lead at a smaller company | Benefits: uploads, reviews, exports | [TO CONFIRM: owner] |
| Consultant preparing reports for clients | Benefits: same flow, per client | [TO CONFIRM: owner] |
| Customers and banks reading the report | Affected: rely on the figures | [SOURCE: Annex I, paragraphs 20 and 44] |
| Approver of this repository | Decides | |

## 4. Value and success criteria

Nothing exists yet, so there are no current values. Targets were accepted by the owner on 2026-12-11. All are measured on synthetic test companies that are held out from prompt development.

| Criterion | Current | Target | How to measure |
|---|---|---|---|
| Reported values whose quoted evidence is really in the cited document and page | none | 100% | Automatic check, enforced in code and in CI |
| Datapoints present in the documents that are extracted correctly | UNKNOWN, baseline by the implementer in the first feature | at least 90% | Compare with the answer sheet |
| Absent datapoints that get a value anyway | UNKNOWN, same | 0 | Compare with the answer sheet |
| Planted traps caught (wrong year, wrong unit, two conflicting values, missing data) | UNKNOWN, same | at least 90% | One labelled case per trap, scored per type |
| Cost and time per report | UNKNOWN, same | reported, target set after the pilot | Logged per run |
| A newcomer runs the demo without an API key | none | one command | Clean checkout in CI, replaying recorded answers |

## 5. Scope

**In**
- Basic Module disclosures B1, B2, B3, B6, B7, B8, B9, B10 and B11
- Input: text PDFs, CSV and XLSX
- Documents in English and Dutch
- Extraction with quote and location; calculations in code; gaps, conflicts and follow-up questions
- Scope 1 and location-based Scope 2 emissions (B3), from published emission factors
- The "voluntary for 10 employees or less" and "if applicable" rules
- Review screen, export of the draft, HTTP API, background processing, Docker
- A comparison of at least two models with cost per report

**Out**
- B4 (pollution) and B5 (biodiversity): shown as "not covered by this demo", never as "not applicable"
- The Comprehensive Module, Scope 3, and the value chain cap datapoint list (Annex II)
- Any claim of compliance or assurance
- Scanned images and OCR, XBRL export
- User accounts, multi-tenancy, a hosted deployment

**Assumptions**
- Synthetic documents are enough to show the approach, not to prove real-world accuracy [TO CONFIRM: owner]
- Documents are generated from the answer sheet, so correct answers do not depend on a model's labelling

## 6. Dependencies

- An LLM provider: OpenRouter, free models only at first, hard limit of 2 US dollars in total [SOURCE: owner, 2026-12-11]. Free models are rate-limited and can disappear, so recorded answers matter.
- Emission factors with an acceptable licence, including an electricity grid factor for the test company's country [TO CONFIRM: owner accepts the licence]
- No enabler epics; CI and the evaluation gate are part of the first feature

## 7. Approach and decisions up front

| Decision | Options | Status | ADR |
|---|---|---|---|
| How values are extracted | (a) one prompt over all documents: simple, weak evidence. (b) per disclosure, over the relevant passages, with a verified quote: traceable, more calls. (c) free-roaming agent: flexible, hard to test and cost | Proposed: (b), compared with (a) as baseline | to write |
| Calculations | In the model: not reproducible. In code: testable | Decided by constitution | |
| Background processing | In-process worker with a database queue: little to run. Separate queue service: closer to production, more moving parts | Open | to write |
| Review screen | Server-rendered pages: small. Single-page app: nicer, much more code | Proposed: server-rendered | |

**Alternatives**
- Do nothing: no demo.
- Cheaper: a spreadsheet template to fill in by hand. Solves structure, not collection or traceability.
- A chatbot over the standard: explains the rules but produces no report.

**Go or no-go after the first pilot** (accepted by the owner on 2026-12-11, before the run): after the first extraction run on development data, continue if at least 70% of present datapoints are correct and every accepted value has verified evidence. If not, change the approach before building the screen.

## 8. Validation

- Evaluation on held-out synthetic companies, scored per disclosure and per trap type; CI fails on a drop beyond an agreed tolerance.
- End-to-end test: upload, process, review, export.
- A manual walk-through of one export against Annex I by the approver.
- Limits are stated next to every score: synthetic data, small sample, documents cleaner than real ones.

## 9. Risks, privacy and compliance

**Risk class: low.** Synthetic data, no decisions about people, every output is a draft that a person reviews. Confirmed by the approver on 2026-12-11.

**Personal data:** none in the repository. B8 to B10 concern employees; the test HR exports hold no names or identifiers. Real HR files would contain personal data, so the README says not to upload them.

**What an agent may see:** everything in the repository; never `.env`.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The model invents or misreads a value | Medium | High | Quote verification, unit checks, human review |
| A real quote supports the wrong datapoint or year | Medium | High | Trap cases, period check, show the source in review |
| Text in an uploaded document steers the model | Low | Medium | Fixed output schema, documents treated as data, one trap case |
| Test data is too easy, so scores flatter the system | High | Medium | Varied layouts and wording, held-out companies, limits stated |
| The standard or its guidance is read wrongly | Medium | Medium | Cite paragraphs per datapoint; mark interpretations |
| Scope grows | Medium | Medium | Out-of-scope list, go or no-go |

## 10. Breakdown into features

| Feature | Delivers |
|---|---|
| FEAT-001-01 Test companies and evaluation | Datapoint catalogue, document generator with answer sheet, scorer, CI |
| FEAT-001-02 Ingestion and evidence-backed extraction | Documents to located passages, extraction, quote check, sums and conversions, baseline and pilot |
| FEAT-001-03 Calculations, gaps and conflicts | Emissions, rates, applicability, follow-up questions |
| FEAT-001-04 API, review and export | Upload, background jobs, review screen, draft export |
| FEAT-001-05 Model comparison and packaging | Quality and cost per model, Docker, README, model card |

## 11. Open questions

| Question | Owner | Due |
|---|---|---|
| Which source for emission and grid factors? | jordhanus | before FEAT-001-03 |
| How is the accident rate calculated? Annex I asks for a rate (paragraph 41) but no formula was found in it; check EFRAG guidance | jordhanus | before FEAT-001-03 |

## 12. Changes and decisions

| Date | What | By | Why |
|---|---|---|---|
| 2026-12-11 | First draft | Claude, at the owner's request | Start of the project |
| 2026-12-11 | Approved: targets, go or no-go, risk class low, English and Dutch; OpenRouter with free models, 2 US dollar limit | jordhanus | Gate: epic |
| 2026-12-11 | Sums, differences, shares and conversions move from FEAT-001-03 to FEAT-001-02: without them the go or no-go cannot be met | jordhanus | Gate: feature |

## Checklist: ready for Approved

- [ ] Evidence for the problem (only the standard is sourced; no user research)
- [x] Every criterion has current value, target and measurement method (current values are measured in FEAT-001-01 and 02)
- [x] Explicit out-of-scope
- [ ] Every decision has a status (background processing is open)
- [x] Risk class set by a human
- [x] Open questions have an owner and a date
- [x] At least one alternative assessed
- [x] Go or no-go criteria fixed before the pilot

Approved with two boxes open: there is no user research, and background processing is decided in FEAT-001-04.
