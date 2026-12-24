from datetime import timedelta

import pytest

from app.sources.Source_base import Source_Error
from app.sources.World_Bank import World_Bank
from app.utils.time_action import utcnow

SOON = utcnow() - timedelta(days=30)


def award(winners, days="300 Day(s)", **changes):
    return {
        "id": "OP1",
        "notice_type": "Contract Award",
        "noticedate": f"{utcnow():%d-%b-%Y}",
        "project_ctry_name": "Nigeria",
        "project_name": "Roads Project",
        "bid_reference_no": "NG-1",
        "bid_description": "WORKS IN KANO",
        "procurement_group": "CW",
        "notice_text": (
            "<p>Contract Award Scope of Contract: REHABILITATION OF 3 ROADS Notice Version No: 0 "
            f"Award Issued (YYYY/MM/DD) {SOON:%Y/%m/%d} Duration of Contract {days} "
            f"{winners}</p>"
        ),
        **changes,
    }


ONE = (
    "Awarded Bidder(s): ACME BUILDERS NIG. LTD (1234) 4 Main Road Kano Country: Nigeria "
    "Bid Price at Opening NGN 9.00 Signed Contract price NGN 97350000.00 "
    "Evaluated Bidder(s): LOSER LTD (9) Road Country: Nigeria Bid Price at Opening NGN 1.00 "
    "Beneficial Ownership Details A PERSON NG"
)


def leads(notice):
    source = World_Bank()
    read = source.award_leads if notice["notice_type"] == "Contract Award" else source.tender_leads
    return list(read(notice))


def test_award_becomes_one_company_with_the_facts_from_the_notice():
    (lead,) = leads(award(ONE))
    assert lead["company"] == "Acme Builders Nig. Ltd"
    assert lead["company_key"] == "acmebuilders"
    assert lead["country"] == "Nigeria"
    assert (lead["amount"], lead["currency"]) == (97350000.0, "NGN")
    assert lead["title"] == "Rehabilitation of 3 roads"
    assert (lead["ends_at"] - lead["signal_date"]).days == 300
    assert "NGN 97,350,000" in lead["signal"]


def test_losing_bidders_and_owners_are_never_stored():
    text = str(leads(award(ONE)))
    assert "LOSER" not in text.upper()
    assert "A PERSON" not in text.upper()


def test_two_winners_become_two_companies():
    two = (
        "Awarded Bidder(s): ONE LTD (1001) Kano Country: Nigeria Bid Price at Opening NGN 5.00 "
        "Signed Contract price NGN 5.00 TWO LTD (1002) Jos Country: Nigeria "
        "Bid Price at Opening NGN 6.00 Signed Contract price NGN 6.00"
    )
    assert [lead["company_key"] for lead in leads(award(two))] == ["one", "two"]


def test_owners_in_the_middle_and_half_months():
    text = (
        "Awarded Firm(s): THAMAR LTD (385) 1 Road Country: Nigeria Registry ID: 69 "
        "Beneficial Ownership Details Form Date: 1 HUSSAINI SOMEONE NG Nigeria Directly holding "
        "Scores Technical: 13 Signed Contract Price NGN 130.00 Price: Currency: Amount: "
        "Nigerian Naira (Nigerian Naira) 130.00 NEXT LTD (386) Country: China Scores Technical: 1 "
        "Signed Contract Price NGN 7.00"
    )
    found = leads(award(text, days="9.5 Month(s)"))
    assert [(lead["company"], lead["country"], lead["amount"]) for lead in found] == [
        ("Thamar Ltd", "Nigeria", 130),
        ("Next Ltd", "China", 7),
    ]
    assert "SOMEONE" not in str(found).upper()


def test_partners_in_a_joint_venture_share_the_price():
    text = (
        "Awarded Bidder(s): A ONE LTD (111) Kano Country: Nigeria B TWO LTD (222) Jos "
        "Country: Nigeria Bid Price at Opening NGN 9.00 Signed Contract price NGN 9.00"
    )
    assert [(x["company_key"], x["amount"]) for x in leads(award(text))] == [
        ("aone", 9),
        ("btwo", 9),
    ]


def test_firm_layout_and_individual_consultants():
    firm = (
        "Awarded Firm(s): {} (7001) Abuja Country: Nigeria Scores Technical: 93 "
        "Signed Contract Price NGN 5000.00"
    )
    group = {"procurement_group": "CS"}
    assert leads(award(firm.format("HIKIMA DEVELOPMENT INITIATIVE"), **group))[0]["amount"] == 5000
    assert leads(award(firm.format("ADA OBI EZE"), **group)) == []


def test_finished_contract_is_dropped():
    assert leads(award(ONE, days="5 Day(s)")) == []


def test_small_contract_is_kept():
    assert leads(award(ONE.replace("97350000.00", "100.00")))[0]["amount"] == 100


def tender(**changes):
    return {
        "id": "OP2",
        "notice_type": "Request for Expression of Interest",
        "noticedate": f"{utcnow():%d-%b-%Y}",
        "submission_deadline_date": f"{utcnow() + timedelta(days=5):%Y-%m-%d}T00:00:00Z",
        "project_ctry_name": "Nigeria",
        "bid_reference_no": "T-1",
        "bid_description": "Student records system",
        "contact_organization": "Lagos State",
        "notice_text": "Write to ada.obi@example.com or +234 803 123 4567 by Friday",
        **changes,
    }


def test_open_tender_hides_personal_contacts():
    (lead,) = leads(tender())
    assert lead["kind"] == "tender"
    assert "ada.obi" not in lead["text"]
    assert "803" not in lead["text"]


def test_tender_stays_open_on_its_last_day_and_closes_after_it():
    today, yesterday = utcnow(), utcnow() - timedelta(days=1)
    assert leads(tender(submission_deadline_date=f"{today:%Y-%m-%d}T00:00:00Z"))
    assert not leads(tender(submission_deadline_date=f"{yesterday:%Y-%m-%d}T00:00:00Z"))


def test_an_empty_answer_for_nigeria_is_a_failure(monkeypatch):
    monkeypatch.setattr(World_Bank, "get", lambda *_, **__: b'{"procnotices": {}}')
    with pytest.raises(Source_Error):
        list(World_Bank().collect())


def test_a_page_that_is_not_json_is_a_failure(monkeypatch):
    monkeypatch.setattr(World_Bank, "get", lambda *_, **__: b"<html>Sorry</html>")
    with pytest.raises(Source_Error):
        list(World_Bank().collect())
