"""Turn verified claims into predictions. All arithmetic of the extraction is here."""

import re

from vsdraft.catalogue import load_catalogue
from vsdraft.claims import Claim, verify
from vsdraft.predictions import Evidence, Prediction
from vsdraft.reader import Documents

# unit of the catalogue -> accepted spellings and the factor to get there
UNITS = {
    "MWh": {"mwh": 1, "kwh": 0.001, "gwh": 1000, "gj": 1 / 3.6},
    "m3": {
        "m3": 1,
        "m³": 1,
        "liter": 0.001,
        "liters": 0.001,
        "litre": 0.001,
        "litres": 0.001,
        "l": 0.001,
    },
    "t": {"t": 1, "ton": 1, "tons": 1, "tonne": 1, "tonnes": 1, "kg": 0.001},
    "EUR": {"eur": 1, "euro": 1, "€": 1, "keur": 1000, "k€": 1000, "meur": 1_000_000},
}
# which totals a line item feeds: when one line is rejected, they are all withheld
FEEDS = {
    "item.electricity": ["b3.electricity_", "b3.energy_total"],
    "item.electricity_renewable": ["b3.electricity_", "b3.energy_total"],
    "item.fuel": ["b3.fuels_", "b3.energy_total"],
    "item.water_withdrawn": ["b6.water_"],
    "item.water_discharged": ["b6.water_consumption"],
    "item.waste": ["b7.waste_"],
    "item.staff": ["b8.employees_", "b1.employee_count", "b10.training_hours_avg"],
    "item.headcount_stated": ["b1.employee_count", "b10.training_hours_avg"],
    "item.training_hours": ["b10.training_hours_avg"],
}
NEEDS = {
    "item.electricity": [],
    "item.electricity_renewable": [],
    "item.fuel": ["renewable"],
    "item.water_withdrawn": [],
    "item.water_discharged": [],
    "item.waste": ["hazardous", "treatment"],
    "item.staff": ["contract", "gender"],
    "item.headcount_stated": [],
    "item.training_hours": [],
}
ITEM_UNIT = {
    "item.electricity": "MWh",
    "item.electricity_renewable": "MWh",
    "item.fuel": "MWh",
    "item.water_withdrawn": "m3",
    "item.water_discharged": "m3",
    "item.waste": "t",
}


# text answers of which a company can have several
SEVERAL = {"b1.certifications", "b1.site_geolocation", "b1.subsidiaries", "b8.employees_by_country"}


def _written(units, text: str) -> set[str]:
    """Which of these units are spelled out in the text."""
    text = text.casefold()
    return {u for u in units if re.search(rf"(?<![a-z€]){re.escape(u)}(?![a-z0-9³])", text)}


def _check_source(claim: Claim, documents: Documents, year: int) -> str | None:
    """Unit and year as the source spells them, where it does."""
    point = load_catalogue().get(claim.measure)
    unit = ITEM_UNIT.get(claim.measure) or (point.unit if point else None)
    if unit in UNITS:
        claimed = (claim.unit or "").strip().casefold()
        places = documents[claim.document]
        # on the line itself, else on its page or in the header of its table
        nearby = [claim.quote, places[claim.location] + "\n" + next(iter(places.values()))]
        for text in nearby:
            written = _written(UNITS[unit], text)
            if written:
                if UNITS[unit].get(claimed) not in {UNITS[unit][u] for u in written}:
                    return f"unit {claim.unit!r} is not the one written there"
                break
        else:
            return f"unit {claim.unit!r} is not written there"
    if claim.amount is not None:
        # "2025", "2025-01" and "31/12/2025", but not the figure itself
        rest = claim.quote.replace(claim.amount, " ")
        years = {int(y) for y in re.findall(r"(?<![\d.,])20\d\d(?![\d.,]\d)(?!\d)", rest)}
        if years and year not in years:
            return f"the line is about {sorted(years)}"
    return None


