import logging
from html import escape

from flask import current_app
from flask_mail import Message

from app.extensions import mail
from app.models import lead as lead_model
from app.models import setting
from app.services import today
from app.utils.guide_action import headline
from app.utils.offers import offer_name
from app.utils.score_action import is_match
from app.utils.text_action import short_money
from app.utils.time_action import long_date, utcnow

logger = logging.getLogger(__name__)

SECTIONS = (
    ("talking", "You are talking to these companies"),
    ("follow_up", "No answer yet. Send a short follow-up"),
    ("preparing", "Finish these applications"),
    ("closing", "These jobs close within 7 days"),
    ("companies", "Contact these companies"),
    ("tenders", "New jobs Umaemi could apply for"),
)


def pick_leads():
    """Today's list, without new leads that were in an earlier email."""
    picked = today.pick()
    now = utcnow()
    fresh = lead_model.open_leads(emailed_at=None, stage="new", reading={"$ne": None})
    fresh = [lead for lead in fresh if is_match(lead["reading"])]
    picked["companies"] = today.pick_companies([x for x in fresh if x["kind"] == "company"])
    picked["tenders"] = [x for x in fresh if x["kind"] == "tender"][: today.NEW_TENDERS]
    shown = {lead["_id"] for leads in picked.values() for lead in leads}
    picked["closing"] = [
        lead
        for lead in lead_model.open_leads(kind="tender", stage="new", reminded_at=None)
        if lead["ends_at"] <= now + today.CLOSING_SOON
        and lead["_id"] not in shown
        and lead["reading"]
        and is_match(lead["reading"])
    ][: today.NEW_TENDERS]
    return picked


def problems(run):
    found = [
        f"{source['label']} failed: {source['error']}"
        for source in run["sources"]
        if source["status"] == "failed"
    ]
    found += [run[name] for name in ("ai_problem", "backup_problem") if run.get(name)]
    return found


def lead_lines(lead):
    if lead["kind"] == "tender":
        place = f"{lead['company']}, {lead['country']}".strip(", ")
        return [headline(lead), place, f"Closes {long_date(lead['ends_at'])}"]
    money = short_money(lead["amount"], lead["currency"])
    lines = [lead["company"], headline(lead), f"Their contract: {money}" if money else ""]
    offer = offer_name(lead["reading"])
    return [line for line in (*lines, f"Sell them: {offer}" if offer else "") if line]


def compose(run, picked):
    """Returns the subject, the plain text and the HTML of the email."""
    site = f"http://localhost:{current_app.config['PORT']}"
    text, html = [], []
    for problem in problems(run):
        text.append(f"PROBLEM: {problem}")
        html.append(f'<p style="color:#9f2d20"><b>Problem:</b> {escape(problem)}</p>')
    for name, heading in SECTIONS:
        if not picked[name]:
            continue
        text.append(f"\n{heading.upper()}")
        html.append(f'<h2 style="font-size:18px;margin:28px 0 8px">{heading}</h2>')
        for lead in picked[name]:
            first, *rest = lead_lines(lead)
            link = f"{site}/{'tenders' if lead['kind'] == 'tender' else 'companies'}/{lead['_id']}"
            text.append("\n" + "\n".join([first, *rest, link]))
            html.append(
                '<div style="margin:0 0 18px">'
                f"<b>{escape(first)}</b><br>\n"
                + "<br>\n".join(escape(line) for line in rest)
                + f'<br><a href="{link}">See what to do</a></div>'
            )
    total = sum(len(leads) for leads in picked.values())
    if not total:
        text.append("Nothing new today.")
        html.append("<p>Nothing new today.</p>")
    else:
        html.append("<p>The links open on the computer that Iwenna runs on.</p>")
    subject = f"Iwenna: {total} {'thing' if total == 1 else 'things'} to do today"
    if problems(run):
        subject += " (a problem needs a look)"
    # Mail servers refuse a message with a line over 998 characters, so every item gets its own.
    lines = "\n".join(html)
    page = (
        '<div style="font-family:Arial,sans-serif;font-size:16px;line-height:1.5;color:#1f2a24;'
        f'max-width:640px">{lines}</div>'
    )
    return subject, "\n".join(text).strip(), page


def send_daily(run):
    """Returns sent, off or failed. Leads count as emailed only after the email has left."""
    if not current_app.config["MAIL_READY"] or not setting.read()["digest_enabled"]:
        return "off"
    picked = pick_leads()
    subject, text, html = compose(run, picked)
    if not send(subject, text, html):
        return "failed"
    now = utcnow()
    for lead in picked["companies"] + picked["tenders"]:
        lead_model.set_fields(lead["_id"], emailed_at=now)
    for lead in picked["closing"]:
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
