"""The datapoints of the Basic Module that this demo covers."""

from functools import cache
from importlib import resources
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict


class Datapoint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    disclosure: str
    paragraph: int  # paragraph of Annex I, Delegated Regulation (EU) 2026/1560
    label: str
    type: Literal["number", "boolean", "text"]
    unit: str | None = None
    calculated: bool = False  # worked out from other figures rather than read
    voluntary_if_small: bool = False  # "voluntary for undertakings with 10 employees or less"
    condition: str | None = None  # applies only in these circumstances
    deferred: bool = False  # answer needs factors or a formula chosen in a later feature


@cache
def load_catalogue() -> dict[str, Datapoint]:
    raw = yaml.safe_load(resources.files("vsdraft").joinpath("catalogue.yaml").read_text("utf-8"))
    points = [Datapoint(**entry) for entry in raw]
    catalogue = {point.id: point for point in points}
    if len(catalogue) != len(points):
        raise ValueError("duplicate datapoint id in catalogue.yaml")
    return catalogue
