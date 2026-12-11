---
id: VALIDATION-FEAT-001-01
type: validation
parent: FEAT-001-01
status: Review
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

The baseline scores are the starting point for later features: 98% of present datapoints correct on development wording, 10% on held-out wording. Details and limits in `eval/reports/baseline.md`.

## 4. Rollback

Revert the merge commit. Nothing is deployed.

## 5. Definition of done

All tests pass, a fresh-context review is done, the results below are filled in, and the approver has merged.

## 6. Results

Run on 2026-12-11, locally. The pipeline has not run on GitHub yet: there is no remote.

| Test | Result |
|---|---|
| TEST-1 | Pass |
| TEST-2 | **Open: approver**. Parts left out of the listed disclosures are named at the top of `catalogue.yaml` |
| TEST-3 to TEST-9 | Pass |
| TEST-10 | Pass locally: an accepted score raised by one gave `FAIL dev: correct fell` and exit 1; a deliberately failing test made `make test` exit 1 |

### Review with fresh context

An agent reviewed the first implementation and found, among other things, that the gate ignored wrong values, that any claimed conflict scored as correct, that an average silently used one side of a disputed headcount, and that the held-out layout reused development sentences. All were fixed with tests before this result. The held-out baseline fell from 39% to 10% with its own wording.

Changed on the way, beyond the requirements: a claim counts as correct only if it cites a line that supports it.
