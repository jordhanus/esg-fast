# ADR 0003: one model interface, answers recorded and replayed

Date: 2026-12-11. Status: accepted on the pilot result, 2026-12-11.

## Decision

`llm.py` is the only code that talks to a provider. The model is named in `model.yaml`. Every answer is stored under a key made of the model, its settings, the prompts and the schema. Without an explicit request to record, a missing answer is an error. Only free models are allowed, and recording stops at 2 US dollars of recorded spend.

The first model is `meta/muse-ember-1.1:free`: free, accepts a strict JSON schema, and followed it in a trial call. No models were compared; that is FEAT-001-05.

## Consequences

- Tests and CI need no key, cost nothing and give the same result every time.
- A replayed score describes the day it was recorded, not the model as it is now.
- Any change to a prompt, a document or the schema needs a new recording.
- Free models can be withdrawn; the recordings keep working, new recording needs another model.
