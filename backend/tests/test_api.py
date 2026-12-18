import io

import pytest
from openpyxl import load_workbook

from app import fx
from conftest import LEDGER, LOANS, approved, client_for, send

BREAK = LEDGER.replace("loans,USD,400.00", "loans,USD,390.00")


def code(response):
    return response.status_code, response.json()["detail"]["code"]


# --- signing in and roles ---

def test_sign_in_and_out():
    client = client_for()
    assert code(client.get("/api/me")) == (401, "not_signed_in")
    assert code(client.post("/api/login", json={"username": "maker", "password": "x"})) == (401, "wrong_login")
    assert code(client.post("/api/login", json={"username": "nobody", "password": "x"})) == (401, "wrong_login")
    answer = client.post("/api/login", json={"username": "maker", "password": "secret"})
    assert "HttpOnly" in answer.headers["set-cookie"] and "SameSite=strict" in answer.headers["set-cookie"]
    token = client.cookies["portal_session"]
    assert client.get("/api/me").json()["role"] == "maker"
    client.post("/api/logout")
    client.cookies.set("portal_session", token)
    assert client.get("/api/me").status_code == 401  # the old token no longer works


@pytest.mark.parametrize("path", ["reports", "reports/1", "reports/1/export.xlsx", "dashboard", "audit"])
def test_everything_needs_a_sign_in(path):
    assert code(client_for().get(f"/api/{path}")) == (401, "not_signed_in")


def test_each_role_can_only_do_its_own_job(maker, checker, viewer):
    report_id = send(maker).json()["id"]
    assert code(send(checker)) == code(send(viewer)) == (403, "not_allowed")
    assert code(checker.post(f"/api/reports/{report_id}/submit")) == (403, "not_allowed")
    maker.post(f"/api/reports/{report_id}/submit")
    assert code(maker.post(f"/api/reports/{report_id}/approve", json={"submission": 1})) == (403, "not_allowed")
    assert code(viewer.get("/api/audit")) == (403, "not_allowed")


def test_head_office_only_sees_approved_months(maker, checker, viewer):
    approved(maker, checker, "2026-09")
    waiting = send(maker, "2026-10").json()["id"]
    assert [r["period"] for r in viewer.get("/api/reports").json()] == ["2026-09"]
    assert code(viewer.get(f"/api/reports/{waiting}")) == (404, "not_found")
    assert code(viewer.get(f"/api/reports/{waiting}/export.xlsx")) == (404, "not_found")


# --- upload ---

def test_figures(maker):
    """Worked out by hand. 1 SGD = 0.8 USD = 5 CNY, so the loans are 1,000 + 500 + 500."""
    k = maker.get(f"/api/reports/{send(maker).json()['id']}").json()["kpis"]
    assert (k["loans"], k["deposits"], k["loan_to_deposit"]) == (2000, 4000, 0.5)
    assert (k["npl"], k["npl_ratio"]) == (500, 0.25)
    assert (k["overdue"], k["overdue_ratio"]) == (1000, 0.5)
    assert k["top10"] == [{"customer": "Alpha", "loans": 1500}, {"customer": "Beta", "loans": 500}]
    assert k["by_industry"] == [{"name": "Trade", "loans": 1500}, {"name": "Construction", "loans": 500}]
    assert k["by_currency"][1] == {"name": "USD", "loans": 500, "deposits": 1000}


def test_top_ten_share_counts_customers_not_loans(maker):
    rows = [f"L{i},C{i:02d},Trade,SGD,{100 if i < 11 else 50},0,Pass" for i in range(1, 13)]
    loans = "\n".join([LOANS.splitlines()[0], *rows, "L99,C01,Trade,SGD,100,0,Pass"])
    k = maker.get(f"/api/reports/{send(maker, loans=loans).json()['id']}").json()["kpis"]
    assert k["top10_share"] == round(1100 / 1200, 6) and k["top10"][0] == {"customer": "C01", "loans": 200}


def test_a_file_with_errors_saves_nothing(maker):
    answer = send(maker, loans=LOANS.replace("1000.00", "-1"))
    assert code(answer) == (422, "file_errors")
    assert answer.json()["detail"]["errors"][0]["line"] == 2
    assert maker.get("/api/reports").json() == []


@pytest.mark.parametrize("period, expected", [("2026-13", "bad_period"), ("2026-1", "bad_period"),
                                              ("2099-12", "month_not_over")])
def test_wrong_months(maker, period, expected):
    assert code(send(maker, period)) == (422, expected)


def test_no_rates_means_no_report(maker, monkeypatch):
    def fail(period):
        raise fx.RatesUnavailable("down")
    monkeypatch.setattr(fx, "month_end_rates", fail)
    assert code(send(maker)) == (503, "rates_unavailable")
    assert maker.get("/api/reports").json() == []


def test_big_files_are_refused(maker):
    assert code(send(maker, loans="x" * (5 * 1024 * 1024 + 1))) == (413, "file_too_big")


# --- workflow ---

def test_issues_must_be_explained_before_submitting(maker):
    report_id = send(maker, ledger=BREAK).json()["id"]
    issue = maker.get(f"/api/reports/{report_id}").json()["issues"][0]
    assert (issue["kind"], issue["file_cents"] - issue["ledger_cents"]) == ("ledger_break", 1000)
    assert code(maker.post(f"/api/reports/{report_id}/submit")) == (409, "issues_not_explained")
    url = f"/api/reports/{report_id}/issues/{issue['id']}"
    maker.put(url, json={"note": "   "})
    assert code(maker.post(f"/api/reports/{report_id}/submit")) == (409, "issues_not_explained")
    maker.put(url, json={"note": "Booked late"})
    assert maker.post(f"/api/reports/{report_id}/submit").status_code == 204
    assert code(maker.put(url, json={"note": "Changed"})) == (409, "locked")


