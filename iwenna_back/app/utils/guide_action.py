"""
Explains a lead in plain words: what happened, what Umaemi could offer, and what to do next.

Everything comes from the lead's own facts and fixed sentences. The AI writes none of it, so it
cannot invent anything about a company.
"""

from app.utils.time_action import long_date

# For each offer: what it is, and the same thing as one sentence for the first message.
PITCHES = {
    "progress_reporting": (
        "A simple web app where site staff post photos, progress and problems from their phones, "
        "and head office sees every site in one place and prints the reports the client asks for.",
        "We could build you a simple tool where your site teams post photos and progress from "
        "their phones, and your office gets every site and the client reports in one place.",
    ),
    "asset_register": (
        "A list of every item the contract covers, with where it is, its condition and who "
        "received it, that staff update from their phones.",
        "We could build you a simple register that shows where every item is, its condition and "
        "who signed for it, updated from a phone.",
    ),
    "distribution_tracking": (
        "A way to record each delivery with a photo and a signature, so the company can prove "
        "what arrived where when it asks to be paid.",
        "We could build you a simple tool that records every delivery with a photo and a "
        "signature, so you can prove what arrived where.",
    ),
    "maintenance": (
        "A tool that logs faults and service visits and reminds staff when the next one is due.",
        "We could build you a simple tool that logs faults and service visits and reminds your "
        "team when the next one is due.",
    ),
    "information_system": (
        "One system for the records that are now kept on paper or in spreadsheets, with reports "
        "made from them.",
        "We could build you one system for the records your team now keeps by hand, with the "
        "reports made from it.",
    ),
    "mobile_app": (
        "A phone app for staff in the field to fill in forms and take photos, even with no "
        "network, with the results collected in the office.",
        "We could build you a phone app for your field staff to fill in forms and take photos, "
        "even with no network.",
    ),
    "website_brand": (
        "A website and brand that show the company's work, so clients and partners trust it.",
        "We could build you a website and brand that show this work to your next clients.",
    ),
    "white_label": (
        "Extra developers who build part of the software under the company's own name.",
        "We could work as extra developers on this contract, under your company's name.",
    ),
}


def make_guide(lead):
    offer = (lead["reading"] or {}).get("offer")
    if lead["kind"] == "tender":
        return tender_guide(lead, offer)
    if lead["source"] == "sec":
        meaning = (
            f"{lead['company']} is a US company. In its yearly report it had to list its problems, "
            "and it wrote about its own systems. That can mean it has a reason to buy software."
        )
        where = "the finance director, because this is a problem with records and reports"
        opening = f"Your yearly report, filed on {long_date(lead['signal_date'])}, mentions "
        opening += f"“{lead['reading']['quote']}”." if lead["reading"] else "your systems."
    else:
        meaning = award_meaning(lead)
        where = "the managing director or the project manager"
        opening = "Congratulations on your World Bank contract"
        opening += f" under {lead['project']}" if lead["project"] else ""
        opening += f" (reference {lead['reference']})." if lead["reference"] else "."
    if offer not in PITCHES:
        waiting = "The AI has not read this one yet, so there is no suggestion."
        nothing = "The AI found nothing clear for Umaemi to offer here."
        return {
            "meaning": meaning,
            "offer": nothing if offer else waiting,
            "steps": ["Skip it, unless you see something Umaemi could help with."] if offer else [],
            "message": "",
        }
    explained, pitch = PITCHES[offer]
    return {
        "meaning": meaning,
        "offer": explained,
        "steps": [
            f"Search the web for “{lead['company']}” to find a phone number, email or website. "
            "The notice gives only an address.",
            f"Ask for {where}.",
            "Send the first message below, or say it on the phone. Change it to sound like you.",
            "If they reply, ask how they do this today before you talk about price.",
            "Mark this lead above, so Iwenna learns which kinds are worth it.",
        ],
        "message": (
            f"Good day,\n\n{opening}\n\n"
            "I am with Umaemi, a Nigerian studio that builds custom software and websites. "
            f"{pitch}\n\n"
            "How do you handle this today? If it takes up your team's time, could we talk for "
            "15 minutes this week?\n\n[Your name]\nUmaemi\numaemi.com"
        ),
    }


def award_meaning(lead):
    worth = f" worth {lead['currency']} {lead['amount']:,.0f}" if lead["amount"] else ""
    return (
        f"{lead['company']} has already won this contract{worth}, so there is nothing for Umaemi "
        f"to bid on. The World Bank lends the money, and the work runs until about "
        f"{long_date(lead['ends_at'])}. The company now has money and a deadline, so it is a "
        "possible customer for Umaemi."
    )


def tender_guide(lead, offer):
    buyer = lead["company"] or "A public office"
    place = f" in {lead['country']}" if lead["country"] else ""
    closes = long_date(lead["ends_at"])
    if lead["notice_type"] == "Request for Expression of Interest":
        asks = "At this stage it only asks firms to say they are interested and show past work."
        answer = "Write a short letter with your company details and similar past work."
    elif lead["notice_type"] == "Invitation for Prequalification":
        asks = "At this stage it checks which firms are able to do the work. Prices come later."
        answer = "Fill in the forms that show your company can do the work."
    elif lead["notice_type"] == "General Procurement Notice":
        asks = "It only announces work that is coming, so there is nothing to send yet."
        answer = "Write to the contact in the notice and ask when the software work will open."
    else:
        asks = "It wants full offers with a price."
        answer = "Ask the buyer for the tender documents, then prepare the offer and price."
    steps = [
        "Open the source and read who may apply. Look for years in business, yearly income and "
        "similar past work.",
        "If Umaemi meets the rules, apply. If it does not, look for a bigger firm to join as its "
        "software partner.",
        f"{answer} Send it before {closes}.",
    ]
    if offer == "none":
        steps = ["Skip it, unless you see a part that Umaemi could do."]
    return {
        "meaning": f"{buyer}{place} is looking for a company to do this work. {asks}",
        "offer": "",
        "steps": steps,
        "message": "",
    }
