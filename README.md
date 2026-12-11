# vsdraft

A demo repository: draft a voluntary sustainability report (EU Delegated Regulation 2026/1560) from company documents, with every figure traceable to its source. All companies and documents are invented.

**Status:** under construction. Test data and evaluation come first; see [the epic](epics/EPIC-001-evidence-first-report-drafting.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and `make`. No API key and no cost.

```sh
make setup
make check      # lint, tests and evaluation
make generate   # rebuild the invented companies from their facts
```

Look at `data/companies/` for the documents and answer sheets, and at [the baseline report](eval/reports/baseline.md) for the score a language model has to beat.
