from datetime import timedelta

from app.sources.Source_base import Source_base
from app.utils.text_action import company_key
from app.utils.time_action import utcnow


def make_lead(number=1, **changes):
    now = utcnow()
    company = changes.get("company", f"Builder {number} Ltd")
    return Source_base().make_lead(
        **{
            "key": f"world_bank:award:REF-{number}:1",
            "kind": "company",
            "source": "world_bank",
            "source_label": "World Bank",
            "company": company,
            "company_key": company_key(company),
            "country": "Nigeria",
            "title": "Construction of 20 health centres",
            "signal": "Won a World Bank contract.",
            "text": "Construction of 20 health centres in Kano State",
            "group": "CW",
            "notice_type": "Contract Award",
            "signal_date": now - timedelta(days=20),
            "ends_at": now + timedelta(days=200),
            "amount": 90_000_000.0,
            "currency": "NGN",
            "source_url": "https://example.com/notice",
            **changes,
        }
    )


def make_tender(number=1, **changes):
    return make_lead(
        number,
        **{
            "key": f"world_bank:tender:T-{number}",
            "kind": "tender",
            "title": "Development of a student records system",
            "text": "Development of a student records system for Lagos State",
            "notice_type": "Request for Expression of Interest",
            "group": "CS",
            "amount": None,
            **changes,
        },
    )


READING = {
    "quote": "Construction of 20 health centres",
    "summary": "Building health centres in Kano State",
    "work_type": "construction",
    "offer": "progress_reporting",
    "model": "large",
}
SOFTWARE = {
    "quote": "student records system",
    "summary": "Build a system for student records",
    "work_type": "software",
    "offer": "information_system",
    "model": "large",
}
