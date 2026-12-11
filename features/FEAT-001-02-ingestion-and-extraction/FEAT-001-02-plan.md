---
id: PLAN-FEAT-001-02
type: plan
parent: FEAT-001-02
status: Approved
---

# Plan: ingestion and evidence-backed extraction

## 1. Approach

The model only points: for each datapoint it returns figures or statements, each with document, location, quote, unit and period. Code verifies the quotes, filters by year, converts, adds up and detects conflicts. This keeps arithmetic testable and every number traceable. The cost is that large tables give long answers; test documents are small, and this limit is reported.

## 2. Decisions

- ADR 0002: per-disclosure extraction with verified quotes, against one prompt over everything.
- ADR 0003: model interface and record and replay. A recording is keyed on model, prompt and settings.
- Passage selection starts simple (by file and keywords per disclosure, all passages if nothing matches). No vector search: the documents are small.

## 3. Steps

| Step | What changes | Covers | Done when |
|---|---|---|---|
| 1 | `reader.py`: headers on row passages, unreadable files | REQ-1 | Reader tests pass; baseline scores unchanged |
| 2 | Model interface, record and replay, spend and time log, ADR 0003 | REQ-2, REQ-3, REQ-9 | Tests pass with a fake provider and no network |
| 3 | Claim schema, quote check, calculations | REQ-5, REQ-6, REQ-7 | Hand-written claims give the expected predictions |
| 4 | Per-disclosure extraction and prompts, ADR 0002 | REQ-4, REQ-7 | A recorded run on one development company is scored |
| 5 | One-prompt method | REQ-8 | Same companies scored |
| 6 | Pilot on development data, report, go or no-go | REQ-10 | Report written; approver decides |
| 7 | Only on go: freeze prompts, run held-out once, accept scores, extend the CI gate | REQ-10, REQ-11 | `make check` passes from a clean checkout without a key |

## 4. Test approach

Tests first, with a fake model. Cases for: invented quote, wrong location, other year, other unit, conflicting values, instruction inside a document, malformed answer, spend limit.

## 5. Risks and fallback

| Risk | Step | Fallback |
|---|---|---|
| The free model disappears or is rate-limited | 4 to 7 | Recordings keep CI working; switch model by configuration and re-record |
| Structured output is unreliable | 4 | Validate against the schema, retry once; try another free model |
| Prompts are fitted to development wording | 4, 6 | Held-out run after the freeze; report the gap |
| Below 70% | 6 | Stop, report, propose another approach before more work |
| Recordings of held-out runs reveal held-out text | 7 | Store them in a separate folder that development does not open |

## 6. Human gates

- Approval of this feature before step 1.
- The owner puts the key in `.env` before step 4.
- Go or no-go after step 6.
- Merge to `main`.