def test_an_issue_cannot_be_reached_through_another_report(maker):
    first, second = send(maker, "2026-09", ledger=BREAK).json()["id"], send(maker, "2026-10").json()["id"]
    issue = maker.get(f"/api/reports/{first}").json()["issues"][0]["id"]
    assert code(maker.put(f"/api/reports/{second}/issues/{issue}", json={"note": "x"})) == (404, "not_found")


def test_return_needs_a_reason_then_the_maker_can_upload_again(maker, checker):
    report_id = send(maker, ledger=BREAK).json()["id"]
    issue = maker.get(f"/api/reports/{report_id}").json()["issues"][0]["id"]
    maker.put(f"/api/reports/{report_id}/issues/{issue}", json={"note": "Booked late"})
    maker.post(f"/api/reports/{report_id}/submit")
    assert code(checker.post(f"/api/reports/{report_id}/return", json={"submission": 1})) == (422, "comment_needed")
    assert checker.post(f"/api/reports/{report_id}/return", json={"submission": 1, "comment": "Check USD"}).status_code == 204
    seen = maker.get(f"/api/reports/{report_id}").json()
    assert (seen["status"], seen["comment"], seen["decided_by"]) == ("returned", "Check USD", "Checker")
    again = send(maker, ledger=BREAK)
    assert again.json()["id"] == report_id
    seen = maker.get(f"/api/reports/{report_id}").json()
    assert seen["issues"][0]["note"] == "Booked late"  # same issue, so the explanation is kept
    assert [h["action"] for h in seen["history"]] == ["upload", "explain", "submit", "return", "upload"]
    assert seen["rows"] == {"loans": 3, "deposits": 2}


def test_a_checker_cannot_approve_a_version_they_have_not_seen(maker, checker):
    url = f"/api/reports/{send(maker).json()['id']}"
    maker.post(f"{url}/submit")
    seen = checker.get(url).json()["submission"]
    checker.post(f"{url}/return", json={"submission": seen, "comment": "Wrong file"})
    send(maker, loans=LOANS.replace("1000.00", "9000.00"), ledger=LEDGER.replace("1000.00", "9000.00"))
    assert maker.post(f"{url}/submit").status_code == 204  # the page of the checker still shows the first version
    assert code(checker.post(f"{url}/approve", json={"submission": seen})) == (409, "status_changed")
    assert checker.post(f"{url}/approve", json={"submission": seen + 1}).status_code == 204


def test_approved_and_submitted_months_are_locked(maker, checker):
    report_id = approved(maker, checker)
    assert code(send(maker)) == (409, "locked")
    assert code(maker.post(f"/api/reports/{report_id}/submit")) == (409, "status_changed")
    assert code(checker.post(f"/api/reports/{report_id}/approve", json={"submission": 1})) == (409, "status_changed")
    assert code(checker.post(f"/api/reports/{report_id}/return", json={"submission": 1, "comment": "x"})) == (409, "status_changed")
    waiting = send(maker, "2026-09").json()["id"]
    maker.post(f"/api/reports/{waiting}/submit")
    assert code(send(maker, "2026-09")) == (409, "locked")


def test_dashboard_and_comparison_use_approved_months_only(maker, checker):
    approved(maker, checker, "2026-08")
    send(maker, "2026-09")
    latest = send(maker, "2026-10").json()["id"]
    assert [r["period"] for r in maker.get("/api/dashboard").json()] == ["2026-08"]
    assert maker.get(f"/api/reports/{latest}").json()["previous"]["period"] == "2026-08"


def test_audit_log_names_who_did_what(maker, checker):
    approved(maker, checker)
    log = checker.get("/api/audit").json()
    assert [(a["user"], a["action"]) for a in log] == [("Checker", "approve"), ("Maker", "submit"), ("Maker", "upload")]


# --- Excel ---

def test_excel_report(maker, checker, viewer):
    report_id = approved(maker, checker)
    answer = viewer.get(f"/api/reports/{report_id}/export.xlsx")
    assert 'filename="branch_report_2026-10.xlsx"' in answer.headers["content-disposition"]
    sheet = load_workbook(io.BytesIO(answer.content)).worksheets[0]
    figures = {r[0]: r[1:3] for r in sheet.iter_rows(values_only=True) if r[0]}
    assert figures["Total loans 贷款总额"] == (2000, 10000)
    assert figures["NPL ratio 不良贷款率"][0] == 0.25


def test_text_is_never_run_as_a_formula_and_drafts_are_marked(maker):
    report_id = send(maker, ledger=BREAK).json()["id"]
    issue = maker.get(f"/api/reports/{report_id}").json()["issues"][0]["id"]
    maker.put(f"/api/reports/{report_id}/issues/{issue}", json={"note": "=1+1"})
    answer = maker.get(f"/api/reports/{report_id}/export.xlsx")
    assert "_DRAFT.xlsx" in answer.headers["content-disposition"]
    cell = load_workbook(io.BytesIO(answer.content)).worksheets[2]["B2"]
    assert (cell.value, cell.data_type) == ("=1+1", "s")


def test_unknown_addresses(maker):
    assert code(maker.get("/api/nothing")) == (404, "not_found")
    assert maker.get("/api/health").json() == {"ok": True}
