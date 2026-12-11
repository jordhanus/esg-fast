---
id: CONSTITUTION
version: 0.1.0
status: Approved       # only the approver sets Approved
owner: "jordhanus"
approver: "jordhanus"
last_reviewed: 2026-12-11
---

# Constitution

This is a demo repository. These rules apply to every spec, change and agent in it. When a rule conflicts with a task, the rule wins and the agent asks.

## Principles

1. **Spec before code.** An approved epic, then an approved feature (requirements, plan, validation), then code.
2. **Evaluation before model choice.** The test data and a baseline exist before the first LLM call.
3. **Evidence or nothing.** A reported value points to a source passage, or to a calculation over such values. Otherwise it is a gap.
4. **Code calculates, models read.** Totals, ratios and conversions are plain, tested code.
5. **Humans decide.** Agents prepare drafts; a person approves.
6. **Honest reporting.** Every score states its data and limits. A weak result is reported.

## Non-negotiables

- No real company data and no personal data. All test documents are synthetic.
- No secrets in git. `.env` is ignored.
- External datasets only with their licence recorded and accepted by a human.
- The review screen and the export say that the content is an AI-assisted draft.

## Engineering

- Python with `uv`, lint and format with `ruff`, tests with `pytest`.
- Write the test first. Unit tests never call the network; LLM calls replay recorded answers.
- Models sit behind one interface; changing a model is configuration plus an evaluation run.
- Free models only for now. Total LLM spend never exceeds 2 US dollars without the approver's say.
- A costly-to-reverse decision gets a short record in `docs/adr/`.

## Flow and gates

| Step | Who decides |
|---|---|
| Epic approved | Approver |
| Feature approved | Approver |
| One branch and pull request per feature; CI (lint, tests, evaluation) is green | Automatic |
| Review by an agent with fresh context | Advisory |
| Merge to `main` | Approver |

Agents never set a status beyond `Review` and never approve their own work.
