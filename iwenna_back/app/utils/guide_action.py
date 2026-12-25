"""
Turns a lead into plain words and ready messages.

Everything comes from the lead's own facts and the fixed words in offers.py. The only thing the AI
wrote is the short summary, so nothing about a company can be made up here.
"""

import re

from app.utils.offers import OFFERS
from app.utils.text_action import short_money, shorten
from app.utils.time_action import long_date

SIGN_OFF = "[Your name]\nUmaemi\numaemi.com"

# What each kind of tender wants first, and what to do about it.
TENDER_KINDS = {
    "Request for Expression of Interest": (
        "Right now it only wants to know who is interested. No price is needed yet.",
        "Write a letter that says you are interested, with your company details and similar past "
        "work.",
    ),
    "Invitation for Prequalification": (
        "Right now it is checking which companies are able to do the work. No price is needed yet.",
        "Fill in the forms that show your company can do the work.",
    ),
    "General Procurement Notice": (
        "It only says that work is coming. There is nothing to send yet.",
        "Write to the contact in the notice and ask when the software work will open.",
    ),
}
FULL_OFFER = (
    "It wants a full offer with a price.",
    "Ask the buyer for the tender documents. Then write the offer and the price.",
)


def headline(lead):
    """One short line that says what the lead is about."""
    summary = (lead["reading"] or {}).get("summary")
    return summary or shorten(re.sub(r"(?i)^lot \d+ ?[-:] ?", "", lead["title"]), 110)


def make_guide(lead):
    if lead["kind"] == "tender":
        return tender_guide(lead)
    offer = OFFERS.get((lead["reading"] or {}).get("offer"))
    return {
        "happened": what_happened(lead),
        "chance": why_it_matters(lead, offer),
        "offer": offer and {name: offer[name] for name in ("name", "what", "parts")},
        "ask_for": "the finance director"
        if lead["source"] == "sec"
        else "the managing director or the project manager",
        "questions": offer["questions"] if offer else [],
        **(messages(lead, offer) if offer else {}),
    }


def what_happened(lead):
    if lead["source"] == "sec":
        return (
            f"{lead['company']} is a US company. In its yearly report, filed on "
            f"{long_date(lead['signal_date'])}, it wrote about problems with its own systems."
        )
    money = short_money(lead["amount"], lead["currency"])
    worth = f"is worth about {money} and " if money else ""
    return (
        f"{lead['company']} won a government contract in {lead['country'] or 'Nigeria'} on "
        f"{long_date(lead['signal_date'])}. The contract {worth}should end around "
        f"{long_date(lead['ends_at'])}. The World Bank lends the government the money."
    )


def why_it_matters(lead, offer):
    if not lead["reading"]:
        return "The AI has not read this one yet. Come back after the next update."
    if not offer:
        return "We found nothing clear for Umaemi to sell here. It is fine to skip it."
    if lead["source"] == "sec":
        return "A company that writes this down may be ready to pay someone to fix it."
    return (
        "The work is already theirs, so there is nothing to apply for. Umaemi can sell them "
        "something that makes the work easier. We do not know yet if they need it, so the first "
        "message asks."
    )


def messages(lead, offer):
    if lead["source"] == "sec":
        opening = f"Your last yearly report mentions “{lead['reading']['quote']}”."
        about = "your internal records"
    else:
        opening = "Congratulations on winning your World Bank contract"
        opening += f" under {lead['project']}." if lead["project"] else "."
        about = "this on the project"
    return {
        "subject": f"{offer['name'].removeprefix('A ').removeprefix('An ').capitalize()} "
        f"for {lead['company']}",
        "message": (
            f"Good day,\n\n{opening}\n\n"
            f"I am with Umaemi, a Nigerian studio that builds software and websites. "
            f"{offer['pitch']}\n\n"
            f"How do you handle {about} today? If it takes up your team's time, can we talk for "
            f"15 minutes this week?\n\n{SIGN_OFF}"
        ),
        "follow_up": (
            "Good day,\n\nI wrote to you a few days ago about "
            f"{lower_first(offer['name'])} for your team. Is this something you need right now? "
            f"A short yes or no is fine.\n\n{SIGN_OFF}"
        ),
        "demo_brief": demo_brief(lead, offer),
        "proposal": proposal(lead, offer),
    }


def demo_brief(lead, offer):
    parts = "\n".join(f"- {part}" for part in offer["parts"])
    return (
        f"Make a clickable demo of {lower_first(offer['name'])} for a company called "
        f"{lead['company']}. Their work: {headline(lead)}.\n\n{offer['what']}\n\n"
        f"The demo needs these parts:\n{parts}\n\n"
        "Use made-up example data and say on the page that it is example data. It must work well "
        "on a phone. Keep it simple enough to show in five minutes."
    )


def proposal(lead, offer):
    parts = "\n".join(f"- {part}" for part in offer["parts"])
    return (
        f"Offer from Umaemi to {lead['company']}\n\n"
        f"What we will build: {lower_first(offer['name'])}.\n{offer['what']}\n\n"
        f"The first version has:\n{parts}\n\n"
        "Ready in: [number] weeks\nPrice: [your price]\n"
        "Payment: [for example half at the start and half when it works]\n"
        "After that: [your monthly price] a month for hosting and help\n\n"
        f"{SIGN_OFF}"
    )


def tender_guide(lead):
    wants, answer = TENDER_KINDS.get(lead["notice_type"], FULL_OFFER)
    place = f" in {lead['country']}" if lead["country"] else ""
    fits = (lead["reading"] or {}).get("offer", "none") != "none"
    if not lead["reading"]:
        chance = "The AI has not read this one yet. Come back after the next update."
    elif fits:
        chance = (
            "This job is still open, so Umaemi can apply for it. Government jobs often go to "
            "companies with years of similar work, so check the rules before you spend time on it."
        )
    else:
        chance = "This is not software or website work. It is fine to skip it."
    return {
        "happened": f"{lead['company'] or 'A public office'}{place} is looking for a company to "
        f"do this. {wants}",
        "chance": chance,
        "answer": answer,
        "message": (
            f"Good day,\n\nYour notice {lead['reference']} asks for this work: "
            f"{shorten(lead['title'], 200)}\n\n"
            "I am with Umaemi, a Nigerian studio that builds software and websites. We are "
            "looking for a larger company to apply with, and we would build the software part.\n\n"
            f"Are you applying? If so, can we talk this week?\n\n{SIGN_OFF}"
        ).replace("Your notice", "The World Bank notice"),
        "subject": f"Applying together: {shorten(lead['title'], 80)}",
    }


def lower_first(text):
    return text[:1].lower() + text[1:]
