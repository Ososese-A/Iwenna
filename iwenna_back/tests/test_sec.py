import json

from app.sources.SEC_filings import SEC_filings
from app.utils.time_action import utcnow

PAGE = (
    "<p>First point. Second point. We depend on reliance on manual&nbsp;processes for our "
    "accounts. This is a weakness. Last words</p>"
)


def hit(number, sic="5000"):
    return {
        "_id": f"0001-26-{number}:report.htm",
        "_source": {
            "ciks": [f"000{number}"],
            "display_names": [f"FARM {number} INC  (FRM)  (CIK 000{number})"],
            "file_date": f"{utcnow():%Y-%m-%d}",
            "adsh": f"0001-26-{number}",
            "sics": [sic],
            "biz_locations": ["Austin, TX"],
        },
    }


def source(monkeypatch, hits, **options):
    def get(self, url, params=None):
        if params:
            found = hits if "reliance on manual" in params["q"] else []
            return json.dumps({"hits": {"hits": found}}).encode()
        return PAGE.encode()

    monkeypatch.setattr(SEC_filings, "get", get)
    return SEC_filings(contact_email="contact@umaemi.com", **options)


def test_filing_becomes_a_lead_with_the_words_around_the_phrase(monkeypatch):
    (lead,) = source(monkeypatch, [hit(1)]).collect()
    assert lead["company"] == "Farm 1 Inc"
    assert lead["country"] == "United States"
    assert "reliance on manual processes for our accounts." in lead["text"]
    assert lead["source_url"].endswith("/data/1/0001261/report.htm")


def test_software_sellers_and_known_filings_are_skipped(monkeypatch):
    hits = [hit(1, sic="7372"), hit(2)]
    known = {"sec:2:0001-26-2"}
    assert list(source(monkeypatch, hits, known=known.__contains__).collect()) == []


def test_only_a_few_filings_a_day(monkeypatch):
    assert len(list(source(monkeypatch, [hit(n) for n in range(1, 20)]).collect())) == 8


def test_the_sec_is_told_who_is_asking():
    agent = SEC_filings(contact_email="contact@umaemi.com").session.headers["User-Agent"]
    assert agent == "Umaemi contact@umaemi.com"
