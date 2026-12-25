import csv
import io

import pytest

from app.models import lead as lead_model
from app.services import jobs, scoring
from tests.helpers import READING, SOFTWARE, make_lead, make_tender


def add(*leads, reading=None):
    for lead in leads:
        lead_model.save(lead)
        lead_model.set_fields(lead_model.open_leads(key=lead["key"])[0]["_id"], reading=reading)
    scoring.rescore()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/today"),
        ("get", "/api/offers"),
        ("get", "/api/leads"),
        ("get", "/api/leads/export"),
        ("get", "/api/leads/507f1f77bcf86cd799439011"),
        ("patch", "/api/leads/507f1f77bcf86cd799439011"),
        ("get", "/api/runs"),
        ("post", "/api/runs"),
        ("get", "/api/settings"),
        ("patch", "/api/settings"),
        ("post", "/api/settings/test-email"),
        ("post", "/api/models/small/download"),
        ("delete", "/api/models/small/download"),
        ("delete", "/api/models/small"),
    ],
)
def test_everything_needs_a_login(http, method, path):
    assert getattr(http, method)(path).status_code == 401


def test_only_one_account_can_be_made(http, headers):
    second = http.post(
        "/api/auth/sign-up", json={"email": "x@example.com", "password": "another password"}
    )
    assert second.status_code == 409


def test_weak_sign_up_is_refused(http):
    answer = http.post("/api/auth/sign-up", json={"email": "no", "password": "short"})
    assert answer.status_code == 422
    assert set(answer.json["error"]["fields"]) == {"email", "password"}


def test_log_in_and_the_limit_on_wrong_tries(http, headers):
    good = {"email": "S@example.com ", "password": "long password 1"}
    assert http.post("/api/auth/log-in", json=good).status_code == 200
    for _ in range(5):
        wrong = http.post("/api/auth/log-in", json={**good, "password": "wrong"})
        assert wrong.status_code == 401
    assert http.post("/api/auth/log-in", json=good).status_code == 429


def test_other_host_names_are_refused(http):
    assert http.get("/api/auth/status", headers={"Host": "evil.example"}).status_code == 400


def test_companies_are_grouped_and_sorted(http, headers):
    add(make_lead(1, company="Two Ltd"), make_lead(2, company="TWO LIMITED"), reading=READING)
    add(make_lead(3, company="Late Ltd", amount=None, group="CS"), reading=None)
    answer = http.get("/api/leads?kind=company", headers=headers).json
    assert [lead["company"] for lead in answer["data"]] == ["Two Ltd", "Late Ltd"]
    assert answer["meta"]["total"] == 2
    detail = http.get(f"/api/leads/{answer['data'][0]['id']}", headers=headers).json["data"]
    assert len(detail["same_company"]) == 1
    assert detail["score"] == sum(reason["points"] for reason in detail["score_reasons"])


def test_the_list_hides_what_does_not_fit_and_all_shows_it(http, headers):
    add(make_tender(1), reading=SOFTWARE)
    add(make_tender(2), reading={**SOFTWARE, "work_type": "supply", "offer": "none"})
    fitting = http.get("/api/leads?kind=tender", headers=headers).json
    everything = http.get("/api/leads?kind=tender&show=all", headers=headers).json
    assert (fitting["meta"]["total"], everything["meta"]["total"]) == (1, 2)


def test_search_and_odd_values_do_not_break_the_list(http, headers):
    add(make_lead(1), make_lead(2, company="Zed (Water) Ltd"))
    found = http.get("/api/leads?search=(water&page=-4&kind[$ne]=x", headers=headers).json
    assert [lead["company"] for lead in found["data"]] == ["Zed (Water) Ltd"]


def test_steps_contact_and_note(http, headers):
    add(make_lead(), reading=READING)
    path = f"/api/leads/{lead_model.open_leads()[0]['_id']}"
    body = {"stage": "contacted", "note": " Call ", "contact": " 0803 "}
    saved = http.patch(path, headers=headers, json=body).json["data"]
    assert (saved["stage"], saved["note"], saved["contact"]) == ("contacted", "Call", "0803")
    assert saved["follow_up_at"] and saved["follow_ups"] == 0
    again = http.patch(path, headers=headers, json={"stage": "contacted"}).json["data"]
    assert again["follow_ups"] == 1
    for bad in ({"stage": {"$ne": 1}}, {"stage": "sent"}, {"note": 5}, {"contact": "x" * 201}):
        assert http.patch(path, headers=headers, json=bad).status_code == 422
    assert http.get("/api/leads/not-an-id", headers=headers).status_code == 404


