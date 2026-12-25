from datetime import timedelta

import pytest

from app.extensions import mail
from app.models import lead as lead_model
from app.models import run as run_model
from app.models import setting
from app.services import ai, backup, digest, jobs, model_files
from app.sources.Source_base import Source_base, Source_Error
from app.utils.time_action import utcnow
from tests.helpers import READING, SOFTWARE, make_lead, make_tender


def source(name_, leads=(), error=None):
    class Test_Source(Source_base):
        name = name_
        label = name_.title()

        def collect(self):
            yield from leads
            if error:
                raise error

    return Test_Source


@pytest.fixture
def reader(monkeypatch):
    """Stands in for the AI engine, which the tests do not start."""

    class Reader:
        answers = {"company": READING, "tender": SOFTWARE}
        read_keys = []

        def __init__(self, model):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self, lead):
            self.read_keys.append(lead["key"])
            return self.answers[lead["kind"]]

    Reader.read_keys = []
    monkeypatch.setattr(ai, "AI_reader", Reader)
    monkeypatch.setattr(ai, "chosen_model", lambda: "large")
    return Reader


def test_a_run_collects_reads_scores_backs_up_and_emails(app, reader):
    with mail.record_messages() as sent:
        run = jobs.daily_run(sources=[source("one", [make_lead(), make_tender()])])
    assert run["status"] == "finished"
    assert run["sources"][0]["new"] == 2
    assert (run["reads_done"], run["reads_total"]) == (2, 2)
    assert len(sent) == 1
    assert "Sell them: A site progress app" in sent[0].body
    assert "Build a system for student records" in sent[0].html
    assert sent[0].recipients == ["contact@umaemi.com"]
    assert all(lead["score"] > 50 for lead in lead_model.open_leads())


def test_a_second_run_repeats_nothing(app, reader):
    sources = [source("one", [make_lead(), make_tender()])]
    jobs.daily_run(sources=sources)
    with mail.record_messages() as sent:
        run = jobs.daily_run(sources=sources)
    assert run["sources"][0]["new"] == 0
    assert len(reader.read_keys) == 2
    assert "Nothing new today" in sent[0].body


def test_a_failed_source_does_not_stop_the_others_and_is_reported(app, reader):
    sources = [
        source("broken", error=Source_Error("Broken answered 500.")),
        source("changed", error=KeyError("field")),
        source("good", [make_lead()]),
    ]
    with mail.record_messages() as sent:
        run = jobs.daily_run(sources=sources)
    assert run["status"] == "finished_with_problems"
    assert [item["status"] for item in run["sources"]] == ["failed", "failed", "ok"]
    assert "Broken answered 500." in sent[0].body
    assert "problem" in sent[0].subject
    assert run_model.last_success("good") and not run_model.last_success("broken")


def test_without_a_model_the_leads_still_arrive(app):
    run = jobs.daily_run(sources=[source("one", [make_lead()])])
    assert "No AI model" in run["ai_problem"]
    assert lead_model.open_leads()[0]["score"] > 0


def test_only_one_run_at_a_time_and_a_dead_run_is_cleared(app, db):
    first = run_model.start("manual")
    assert jobs.daily_run(sources=[]) is None
    db.runs.update_one({"_id": first}, {"$set": {"heartbeat_at": utcnow() - timedelta(minutes=20)}})
    assert jobs.daily_run(sources=[])["status"] == "finished"
    assert run_model.find(first)["status"] == "failed"


def test_an_unexpected_error_ends_the_run_and_frees_the_lock(app, monkeypatch):
    monkeypatch.setattr(jobs.scoring, "rescore", lambda: 1 / 0)
    assert jobs.daily_run(sources=[])["status"] == "failed"
    assert not run_model.is_running()


def test_leads_are_sent_again_when_the_email_failed(app, reader, monkeypatch):
    def fail(message):
        raise OSError("no network")

    with monkeypatch.context() as patch:
        patch.setattr(mail, "send", fail)
        run = jobs.daily_run(sources=[source("one", [make_lead()])])
    assert (run["digest"], run["status"]) == ("failed", "finished_with_problems")
    with mail.record_messages() as sent:
        jobs.daily_run(sources=[])
    assert "Builder 1 Ltd" in sent[0].body


def test_no_email_when_it_is_turned_off(app, reader):
    setting.update(digest_enabled=False)
    with mail.record_messages() as sent:
        assert jobs.daily_run(sources=[])["digest"] == "off"
    assert sent == []


def test_a_tender_gets_one_reminder_before_it_closes(app):
    lead_model.save(make_tender(ends_at=utcnow() + timedelta(days=5)))
    lead = lead_model.open_leads()[0]
    lead_model.set_fields(lead["_id"], reading=SOFTWARE, emailed_at=utcnow())
    run = run_model.find(run_model.start("manual"))
    with mail.record_messages() as sent:
        digest.send_daily(run)
        digest.send_daily(run)
    assert ["close within 7 days" in message.body.lower() for message in sent] == [True, False]


def test_the_email_reminds_about_a_company_that_did_not_answer(app):
    lead_model.save(make_lead())
    lead = lead_model.open_leads()[0]
    lead_model.set_stage(lead, "contacted")
    run = run_model.find(run_model.start("manual"))
    with mail.record_messages() as sent:
        digest.send_daily(run)
        lead_model.set_fields(lead["_id"], follow_up_at=utcnow() - timedelta(hours=1))
        digest.send_daily(run)
    assert ["Builder 1 Ltd" in message.body for message in sent] == [False, True]


def test_html_from_a_notice_is_shown_as_text(app):
    lead_model.save(make_lead(company="<script>x</script> Ltd"))
    lead_model.set_fields(lead_model.open_leads()[0]["_id"], reading=READING)
    run = run_model.find(run_model.start("manual"))
    with mail.record_messages() as sent:
        digest.send_daily(run)
    assert "&lt;script&gt;" in sent[0].html
    assert "<script>" not in sent[0].html


