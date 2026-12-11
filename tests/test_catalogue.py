"""TEST-1: the datapoint catalogue (REQ-1)."""

import pytest
from pydantic import ValidationError

from vsdraft.catalogue import Datapoint, load_catalogue

DISCLOSURES = {"B1", "B2", "B3", "B6", "B7", "B8", "B9", "B10", "B11"}


def test_covers_exactly_the_nine_disclosures():
    assert {d.disclosure for d in load_catalogue().values()} == DISCLOSURES


def test_ids_match_their_disclosure_and_paragraphs_are_in_range():
    for key, point in load_catalogue().items():
        assert key == point.id
        assert key.startswith(point.disclosure.lower() + ".")
        assert 27 <= point.paragraph <= 43


def test_numbers_have_a_unit_and_other_types_do_not():
    for point in load_catalogue().values():
        assert (point.unit is not None) == (point.type == "number"), point.id


def test_invalid_entry_is_rejected():
    with pytest.raises(ValidationError):
        Datapoint(id="b3.x", disclosure="B3", paragraph=32, label="x", type="colour")


def test_emissions_and_accident_rate_are_deferred():
    deferred = {key for key, point in load_catalogue().items() if point.deferred}
    assert deferred == {"b3.scope1_emissions", "b3.scope2_location_emissions", "b9.accident_rate"}