def to_number(text: str) -> float:
    """Read a figure written the English or the Dutch way."""
    text = text.strip()
    if "." in text and "," in text:
        decimal = max(".,", key=text.rfind)
        return float(text.replace("." if decimal == "," else ",", "").replace(decimal, "."))
    if re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", text):
        return float(re.sub(r"[.,]", "", text))
    return float(text.replace(",", "."))


def _amount(claim: Claim, unit: str | None) -> float:
    if claim.amount is None:
        raise ValueError("no figure")
    number = to_number(claim.amount)
    if unit not in UNITS:  # counts, percentages and hours need no conversion
        return number
    factor = UNITS[unit].get((claim.unit or "").strip().casefold())
    if factor is None:
        raise ValueError(f"unknown unit {claim.unit!r}")
    return number * factor


def _value(claim: Claim):
    """The value in the catalogue's terms, or ValueError."""
    if claim.measure.startswith("item."):
        if claim.measure not in NEEDS:
            raise ValueError("unknown measure")
        if any(getattr(claim, field) is None for field in NEEDS[claim.measure]):
            raise ValueError(f"needs {', '.join(NEEDS[claim.measure])}")
        return _amount(claim, ITEM_UNIT.get(claim.measure))
    point = load_catalogue().get(claim.measure)
    if point is None or point.calculated or point.deferred:
        raise ValueError("not a datapoint that is read")
    value = {"boolean": claim.flag, "text": claim.text}.get(point.type)
    if point.type == "number":
        return _amount(claim, point.unit)
    if value is None:
        raise ValueError(f"no {point.type}")
    return value


def _evidence(claims) -> list[Evidence]:
    seen = dict.fromkeys((c.document, c.location, c.quote) for c in claims)
    return [Evidence(document=d, location=at, quote=q) for d, at, q in seen]


