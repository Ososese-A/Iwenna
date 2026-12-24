import csv
import io

from app.utils.prompt_action import OFFERS

COLUMNS = (
    "company", "website", "country", "signal", "source_link", "signal_date", "score",
    "suggested_offer", "contact_department",
)  # fmt: skip


def safe_cell(value):
    """Stop a spreadsheet from running text that starts like a formula."""
    value = str(value)
    return f"'{value}" if value[:1] in {"=", "+", "-", "@", "\t", "\r"} else value


def offer_text(lead):
    offer = (lead["reading"] or {}).get("offer", "none")
    return "" if offer == "none" else OFFERS[offer]


def leads_csv(leads):
    """The file for outreach. It holds companies only: no names of people and no addresses."""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(COLUMNS)
    for lead in leads:
        signal = f"{lead['signal']} {lead['title']}" if lead["kind"] == "company" else lead["title"]
        row = (
            lead["company"],
            lead["website"],
            lead["country"],
            signal,
            lead["source_url"],
            lead["signal_date"].date().isoformat() if lead["signal_date"] else "",
            lead["score"],
            offer_text(lead),
            "IT or finance" if lead["source"] == "sec" else "Projects or operations",
        )
        writer.writerow([safe_cell(value) for value in row])
    # The mark at the start makes Excel show letters such as ọ and ₦ correctly.
    return "\ufeff" + output.getvalue()