def test_today_shows_a_few_companies_from_different_jobs(http, headers):
    leads = [make_lead(n, reference="Schools" if n < 4 else f"Job {n}") for n in range(1, 8)]
    add(*leads, make_tender(1), reading=READING)
    add(make_lead(8, reference="Unread"), reading=None)
    today = http.get("/api/today", headers=headers).json["data"]
    companies = {lead["company"] for lead in today["companies"]}
    assert len(companies) == 3
    assert len(companies & {f"Builder {n} Ltd" for n in (1, 2, 3)}) <= 1
    assert "Builder 8 Ltd" not in companies
    assert today["follow_up"] == today["talking"] == []


def test_today_brings_back_what_is_waiting(http, headers):
    from app.utils.time_action import utcnow

    add(make_lead(1), make_lead(2), reading=READING)
    first, second = lead_model.open_leads()
    lead_model.set_stage(first, "contacted")
    lead_model.set_stage(second, "talking")
    today = http.get("/api/today", headers=headers).json["data"]
    assert (len(today["follow_up"]), len(today["talking"])) == (0, 1)
    assert today["progress"] == {"contacted": 1, "talking": 1, "sent": 0, "won": 0}
    lead_model.set_fields(first["_id"], follow_up_at=utcnow())
    assert len(http.get("/api/today", headers=headers).json["data"]["follow_up"]) == 1


def test_export_has_the_agreed_columns_and_is_safe_in_excel(http, headers):
    add(make_lead(company="=HYPERLINK(1)"), reading=READING)
    answer = http.get("/api/leads/export", headers=headers)
    rows = list(csv.DictReader(io.StringIO(answer.text.lstrip("\ufeff"))))
    assert list(rows[0]) == [
        "company", "website", "country", "signal", "source_link", "signal_date", "score",
        "suggested_offer", "contact_department",
    ]  # fmt: skip
    assert rows[0]["company"] == "'=HYPERLINK(1)"
    assert rows[0]["suggested_offer"] == "A site progress app"


def test_run_now_starts_one_run(http, headers, monkeypatch):
    from app.models import run as run_model

    started = []
    monkeypatch.setattr(jobs, "start_in_background", lambda: started.append(1))
    assert http.post("/api/runs", headers=headers).status_code == 202
    run_model.start("manual")
    assert http.post("/api/runs", headers=headers).status_code == 409
    assert started == [1]


def test_settings_switch_the_model(http, headers):
    first = http.get("/api/settings", headers=headers).json["data"]
    assert first["model"] == "large"
    assert [model["status"] for model in first["models"]] == ["missing", "missing"]
    changed = http.patch("/api/settings", headers=headers, json={"model": "small"}).json["data"]
    assert changed["model"] == "small"
    assert http.patch("/api/settings", headers=headers, json={"model": []}).status_code == 422
    assert "PASSWORD" not in str(changed).upper()


def test_the_website_and_its_addresses(app, http, tmp_path):
    assert http.get("/").status_code == 503
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text("site")
    (tmp_path / "secret.txt").write_text("secret")
    assert http.get("/companies/abc").text == "site"
    assert http.get("/api/nothing").status_code == 404
    assert "secret" not in http.get("/../secret.txt").text


def test_scripts_run_on_computers_that_call_them_plain_text(http, tmp_path, monkeypatch):
    import mimetypes

    mimetypes.init()
    monkeypatch.setitem(mimetypes.types_map, ".js", "text/plain")
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text("site")
    (tmp_path / "dist" / "site.js").write_text("1")
    answer = http.get("/site.js", headers={"If-None-Match": "*"})
    assert (answer.status_code, answer.mimetype) == (200, "text/javascript")
    assert http.get("/today").headers["Cache-Control"] == "no-store"
    assert http.get("/").mimetype == "text/html"
