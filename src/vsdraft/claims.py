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
    lines = [_squash(x) for x in documents[claim.document][claim.location].splitlines()]
    lines = [x for x in lines if x]
    quote = _squash(claim.quote)
    # Whole lines only: a cut-off quote could turn 1,000,000 into 1.
    spans = {
        " ".join(lines[i:j]): j - i for i in range(len(lines)) for j in range(i + 1, len(lines) + 1)
    }
    if quote not in spans:
        return "quote is not a whole line"
    if claim.measure.startswith("item.") and spans[quote] > 1:
        return "an item is one line"
    if claim.amount is not None and not _holds_figure(claim.quote, claim.amount.strip()):
        return "figure is not in the quote"
    if claim.text is not None:
        if not claim.text.strip() or _squash(claim.text) not in quote:
            return "text is not in the quote"
    return None


def _holds_figure(quote: str, amount: str) -> bool:
    """Is the amount a complete, unsigned figure somewhere in the quote?"""
    if not amount[:1].isdigit():
        return False
    for match in re.finditer(rf"(?<![\d.,]){re.escape(amount)}(?![.,]?\d)", quote):
        before, after = quote[: match.start()], quote[match.end() :]
        grouped_before = re.match(r"\d{3}(?!\d)", amount) and re.search(
            r"\d[ \u00a0\u202f]$", before
        )
        grouped_after = re.match(r"[ \u00a0\u202f]\d{3}(?!\d)", after)
        negative = re.search(r"(^|[\s:(|€])[-−]\s?$", before)
        if not (grouped_before or grouped_after or negative):
            return True
    return False
