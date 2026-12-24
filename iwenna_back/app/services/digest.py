import logging
from datetime import timedelta
from html import escape

from flask import current_app
from flask_mail import Message

from app.extensions import mail
from app.models import lead as lead_model
from app.models import setting
from app.services.scoring import best_per_company
from app.utils.prompt_action import OFFERS
from app.utils.score_action import is_match
from app.utils.time_action import long_date, utcnow

TOP = 10
REMIND_WITHIN = timedelta(days=7)

logger = logging.getLogger(__name__)


def pick_leads():
    """The best new companies, the new tenders worth a look, and the tenders closing soon."""
    now = utcnow()
    new = [
        lead
        for lead in lead_model.open_leads(emailed_at=None, verdict="to_mark")
        if not lead["reading"] or is_match(lead["reading"])
    ]
    companies = best_per_company([lead for lead in new if lead["kind"] == "company"])[:TOP]
    tenders = [lead for lead in new if lead["kind"] == "tender" and lead["reading"]][:TOP]
    shown = {lead["_id"] for lead in tenders}
    closing = [
        lead
        for lead in lead_model.open_leads(kind="tender", reminded_at=None)
        if lead["ends_at"] <= now + REMIND_WITHIN
        and lead["_id"] not in shown
        and (
            lead["verdict"] in ("worth_it", "maybe")
            or (lead["reading"] and is_match(lead["reading"]))
        )
        and lead["verdict"] != "not_worth_it"
    ]
    return companies, tenders, closing


def problems(run):
    found = [
        f"{source['label']} failed: {source['error']}"
        for source in run["sources"]
        if source["status"] == "failed"
    ]
    found += [run[name] for name in ("ai_problem", "backup_problem") if run.get(name)]
    return found


def compose(run, companies, tenders, closing):
    """Returns the subject, the plain text and the HTML of the email."""
    sections = [
        ("New companies", companies, company_lines),
        ("New software tenders", tenders, tender_lines),
        ("Tenders closing within 7 days", closing, tender_lines),
    ]
    text, html = [], []
    for problem in problems(run):
        text.append(f"PROBLEM: {problem}")
        html.append(f'<p style="color:#9f2d20"><b>Problem:</b> {escape(problem)}</p>')
    for heading, leads, lines in sections:
        if not leads:
            continue
        text.append(f"\n{heading.upper()}")
        html.append(f'<h2 style="font-size:17px;margin:28px 0 8px">{heading}</h2>')
        for lead in leads:
            first, *rest = lines(lead)
            text.append("\n" + "\n".join([first, *rest, lead["source_url"]]))
            html.append(
                '<div style="margin:0 0 18px">'
                f"<b>{escape(first)}</b><br>\n"
                + "<br>\n".join(escape(line) for line in rest)
                + f'<br><a href="{escape(lead["source_url"], quote=True)}">Open the source</a></div>'
            )
    if not any(leads for _, leads, _ in sections):
        text.append("Nothing new today.")
        html.append("<p>Nothing new today.</p>")
    subject = f"Iwenna: {count(companies, 'company', 'companies')}, "
    subject += count(tenders, "tender", "tenders")
    if problems(run):
        subject += " (a problem needs a look)"
    lines = "\n".join(html)
    # Mail servers refuse a message with a line over 998 characters, so every item gets its own.
    page = (
        '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#1f2a24;'
        f'max-width:640px">{lines}</div>'
    )
    return subject, "\n".join(text).strip(), page


def count(items, one, many):
    return f"{len(items)} new {one if len(items) == 1 else many}"


def company_lines(lead):
    offer = (lead["reading"] or {}).get("offer")
    lines = [f"{lead['company']} ({lead['score']})", lead["title"], lead["signal"]]
    return [*lines, f"Offer: {OFFERS[offer]}"] if offer else lines


def tender_lines(lead):
    country = f"{lead['country']}. " if lead["country"] else ""
    return [f"{lead['title']} ({lead['score']})", f"{country}Closes {long_date(lead['ends_at'])}."]


def send_daily(run):
    """Returns sent, off or failed. Leads count as emailed only after the email has left."""
    if not current_app.config["MAIL_READY"] or not setting.read()["digest_enabled"]:
        return "off"
    companies, tenders, closing = pick_leads()
    subject, text, html = compose(run, companies, tenders, closing)
    if not send(subject, text, html):
        return "failed"
    now = utcnow()
    for lead in companies + tenders:
        lead_model.set_fields(lead["_id"], emailed_at=now)
    for lead in closing:
        lead_model.set_fields(lead["_id"], reminded_at=now)
    return "sent"


def send_test():
    text = "The Iwenna email works. The daily list will come to this address."
    return send("Iwenna: test email", text, f"<p>{text}</p>")


def send(subject, text, html):
    try:
        mail.send(
            Message(subject, recipients=[current_app.config["DIGEST_TO"]], body=text, html=html)
        )
    except Exception as error:
        # The mail library raises many kinds of errors, and some hold the login. Log the kind only.
        logger.error("email_failed kind=%s", type(error).__name__)
        return False
    return True
