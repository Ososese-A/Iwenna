from collections import Counter

from app.models import lead as lead_model
from app.utils.score_action import score_lead
from app.utils.time_action import utcnow

MOST_TASTE = 10


def learn_taste():
    """
    Turn what Umaemi contacted or skipped into a small push up or down for each kind of work.
    It needs at least 3 choices on a kind of work, and never moves a score more than 10 points.
    """
    votes = {}
    for lead in lead_model.chosen():
        group = (lead["kind"], lead["reading"]["work_type"])
        votes.setdefault(group, {})[lead["company_key"] or lead["_id"]] = lead["stage"] == "skipped"
    taste = {}
    for group, companies in votes.items():
        counts = Counter(companies.values())
        total = sum(counts.values())
        if total >= 3:
            share = (counts[False] - counts[True]) / total
            taste[group] = round(share * MOST_TASTE)
    return taste


def rescore():
    """Work out every open lead's score again."""
    now = utcnow()
    taste = learn_taste()
    leads = lead_model.open_leads()
    contracts = Counter(lead["company_key"] for lead in leads if lead["kind"] == "company")
    for lead in leads:
        work_type = (lead["reading"] or {}).get("work_type")
        score, reasons = score_lead(
            lead, now, contracts[lead["company_key"]], taste.get((lead["kind"], work_type), 0)
        )
        if score != lead["score"] or reasons != lead["score_reasons"]:
            lead_model.set_fields(lead["_id"], score=score, score_reasons=reasons)


def best_per_company(leads):
    """Keep the best lead of each company. Tenders all stay."""
    kept = {}
    for lead in leads:
        is_company = lead["kind"] == "company" and lead["company_key"]
        key = lead["company_key"] if is_company else str(lead["_id"])
        kept.setdefault(key, lead)
    return list(kept.values())
