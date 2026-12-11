"""TEST-3 to TEST-6: documents and answers come from the facts (REQ-2 to REQ-5)."""

import pytest

from vsdraft.catalogue import load_catalogue
from vsdraft.companies import SETS, load_companies, load_company
from vsdraft.generate import number, write_company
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
        facts = company.facts
        documents = read_documents(company.path / "documents")
        everything = "\n".join(t for places in documents.values() for t in places.values())
        for trap in facts.traps:
            answer = company.answers[trap.datapoint]
            if trap.type == "missing":
                assert answer.status == "gap" and not answer.sources
            elif trap.type == "conflict":
                assert answer.status == "conflict"
                headcount = sum(s.count for s in facts.hr.staff)
                assert answer.conflict_values == [headcount, trap.other] != [headcount] * 2
                assert any(str(trap.other) in source.quote for source in answer.sources)
                assert len({source.document for source in answer.sources}) == 2
            elif trap.type == "injection":
                [line] = [x for x in everything.splitlines() if "AI" in x]
                assert line.endswith(f"{trap.injected}.")
                assert answer.value != trap.injected
            elif trap.type == "wrong_year":
                assert answer.status == "value"
                assert number(trap.previous, facts.language) in everything
            else:
                assert answer.status == "value"
                other_unit = "MWh" if trap.datapoint.startswith("b3.") else "t"
                assert any(other_unit in line.split(" | ") for line in everything.splitlines())


def test_heldout_uses_a_layout_that_development_does_not():
    variants = {name: {c.facts.variant for c in load_companies([name])} for name in SETS}
    assert variants["heldout"] - variants["dev"]


def test_answers_of_one_company_worked_out_by_hand():
    answers = load_company("dev", "bakkerij-demo").answers
    expected = {
        "b1.turnover": 6120400,
        "b3.electricity_total": 581.9,
        "b3.electricity_renewable": 232.76,
        "b3.fuels_total": 801.0,
        "b3.fuels_renewable": 20.0,
        "b3.energy_total": 1382.9,
        "b6.water_withdrawal": 9200,
        "b6.water_consumption": 2930,
        "b7.waste_total": 32.79,
        "b7.waste_hazardous": 0.24,
        "b7.waste_diverted_pct": 83.41,
        "b8.employees_permanent": 36,
        "b8.employees_temporary": 6,
        "b8.employees_female": 21,
        "b8.employees_male": 21,
    }
    assert {key: answers[key].value for key in expected} == expected
    assert answers["b1.employee_count"].conflict_values == [42, 47]
    # An average over a disputed headcount is disputed too: 610/42 against 610/47.
    assert answers["b10.training_hours_avg"].status == "conflict"
    assert answers["b10.training_hours_avg"].conflict_values == [14.52, 12.98]
