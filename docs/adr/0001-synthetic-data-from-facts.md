# ADR 0001: test data is generated from facts

Date: 2026-12-11. Status: accepted with FEAT-001-01.

## Context

The evaluation needs documents with known answers. Real company documents are not allowed here, and documents written and labelled by a model carry that model's mistakes into the labels.

## Decision

Each invented company is a small file of facts. Code turns the facts into documents and, separately, into the expected answers. Generated files are committed so they can be read, and a test checks they still match.

## What this cannot show

- The documents are far cleaner and shorter than real ones: no scans, no merged cells, no long prose.
- Facts and templates have one author, held-out layouts included. Held-out scores are not independent evidence.
- Five companies are a small sample; one datapoint moves a score by several points.
