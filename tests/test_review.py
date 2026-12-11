"""Defects found by the fresh-context review of FEAT-001-02 (REQ-1, REQ-5, REQ-6, REQ-7)."""

import openpyxl
import pytest

from vsdraft.calculate import assemble, to_number
from vsdraft.claims import Claim, verify
from vsdraft.extract import render
from vsdraft.reader import read_document

TEXT = "\n".join(
    [
        "Turnover 2025: EUR 1,000,000",
        "Turnover previous year 2024: EUR 900",
        "Electricity 412,300 kWh",
        "Electricity 100 kWh",
        "Of which renewable 50 kWh",
        "Staff 1 234",
        "Result EUR -5000",
        "We have targets",
        "for the coming years.",
        "Certificates: ISO 14001, ISO 9001",
        "Employees: 8",
    ]
)
DOCS = {"a.pdf": {"page 1": TEXT}}


def claim(measure, quote, **fields):
    return Claim(measure=measure, document="a.pdf", location="page 1", quote=quote, **fields)


def power(quote, amount, unit="kWh", measure="item.electricity"):
    return claim(measure, quote, amount=amount, unit=unit)


def run(*claims, **options):
    predictions, log = assemble(list(claims), DOCS, year=2025, **options)
    return {p.datapoint: p for p in predictions}, log


@pytest.mark.parametrize(
    ("quote", "amount"),
    [("EUR 1", "1"), ("Staff 1 234", "234"), ("Result EUR -5000", "5000")],
)
def test_a_figure_cannot_be_cut_out_of_a_longer_one(quote, amount):
    assert verify(claim("b1.turnover", quote, amount=amount), DOCS)


def test_a_quote_is_whole_lines():
    assert verify(claim("b2.targets", "a", flag=True), DOCS)
    wrapped = claim("b2.targets", "We have targets for the coming years.", flag=True)
    assert verify(wrapped, DOCS) is None
    assert verify(claim("b1.legal_form", "Employees: 8", text=""), DOCS)


def test_unit_and_year_written_on_the_line_win_over_the_model():
    found, log = run(power("Electricity 412,300 kWh", "412,300", unit="MWh"))
    assert not found and "unit" in log[0]
    old = claim("b1.turnover", "Turnover previous year 2024: EUR 900", amount="900", unit="EUR")
    assert not run(old)[0]


def test_one_line_counts_once_and_an_item_is_one_line():
    line = power("Electricity 100 kWh", "100")
    joined = power("Electricity 100 kWh Of which renewable 50 kWh", "100")
    found, log = run(line, line)
    assert found["b3.electricity_total"].value == 0.1
    assert not run(line, joined)[0] and run(joined)[1]


def test_a_renewable_split_needs_a_renewable_figure_for_every_line():
    found, _ = run(
        power("Electricity 412,300 kWh", "412,300"),
        power("Electricity 100 kWh", "100"),
        power("Of which renewable 50 kWh", "50", measure="item.electricity_renewable"),
    )
    assert set(found) == {"b3.electricity_total"}


def test_a_rejected_direct_claim_withholds_its_datapoint():
    good = claim("b1.turnover", "Turnover 2025: EUR 1,000,000", amount="1,000,000", unit="EUR")
    bad = claim("b1.turnover", "Employees: 8", amount="8", unit="k$")
    assert not run(good, bad)[0]


def test_withheld_items_take_their_totals_with_them():
    found, _ = run(power("Electricity 100 kWh", "100"), failed={"item.electricity"})
    assert not found


def test_several_certificates_are_one_answer():
    line = "Certificates: ISO 14001, ISO 9001"
    found, _ = run(
        claim("b1.certifications", line, text="ISO 14001"),
        claim("b1.certifications", line, text="ISO 9001"),
    )
    assert found["b1.certifications"].value == "ISO 14001; ISO 9001"


def test_three_decimals_in_a_sheet_cell_stay_decimals(tmp_path):
    book = openpyxl.Workbook()
    book.active.append([1.125, 4180])
    book.save(tmp_path / "a.xlsx")
    text = next(iter(read_document(tmp_path / "a.xlsx").values()))
    assert [to_number(cell) for cell in text.split(" | ")] == [1.125, 4180]


def test_semicolon_csv_and_headers_in_the_prompt(tmp_path):
    (tmp_path / "w.csv").write_text("maand;hoeveelheid;eenheid\n2025-01;0,5;t\n", "utf-8")
    places = read_document(tmp_path / "w.csv")
    assert places["row 2"] == "2025-01 | 0,5 | t"
    shown = render({"w.csv": places})
    assert shown.index("maand | hoeveelheid") < shown.index("0,5")


def test_another_spelling_of_the_same_unit_is_accepted():
    docs = {"a.pdf": {"page 1": "Omzet (2025) 6.120.400 euro"}}
    line = claim("b1.turnover", "Omzet (2025) 6.120.400 euro", amount="6.120.400", unit="EUR")
    predictions, log = assemble([line], docs, year=2025)
    assert predictions[0].value == 6120400 and not log
