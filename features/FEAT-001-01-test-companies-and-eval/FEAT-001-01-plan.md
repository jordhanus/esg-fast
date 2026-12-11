---
id: PLAN-FEAT-001-01
type: plan
parent: FEAT-001-01
status: Approved
---

# Plan: test companies and evaluation

## 1. Approach

Start from facts, not from documents. Each company is a hand-checked file of facts; templates turn those facts into documents, and the same facts give the expected answers. No model labels anything, so labels cannot inherit a model's mistakes.

## 2. Decisions

- Python package under `src/`, managed with `uv`. Pydantic for the catalogue, answer sheet and predictions.
- `reportlab` writes PDFs, `pypdf` reads them, `openpyxl` handles XLSX.
- Generated documents are committed, so a visitor can open them. A test checks they match the generator.
- A minimal reader (text per PDF page, per CSV or sheet row) is built here, because the evidence check and the baseline need it. FEAT-001-02 extends it.
- ADR 0001: synthetic data generated from facts, and what that cannot show.

## 3. Steps

| Step | What changes | Covers | Done when |
|---|---|---|---|
| 1 | Project setup: `pyproject.toml`, `Makefile`, CI workflow, `CLAUDE.md` | REQ-9 | `make check` passes on an empty package |
| 2 | Datapoint catalogue (`src/.../catalogue.yaml` and loader) | REQ-1 | Catalogue tests pass and the approver has checked it against Annex I |
| 3 | Answer sheet format, generator, document reader, ADR 0001 | REQ-2, REQ-3 | Documents regenerate with the same text; every answer traces to a document |
| 4 | Traps, development set and held-out set | REQ-4, REQ-5 | Each trap type is in each set |
| 5 | Prediction format, evidence check, scorer, report | REQ-6, REQ-7 | Scorer tests with hand-made predictions pass |
| 6 | Rule-based baseline, accepted scores, evaluation gate in CI | REQ-8, REQ-9 | `make eval` writes the report and fails on a lowered score |

## 4. Test approach

Tests are written first. The scorer is tested with a tiny hand-written company and predictions with a known result for every outcome. A perfect set of predictions must score 100% and an empty one 0 correct and 0 invented.

## 5. Risks and fallback

| Risk | Step | Fallback |
|---|---|---|
| A paragraph of the standard is read wrongly | 2 | Cite the paragraph per entry; the approver checks |
| The generator grows large | 3, 4 | Fewer layouts; keep both languages and all trap types |
| Documents are too clean, so the baseline scores high | 4, 6 | Add wording variation and distracting numbers, and report it |
| Held-out data is weak, as one author writes all templates | 4 | State this limit next to every score |

## 6. Human gates

- Approval of this feature before step 1.
- Check of the catalogue after step 2 (does not block step 3, blocks the merge).
- Creating the remote repository and pushing: only on the approver's say.
- Merge to `main`.
