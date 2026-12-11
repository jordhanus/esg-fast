---
id: VALIDATION-FEAT-001-01
type: validation
parent: FEAT-001-01
status: Approved
---

# Validation: test companies and evaluation

## 1. Tests

| Test | Checks | How | Expected result | Who |
|---|---|---|---|---|
| TEST-1 | REQ-1 | Automated | Catalogue validates; all nine disclosures present; every entry has a paragraph | CI |
| TEST-2 | REQ-1 | Manual | Entries match Annex I | Approver |
| TEST-3 | REQ-2 | Automated | Regenerated text equals committed text; every non-gap answer is traced to a document | CI |
| TEST-4 | REQ-3 | Automated | Three formats and two languages in each set | CI |
| TEST-5 | REQ-4 | Automated | Five trap types in each set, each linked to a datapoint and visible in a document where it should be | CI |
| TEST-6 | REQ-5 | Automated | Held-out set has templates absent from development; loaders skip it by default | CI |
| TEST-7 | REQ-6 | Automated | A value without complete evidence is rejected | CI |
| TEST-8 | REQ-7 | Automated | Hand-made predictions give the exact expected counts for every outcome | CI |
| TEST-9 | REQ-8 | Automated | Baseline runs without network and its report states the limits | CI |
| TEST-10 | REQ-9 | Manual, once | A deliberately lowered score and a failing test each fail the pipeline | Implementer |

## 2. Regression

Nothing exists yet. After this feature, a change to the catalogue, answer sheets or scorer changes what scores mean, so it needs a new accepted run and a note saying why.

## 3. Quality

The baseline scores are the starting point for later features. Current values: UNKNOWN, to be measured by the implementer in step 6.

## 4. Rollback

Revert the merge commit. Nothing is deployed.

## 5. Definition of done

All tests pass, a fresh-context review is done, the results below are filled in, and the approver has merged.

## 6. Results

Empty until implementation.
