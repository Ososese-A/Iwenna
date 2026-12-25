"""The daily run. The schedule and the Look now button both use it."""

import logging
import subprocess
import sys
from pathlib import Path

from flask import current_app

from app.models import lead as lead_model
from app.models import run as run_model
from app.services import ai, backup, digest, scoring
from app.sources import SOURCES
from app.sources.Source_base import Source_Error

BACK_DIR = Path(__file__).resolve().parents[2]

logger = logging.getLogger(__name__)


def start_in_background():
    """Run in its own process, so closing the website does not stop it."""
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [sys.executable, "-m", "flask", "--app", "main", "daily-run", "--trigger", "manual"],
        cwd=BACK_DIR,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
        start_new_session=sys.platform != "win32",
    )


def daily_run(trigger="schedule", sources=SOURCES):
    """Returns the finished run, or None when another run is already going."""
    run_id = run_model.start(trigger)
    if run_id is None:
        return None
    try:
        problems = run_steps(run_id, sources)
        run_model.finish(run_id, "finished_with_problems" if problems else "finished")
    except Exception as error:
        logger.exception("daily_run_failed")
        run_model.finish(run_id, "failed", error=f"The run stopped: {type(error).__name__}.")
    except BaseException:
        run_model.finish(run_id, "failed", error="The run was stopped.")
        raise
    return run_model.find(run_id)


def run_steps(run_id, sources):
    # NOTE: STEP 1 - Collect. One source that fails never stops the others.
    results = []
    for source in sources:
        run_model.update(run_id, step=f"Collecting from {source.label}")
        results.append(collect(run_id, source))
        run_model.update(run_id, sources=results)

    # NOTE: STEP 2 - Drop what is over, and put the rest in a first order
    run_model.update(run_id, step="Scoring", closed=lead_model.close_finished())
    scoring.rescore()

    # NOTE: STEP 3 - Let the AI read the best new ones, then score again
    ai_problem = read_new_leads(run_id)
    run_model.update(run_id, step="Scoring", ai_problem=ai_problem)
    scoring.rescore()

    # NOTE: STEP 4 - Back up, then send the email
    run_model.update(run_id, step="Saving a backup")
    backup_problem = save_backup()
    run_model.update(run_id, step="Sending the email", backup_problem=backup_problem)
    digest_status = digest.send_daily(run_model.find(run_id))
    run_model.update(run_id, digest=digest_status)

    source_failed = any(result["status"] == "failed" for result in results)
    return source_failed or ai_problem or backup_problem or digest_status == "failed"


def collect(run_id, source):
    result = {"name": source.name, "label": source.label, "status": "ok", "found": 0, "new": 0}
    try:
        reader = source(
            contact_email=current_app.config["CONTACT_EMAIL"],
            last_success=run_model.last_success(source.name),
            known=lead_model.exists,
        )
        for lead in reader.collect():
            result["found"] += 1
            result["new"] += lead_model.save(lead)
            if result["found"] % 50 == 0:
                run_model.update(run_id)
    except Source_Error as error:
        result.update(status="failed", error=str(error))
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
        # The site changed the shape of its answers.
        logger.exception("source_failed name=%s", source.name)
        result.update(
            status="failed",
            error=f"{source.label} has changed its format ({type(error).__name__}).",
        )
    return result


def read_new_leads(run_id):
    """Returns a sentence about what went wrong, or an empty string."""
    leads = lead_model.unread(current_app.config["AI_MAX_READS"])
    if not leads:
        return ""
    # Leads of one kind share their instructions, which the AI keeps in memory between them.
    leads.sort(key=lambda lead: (lead["kind"] == "company", lead["source"]))
    model = ai.chosen_model()
    if not model:
        return "No AI model is downloaded yet. Download one in Settings."
    run_model.update(run_id, step="Loading the AI model", model=model, reads_total=len(leads))
    try:
        with ai.AI_reader(model) as reader:
            for number, lead in enumerate(leads, 1):
                reading = reader.read(lead)
                if reading:
                    lead_model.set_fields(lead["_id"], reading=reading)
                else:
                    lead_model.count_failure(lead["_id"])
                run_model.update(run_id, step="The AI is reading new leads", reads_done=number)
    except ai.AI_Error as error:
        return str(error)
    return ""


def save_backup():
    try:
        backup.create()
    except OSError as error:
        logger.warning("backup_failed kind=%s", type(error).__name__)
        return "The backup could not be saved. Check the free space on the disk."
    return ""
