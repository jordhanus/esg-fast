# vsdraft

A demo repository: draft a voluntary sustainability report (EU Delegated Regulation 2026/1560) from company documents, with every figure traceable to its source. All companies and documents are invented.

**Status:** under construction. Test data, evaluation and extraction work; calculations of emissions, the review screen and the export do not exist yet. See [the epic](epics/EPIC-001-evidence-first-report-drafting.md). Do not use it on real files: documents are sent to a model provider.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and `make`. No API key and no cost.

```sh
make setup
make check      # lint, tests and evaluation, replaying recorded model answers
make generate   # rebuild the invented companies from their facts
```

## Results

The model only points at lines and quotes them; code checks each quote and does the arithmetic ([ADR 0002](docs/adr/0002-model-points-code-calculates.md)).

| Present datapoints correct | development | held-out |
|---|---|---|
| Model extraction | 114 of 114 | 74 of 77 |
| Rules without a model | 112 of 114 | 8 of 77 |

Invented companies with clean documents, one author, two held-out companies. Read the limits in [the model report](eval/reports/model.md) and [the baseline report](eval/reports/baseline.md). Documents and answer sheets are in `data/companies/`.

To record new model answers, put `OPENROUTER_API_KEY` in `.env` and run `uv run python -m vsdraft.evaluate --record`.
