from collections import Counter

from app.models import lead as lead_model
from app.utils.score_action import score_lead
from app.utils.time_action import utcnow

MOST_TASTE = 10


def learn_taste():
    """
    Turn past verdicts into a small push up or down for each kind of work.
    It needs at least 3 verdicts on a kind of work, and never moves a score more than 10 points.
    """
    votes = {}
    for lead in lead_model.marked():
        group = (lead["kind"], lead["reading"]["work_type"])
        votes.setdefault(group, {})[lead["company_key"] or lead["_id"]] = lead["verdict"]
    taste = {}
    for group, companies in votes.items():
        counts = Counter(companies.values())
        total = sum(counts.values())
        if total >= 3:
            share = (counts["worth_it"] - counts["not_worth_it"]) / total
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
    """Keep the best lead of each company, and count the others."""
    kept = {}
    for lead in leads:
        key = lead["company_key"] or str(lead["_id"])
        if key in kept:
            kept[key]["company_contracts"] += 1
        else:
            kept[key] = {**lead, "company_contracts": 1}
    return list(kept.values())
