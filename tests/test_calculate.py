"""TEST-5, TEST-6 and TEST-7: evidence check and calculations (REQ-5, REQ-6, REQ-7)."""

import pytest

from vsdraft.calculate import assemble, to_number
from vsdraft.claims import Claim, verify

DOCS = {
    "profile.pdf": {"page 1": "Turnover 2024: EUR 900\nTurnover 2025: EUR 1,000\nEmployees: 9"},
    "waste.csv": {
        "row 1": "month | type | hazardous | quantity | unit | treatment",
        "row 2": "2025-01 | paper | no | 1500 | kg | recycling",
        "row 3": "2025-02 | solvent | yes | 0,5 | t | disposal",
    },
    "hr.xlsx": {
        "S!row 2": "permanent | female | 5",
        "S!row 3": "temporary | male | 3",
        "S!row 4": "Total training hours | 80",
    },
}


def claim(measure, document, location, quote, **fields):
    return Claim(measure=measure, document=document, location=location, quote=quote, **fields)


def turnover(year, amount):
    quote = f"Turnover {year}: EUR {amount}"
    return claim(
        "b1.turnover", "profile.pdf", "page 1", quote, amount=amount, unit="EUR", year=year
    )


def waste(row, amount, unit, hazardous, treatment):
    return claim(
        "item.waste",
        "waste.csv",
        f"row {row}",
        DOCS["waste.csv"][f"row {row}"],
        amount=amount,
        unit=unit,
        year=2025,
        hazardous=hazardous,
        treatment=treatment,
    )


def staff(row, amount, contract, gender):
    quote = DOCS["hr.xlsx"][f"S!row {row}"]
    return claim(
        "item.staff", "hr.xlsx", f"S!row {row}", quote,
        amount=amount, contract=contract, gender=gender,
    )  # fmt: skip


def run(*claims):
    predictions, rejected = assemble(list(claims), DOCS, year=2025)
    return {p.datapoint: p for p in predictions}, rejected


@pytest.mark.parametrize(
    ("text", "number"),
    [("1,000", 1000), ("3.850.000", 3850000), ("3,1", 3.1), ("14.5", 14.5), ("1.234,5", 1234.5),
     ("412,300.50", 412300.5), ("0", 0)],
)  # fmt: skip
def test_numbers_are_parsed_by_code(text, number):
    assert to_number(text) == number


def test_invented_quote_wrong_place_and_figure_not_in_quote_are_rejected():
    invented = claim("b1.turnover", "profile.pdf", "page 1", "Turnover: 5", amount="5")
    elsewhere = claim("b1.turnover", "profile.pdf", "page 2", "Employees: 9", amount="9")
    computed = claim("b1.turnover", "profile.pdf", "page 1", "Employees: 9", amount="900")
    partial = claim(
        "b1.turnover", "profile.pdf", "page 1", "Turnover 2025: EUR 1,000", amount="000"
    )
    for bad in (invented, elsewhere, computed, partial):
        assert verify(bad, DOCS)
    found, rejected = run(invented, elsewhere, computed, partial)
    assert not found and len(rejected) == 4


def test_a_text_value_must_be_in_its_quote():
    bad = claim("b1.legal_form", "profile.pdf", "page 1", "Employees: 9", text="NV")
    assert verify(bad, DOCS)


def test_other_year_is_excluded():
    found, _ = run(turnover(2024, "900"), turnover(2025, "1,000"))
    assert found["b1.turnover"].value == 1000


def test_two_values_are_a_conflict():
    other = claim("b1.turnover", "profile.pdf", "page 1", "Employees: 9", amount="9", unit="EUR")
    found, _ = run(turnover(2025, "1,000"), other)
    assert found["b1.turnover"].status == "conflict"


def test_waste_is_converted_and_added_and_repeats_count_once():
    paper = waste(2, "1500", "kg", False, "recycling")
    found, _ = run(paper, paper, waste(3, "0,5", "t", True, "disposal"))
    assert found["b7.waste_total"].value == 2.0
    assert found["b7.waste_hazardous"].value == 0.5
    assert found["b7.waste_non_hazardous"].value == 1.5
    assert found["b7.waste_diverted_pct"].value == 75.0
    assert found["b7.waste_total"].unit == "t"
    assert len(found["b7.waste_total"].evidence) == 2


def test_a_rejected_line_withholds_the_total():
    bad = waste(3, "0,5", "t", True, "disposal").model_copy(update={"quote": "made up"})
    found, rejected = run(waste(2, "1500", "kg", False, "recycling"), bad)
    assert not any(d.startswith("b7.waste") for d in found)
    assert rejected


def test_unknown_unit_is_rejected():
    found, rejected = run(waste(2, "1500", "bags", False, "recycling"))
    assert not found and rejected


def test_headcount_and_training_average():
    hours = claim(
        "item.training_hours", "hr.xlsx", "S!row 4", "Total training hours | 80", amount="80"
    )
    rows = staff(2, "5", "permanent", "female"), staff(3, "3", "temporary", "male")
    found, _ = run(*rows, hours)
    assert found["b1.employee_count"].value == 8
    assert found["b8.employees_female"].value == 5
    assert found["b8.employees_other"].value == 0
    assert found["b10.training_hours_avg"].value == 10

    stated = claim("item.headcount_stated", "profile.pdf", "page 1", "Employees: 9", amount="9")
    found, _ = run(*rows, hours, stated)
    for datapoint in ("b1.employee_count", "b10.training_hours_avg"):
        assert found[datapoint].status == "conflict"
        assert {e.document for e in found[datapoint].evidence} >= {"profile.pdf", "hr.xlsx"}


def test_brackets_around_a_location_are_dropped():
    assert claim("b1.turnover", "profile.pdf", "[page 1]", "Employees: 9").location == "page 1"
