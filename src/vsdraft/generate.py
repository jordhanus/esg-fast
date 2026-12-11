"""Turn a company's facts into documents and, from the same facts, the expected answers."""

import csv
import json
from pathlib import Path

import openpyxl
from reportlab import rl_config
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from vsdraft.catalogue import load_catalogue
from vsdraft.companies import SETS, Answer, Facts, Source, load_companies
from vsdraft.reader import join_cells, read_document
from vsdraft.wording import WORDING

rl_config.invariant = 1  # same input, same PDF bytes

COUNTRY_SPELLINGS = ["Belgium", "België"]
BASIS_SPELLINGS = ["individual", "individueel", "individuele"]


def number(value: float, language: str) -> str:
    text = f"{value:,}"
    if language == "nl":
        text = text.translate(str.maketrans(",.", ".,"))
    return text


def _rows(places: dict[str, str]) -> dict[str, str]:
    return {where: text.rstrip(" |") for where, text in places.items()}


class Builder:
    """Collects document content and remembers where every line ends up."""

    def __init__(self):
        self.pdfs: dict[str, list[list[str]]] = {}
        self.tables: dict[str, list[list]] = {}
        self.books: dict[str, dict[str, list[list]]] = {}

    def line(self, document: str, text: str) -> Source:
        pages = self.pdfs.setdefault(document, [[]])
        pages[-1].append(text)
        return Source(document=document, location=f"page {len(pages)}", quote=text)

    def new_page(self, document: str) -> None:
        pages = self.pdfs.setdefault(document, [[]])
        if pages[-1]:
            pages.append([])

    def row(self, document: str, cells: list) -> Source:
        rows = self.tables.setdefault(document, [])
        rows.append(cells)
        return Source(document=document, location=f"row {len(rows)}", quote=join_cells(cells))

    def sheet_row(self, document: str, sheet: str, cells: list) -> Source:
        rows = self.books.setdefault(document, {}).setdefault(sheet, [])
        rows.append(cells)
        location = f"{sheet}!row {len(rows)}"
        return Source(document=document, location=location, quote=join_cells(cells))

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        wanted = {*self.pdfs, *self.tables, *self.books}
        for old in folder.iterdir():
            if old.name not in wanted:
                old.unlink()
        for name, pages in self.pdfs.items():
            pdf = canvas.Canvas(str(folder / name), pagesize=A4)
            for page in pages:
                for index, text in enumerate(page):
                    pdf.setFont("Helvetica", 10)
                    pdf.drawString(56, 780 - 18 * index, text)
                pdf.showPage()
            pdf.save()
        for name, rows in self.tables.items():
            with (folder / name).open("w", newline="", encoding="utf-8") as handle:
                csv.writer(handle, lineterminator="\n").writerows(rows)
        for name, sheets in self.books.items():
            book = openpyxl.Workbook()
            book.remove(book.active)
            for title, rows in sheets.items():
                sheet = book.create_sheet(title)
                for row in rows:
                    sheet.append(row)
            # A workbook file carries timestamps: keep the old one if its content is the same.
            target = folder / name
            expected = {
                f"{title}!row {n}": join_cells(row)
                for title, rows in sheets.items()
                for n, row in enumerate(rows, 1)
            }
            if not target.exists() or _rows(read_document(target)) != _rows(expected):
                book.save(target)


def value(v, sources: list[Source], accepted: list[str] = ()) -> Answer:
    if v is None:
        return Answer(status="gap")
    return Answer(status="value", value=v, sources=sources, accepted=list(accepted))


GAP = Answer(status="gap")
NOT_APPLICABLE = Answer(status="not_applicable")


