"""REST API, plus the built Vue pages when frontend/dist exists."""
import os

from fastapi import Body, Cookie, Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select, text

from . import export, kpi, workflow
from .auth import COOKIE, HOURS, current_user, end_session, get_db, hash_password, password_matches, require, start_session
from .db import ROOT, AuditLog, Deposit, Loan, Report, User

app = FastAPI(title="Branch Reporting Portal", version="1.0")
MAX_FILE = 5 * 1024 * 1024
NO_USER = hash_password("no such user")  # checked for unknown names too, so both cases take the same time
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
maker, checker, staff = require("maker"), require("checker"), require("maker", "checker")


@app.exception_handler(workflow.Problem)
def show_problem(request: Request, e: workflow.Problem):
    return JSONResponse({"detail": {"code": e.code, **e.info}}, e.status)


def find(db, user: User, report_id: int) -> Report:
    report = db.get(Report, report_id)
    if report is None or (user.role == "viewer" and report.status != "approved"):
        raise HTTPException(404, {"code": "not_found"})
    return report


def user_info(user: User) -> dict:
    return {"username": user.username, "name": user.name, "role": user.role}


# --- signing in ---

@app.post("/api/login")
def login(response: Response, username: str = Body(max_length=40), password: str = Body(max_length=200),
          db=Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username))
    if not password_matches(password, user.password_hash if user else NO_USER) or user is None:
        raise HTTPException(401, {"code": "wrong_login"})
    token = start_session(db, user)
    db.commit()
    response.set_cookie(COOKIE, token, max_age=HOURS * 3600, httponly=True, samesite="strict",
                        secure=os.environ.get("COOKIE_SECURE") == "1")
    return user_info(user)


@app.post("/api/logout", status_code=204)
def logout(response: Response, portal_session: str = Cookie(default=""), db=Depends(get_db)):
    end_session(db, portal_session)
    db.commit()
    response.delete_cookie(COOKIE)


@app.get("/api/me")
def me(user: User = Depends(current_user)):
    return user_info(user)


# --- reports ---

@app.get("/api/reports")
def reports(user: User = Depends(current_user), db=Depends(get_db)):
    query = select(Report).order_by(Report.period.desc())
    if user.role == "viewer":
        query = query.where(Report.status == "approved")
    return [{"id": r.id, "period": r.period, "status": r.status, "updated_at": r.updated_at, "issues": len(r.issues)}
            for r in db.scalars(query)]


@app.post("/api/reports", status_code=201)
def upload(period: str = Form(), loans: UploadFile = File(), deposits: UploadFile = File(), ledger: UploadFile = File(),
           user: User = Depends(maker), db=Depends(get_db)):
    contents = {}
    for name, file in (("loans", loans), ("deposits", deposits), ("ledger", ledger)):
        contents[name] = file.file.read(MAX_FILE + 1)
        if len(contents[name]) > MAX_FILE:
            raise HTTPException(413, {"code": "file_too_big"})
    return {"id": workflow.upload(db, user, period, contents).id}


@app.get("/api/reports/{report_id}")
def report(report_id: int, user: User = Depends(current_user), db=Depends(get_db)):
    r = find(db, user, report_id)
    names = dict(db.execute(select(User.id, User.name)).all())
    previous = db.scalar(select(Report).where(Report.period < r.period, Report.status == "approved")
                         .order_by(Report.period.desc()).limit(1))
    history = db.scalars(select(AuditLog).where(AuditLog.period == r.period).order_by(AuditLog.id))
    count = lambda table: db.scalar(select(func.count()).where(table.report_id == r.id))  # noqa: E731
    return {
        "id": r.id, "period": r.period, "status": r.status, "submission": r.submission, "comment": r.comment, "updated_at": r.updated_at,
        "submitted_by": names.get(r.submitted_by), "decided_by": names.get(r.decided_by), "fx_date": r.fx_date,
        "rows": {"loans": count(Loan), "deposits": count(Deposit)},
        "issues": [{"id": i.id, "kind": i.kind, "note": i.note, **i.data} for i in r.issues],
        "kpis": kpi.summary(db, r.id),
        "previous": {"period": previous.period, "kpis": kpi.summary(db, previous.id)} if previous else None,
        "history": [{"at": h.at, "user": names[h.user_id], "action": h.action, "detail": h.detail} for h in history],
    }


@app.put("/api/reports/{report_id}/issues/{issue_id}", status_code=204)
def explain(report_id: int, issue_id: int, note: str = Body(embed=True, max_length=500), user: User = Depends(maker),
            db=Depends(get_db)):
    workflow.explain(db, user, find(db, user, report_id), issue_id, note)


@app.post("/api/reports/{report_id}/submit", status_code=204)
def submit(report_id: int, user: User = Depends(maker), db=Depends(get_db)):
    workflow.submit(db, user, find(db, user, report_id))


@app.post("/api/reports/{report_id}/approve", status_code=204)
def approve(report_id: int, submission: int = Body(), comment: str = Body("", max_length=500),
            user: User = Depends(checker), db=Depends(get_db)):
    workflow.decide(db, user, find(db, user, report_id), True, submission, comment)


@app.post("/api/reports/{report_id}/return", status_code=204)
def send_back(report_id: int, submission: int = Body(), comment: str = Body("", max_length=500),
              user: User = Depends(checker), db=Depends(get_db)):
    workflow.decide(db, user, find(db, user, report_id), False, submission, comment)


@app.get("/api/reports/{report_id}/export.xlsx")
def export_excel(report_id: int, user: User = Depends(current_user), db=Depends(get_db)):
    r = find(db, user, report_id)
    suffix = "" if r.status == "approved" else "_DRAFT"
    workflow.log(db, user, "export", r.period)
    db.commit()
    return Response(export.workbook(r, kpi.summary(db, r.id), r.issues), media_type=XLSX,
                    headers={"Content-Disposition": f'attachment; filename="branch_report_{r.period}{suffix}.xlsx"'})


@app.get("/api/dashboard")
def dashboard(user: User = Depends(current_user), db=Depends(get_db)):
    """The last 12 approved months."""
    approved = db.scalars(select(Report).where(Report.status == "approved").order_by(Report.period.desc()).limit(12))
    return [{"id": r.id, "period": r.period, "fx_date": r.fx_date, "kpis": kpi.summary(db, r.id)}
            for r in reversed(approved.all())]


@app.get("/api/audit")
def audit(user: User = Depends(staff), db=Depends(get_db)):
    rows = db.execute(select(AuditLog, User.name).join(User).order_by(AuditLog.id.desc()).limit(200))
    return [{"at": a.at, "user": name, "action": a.action, "period": a.period, "detail": a.detail} for a, name in rows]


@app.get("/api/health")
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True}


@app.get("/api/{path:path}", include_in_schema=False)
def no_such_api(path: str):
    raise HTTPException(404, {"code": "not_found"})


# --- the Vue pages ---

DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str):
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