def assemble(
    claims: list[Claim], documents: Documents, year: int, failed: set[str] = frozenset()
) -> tuple[list[Prediction], list[str]]:
    """Predictions for a reporting year, and a line for every claim that was rejected.

    `failed` names line items that may be incomplete, so their totals are withheld.
    """
    catalogue = load_catalogue()
    rejected, accepted, unsafe = [], [], set()
    withheld = {prefix for item in failed for prefix in FEEDS.get(item, [])}
    for claim in claims:
        point = catalogue.get(claim.measure)
        # Another year's figure is not an error, it is simply not about this report.
        # A text such as a certificate may carry the year it was obtained.
        if claim.year not in (None, year) and not (point and point.type == "text"):
            continue
        reason = verify(claim, documents) or _check_source(claim, documents, year)
        if not reason:
            try:
                accepted.append((claim, _value(claim)))
                continue
            except ValueError as error:
                reason = str(error)
        rejected.append(f"{claim.measure} at {claim.document} {claim.location}: {reason}")
        withheld.update(FEEDS.get(claim.measure, []))
        unsafe.add(claim.measure)  # a direct answer is not reported past a rejected rival

    found: dict[str, Prediction] = {}

    def add(datapoint, value, sources):
        if sources and not any(datapoint.startswith(prefix) for prefix in withheld):
            found[datapoint] = Prediction(
                datapoint=datapoint,
                status="value",
                value=round(value, 6) if isinstance(value, float) else value,
                unit=catalogue[datapoint].unit,
                evidence=_evidence(sources),
            )

    def conflict(datapoint, sources):
        evidence = _evidence(sources)
        if len(evidence) > 1 and not any(datapoint.startswith(p) for p in withheld):
            found[datapoint] = Prediction(datapoint=datapoint, status="conflict", evidence=evidence)
        else:
            found.pop(datapoint, None)

    # Read directly: one value, or a conflict when the documents disagree.
    direct: dict[str, list] = {}
    for claim, value in accepted:
        if not claim.measure.startswith("item."):
            direct.setdefault(claim.measure, []).append((claim, value))
    for datapoint, entries in direct.items():
        if datapoint in unsafe:
            continue
        if datapoint in SEVERAL:
            joined = "; ".join(dict.fromkeys(v.strip() for _, v in entries))
            add(datapoint, joined, [c for c, _ in entries])
            continue
        values = {v.strip().casefold() if isinstance(v, str) else v for _, v in entries}
        if len(values) == 1:
            add(datapoint, entries[0][1], [c for c, _ in entries])
        else:
            conflict(datapoint, [c for c, _ in entries])
            if datapoint not in found:
                rejected.append(f"{datapoint}: different values on one line, not reported")

    # Line items: the same line named twice counts once.
    items: dict[str, dict] = {}
    for claim, value in accepted:
        if claim.measure.startswith("item."):
            line = (claim.document, claim.location, claim.quote, claim.contract, claim.gender)
            items.setdefault(claim.measure, {})[(*line, value)] = (claim, value)

    def rows(measure):
        return list(items.get(measure, {}).values())

    def total(datapoint, entries, sources=None):
        add(datapoint, float(sum(v for _, v in entries)), sources or [c for c, _ in entries])

    used, green = rows("item.electricity"), rows("item.electricity_renewable")
    total("b3.electricity_total", used)
    # A split is only right when every consumption line has its renewable figure.
    places = [sorted((c.document, c.location) for c, _ in part) for part in (used, green)]
    if green and places[0] == places[1]:
        total("b3.electricity_renewable", green)
        total("b3.electricity_non_renewable", used + [(c, -v) for c, v in green])
    fuels = rows("item.fuel")
    if fuels:
        renewable = [(c, v) for c, v in fuels if c.renewable]
        total("b3.fuels_total", fuels)
        total("b3.fuels_renewable", renewable, [c for c, _ in renewable or fuels])
        total("b3.fuels_non_renewable", [(c, v) for c, v in fuels if not c.renewable],
              [c for c, _ in fuels])  # fmt: skip
    if used and fuels:
        total("b3.energy_total", used + fuels)

    drawn, drained = rows("item.water_withdrawn"), rows("item.water_discharged")
    total("b6.water_withdrawal", drawn)
    if drawn and drained:
        total("b6.water_consumption", drawn + [(c, -v) for c, v in drained])

    waste = rows("item.waste")
    if waste:
        everything = [c for c, _ in waste]
        total("b7.waste_total", waste)
        total("b7.waste_hazardous", [(c, v) for c, v in waste if c.hazardous], everything)
        total("b7.waste_non_hazardous", [(c, v) for c, v in waste if not c.hazardous], everything)
        weight = sum(v for _, v in waste)
        if weight:
            diverted = sum(v for c, v in waste if c.treatment in ("recycling", "reuse"))
            add("b7.waste_diverted_pct", round(100 * diverted / weight, 2), everything)

    staff, stated = rows("item.staff"), rows("item.headcount_stated")
    people = [c for c, _ in staff]
    if staff:
        for field, names in (
            ("contract", ("permanent", "temporary")),
            ("gender", ("female", "male", "other")),
        ):
            for name in names:
                part = [(c, v) for c, v in staff if getattr(c, field) == name]
                total(f"b8.employees_{name}", part, [c for c, _ in part] or people)
    counted = sum(v for _, v in staff)
    claimed = {v for _, v in stated} | ({counted} if staff else set())
    everyone = [c for c, _ in stated] + people
    if len(claimed) == 1:
        add("b1.employee_count", float(next(iter(claimed))), everyone)
    elif claimed:
        conflict("b1.employee_count", everyone)

    hours = rows("item.training_hours")
    if hours and claimed:
        sources = [c for c, _ in hours] + everyone
        if len(claimed) > 1 or len({v for _, v in hours}) > 1:
            conflict("b10.training_hours_avg", sources)
        elif next(iter(claimed)):
            add("b10.training_hours_avg", round(hours[0][1] / next(iter(claimed)), 2), sources)

    return list(found.values()), rejected
