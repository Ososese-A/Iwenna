"""
Works out a score from 0 to 100 and says where every point came from.

Nothing here downloads or asks the AI anything, so scores can be worked out again at any time.
"""

# NOTE: The size of a contract only adds points. No lead is ever left out for being small.
COMPANY_FIT = {
    "construction": 35,
    "supply": 28,
    "devices": 26,
    "services": 24,
    "software": 18,
    "unclear": 8,
}
TENDER_FIT = {"software": 50, "devices": 18, "services": 12, "supply": 4, "construction": 4}
PART_FIT = 28
# Used until the AI has read a lead. GO is goods, CW is works, CS and NC are services.
GROUP_FIT = {"CW": 30, "GO": 24, "NC": 18, "CS": 18}
NAIRA_PER = {"NGN": 1, "USD": 1450, "EUR": 1650, "GBP": 1900}


def is_match(reading):
    """
    True when the AI found something Umaemi could do. A tender counts if either the kind of work
    or the offer says so, because a missed tender costs more than an extra one on the list.
    """
    return reading["offer"] != "none" or reading["work_type"] == "software"


def match_word(score):
    """A word is easier to read than a number."""
    return "Strong match" if score >= 75 else "Good match" if score >= 50 else "Weak match"


def days_between(later, earlier):
    return (later - earlier).days if later and earlier else None


def steps(value, table, otherwise=0):
    """The points for the first limit that the value reaches."""
    if value is None:
        return otherwise
    return next((points for limit, points in table if value >= limit), otherwise)


def score_lead(lead, now, company_contracts=1, taste=0):
    reading = lead.get("reading") or {}
    if lead["kind"] == "tender":
        reasons = tender_reasons(lead, reading, now)
    elif lead["source"] == "sec":
        reasons = filing_reasons(lead, reading, now)
    else:
        reasons = award_reasons(lead, reading, now, company_contracts)
    if taste:
        reasons.append({"text": "You often choose or skip this kind", "points": taste})
    total = sum(reason["points"] for reason in reasons)
    return max(0, min(100, total)), [reason for reason in reasons if reason["points"]]


def award_reasons(lead, reading, now, company_contracts):
    if reading:
        fit = 0 if reading["offer"] == "none" else COMPANY_FIT.get(reading["work_type"], 8)
        fit_text = "What the company does fits something Umaemi offers"
    else:
        fit = GROUP_FIT.get(lead["group"], 10)
        fit_text = "Type of contract (the AI has not read it yet)"
    naira = (lead["amount"] or 0) * NAIRA_PER.get(lead["currency"], 0)
    return [
        {"text": fit_text, "points": fit},
        {
            "text": "Time left on the contract",
            "points": steps(
                days_between(lead["ends_at"], now), [(270, 20), (150, 17), (75, 12), (30, 7)], 2
            ),
        },
        {
            "text": "How recently it was won",
            "points": 15
            - steps(days_between(now, lead["signal_date"]), [(365, 14), (180, 10), (90, 5)]),
        },
        {
            "text": "Money available",
            "points": steps(
                naira or None, [(1_000_000_000, 15), (200_000_000, 13), (50_000_000, 10)], 6
            ),
        },
        {
            "text": f"{company_contracts} running contracts",
            "points": steps(company_contracts, [(3, 10), (2, 6)]),
        },
        {"text": "In Nigeria", "points": 5 if lead["country"] == "Nigeria" else 0},
    ]


def tender_reasons(lead, reading, now):
    if reading:
        fit = TENDER_FIT.get(reading["work_type"], 2)
        fit_text = f"The work is mainly {reading['work_type']}"
        if fit < PART_FIT and is_match(reading):
            fit, fit_text = PART_FIT, "Part of the work looks like software"
    else:
        fit, fit_text = 10, "The AI has not read it yet"
    interest = lead["notice_type"] == "Request for Expression of Interest"
    return [
        {"text": fit_text, "points": fit},
        {
            "text": "Time left to answer",
            "points": steps(days_between(lead["ends_at"], now), [(21, 20), (10, 14), (4, 6)], 1),
        },
        {
            "text": "In Nigeria" if lead["country"] == "Nigeria" else "Elsewhere in Africa",
            "points": 20 if lead["country"] == "Nigeria" else 10,
        },
        {"text": "Only asks for interest at first", "points": 10 if interest else 0},
    ]


def filing_reasons(lead, reading, now):
    if reading:
        fit = 0 if reading["offer"] == "none" else 35
        fit_text = "The problem fits something Umaemi offers"
    else:
        fit, fit_text = 12, "The AI has not read it yet"
    return [
        {"text": fit_text, "points": fit},
        {
            "text": "How recently it was filed",
            "points": 15 - steps(days_between(now, lead["signal_date"]), [(90, 10), (45, 5)]),
        },
        {
            "text": "In the United States",
            "points": 5 if lead["country"] == "United States" else 0,
        },
    ]
