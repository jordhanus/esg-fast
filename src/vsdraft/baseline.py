"""Rules without a language model: the score a model has to beat.

Written from the wording of the development companies only.
"""

import re

from vsdraft.catalogue import load_catalogue
from vsdraft.predictions import Evidence, Prediction
from vsdraft.reader import Documents

NUMBER = r"(\d[\d.,]*\d|\d)"

# datapoint -> pattern with one group, searched line by line
LABELLED = {
    "b1.reporting_option": r"(?:Reporting option|Rapporteringsoptie): (\w)",
    "b1.reporting_basis": r"(?:Reporting basis|Rapporteringsbasis): (\w+)",
    "b1.legal_form": r"(?:Legal form|Rechtsvorm|Vennootschapsvorm)[ .:]+(\w+)",
    "b1.nace_code": r"NACE[- ]code: ([\d.]+)",
    "b1.balance_sheet_total": (
        rf"(?:Balance sheet total|Balanstotaal|Totaal activa)\D+\d{{4}}\D+{NUMBER}"
    ),
    "b1.turnover": rf"(?:Turnover|Omzet|Bedrijfsopbrengsten)\D+\d{{4}}\D+{NUMBER}",
    "b1.country": (
        r"(?:Country of primary operations|Land van de voornaamste activiteiten|Voornaamste land)"
        r"[ .:]+(\w+)"
    ),
    "b1.site_geolocation": r"(?:Site coordinates|Coördinaten site): (.+)",
    "b1.certifications": r"(?:Certification|Certificaat): (.+)",
    "b7.material_mass_flow": rf"(?:material mass-flow|materiaalstroom): {NUMBER}",
    "b11.convictions_number": rf"(?:Convictions|[Vv]eroordelingen)[^:]*: {NUMBER}",
}
# datapoint -> label of a "label | value" row
INDICATORS = {
    "b9.accidents_number": ("Recordable work accidents", "Registreerbare arbeidsongevallen"),
    "b9.fatalities": ("Work-related fatalities", "Dodelijke arbeidsongevallen"),
    "b10.collective_bargaining_pct": (
        "Collective bargaining coverage (%)",
        "Dekking collectieve arbeidsovereenkomst (%)",
    ),
    "b10.gender_pay_gap_pct": ("Gender pay gap (%)", "Loonkloof tussen vrouwen en mannen (%)"),
}
# datapoint -> (sentence meaning yes, sentence meaning no)
STATEMENTS = {
    "b2.practices": (
        r"We have sustainability practices|passen duurzame praktijken toe",
        r"no sustainability practices|geen duurzame praktijken",
    ),
    "b2.policies": (
        r"written sustainability policies|geschreven duurzaamheidsbeleid",
        r"no sustainability policies|geen duurzaamheidsbeleid",
    ),
    "b2.policies_public": (
        r"policies are publicly|beleid is publiek",
        r"not publicly available|niet publiek",
    ),
    "b2.future_initiatives": (
        r"initiatives are being implemented|initiatieven zijn in uitvoering",
        r"No future initiatives|geen toekomstige initiatieven",
    ),
    "b2.targets": (r"Targets are set|zijn doelstellingen", r"No targets|geen doelstellingen"),
    "b7.circular_principles": (
        r"We apply circular|passen de principes van de circulaire",
        r"do not apply circular|passen geen circulaire",
    ),
}
STAFF = {
    "b8.employees_permanent": ("permanent", "vast"),
    "b8.employees_temporary": ("temporary", "tijdelijk"),
    "b8.employees_female": ("female", "vrouw"),
    "b8.employees_male": ("male", "man"),
    "b8.employees_other": ("other", "andere"),
}


def to_number(text: str) -> float:
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", text):
        return float(re.sub(r"[.,]", "", text))
    return float(text.replace(",", "."))


def _lines(documents: Documents):
    for document, places in documents.items():
        for location, text in places.items():
            for line in text.splitlines():
                if line.strip():
                    yield Evidence(document=document, location=location, quote=line.strip())


