"""
What Umaemi can sell, in plain words. To change an offer, change it here: the Today screen, the
messages, the How it works page and the email all use these words.

name       what it is called on the screen
what       what it does, for someone who has never seen one
pitch      the same as one sentence in the first message
questions  what to ask in the first call
parts      what the first small version contains
"""

OFFERS = {
    "progress_reporting": {
        "name": "A site progress app",
        "what": "Workers at each building site send photos and updates from their phones. The "
        "office sees every site on one screen and prints reports for the client.",
        "pitch": "We could build you a simple app where your site teams send photos and progress "
        "from their phones, and your office sees every site and makes the client reports in one "
        "place.",
        "questions": [
            "How many sites do you have now, and who reports from each one?",
            "How do photos and updates reach the office today?",
            "Who asks you for progress reports, and how long do they take to write?",
        ],
        "parts": [
            "A list of sites, each with how much is done",
            "A phone page to send photos, notes and problems",
            "One screen for the office with every site",
            "A weekly report to print or send as a PDF",
        ],
    },
    "asset_register": {
        "name": "An equipment tracker",
        "what": "A list of every item the company buys or installs: where it is, who has it and "
        "what condition it is in.",
        "pitch": "We could build you a simple tracker that shows where every item is, who signed "
        "for it and what condition it is in, updated from a phone.",
        "questions": [
            "What items do you have to account for on this contract?",
            "Where is that list kept today, and who updates it?",
            "What happens when an item is lost or breaks?",
        ],
        "parts": [
            "A list of items with a photo, a place and a condition",
            "A code to scan on each item",
            "A record of who received each one",
            "A list to print for the client",
        ],
    },
    "distribution_tracking": {
        "name": "A delivery tracker",
        "what": "Drivers record each delivery with a photo and a signature, so the company can "
        "prove what arrived and get paid.",
        "pitch": "We could build you a simple tool that records every delivery with a photo and a "
        "signature, so you can prove what arrived where.",
        "questions": [
            "How many places do you deliver to on this contract?",
            "How do you prove today that a delivery arrived?",
            "Has a payment ever been late because of missing papers?",
        ],
        "parts": [
            "A list of deliveries and the places they go to",
            "A phone page for a photo and a signature",
            "One screen that shows what has arrived and what is late",
            "Proof of delivery to print for the client",
        ],
    },
    "maintenance": {
        "name": "A repairs and service tracker",
        "what": "Staff report faults from their phones, and the company is reminded when each "
        "machine needs a service.",
        "pitch": "We could build you a simple tool that logs faults and service visits and "
        "reminds your team when the next one is due.",
        "questions": [
            "How many machines must you look after, and for how long?",
            "How do people tell you today that something is broken?",
            "How do you remember when a service is due?",
        ],
        "parts": [
            "A list of machines and their service dates",
            "A phone page to report a fault with a photo",
            "Reminders before each service",
            "A history of every repair",
        ],
    },
    "information_system": {
        "name": "A records system",
        "what": "One place for the records that are now on paper or in Excel, with reports made "
        "at the press of a button.",
        "pitch": "We could build you one system for the records your team now keeps by hand, with "
        "the reports made from it.",
        "questions": [
            "Which records take your team the most time?",
            "Where are they kept today: paper, Excel or something else?",
            "Which reports do you have to make, and for whom?",
        ],
        "parts": [
            "Logins, so each person sees only what they should",
            "Forms for the records used most",
            "Search and filters",
            "The one or two reports needed most often",
        ],
    },
    "mobile_app": {
        "name": "A phone app for field staff",
        "what": "Staff fill in forms and take photos on their phones, even with no network, and "
        "the office gets the results.",
        "pitch": "We could build you a phone app for your field staff to fill in forms and take "
        "photos, even with no network, with the results collected in your office.",
        "questions": [
            "How many people work in the field, and where?",
            "Do they use paper forms or WhatsApp now?",
            "What do you do with the answers afterwards?",
        ],
        "parts": [
            "The form staff fill in most, on a phone",
            "Photos and location with each form",
            "Saving with no network and sending later",
            "A table of all answers for the office",
        ],
    },
    "website_brand": {
        "name": "A website and brand",
        "what": "A logo, a look and a website that show the company's work, so clients and "
        "partners trust it.",
        "pitch": "We could build you a website and brand that show this work to your next clients "
        "and partners.",
        "questions": [
            "How do new clients find you today?",
            "What do you send when someone asks to see your work?",
            "Which past jobs are you most proud of?",
        ],
        "parts": [
            "A logo, colours and letterhead",
            "A website with your services and past work",
            "A company profile to send as a PDF",
            "Email addresses with your own name",
        ],
    },
    "white_label": {
        "name": "Extra developers",
        "what": "This company builds software itself. Umaemi can build part of the job for it, "
        "under its name.",
        "pitch": "We could work as extra developers on this contract, under your company's name.",
        "questions": [
            "Which parts of the work are you short of people for?",
            "What do you build with?",
            "How do you usually pay partners?",
        ],
        "parts": [
            "One clear piece of the job, agreed in writing",
            "A weekly demo",
            "Code in your own repository",
            "Help for a month after handing over",
        ],
    },
}


def offer_name(reading):
    """The offer's name, or an empty string when there is nothing to offer."""
    return OFFERS.get((reading or {}).get("offer"), {}).get("name", "")
