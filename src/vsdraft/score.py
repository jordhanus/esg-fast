"""Compare predictions with a company's answer sheet."""

from collections import Counter
from dataclasses import dataclass

from vsdraft.catalogue import load_catalogue
from vsdraft.companies import Answer, Trap
from vsdraft.predictions import Prediction
from vsdraft.reader import Documents, contains

TOLERANCE = 0.005  # numbers within 0.5%


@dataclass(frozen=True)
class Result:
    datapoint: str
    expected: str
    outcome: str  # correct, wrong, missed, unsupported, correct_absent or invented
    claimed: bool  # the prediction gave a value or a conflict
    evidence_found: bool
    trap: str | None = None


def _normal(text: str) -> str:
    return " ".join(text.split()).casefold()


def _matches(datapoint: str, answer: Answer, prediction: Prediction) -> bool:
    point = load_catalogue()[datapoint]
    expected, got = answer.value, prediction.value
    if point.type == "boolean":
        return isinstance(got, bool) and got == expected
    if point.type == "number":
        if isinstance(got, bool) or not isinstance(got, float | int):
            return False
        return prediction.unit == point.unit and abs(got - expected) <= TOLERANCE * abs(expected)
    spellings = {_normal(s) for s in (str(expected), *answer.accepted)}
    return isinstance(got, str) and _normal(got) in spellings


def _points_at(evidence, source) -> bool:
    """Does the quote come from this source line, and is it more than a crumb of it?"""
    if (evidence.document, evidence.location) != (source.document, source.location):
        return False
    quote, line = _normal(evidence.quote), _normal(source.quote)
    return (quote in line and len(quote) >= min(8, len(line))) or line in quote


def _supports(answer: Answer, prediction: Prediction) -> bool:
    """A value must cite one of its sources; a conflict must cite every document involved."""
    cited = {s.document for e in prediction.evidence for s in answer.sources if _points_at(e, s)}
    if answer.status == "conflict":
        return cited == {s.document for s in answer.sources}
    return bool(cited)


def _outcome(datapoint: str, answer: Answer, prediction: Prediction | None, found: bool) -> str:
    status = prediction.status if prediction else "gap"
    claimed = status in ("value", "conflict")
    if answer.status in ("gap", "not_applicable"):
        if claimed:
            return "invented"
        # Saying "does not apply" about something merely missing is a false claim.
        return "wrong" if (answer.status, status) == ("gap", "not_applicable") else "correct_absent"
    if not claimed:
        return "missed"
    if status != answer.status:
        return "wrong"
    if status == "value" and not _matches(datapoint, answer, prediction):
        return "wrong"
    return "correct" if found and _supports(answer, prediction) else "unsupported"


def score(
    answers: dict[str, Answer],
    predictions: list[Prediction],
    documents: Documents,
    traps: list[Trap] = (),
) -> list[Result]:
    """One result per datapoint of the answer sheet. No prediction counts as a gap."""
    by_datapoint = {p.datapoint: p for p in predictions}
    if len(by_datapoint) != len(predictions):
        raise ValueError("more than one prediction for a datapoint")
    unknown = set(by_datapoint) - set(answers)
    if unknown:
        raise ValueError(f"predictions for unknown datapoints: {sorted(unknown)}")
    trap_of = {t.datapoint: t.type for t in traps}
    results = []
    for datapoint, answer in answers.items():
        prediction = by_datapoint.get(datapoint)
        claimed = bool(prediction) and prediction.status in ("value", "conflict")
        found = claimed and all(
            contains(documents, e.document, e.location, e.quote) for e in prediction.evidence
        )
        outcome = _outcome(datapoint, answer, prediction, found)
        results.append(
            Result(datapoint, answer.status, outcome, claimed, found, trap_of.get(datapoint))
        )
    return results


def summarise(results: list[Result]) -> dict:
    outcomes = Counter(r.outcome for r in results)
    present = sum(r.expected in ("value", "conflict") for r in results)
    traps: dict[str, list[int]] = {}
    for r in results:
        if r.trap:
            counts = traps.setdefault(r.trap, [0, 0])
            counts[0] += r.outcome in ("correct", "correct_absent")
            counts[1] += 1
    return {
        "present": present,
        "absent": len(results) - present,
        **{
            name: outcomes[name]
            for name in ("correct", "wrong", "missed", "unsupported", "correct_absent", "invented")
        },
        "claimed": sum(r.claimed for r in results),
        "evidence_found": sum(r.evidence_found for r in results),
        "traps": dict(sorted(traps.items())),
    }
