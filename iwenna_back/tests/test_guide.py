import pytest

from app.utils.guide_action import headline, make_guide
from app.utils.offers import OFFERS
from app.utils.text_action import short_money
from tests.helpers import READING, SOFTWARE, make_lead, make_tender


def guide(lead, reading=None):
    return make_guide({**lead, "reading": reading})


@pytest.mark.parametrize("key", OFFERS)
def test_every_offer_is_complete(key):
    assert set(OFFERS[key]) == {"name", "what", "pitch", "questions", "parts"}
    found = guide(make_lead(), {**READING, "offer": key})
    assert OFFERS[key]["pitch"] in found["message"]
    assert all(part in found["demo_brief"] for part in OFFERS[key]["parts"])
    assert "[your price]" in found["proposal"]


def test_a_winner_is_explained_with_short_money():
    found = guide(make_lead(project="Schools Project"), READING)
    assert "won a government contract in Nigeria" in found["happened"]
    assert "about ₦90 million" in found["happened"]
    assert "contract under Schools Project." in found["message"]


@pytest.mark.parametrize("reading", [None, {**READING, "offer": "none"}])
def test_no_message_without_something_to_offer(reading):
    assert "message" not in guide(make_lead(), reading)


def test_a_filing_does_not_claim_a_government_contract():
    reading = {**READING, "offer": "information_system"}
    text = str(guide(make_lead(source="sec"), reading))
    assert "World Bank" not in text and "government" not in text
    assert READING["quote"] in text


def test_a_tender_says_what_kind_of_answer_it_wants():
    assert "No price is needed yet" in guide(make_tender(), SOFTWARE)["happened"]
    bid = guide(make_tender(notice_type="Invitation for Bids"), SOFTWARE)
    assert "full offer with a price" in bid["happened"]


def test_the_title_is_used_until_there_is_a_summary():
    lead = make_lead(title="LOT 2- Construction of schools")
    assert headline({**lead, "reading": None}) == "Construction of schools"
    assert headline({**lead, "reading": READING}) == READING["summary"]


def test_short_money():
    assert short_money(5538139039.78, "NGN") == "₦5.5 billion"
    assert short_money(5_000_000, "USD") == "$5 million"
    assert short_money(145106, "XOF") == "XOF 145,106"
    assert short_money(None, "") == ""
