---
id: VALIDATION-FEAT-001-02
type: validation
parent: FEAT-001-02
status: Approved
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

Run on 2026-12-11, locally, after steps 1 to 6.

| Test | Result |
|---|---|
| TEST-1 to TEST-9 | Pass |
| TEST-10 | **Open: approver.** `eval/reports/pilot.md` says go: 114 of 114 present development datapoints correct per disclosure, 113 with one prompt, 112 with the rules |
| TEST-11 | Partly: a recording that no longer matches fails the tests. The score gate is step 7 |

Steps 7 (held-out run, accepted scores, CI gate) and the fresh-context review are not done.
