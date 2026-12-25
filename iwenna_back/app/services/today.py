"""What Umaemi should do today. The Today screen and the daily email both use it."""

from datetime import timedelta

from app.models import lead as lead_model
from app.services.scoring import best_per_company
from app.utils.score_action import is_match
from app.utils.time_action import utcnow

NEW_COMPANIES = 3
NEW_TENDERS = 2
CLOSING_SOON = timedelta(days=7)


def pick():
    now = utcnow()
    leads = lead_model.open_leads()
    companies = best_per_company([lead for lead in leads if lead["kind"] == "company"])
    tenders = [lead for lead in leads if lead["kind"] == "tender"]
    fresh = [
        lead
        for lead in leads
        if lead["stage"] == "new" and lead["reading"] and is_match(lead["reading"])
    ]
    return {
        "talking": [lead for lead in companies if lead["stage"] == "talking"],
        "follow_up": [
            lead
            for lead in companies
            if lead["stage"] == "contacted" and lead["follow_up_at"] <= now
        ],
        "preparing": sorted(
            (lead for lead in tenders if lead["stage"] == "preparing"),
            key=lambda lead: lead["ends_at"],
        ),
        "companies": pick_companies([lead for lead in fresh if lead["kind"] == "company"]),
        "tenders": [lead for lead in fresh if lead["kind"] == "tender"][:NEW_TENDERS],
    }


def pick_companies(leads):
    """The best few, from different jobs, so that one big project does not fill the list."""
    picked, jobs = [], set()
    for lead in best_per_company(leads):
        job = lead["reference"] or lead["key"]
        if job not in jobs:
            jobs.add(job)
            picked.append(lead)
        if len(picked) == NEW_COMPANIES:
            break
    return picked


def progress():
    """How many leads are in each stage, counting a company once."""
    counts = dict.fromkeys(("contacted", "talking", "sent", "won"), 0)
    leads = [lead for lead in lead_model.open_leads() if lead["stage"] in counts]
    for lead in best_per_company(leads):
        counts[lead["stage"]] += 1
    return counts
