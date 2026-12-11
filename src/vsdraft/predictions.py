"""What an extraction method claims, and the evidence for it."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

Status = Literal["value", "gap", "conflict", "not_applicable"]
Value = bool | float | str


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document: str
    location: str
    quote: str

    @model_validator(mode="after")
    def complete(self):
        if not (self.document.strip() and self.location.strip() and self.quote.strip()):
            raise ValueError("evidence needs a document, a location and a quote")
        return self


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    datapoint: str
    status: Status
    value: Value | None = None
    unit: str | None = None
    evidence: list[Evidence] = []

    @model_validator(mode="after")
    def backed_by_evidence(self):
        if self.status == "value" and (self.value is None or not self.evidence):
            raise ValueError(f"{self.datapoint}: a value needs a value and evidence")
        distinct = {(e.document, e.location, e.quote) for e in self.evidence}
        if self.status == "conflict" and len(distinct) < 2:
            raise ValueError(f"{self.datapoint}: a conflict needs evidence for both sides")
        if self.status != "value" and self.value is not None:
            raise ValueError(f"{self.datapoint}: only status 'value' carries a value")
        return self
