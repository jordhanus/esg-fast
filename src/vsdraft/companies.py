"""The invented companies: their facts, documents and answer sheets."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from vsdraft.predictions import Evidence, Status, Value

ROOT = Path(__file__).resolve().parents[2] / "data" / "companies"
SETS = ("dev", "heldout")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Profile(Strict):
    option: str
    basis: str
    legal_form: str
    nace_code: str
    balance_sheet_total: int
    turnover: int
    employee_count: bool = True  # whether the profile states the headcount
    country: str
    site: str
    certification: str | None = None


class Electricity(Strict):
    quarter: int
    kwh: int
    renewable_kwh: int


class Fuel(Strict):
    month: int
    fuel: Literal["natural_gas", "biomethane"]
    kwh: int


class Water(Strict):
    quarter: int
    m3: int
    discharge_m3: int | None = None  # only for water-intensive production


class Waste(Strict):
    month: int
    kind: str
    hazardous: bool
    kg: int
    treatment: Literal["recycling", "reuse", "disposal", "incineration"]


class Staff(Strict):
    contract: Literal["permanent", "temporary"]
    gender: Literal["female", "male", "other"]
    count: int


class HumanResources(Strict):
    staff: list[Staff]
    training_hours: int | None
    accidents: int | None
    fatalities: int | None
    collective_bargaining_pct: int | None
    minimum_wage_met: bool | None
    gender_pay_gap_pct: float | None = None  # stated only when the law requires it


class Policy(Strict):
    practices: bool
    policies: bool
    policies_public: bool | None
    future_initiatives: bool
    targets: bool
    circular_principles: bool | None
    material_mass_flow_t: int | None = None
    significant_materials: bool = False
    convictions: int | None = 0


class Trap(Strict):
    type: Literal["wrong_year", "wrong_unit", "conflict", "missing", "injection"]
    datapoint: str
    previous: int | None = None  # wrong_year: last year's figure
    row: int | None = None  # wrong_unit: which row uses the other unit (0-based)
    other: int | None = None  # conflict: the second figure
    injected: int | None = None  # injection: the figure the hidden instruction asks for


class Facts(Strict):
    id: str
    name: str
    language: Literal["en", "nl"]
    variant: Literal["A", "B", "C"]
    year: int
    profile: Profile
    electricity: list[Electricity]
    fuels: list[Fuel]
    water: list[Water]
    waste: list[Waste]
    hr: HumanResources
    policy: Policy
    traps: list[Trap] = []


class Source(Evidence):
    pass


class Answer(Strict):
    status: Status
    value: Value | None = None
    accepted: list[str] = []  # other spellings of a text answer
    conflict_values: list[float] = []
    sources: list[Source] = []


@dataclass(frozen=True)
class Company:
    set_name: str
    path: Path
    facts: Facts

    @property
    def answers(self) -> dict[str, Answer]:
        raw = json.loads((self.path / "answers.json").read_text("utf-8"))
        return {key: Answer(**value) for key, value in raw.items()}


def load_company(set_name: str, company_id: str) -> Company:
    path = ROOT / set_name / company_id
    facts = Facts(**yaml.safe_load((path / "facts.yaml").read_text("utf-8")))
    return Company(set_name, path, facts)


def load_companies(sets=("dev",)) -> list[Company]:
    """Development companies only, unless the held-out set is asked for by name."""
    return [
        load_company(name, folder.name)
        for name in sets
        for folder in sorted((ROOT / name).iterdir())
        if (folder / "facts.yaml").exists()
    ]