def test_a_full_email_has_no_line_that_mail_servers_refuse(app):
    for number in range(1, 13):
        lead_model.save(make_tender(number, title="Building & fitting " * 21))
    for lead in lead_model.open_leads():
        lead_model.set_fields(lead["_id"], reading={**SOFTWARE, "summary": ""}, stage="preparing")
    run = run_model.find(run_model.start("manual"))
    with mail.record_messages() as sent:
        digest.send_daily(run)
    assert max(len(line) for line in sent[0].as_bytes().splitlines()) < 998


def test_finished_contracts_leave_the_list(app):
    lead_model.save(make_lead(ends_at=utcnow() - timedelta(hours=1)))
    jobs.daily_run(sources=[])
    assert lead_model.open_leads() == []


def test_work_in_progress_stays_after_the_contract_ends(app):
    lead_model.save(make_lead(ends_at=utcnow() - timedelta(hours=1)))
    lead_model.set_stage(lead_model.open_leads()[0], "talking")
    jobs.daily_run(sources=[])
    assert len(lead_model.open_leads()) == 1


def test_new_facts_keep_what_umaemi_wrote(app):
    lead_model.save(make_lead())
    lead = lead_model.open_leads()[0]
    lead_model.set_stage(lead, "contacted")
    lead_model.save_own_work(lead, note="Call them", contact="0803")
    lead_model.set_fields(lead["_id"], reading=READING)
    assert lead_model.save(make_lead(amount=1.0)) is False
    lead = lead_model.open_leads()[0]
    assert (lead["stage"], lead["note"], lead["amount"]) == ("contacted", "Call them", 1.0)
    assert lead["reading"] == READING


def test_the_next_contract_of_a_company_starts_where_umaemi_is(app):
    lead_model.save(make_lead(1, company="Same Ltd"))
    lead = lead_model.open_leads()[0]
    lead_model.save_own_work(lead, contact="0803")
    lead_model.set_stage(lead, "skipped")
    lead_model.save(make_lead(2, company="SAME LIMITED"))
    found = {(lead["stage"], lead["contact"]) for lead in lead_model.open_leads()}
    assert found == {("skipped", "0803")}


def test_leads_from_the_first_version_move_over_and_are_read_again(app, db):
    lead_model.save(make_lead(1))
    lead_model.save(make_lead(2))
    old = {"quote": "x", "work_type": "construction", "offer": "none", "model": "large"}
    gone = dict.fromkeys(("stage", "stage_at", "follow_up_at", "follow_ups", "contact"), "")
    db.leads.update_many({}, {"$unset": gone, "$set": {"reading": old, "note": "Kept"}})
    db.leads.update_one({"key": make_lead(1)["key"]}, {"$set": {"verdict": "not_worth_it"}})
    db.leads.update_one({"key": make_lead(2)["key"]}, {"$set": {"verdict": "worth_it"}})
    lead_model.create_indexes()
    leads = {lead["key"]: lead for lead in lead_model.open_leads()}
    assert [leads[make_lead(n)["key"]]["stage"] for n in (1, 2)] == ["skipped", "new"]
    assert all(lead["note"] == "Kept" and "verdict" not in lead for lead in leads.values())
    assert [lead["key"] for lead in lead_model.unread(5)] == [make_lead(2)["key"]]


def test_a_backup_brings_everything_back(app, db):
    lead_model.save(make_lead())
    before = lead_model.open_leads()
    path = backup.create()
    db.leads.delete_many({})
    assert backup.restore(path)["leads"] == 1
    assert lead_model.open_leads() == before


def test_a_wrong_file_changes_nothing(app, tmp_path):
    import gzip

    lead_model.save(make_lead())
    wrong = tmp_path / "wrong.json.gz"
    wrong.write_bytes(gzip.compress(b'{"leads": []}'))
    with pytest.raises(ValueError):
        backup.restore(wrong)
    assert len(lead_model.open_leads()) == 1


@pytest.fixture
def tiny_model(app, monkeypatch):
    import hashlib

    body = b"model bytes" * 1000
    model = {
        **model_files.MODELS["small"],
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }
    monkeypatch.setitem(model_files.MODELS, "small", model)
    model_files._downloads.clear()
    asked = []

    class Answer:
        def __init__(self, start):
            self.status_code = 206 if start else 200
            self.start = start

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def iter_content(self, size):
            yield body[self.start :]

    def get(url, headers, **_):
        start = int(headers["Range"][6:-1]) if headers else 0
        asked.append(start)
        return Answer(start)

    monkeypatch.setattr(model_files.requests, "get", get)
    path = model_files.model_path("small")
    path.parent.mkdir(parents=True)
    return {"body": body, "path": path, "asked": asked, "model": model}


def download(tiny):
    import threading

    state = {"status": "downloading", "error": "", "stop": threading.Event()}
    model_files._run(tiny["model"], tiny["path"], state)
    return state


def test_a_stopped_download_carries_on(tiny_model):
    model_files.part_path(tiny_model["path"]).write_bytes(tiny_model["body"][:500])
    assert download(tiny_model)["status"] == "ready"
    assert tiny_model["asked"] == [500]
    assert tiny_model["path"].read_bytes() == tiny_model["body"]
    assert ai.chosen_model() == "small"


def test_a_damaged_download_is_deleted(tiny_model):
    model_files.part_path(tiny_model["path"]).write_bytes(b"x" * 500)
    state = download(tiny_model)
    assert state["status"] == "failed" and "damaged" in state["error"]
    assert not model_files.is_ready("small")
    assert not model_files.part_path(tiny_model["path"]).exists()