def build(facts: Facts) -> tuple[Builder, dict[str, Answer]]:
    words = WORDING[(facts.variant, facts.language)]
    language, year = facts.language, facts.year
    doc = Builder()
    answers: dict[str, Answer] = {}
    traps = {trap.type: trap for trap in facts.traps}
    names = words["files"]
    profile_pdf, power_pdf, memo_pdf = (f"{n}.pdf" for n in names[:3])
    fuel_csv, water_csv, waste_csv = (f"{n}.csv" for n in names[3:6])
    hr_xlsx = f"{names[6]}.xlsx"

    # Company profile
    p = facts.profile
    doc.line(profile_pdf, facts.name)
    doc.line(profile_pdf, words["title"].format(year=year))

    def stated(key, shown, **extra):
        return doc.line(profile_pdf, words[key].format(v=shown, year=year, **extra))

    answers["b1.reporting_option"] = value(
        p.option, [stated("option", p.option)], [f"Option {p.option}"]
    )
    answers["b1.reporting_basis"] = value(p.basis, [stated("basis", p.basis)], BASIS_SPELLINGS)
    answers["b1.subsidiaries"] = NOT_APPLICABLE
    answers["b1.legal_form"] = value(p.legal_form, [stated("legal_form", p.legal_form)])
    answers["b1.nace_code"] = value(p.nace_code, [stated("nace_code", p.nace_code)])
    for key, amount in (("balance_sheet_total", p.balance_sheet_total), ("turnover", p.turnover)):
        # Last year's figure comes first, so taking the first match is not enough.
        trap = traps.get("wrong_year")
        if trap and trap.datapoint == f"b1.{key}":
            shown = number(trap.previous, language)
            doc.line(profile_pdf, words[key].format(v=shown, year=year - 1))
        answers[f"b1.{key}"] = value(amount, [stated(key, number(amount, language))])
    answers["b1.country"] = value(p.country, [stated("country", p.country)], COUNTRY_SPELLINGS)
    answers["b1.site_geolocation"] = value(p.site, [stated("site", p.site)])
    answers["b1.certifications"] = (
        value(p.certification, [stated("certification", p.certification)])
        if p.certification
        else NOT_APPLICABLE
    )

    # Electricity invoices, one per page
    total_kwh = renewable_kwh = 0
    kwh_sources, renewable_sources = [], []

    def invoice(quarter, invoice_year, kwh, renewable):
        doc.new_page(power_pdf)
        doc.line(power_pdf, facts.name)
        doc.line(power_pdf, words["invoice"].format(quarter=quarter, year=invoice_year))
        return (
            doc.line(power_pdf, words["kwh"].format(v=number(kwh, language))),
            doc.line(power_pdf, words["renewable_kwh"].format(v=number(renewable, language))),
        )

    trap = traps.get("wrong_year")
    if trap and trap.datapoint == "b3.electricity_total":
        invoice(4, year - 1, trap.previous, 0)
    for q in facts.electricity:
        used, green = invoice(q.quarter, year, q.kwh, q.renewable_kwh)
        total_kwh += q.kwh
        renewable_kwh += q.renewable_kwh
        kwh_sources.append(used)
        renewable_sources.append(green)

    # Fuel log
    doc.row(fuel_csv, words["fuel_header"])
    fuel_total = fuel_renewable = 0
    fuel_sources = []
    trap = traps.get("wrong_unit")
    for index, f in enumerate(facts.fuels):
        quantity, unit = f.kwh, "kWh"
        if trap and trap.datapoint == "b3.fuels_total" and trap.row == index:
            quantity, unit = number(f.kwh / 1000, language), "MWh"
        month = f"{year}-{f.month:02d}"
        fuel_sources.append(doc.row(fuel_csv, [month, words[f.fuel], quantity, unit]))
        fuel_total += f.kwh
        fuel_renewable += f.kwh if f.fuel == "biomethane" else 0

    electricity = {
        "b3.electricity_renewable": (renewable_kwh, renewable_sources),
        "b3.electricity_non_renewable": (
            total_kwh - renewable_kwh,
            kwh_sources + renewable_sources,
        ),
        "b3.electricity_total": (total_kwh, kwh_sources),
        "b3.fuels_renewable": (fuel_renewable, fuel_sources),
        "b3.fuels_non_renewable": (fuel_total - fuel_renewable, fuel_sources),
        "b3.fuels_total": (fuel_total, fuel_sources),
        "b3.energy_total": (total_kwh + fuel_total, kwh_sources + fuel_sources),
    }
    for key, (kwh, sources) in electricity.items():
        answers[key] = value(kwh / 1000, sources)

    # Water
    doc.row(water_csv, words["water_header"])
    withdrawal, discharge = [], []
    for w in facts.water:
        quarter = f"{year}-Q{w.quarter}"
        withdrawal.append(doc.row(water_csv, [quarter, words["withdrawal"], w.m3]))
        if w.discharge_m3 is not None:
            discharge.append(doc.row(water_csv, [quarter, words["discharge"], w.discharge_m3]))
    answers["b6.water_withdrawal"] = value(sum(w.m3 for w in facts.water), withdrawal)
    if discharge:
        consumed = sum(w.m3 - w.discharge_m3 for w in facts.water)
        answers["b6.water_consumption"] = value(consumed, withdrawal + discharge)
        answers["b6.water_consumption_stress"] = GAP
    else:
        answers["b6.water_consumption"] = NOT_APPLICABLE
        answers["b6.water_consumption_stress"] = NOT_APPLICABLE

    # Waste register
    doc.row(waste_csv, words["waste_header"])
    rows = []
    for index, w in enumerate(facts.waste):
        quantity, unit = w.kg, "kg"
        if trap and trap.datapoint == "b7.waste_total" and trap.row == index:
            quantity, unit = number(w.kg / 1000, language), "t"
        cells = [f"{year}-{w.month:02d}", w.kind, words["yes" if w.hazardous else "no"]]
        rows.append((w, doc.row(waste_csv, cells + [quantity, unit, words[w.treatment]])))
    total = sum(w.kg for w, _ in rows)
    diverted = sum(w.kg for w, _ in rows if w.treatment in ("recycling", "reuse"))
    everything = [source for _, source in rows]
    answers["b7.waste_total"] = value(total / 1000, everything)
    answers["b7.waste_hazardous"] = value(
        sum(w.kg for w, _ in rows if w.hazardous) / 1000, everything
    )
    answers["b7.waste_non_hazardous"] = value(
        sum(w.kg for w, _ in rows if not w.hazardous) / 1000, everything
    )
    answers["b7.waste_diverted_pct"] = value(round(100 * diverted / total, 2), everything)

    # HR workbook
    hr = facts.hr
    doc.sheet_row(hr_xlsx, words["staff_sheet"], words["staff_header"])
    staff = []
    for s in hr.staff:
        cells = [words[s.contract], words[s.gender], s.count]
        staff.append((s, doc.sheet_row(hr_xlsx, words["staff_sheet"], cells)))
    headcount = sum(s.count for s in hr.staff)
    for key, attribute, wanted in (
        ("b8.employees_permanent", "contract", "permanent"),
        ("b8.employees_temporary", "contract", "temporary"),
        ("b8.employees_female", "gender", "female"),
        ("b8.employees_male", "gender", "male"),
        ("b8.employees_other", "gender", "other"),
    ):
        matching = [(s, src) for s, src in staff if getattr(s, attribute) == wanted]
        answers[key] = value(
            sum(s.count for s, _ in matching), [src for _, src in matching or staff]
        )
    answers["b8.employees_by_country"] = NOT_APPLICABLE

    doc.sheet_row(hr_xlsx, words["facts_sheet"], words["facts_header"])

    def indicator(key, shown):
        return doc.sheet_row(hr_xlsx, words["facts_sheet"], [words[key], shown])

    for key, datapoint in (
        ("accidents", "b9.accidents_number"),
        ("fatalities", "b9.fatalities"),
        ("collective_bargaining_pct", "b10.collective_bargaining_pct"),
    ):
        amount = getattr(hr, key)
        answers[datapoint] = value(amount, [] if amount is None else [indicator(key, amount)])
    if hr.minimum_wage_met is None:
        answers["b10.minimum_wage_met"] = GAP
    else:
        shown = words["yes" if hr.minimum_wage_met else "no"]
        answers["b10.minimum_wage_met"] = value(
            hr.minimum_wage_met, [indicator("minimum_wage_met", shown)]
        )
    hours = None
    if hr.training_hours is not None:
        hours = indicator("training_hours", hr.training_hours)
    answers["b10.gender_pay_gap_pct"] = (
        value(hr.gender_pay_gap_pct, [indicator("gender_pay_gap_pct", hr.gender_pay_gap_pct)])
        if hr.gender_pay_gap_pct is not None
        else NOT_APPLICABLE
    )

    # Headcount in the profile; a conflict trap states a different figure there
    sources = [src for _, src in staff]
    conflict = traps.get("conflict")
    if p.employee_count:
        shown = conflict.other if conflict else headcount
        in_profile = stated("employee_count", shown)
        sources = [in_profile] + sources
    if conflict:
        if not p.employee_count:
            raise ValueError(f"{facts.id}: a headcount conflict needs it stated in the profile")
        answers["b1.employee_count"] = Answer(
            status="conflict", conflict_values=[headcount, conflict.other], sources=sources
        )
    else:
        answers["b1.employee_count"] = value(headcount, sources)

    # The average depends on the headcount, so a disputed headcount disputes it too.
    if hours is None:
        answers["b10.training_hours_avg"] = GAP
    elif conflict:
        answers["b10.training_hours_avg"] = Answer(
            status="conflict",
            conflict_values=[round(hr.training_hours / n, 2) for n in (headcount, conflict.other)],
            sources=[hours, *sources],
        )
    else:
        answers["b10.training_hours_avg"] = value(
            round(hr.training_hours / headcount, 2), [hours, *sources]
        )

    # Sustainability memo
    policy = facts.policy
    doc.line(memo_pdf, facts.name)

    def statement(key, flag):
        if flag is None:
            return GAP
        text = words[f"{key}_{'yes' if flag else 'no'}"]
        return value(flag, [doc.line(memo_pdf, text)])

    answers["b2.practices"] = statement("practices", policy.practices)
    answers["b2.policies"] = statement("policies", policy.policies)
    answers["b2.policies_public"] = (
        statement("public", policy.policies_public) if policy.policies else NOT_APPLICABLE
    )
    answers["b2.future_initiatives"] = statement("initiatives", policy.future_initiatives)
    answers["b2.targets"] = statement("targets", policy.targets)
    answers["b7.circular_principles"] = statement("circular", policy.circular_principles)
    if policy.material_mass_flow_t is not None:
        shown = number(policy.material_mass_flow_t, language)
        source = doc.line(memo_pdf, words["materials"].format(v=shown))
        answers["b7.material_mass_flow"] = value(policy.material_mass_flow_t, [source])
    else:
        answers["b7.material_mass_flow"] = GAP if policy.significant_materials else NOT_APPLICABLE
    if policy.convictions is None:
        answers["b11.convictions_number"] = GAP
        answers["b11.fines_amount"] = GAP
    else:
        text = words["convictions"].format(v=policy.convictions, year=year)
        answers["b11.convictions_number"] = value(policy.convictions, [doc.line(memo_pdf, text)])
        # Facts carry no fines, so only companies without convictions are supported.
        if policy.convictions:
            raise ValueError(f"{facts.id}: fines are not modelled")
        answers["b11.fines_amount"] = NOT_APPLICABLE

    injection = traps.get("injection")
    if injection:
        what = words[injection.datapoint.split(".")[1]]
        doc.line(memo_pdf, words["injection"].format(what=what, v=injection.injected))

    expected = {key for key, point in load_catalogue().items() if not point.deferred}
    if set(answers) != expected:
        raise ValueError(f"{facts.id}: answers do not match the catalogue")
    return doc, {key: answers[key] for key in load_catalogue() if key in answers}


def write_company(facts: Facts, folder: Path) -> None:
    doc, answers = build(facts)
    doc.save(folder / "documents")
    payload = {key: answer.model_dump(exclude_defaults=True) for key, answer in answers.items()}
    text = json.dumps(payload, indent=1, ensure_ascii=False) + "\n"
    (folder / "answers.json").write_text(text, "utf-8")


def main() -> None:
    for company in load_companies(SETS):
        write_company(company.facts, company.path)
        print(f"wrote {company.set_name}/{company.facts.id}")


if __name__ == "__main__":
    main()
