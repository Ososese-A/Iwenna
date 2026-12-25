"""What the AI is asked, and the only shapes its answer may take."""

from app.utils.offers import OFFERS

WORK_TYPES = ("software", "devices", "construction", "supply", "services")

SCHEMA = {
    "type": "object",
    "properties": {
        "quote": {"type": "string", "maxLength": 220},
        "summary": {"type": "string", "maxLength": 180},
        "work_type": {"enum": list(WORK_TYPES)},
        "offer": {"enum": [*OFFERS, "none"]},
    },
    "required": ["quote", "summary", "work_type", "offer"],
    "additionalProperties": False,
}

WORK_RULES = """work_type:
- "software" only if the main work is building or installing software, an app, a website, a database or an information system.
- "devices" if it is mainly computers, solar, medical, laboratory or other equipment.
- "construction" if it is mainly building or repairing roads, schools, water, power lines or other works.
- "supply" if it is mainly delivering goods, vehicles, furniture, books, food or farm items.
- "services" for consultancy, training, audits, surveys, campaigns and everything else."""  # noqa: E501

PLAIN = "Use at most 12 everyday words, in English, for a reader who knows nothing about contracts. Name the place if it is given. Never say how many or how long. Use no numbers, codes or short forms."  # noqa: E501

AWARD_PROMPT = f"""You read public contract awards for Umaemi, a small Nigerian studio that builds custom software, websites and brands. Umaemi wants to sell to the company that WON the contract.
Reply in JSON:
quote: copy one short phrase, word for word, from the notice that shows what the winner must do.
summary: say what the winner must do, starting with a word such as Building, Supplying, Repairing or Training. {PLAIN}
{WORK_RULES}
offer: the one thing that would help the winner deliver this contract.
- "progress_reporting" for building works spread over sites.
- "asset_register" for equipment that must be installed and accounted for.
- "distribution_tracking" for goods delivered to many places or people.
- "maintenance" for equipment that must be serviced for a long time.
- "mobile_app" for surveys, field data or training of many people.
- "information_system" for large programmes with many records.
- "website_brand" for campaigns, media and organisations that need the public to know them.
- "white_label" if the winner is itself building software and could use extra developers.
- "none" for audits, single vehicles, office items and anything where software would not help."""  # noqa: E501

TENDER_PROMPT = f"""You read public tenders for Umaemi, a small Nigerian studio that builds custom software, websites and brands. Umaemi wants to know if it could do the work itself.
Reply in JSON:
quote: copy one short phrase, word for word, from the notice that shows what work is wanted.
summary: say what the buyer wants done, starting with a word such as Build, Supply, Repair or Train. {PLAIN}
{WORK_RULES}
offer: "information_system", "mobile_app" or "website_brand" if Umaemi would build that. "none" for everything else."""  # noqa: E501

FILING_PROMPT = f"""You read passages from yearly reports of US companies for Umaemi, a small studio that builds custom software and websites. Umaemi looks for companies whose own internal systems are old or manual.
Reply in JSON:
quote: copy one short phrase, word for word, from the passage that shows the problem.
summary: say what the company's problem is, starting with "Its". {PLAIN}
work_type: "software" if the company itself sells software, otherwise "services".
offer: "information_system" if the company says its OWN internal records, accounting or operations are manual, outdated or being replaced. "none" if it only mentions the topic, sells technology itself, or the problem is only about hiring staff."""  # noqa: E501


def build_prompt(lead):
    if lead["kind"] == "tender":
        system = TENDER_PROMPT
    elif lead["source"] == "sec":
        system = FILING_PROMPT
    else:
        system = AWARD_PROMPT
    facts = f"Title: {lead['title'][:400]}\n"
    if lead["project"]:
        facts += f"Project: {lead['project'][:150]}\n"
    text = lead["text"][:1200]
    # These marks steer the model, so text from a website may not contain them.
    facts = f"{facts}Text: {text}".replace("<|", "< |")
    return (
        f"<|im_start|>system\n{system}<|im_end|>\n"
        f"<|im_start|>user\n{facts}<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
