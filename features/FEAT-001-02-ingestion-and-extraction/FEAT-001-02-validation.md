---
id: VALIDATION-FEAT-001-02
type: validation
parent: FEAT-001-02
status: Review
---

# Validation: ingestion and evidence-backed extraction

## 1. Tests

| Test | Checks | How | Expected result | Who |
|---|---|---|---|---|
| TEST-1 | REQ-1 | Automated | Each format gives located passages; a broken file is named and skipped | CI |
| TEST-2 | REQ-2 | Automated | A second fake model works by configuration only | CI |
| TEST-3 | REQ-3 | Automated | Replay without key or network; missing recording fails | CI |
| TEST-4 | REQ-4 | Automated | One call per disclosure; a malformed answer is retried once | CI |
| TEST-5 | REQ-5 | Automated | An invented quote or wrong location is rejected and logged | CI |
| TEST-6 | REQ-6 | Automated | Totals and conversions from hand-written claims are exact | CI |
| TEST-7 | REQ-7 | Automated | Other year excluded, unit converted, conflict raised, instruction not in the system prompt | CI |
| TEST-8 | REQ-8 | Automated | The one-prompt method replays and is scored | CI |
| TEST-9 | REQ-9 | Automated | Log has calls, tokens, cost, duration; the run stops at the limit | CI |
| TEST-10 | REQ-10 | Manual | Report has both methods and the baseline, limits and a go or no-go | Approver |
| TEST-11 | REQ-11 | Automated, plus once manual | A changed prompt without new recordings fails; a lowered score fails | CI, implementer |

## 2. Regression

The prediction format, the scorer and the rule baseline's accepted scores do not change. If step 1 changes the passage text, a new accepted run states why.

## 3. Quality

Before: rule baseline, 112 of 114 present correct on development, 8 of 77 on held-out. After: the same measures for both model methods, on the same data. Synthetic, small sample, one author for all layouts.

## 4. Rollback

Revert the merge commit. Nothing is deployed.

## 5. Definition of done

All tests pass, a fresh-context review is done, results are filled in, and the approver has merged.

## 6. Results

Run on 2026-12-11, locally.

| Test | Result |
|---|---|
| TEST-1 | Pass. Headers are the first row of each table and go into the prompt with its rows, not into each passage |
| TEST-2 to TEST-9 | Pass |
| TEST-10 | Pass: the approver decided go. Pilot in `eval/reports/pilot.md` |
| TEST-11 | Pass: a raised accepted score fails the gate, and a changed prompt has no recording and fails |

Held-out, one run after the freeze (commit `6e0a3d2`): 74 of 77 present datapoints correct, 2 wrong, 1 missed, 0 invented of 15 absent, every trap caught, evidence found for 76 of 76 claims. The rules scored 8 of 77. Details and limits in `eval/reports/model.md`. The misses were not inspected and nothing was tuned on them.

The two wrong values carry evidence that is really in the document. A quote check does not show that a value is right.

### Review with fresh context

Done before the freeze, without access to held-out data. It found, among other things, that a cut-off quote could turn 1,000,000 into 1, that a unit or year contradicting the line was accepted, that totals could be partial or doubled, and that semicolon CSV files were misread. These were fixed with tests. What remains is listed in ADR 0002.
