"""What a model says it read, and the check that it is really there."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from vsdraft.reader import Documents, contains


class Claim(BaseModel):
    """One thing read from one line. Figures are copied as written; code parses them."""

    model_config = ConfigDict(extra="forbid")

    measure: str  # a datapoint id, or item.* for a line that code adds up
    document: str
    location: str
    quote: str
    amount: str | None = None
    text: str | None = None
    flag: bool | None = None
    unit: str | None = None
    year: int | None = None
    renewable: bool | None = None
    hazardous: bool | None = None
    treatment: Literal["recycling", "reuse", "disposal", "incineration", "other"] | None = None
    contract: Literal["permanent", "temporary"] | None = None
    gender: Literal["female", "male", "other"] | None = None

    @field_validator("location")
    @classmethod
    def unlabelled(cls, location: str) -> str:
        """Models tend to copy the brackets that mark a location in the prompt."""
        return location.strip().removeprefix("[").removesuffix("]")


class Claims(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims: list[Claim]


def schema() -> dict:
    """JSON schema in the strict form: every field required, nothing extra."""
    full = Claims.model_json_schema()
    for node in (full, full["$defs"]["Claim"]):
        node["required"] = list(node["properties"])
    for field in full["$defs"]["Claim"]["properties"].values():
        field.pop("default", None)
    return full


def _squash(text: str) -> str:
    return " ".join(text.split()).casefold()


def verify(claim: Claim, documents: Documents) -> str | None:
    """Why this claim cannot be accepted, or None."""
    if not contains(documents, claim.document, claim.location, claim.quote):
        return "quote is not at that place"
    if claim.amount is not None:
        whole = rf"(?<![\d.,]){re.escape(claim.amount.strip())}(?![.,]?\d)"
        if not claim.amount.strip()[:1].isdigit() or not re.search(whole, claim.quote):
            return "figure is not in the quote"
    if claim.text is not None and _squash(claim.text) not in _squash(claim.quote):
        return "text is not in the quote"
    return None
