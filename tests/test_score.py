"""TEST-7 and TEST-8: prediction format and scorer (REQ-6, REQ-7)."""

import pytest
from pydantic import ValidationError

from vsdraft.catalogue import load_catalogue
from vsdraft.companies import SETS, Answer, Trap, load_companies
from vsdraft.predictions import Evidence, Prediction
from vsdraft.reader import read_documents
from vsdraft.score import score, summarise

DOCS = {
    "a.pdf": {"page 1": "Turnover: 1000\nTurnover again: 900\nUnrelated line here"},
    "b.pdf": {"page 1": "Turnover: 900 according to us"},
}
HERE = {"document": "a.pdf", "location": "page 1", "quote": "Turnover: 1000"}
THERE = {"document": "a.pdf", "location": "page 1", "quote": "Turnover again: 900"}
ELSEWHERE = {"document": "b.pdf", "location": "page 1", "quote": "Turnover: 900 according to us"}
UNRELATED = {"document": "a.pdf", "location": "page 1", "quote": "Unrelated line here"}
CRUMB = {"document": "a.pdf", "location": "page 1", "quote": "r"}
FAKE = {"document": "a.pdf", "location": "page 2", "quote": "Turnover: 1000"}


def value(datapoint, v, unit="EUR", evidence=HERE):
    return Prediction(
        datapoint=datapoint, status="value", value=v, unit=unit, evidence=[Evidence(**evidence)]
    )


def test_value_without_complete_evidence_is_rejected():
    with pytest.raises(ValidationError):
        Prediction(datapoint="b1.turnover", status="value", value=1, unit="EUR")
    with pytest.raises(ValidationError):
        Evidence(document="a.pdf", location="page 1", quote=" ")
    with pytest.raises(ValidationError):
        Prediction(datapoint="b1.turnover", status="conflict", evidence=[Evidence(**HERE)])
    with pytest.raises(ValidationError):
        Prediction(datapoint="b1.turnover", status="gap", value=1)


@pytest.mark.parametrize(
    ("expected", "predicted", "outcome"),
    [
        ("value", value("b1.turnover", 1004), "correct"),
        ("value", value("b1.turnover", 1006), "wrong"),
        ("value", value("b1.turnover", 1000, unit="kEUR"), "wrong"),
        ("value", value("b1.turnover", "1000"), "wrong"),
        ("value", value("b1.turnover", 1000, evidence=FAKE), "unsupported"),
        ("value", value("b1.turnover", 1000, evidence=UNRELATED), "unsupported"),
        ("value", value("b1.turnover", 1000, evidence=CRUMB), "unsupported"),
        (
            "conflict",
            Prediction(datapoint="b1.turnover", status="conflict", evidence=[HERE, THERE]),
            "unsupported",
        ),
        ("value", None, "missed"),
        ("gap", None, "correct_absent"),
        ("gap", value("b1.turnover", 1000), "invented"),
        ("gap", Prediction(datapoint="b1.turnover", status="not_applicable"), "wrong"),
        ("not_applicable", None, "correct_absent"),
        ("not_applicable", value("b1.turnover", 1000), "invented"),
        ("conflict", value("b1.turnover", 1000), "wrong"),
        (
            "conflict",
            Prediction(datapoint="b1.turnover", status="conflict", evidence=[HERE, ELSEWHERE]),
            "correct",
        ),
        (
            "conflict",
            Prediction(datapoint="b1.turnover", status="conflict", evidence=[HERE, FAKE]),
            "unsupported",
        ),
    ],
)
def test_every_outcome(expected, predicted, outcome):
    sources = {"value": [HERE], "conflict": [HERE, ELSEWHERE]}.get(expected, [])
    answer = Answer(status=expected, value=1000 if expected == "value" else None, sources=sources)
    predictions = [predicted] if predicted else []
    [result] = score({"b1.turnover": answer}, predictions, DOCS)
    assert result.outcome == outcome


def test_a_conflict_cannot_cite_the_same_line_twice():
    with pytest.raises(ValidationError):
        Prediction(datapoint="b1.turnover", status="conflict", evidence=[HERE, HERE])


def test_text_and_boolean_matching():
    answers = {
        "b1.country": Answer(status="value", value="België", accepted=["Belgium"], sources=[HERE]),
        "b2.targets": Answer(status="value", value=False, sources=[HERE]),
    }
    results = score(
        answers,
        [value("b1.country", " belgium ", unit=None), value("b2.targets", False, unit=None)],
        DOCS,
    )
    assert [r.outcome for r in results] == ["correct", "correct"]


def test_unknown_or_repeated_datapoint_is_rejected():
    answers = {"b1.turnover": Answer(status="gap")}
    with pytest.raises(ValueError):
        score(answers, [value("b1.typo", 1)], DOCS)
    with pytest.raises(ValueError):
        score(answers, [value("b1.turnover", 1), value("b1.turnover", 1)], DOCS)


def test_summary_counts_and_traps():
    answers = {
        "b1.turnover": Answer(status="value", value=1000, sources=[HERE]),
        "b1.nace_code": Answer(status="gap"),
    }
    traps = [Trap(type="missing", datapoint="b1.nace_code")]
    summary = summarise(score(answers, [value("b1.turnover", 1000)], DOCS, traps))
    assert (summary["present"], summary["correct"], summary["absent"]) == (1, 1, 1)
    assert (summary["claimed"], summary["evidence_found"]) == (1, 1)
    assert summary["traps"] == {"missing": [1, 1]}


def perfect(company):
    catalogue = load_catalogue()
    for key, answer in company.answers.items():
        evidence = [Evidence(**s.model_dump()) for s in answer.sources]
        yield Prediction(
            datapoint=key,
            status=answer.status,
            value=answer.value,
            unit=catalogue[key].unit if answer.status == "value" else None,
            evidence=evidence,
        )


@pytest.mark.parametrize("company", load_companies(SETS), ids=lambda c: c.facts.id)
def test_perfect_and_empty_predictions(company):
    documents = read_documents(company.path / "documents")
    best = summarise(score(company.answers, list(perfect(company)), documents, company.facts.traps))
    assert best["correct"] == best["present"] and best["invented"] == 0
    assert best["correct_absent"] == best["absent"]
    assert all(caught == total for caught, total in best["traps"].values())
    nothing = summarise(score(company.answers, [], documents, company.facts.traps))
    assert nothing["correct"] == 0 and nothing["invented"] == 0
