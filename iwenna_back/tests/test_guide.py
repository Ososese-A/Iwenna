import pytest

from app.utils.guide_action import PITCHES, make_guide
from app.utils.prompt_action import OFFERS
from tests.helpers import READING, SOFTWARE, make_lead, make_tender


def guide(lead, reading=None):
    return make_guide({**lead, "reading": reading})


def test_every_offer_is_explained():
    assert set(PITCHES) == set(OFFERS) - {"none"}


def test_a_winner_is_explained_as_a_customer_and_gets_a_message():
    found = guide(make_lead(project="Schools Project", reference="NG-1"), READING)
    assert "already won this contract worth NGN 90,000,000" in found["meaning"]
    assert "Schools Project (reference NG-1)." in found["message"]
    assert len(found["steps"]) == 5


@pytest.mark.parametrize("reading", [None, {**READING, "offer": "none"}])
def test_no_message_without_something_to_offer(reading):
    assert guide(make_lead(), reading)["message"] == ""


def test_a_filing_does_not_claim_a_world_bank_contract():
    found = guide(make_lead(source="sec"), {**READING, "offer": "information_system"})
    assert "World Bank" not in found["message"] + found["meaning"]


def test_a_tender_says_what_kind_of_answer_it_wants():
    interest = guide(make_tender(), SOFTWARE)
    bid = guide(make_tender(notice_type="Invitation for Bids"), SOFTWARE)
    assert "only asks firms to say they are interested" in interest["meaning"]
    assert "full offers with a price" in bid["meaning"]