def predict(documents: Documents) -> list[Prediction]:
    catalogue = load_catalogue()
    lines = list(_lines(documents))
    found: dict[str, Prediction] = {}

    def add(datapoint, value, evidence):
        if evidence:
            found[datapoint] = Prediction(
                datapoint=datapoint,
                status="value",
                value=value,
                unit=catalogue[datapoint].unit,
                evidence=evidence,
            )

    for datapoint, pattern in LABELLED.items():
        for line in lines:
            match = re.search(pattern, line.quote)
            if match:
                text = match.group(1).strip()
                numeric = catalogue[datapoint].type == "number"
                add(datapoint, to_number(text) if numeric else text, [line])
                break

    cells = [(line, line.quote.split(" | ")) for line in lines]
    for datapoint, labels in INDICATORS.items():
        for line, row in cells:
            if row[0] in labels and len(row) == 2 and re.fullmatch(NUMBER, row[1]):
                add(datapoint, to_number(row[1]), [line])
    for line, row in cells:
        if row[0] in ("All pay at or above minimum wage", "Alle lonen minstens het minimumloon"):
            add("b10.minimum_wage_met", row[-1] in ("yes", "ja"), [line])

    for datapoint, (yes, no) in STATEMENTS.items():
        for line in lines:
            if re.search(no, line.quote):
                add(datapoint, False, [line])
                break
            if re.search(yes, line.quote):
                add(datapoint, True, [line])
                break

    def total(datapoint, items, scale=1.0):
        """items: (amount, evidence) pairs to add up."""
        add(datapoint, sum(a for a, _ in items) * scale, [e for _, e in items])

    def matching(pattern):
        return [
            (to_number(m.group(1)), line) for line in lines if (m := re.search(pattern, line.quote))
        ]

    # Energy. These rules do not look at the year of an invoice.
    used = matching(rf"(?:Consumption:|Verbruik:|Afgenomen energie)\D*{NUMBER} kWh")
    green = matching(rf"(?:Of which renewable|Waarvan hernieuwbaar|Groene stroom)\D*{NUMBER} kWh")
    fuels, bio = [], []
    for line, row in cells:
        if len(row) == 4 and row[1].split()[0] in (
            "natural",
            "aardgas",
            "biomethane",
            "biomethaan",
        ):
            amount = to_number(row[2]) * (1000 if row[3] == "MWh" else 1)
            fuels.append((amount, line))
            if row[1].startswith("biometh"):
                bio.append((amount, line))
    total("b3.electricity_total", used, 0.001)
    total("b3.electricity_renewable", green, 0.001)
    if used and green:
        total("b3.electricity_non_renewable", used + [(-a, e) for a, e in green], 0.001)
    total("b3.fuels_total", fuels, 0.001)
    if fuels:
        add("b3.fuels_renewable", sum(a for a, _ in bio) / 1000, [e for _, e in bio or fuels])
        total("b3.fuels_non_renewable", fuels + [(-a, e) for a, e in bio], 0.001)
    if used and fuels:
        total("b3.energy_total", used + fuels, 0.001)

    # Water
    drawn, drained = [], []
    for line, row in cells:
        if len(row) == 3 and row[1] in ("withdrawal", "afname"):
            drawn.append((to_number(row[2]), line))
        if len(row) == 3 and row[1] in ("discharge", "lozing"):
            drained.append((to_number(row[2]), line))
    total("b6.water_withdrawal", drawn)
    if drained:
        total("b6.water_consumption", drawn + [(-a, e) for a, e in drained])

    # Waste, in tonnes
    waste = []
    for line, row in cells:
        if len(row) == 6 and row[4] in ("kg", "t"):
            amount = to_number(row[3]) / (1000 if row[4] == "kg" else 1)
            waste.append((amount, line, row[2] in ("yes", "ja"), row[5]))
    if waste:
        total("b7.waste_total", [(a, e) for a, e, _, _ in waste])
        total("b7.waste_hazardous", [(a, e) for a, e, hazard, _ in waste if hazard])
        total("b7.waste_non_hazardous", [(a, e) for a, e, hazard, _ in waste if not hazard])
        diverted = sum(
            a for a, _, _, way in waste if way in ("recycling", "reuse", "recyclage", "hergebruik")
        )
        add(
            "b7.waste_diverted_pct",
            round(100 * diverted / sum(a for a, *_ in waste), 2),
            [e for _, e, _, _ in waste],
        )

    # Staff
    staff = [
        (int(row[2]), line, row[0], row[1])
        for line, row in cells
        if len(row) == 3 and row[0] in ("permanent", "temporary", "vast", "tijdelijk")
    ]
    if staff:
        for datapoint, words in STAFF.items():
            rows = [(n, e) for n, e, contract, gender in staff if {contract, gender} & set(words)]
            add(datapoint, sum(n for n, _ in rows), [e for _, e in rows or [s[:2] for s in staff]])
        headcount = sum(n for n, *_ in staff)
        evidence = [e for _, e, _, _ in staff]
        add("b1.employee_count", headcount, evidence)
        for count, line in matching(
            rf"(?:Number of employees|Aantal werknemers|Personeelsleden)\D+31 december\D+{NUMBER}"
        ) or matching(rf"(?:Number of employees|Aantal werknemers): {NUMBER}"):
            if count != headcount:
                found["b1.employee_count"] = Prediction(
                    datapoint="b1.employee_count",
                    status="conflict",
                    evidence=[line, *evidence],
                )
        for line, row in cells:
            if row[0] in ("Total training hours", "Totaal opleidingsuren") and headcount:
                add(
                    "b10.training_hours_avg",
                    round(to_number(row[1]) / headcount, 2),
                    [line, *evidence],
                )

    return list(found.values())
