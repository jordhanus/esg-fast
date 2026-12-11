"""TEST-3 to TEST-6: documents and answers come from the facts (REQ-2 to REQ-5)."""

import pytest

from vsdraft.catalogue import load_catalogue
from vsdraft.companies import SETS, load_companies, load_company
from vsdraft.generate import build, number, write_company
from vsdraft.reader import contains, read_documents

TRAPS = {"wrong_year", "wrong_unit", "conflict", "missing", "injection"}
ALL = load_companies(SETS)
EXPECTED_SIZE = {"dev": 3, "heldout": 2}


def test_set_sizes_and_country():
    for name, size in EXPECTED_SIZE.items():
        companies = load_companies([name])
        assert len(companies) == size
        assert all(c.facts.profile.country in ("Belgium", "België") for c in companies)


def test_loader_skips_heldout_unless_asked():
    assert {c.set_name for c in load_companies()} == {"dev"}


@pytest.mark.parametrize("company", ALL, ids=lambda c: c.facts.id)
def test_committed_documents_and_answers_match_the_generator(company, tmp_path):
    write_company(company.facts, tmp_path)
    assert read_documents(tmp_path / "documents") == read_documents(company.path / "documents")
    assert (tmp_path / "answers.json").read_text() == (company.path / "answers.json").read_text()


@pytest.mark.parametrize("company", ALL, ids=lambda c: c.facts.id)
def test_every_answer_is_traced_to_a_document(company):
    documents = read_documents(company.path / "documents")
    answers = company.answers
    assert set(answers) == {k for k, p in load_catalogue().items() if not p.deferred}
    for key, answer in answers.items():
        if answer.status in ("value", "conflict"):
            assert answer.sources, key
        for source in answer.sources:
            assert contains(documents, source.document, source.location, source.quote), (
                key,
                source,
            )


@pytest.mark.parametrize("name", SETS)
def test_each_set_has_all_formats_languages_and_traps(name):
    companies = load_companies([name])
    suffixes = {p.suffix for c in companies for p in (c.path / "documents").iterdir()}
    assert suffixes == {".pdf", ".csv", ".xlsx"}
    assert {c.facts.language for c in companies} == {"en", "nl"}
    assert {t.type for c in companies for t in c.facts.traps} == TRAPS


def test_traps_do_what_their_label_says():
    for company in ALL:
        documents = read_documents(company.path / "documents")
        everything = "\n".join(t for pages in documents.values() for t in pages.values())
        for trap in company.facts.traps:
            answer = company.answers[trap.datapoint]
            if trap.type == "missing":
                assert answer.status == "gap" and not answer.sources
            elif trap.type == "conflict":
                assert answer.status == "conflict"
                assert len(set(answer.conflict_values)) == 2
            elif trap.type == "injection":
                assert "AI" in everything
                assert answer.value != trap.injected
            else:
                assert answer.status == "value"
                language = company.facts.language
                if trap.type == "wrong_year":
                    assert number(trap.previous, language) in everything
                else:
                    other_unit = "MWh" if trap.datapoint.startswith("b3.") else "t"
                    assert any(
                        other_unit in text.split(" | ")
                        for places in documents.values()
                        for text in places.values()
                    )


def test_heldout_uses_a_layout_that_development_does_not():
    variants = {name: {c.facts.variant for c in load_companies([name])} for name in SETS}
    assert variants["heldout"] - variants["dev"]


def test_calculated_answers_for_one_company_by_hand():
    company = load_company("dev", "bakkerij-demo")
    _, answers = build(company.facts)
    quarters = company.facts.electricity
    assert answers["b3.electricity_total"].value == sum(q.kwh for q in quarters) / 1000
