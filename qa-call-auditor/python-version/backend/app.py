"""FastAPI application: REST API + static frontend."""
import hashlib
import hmac
import os
import re
import uuid
from collections import Counter, defaultdict
from typing import List, Optional

from fastapi import Body, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import auditor, db, documents, pipeline, reports, stt

STATIC = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".webm", ".amr", ".wma", ".mp4")
TEXT_EXT = (".txt",)

app = FastAPI(title="QA Auditor")
db.init()

# ---------------- optional password protection ----------------
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")
_TOKEN = hmac.new(b"qa-auditor", APP_PASSWORD.encode(), hashlib.sha256).hexdigest() if APP_PASSWORD else ""


@app.middleware("http")
async def auth(request: Request, call_next):
    p = request.url.path
    if APP_PASSWORD and p.startswith("/api/") and p not in ("/api/login", "/api/auth"):
        if not hmac.compare_digest(request.cookies.get("qa_session", ""), _TOKEN):
            return JSONResponse({"detail": "login required"}, status_code=401)
    return await call_next(request)


@app.get("/api/auth")
def auth_state(request: Request):
    ok = not APP_PASSWORD or hmac.compare_digest(request.cookies.get("qa_session", ""), _TOKEN)
    return {"required": bool(APP_PASSWORD), "ok": ok}


@app.post("/api/login")
def login(password: str = Body(..., embed=True)):
    if not APP_PASSWORD or not hmac.compare_digest(password, APP_PASSWORD):
        raise HTTPException(401, "Wrong password")
    r = JSONResponse({"ok": True})
    r.set_cookie("qa_session", _TOKEN, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 30)
    return r


@app.on_event("startup")
def _startup():
    pipeline.resume_stuck()


# ---------------- helpers ----------------
def _process(pid):
    p = db.one("SELECT * FROM processes WHERE id=?", (pid,))
    if not p:
        raise HTTPException(404, "Process not found")
    return p


def _call(cid):
    c = db.one("SELECT * FROM calls WHERE id=?", (cid,))
    if not c:
        raise HTTPException(404, "Call not found")
    return c


def _decorate(c, full=False):
    if c.get("audit"):
        s = pipeline.recompute(c)
        c["fatal_params"] = s["fatal_params"]
        c["sections"] = s["sections"]
    if not full:
        a = c.get("audit") or {}
        c["audit"] = {k: a.get(k) for k in ("call_summary", "call_driver", "root_cause_category", "resolution_status")}
        c.pop("transcript", None)
        c.pop("overrides", None)
        c.pop("sections", None)
    return c


def _safe_name(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name or "file")[-80:]


# ---------------- meta & settings ----------------
@app.get("/api/meta")
def meta():
    return {
        "settings": db.get_settings(),
        "keys": {
            "sarvam": bool(os.environ.get("SARVAM_API_KEY")),
            "gemini": bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
        },
        "password_protected": bool(APP_PASSWORD),
    }


@app.post("/api/settings")
def save_settings(values: dict = Body(...)):
    db.save_settings(values)
    return db.get_settings()


# ---------------- processes / SOP / scorecard ----------------
@app.get("/api/processes")
def list_processes():
    rows = db.query("SELECT * FROM processes ORDER BY name")
    counts = {r["process_id"]: r["n"] for r in db.query("SELECT process_id, COUNT(*) n FROM calls GROUP BY process_id")}
    for r in rows:
        r["sop_chars"] = len(r["sop_text"] or "")
        r.pop("sop_text")
        r["calls"] = counts.get(r["id"], 0)
    return rows


@app.get("/api/processes/{pid}")
def get_process(pid: int):
    return _process(pid)


@app.post("/api/processes")
def create_process(name: str = Form(...), lob: str = Form(""), description: str = Form(""), keyterms: str = Form("")):
    pid = db.insert("processes", {"name": name.strip(), "lob": lob.strip(), "description": description.strip(),
                                   "keyterms": keyterms.strip(), "created_at": db.now(), "updated_at": db.now()})
    return _process(pid)


@app.put("/api/processes/{pid}")
def edit_process(pid: int, data: dict = Body(...)):
    _process(pid)
    allowed = {k: v for k, v in data.items() if k in ("name", "lob", "description", "keyterms", "sop_text")}
    allowed["updated_at"] = db.now()
    db.update("processes", pid, allowed)
    return _process(pid)


@app.delete("/api/processes/{pid}")
def delete_process(pid: int):
    _process(pid)
    db.delete("processes", pid)
    return {"ok": True}


@app.post("/api/processes/{pid}/sop")
async def upload_sop(pid: int, files: List[UploadFile] = File(...), replace: bool = Form(False)):
    p = _process(pid)
    texts = [] if replace else [p["sop_text"]] if p["sop_text"] else []
    names = [] if replace else list(p["sop_files"] or [])
    for f in files:
        data = await f.read()
        try:
            t = documents.extract_text(f.filename, data)
        except ValueError as e:
            raise HTTPException(400, str(e))
        if not t.strip():
            raise HTTPException(400, f"No readable text in {f.filename} (scanned PDF? export it as text/DOCX).")
        texts.append(f"===== {f.filename} =====\n{t}")
        names.append({"name": f.filename, "chars": len(t), "uploaded_at": db.now()})
    db.update("processes", pid, {"sop_text": "\n\n".join(texts), "sop_files": names,
                                  "version": (p["version"] or 1) + 1, "updated_at": db.now()})
    return _process(pid)


@app.post("/api/processes/{pid}/scorecard")
async def upload_scorecard(pid: int, file: UploadFile = File(...)):
    p = _process(pid)
    try:
        params = documents.parse_scorecard(await file.read())
    except Exception as e:
        raise HTTPException(400, f"Could not read scorecard: {e}")
    db.update("processes", pid, {"scorecard": params, "version": (p["version"] or 1) + 1, "updated_at": db.now()})
    return _process(pid)


@app.put("/api/processes/{pid}/scorecard")
def save_scorecard(pid: int, params: list = Body(...)):
    p = _process(pid)
    clean = []
    for i, x in enumerate(params):
        if not str(x.get("parameter", "")).strip():
            continue
        clean.append({"id": x.get("id") or f"p{i + 1}", "section": x.get("section") or "General",
                      "parameter": x["parameter"].strip(), "description": x.get("description", ""),
                      "max_score": float(x.get("max_score") or 0), "fatal": bool(x.get("fatal")),
                      "na_allowed": bool(x.get("na_allowed"))})
    ids = [c["id"] for c in clean]
    if len(set(ids)) != len(ids):
        for i, c in enumerate(clean):
            c["id"] = f"p{i + 1}"
    db.update("processes", pid, {"scorecard": clean, "version": (p["version"] or 1) + 1, "updated_at": db.now()})
    return _process(pid)


@app.post("/api/processes/{pid}/generate-scorecard")
def gen_scorecard(pid: int):
    p = _process(pid)
    if not (p["sop_text"] or "").strip():
        raise HTTPException(400, "Upload the SOP first.")
    try:
        params = auditor.generate_scorecard(p, db.get_settings())
    except auditor.AuditError as e:
        raise HTTPException(400, str(e))
    db.update("processes", pid, {"scorecard": params, "version": (p["version"] or 1) + 1, "updated_at": db.now()})
    return _process(pid)


@app.get("/api/scorecard-template")
def template():
    return Response(documents.scorecard_template(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=QA_Scorecard_Template.xlsx"})


@app.get("/api/processes/{pid}/scorecard.xlsx")
def download_scorecard(pid: int):
    from openpyxl import Workbook
    import io
    p = _process(pid)
    wb = Workbook()
    ws = wb.active
    ws.append(["Section", "Parameter", "Description", "Weightage", "Fatal (Y/N)", "NA Allowed (Y/N)"])
    for x in p["scorecard"] or []:
        ws.append([x["section"], x["parameter"], x["description"], x["max_score"], "Y" if x["fatal"] else "N",
                   "Y" if x["na_allowed"] else "N"])
    buf = io.BytesIO()
    wb.save(buf)
    return Response(buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename={_safe_name(p['name'])}_scorecard.xlsx"})


# ---------------- calls ----------------
@app.post("/api/calls")
async def upload_calls(
    process_id: int = Form(...),
    files: List[UploadFile] = File(...),
    advisor: str = Form(""),
    team_lead: str = Form(""),
    case_id: str = Form(""),
    suborder: str = Form(""),
    call_datetime: str = Form(""),
    call_id: str = Form(""),
):
    _process(process_id)
    created = []
    for f in files:
        name = f.filename or "call"
        low = name.lower()
        data = await f.read()
        base = os.path.splitext(name)[0]
        cid = (call_id.strip() if len(files) == 1 and call_id.strip() else base)[:60]
        row = {"call_id": cid, "process_id": process_id, "advisor": advisor.strip(), "team_lead": team_lead.strip(),
               "case_id": case_id.strip(), "suborder": suborder.strip(), "call_datetime": call_datetime.strip() or db.now()[:16],
               "audio_name": name, "status": "Queued", "created_at": db.now()}
        if low.endswith(AUDIO_EXT):
            path = os.path.join(db.UPLOAD_DIR, f"{uuid.uuid4().hex[:10]}_{_safe_name(name)}")
            with open(path, "wb") as out:
                out.write(data)
            row["audio_path"] = path
            new_id = db.insert("calls", row)
            pipeline.submit(new_id, transcribe=True)
        elif low.endswith(TEXT_EXT):
            text = documents.extract_text(name, data)
            turns = stt.parse_text_transcript(text)
            row["call_type"] = "Transcript"
            row["transcript"] = turns
            row["duration"] = max((t["start"] for t in turns), default=0)
            new_id = db.insert("calls", row)
            pipeline.submit(new_id, transcribe=False)
        else:
            raise HTTPException(400, f"{name}: unsupported file. Upload audio ({', '.join(AUDIO_EXT)}) or a .txt transcript.")
        created.append(new_id)
    return {"created": created}


@app.get("/api/calls")
def list_calls(status: str = "", process_id: Optional[int] = None, advisor: str = "", q: str = "", fatal: str = "",
               date_from: str = "", date_to: str = "", limit: int = 500):
    sql, args = "SELECT * FROM calls WHERE 1=1", []
    if status:
        sql += " AND status=?"; args.append(status)
    if process_id:
        sql += " AND process_id=?"; args.append(process_id)
    if advisor:
        sql += " AND advisor=?"; args.append(advisor)
    if fatal == "1":
        sql += " AND fatal=1"
    if date_from:
        sql += " AND substr(call_datetime,1,10)>=?"; args.append(date_from)
    if date_to:
        sql += " AND substr(call_datetime,1,10)<=?"; args.append(date_to)
    if q:
        sql += " AND (call_id LIKE ? OR advisor LIKE ? OR case_id LIKE ? OR suborder LIKE ?)"
        args += [f"%{q}%"] * 4
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    return [_decorate(c) for c in db.query(sql, args)]


@app.get("/api/calls/{cid}")
def get_call(cid: int):
    c = _decorate(_call(cid), full=True)
    c["process"] = db.one("SELECT id, name, lob FROM processes WHERE id=?", (c["process_id"],))
    return c


@app.delete("/api/calls/{cid}")
def delete_call(cid: int):
    c = _call(cid)
    if c["audio_path"] and os.path.exists(c["audio_path"]):
        os.remove(c["audio_path"])
    db.delete("calls", cid)
    return {"ok": True}


@app.put("/api/calls/{cid}")
def edit_call(cid: int, data: dict = Body(...)):
    _call(cid)
    allowed = {k: v for k, v in data.items() if k in ("advisor", "team_lead", "case_id", "suborder", "call_datetime", "call_id", "process_id")}
    db.update("calls", cid, allowed)
    return get_call(cid)


@app.post("/api/calls/{cid}/reaudit")
def reaudit(cid: int, retranscribe: bool = Body(False, embed=True)):
    c = _call(cid)
    if retranscribe and not c["audio_path"]:
        raise HTTPException(400, "No audio for this call.")
    if not retranscribe and not c["transcript"]:
        retranscribe = bool(c["audio_path"])
    db.update("calls", cid, {"status": "Queued", "error": ""})
    pipeline.submit(cid, transcribe=retranscribe)
    return {"ok": True}


@app.post("/api/calls/{cid}/swap-speakers")
def swap_speakers(cid: int):
    c = _call(cid)
    a = c["audit"] or {}
    spk = {str(t["speaker"]) for t in c["transcript"] or []}
    cur = str(a.get("advisor_speaker_id", "0"))
    others = sorted(spk - {cur}) or ["1" if cur == "0" else "0"]
    a["advisor_speaker_id"] = others[0]
    db.update("calls", cid, {"audit": a})
    return get_call(cid)


@app.post("/api/calls/{cid}/review")
def review(cid: int, data: dict = Body(...)):
    """data: {overrides: {param_id: {result, score, comment}}, reviewer, comments, final: bool}"""
    c = _call(cid)
    if not c["audit"]:
        raise HTTPException(400, "Call has not been audited yet.")
    ov = {k: v for k, v in (data.get("overrides") or {}).items() if v and v.get("result")}
    c["overrides"] = ov
    s = pipeline.recompute(c)
    upd = {"overrides": ov, "final_score": s["score"], "fatal": 1 if s["fatal"] else 0,
           "reviewer": data.get("reviewer", c["reviewer"]) or "", "review_comments": data.get("comments", "") or ""}
    if data.get("final"):
        upd["status"] = "Reviewed"
        upd["reviewed_at"] = db.now()
    elif c["status"] == "Reviewed":
        upd["status"] = "Reviewed"
    if data.get("dispute"):
        upd["status"] = "Disputed"
    db.update("calls", cid, upd)
    return get_call(cid)


@app.get("/api/calls/{cid}/audio")
def audio(cid: int):
    c = _call(cid)
    if not c["audio_path"] or not os.path.exists(c["audio_path"]):
        raise HTTPException(404, "No audio")
    return FileResponse(c["audio_path"], filename=c["audio_name"])


@app.get("/api/calls/{cid}/report", response_class=HTMLResponse)
def report(cid: int):
    c = _decorate(_call(cid), full=True)
    p = db.one("SELECT * FROM processes WHERE id=?", (c["process_id"],))
    return reports.report_html(c, p)


# ---------------- analytics ----------------
def _audited(process_id=None, date_from="", date_to=""):
    sql = "SELECT * FROM calls WHERE status IN ('Pending','Reviewed','Disputed')"
    args = []
    if process_id:
        sql += " AND process_id=?"; args.append(process_id)
    if date_from:
        sql += " AND substr(call_datetime,1,10)>=?"; args.append(date_from)
    if date_to:
        sql += " AND substr(call_datetime,1,10)<=?"; args.append(date_to)
    return [_decorate(c, full=True) for c in db.query(sql, args)]


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 1) if xs else None


def _final_res(c, r):
    ov = (c.get("overrides") or {}).get(r["param_id"])
    return ov.get("result") if ov else r["result"]


@app.get("/api/dashboard")
def dashboard(process_id: Optional[int] = None, date_from: str = "", date_to: str = ""):
    calls = _audited(process_id, date_from, date_to)
    settings = db.get_settings()
    pass_mark = float(settings.get("pass_mark") or 85)
    status = Counter(r["status"] for r in db.query("SELECT status FROM calls"))
    by_day = defaultdict(list)
    for c in calls:
        by_day[(c["call_datetime"] or c["created_at"] or "")[:10]].append(c["final_score"])
    trend = [{"date": d, "avg": _avg(v), "count": len(v)} for d, v in sorted(by_day.items()) if d][-30:]
    param_fail = defaultdict(lambda: {"fail": 0, "total": 0, "section": ""})
    for c in calls:
        snap = {p["id"]: p for p in (c["audit"] or {}).get("scorecard_snapshot") or []}
        for r in (c["audit"] or {}).get("parameters") or []:
            res = _final_res(c, r)
            if res == "na":
                continue
            p = snap.get(r["param_id"], {})
            k = p.get("parameter", r["param_id"])
            param_fail[k]["total"] += 1
            param_fail[k]["section"] = p.get("section", "")
            if res in ("not_met", "partial"):
                param_fail[k]["fail"] += 1
    params = sorted(({"parameter": k, **v, "rate": round(v["fail"] / v["total"] * 100, 1)} for k, v in param_fail.items() if v["total"]),
                    key=lambda x: -x["rate"])
    procs = {p["id"]: p["name"] for p in db.query("SELECT id, name FROM processes")}
    by_proc = defaultdict(list)
    for c in calls:
        by_proc[procs.get(c["process_id"], "Unknown")].append(c["final_score"])
    return {
        "kpis": {
            "audited": len(calls),
            "avg_ai": _avg([c["ai_score"] for c in calls]),
            "avg_final": _avg([c["final_score"] for c in calls]),
            "avg_sop": _avg([c["sop_compliance"] for c in calls]),
            "fatal": sum(1 for c in calls if c["fatal"]),
            "fatal_rate": round(sum(1 for c in calls if c["fatal"]) / len(calls) * 100, 1) if calls else 0,
            "pass_rate": round(sum(1 for c in calls if (c["final_score"] or 0) >= pass_mark) / len(calls) * 100, 1) if calls else 0,
            "pending_review": sum(1 for c in calls if c["status"] == "Pending"),
            "pass_mark": pass_mark,
        },
        "status": dict(status),
        "trend": trend,
        "params": params[:15],
        "by_process": [{"process": k, "avg": _avg(v), "count": len(v)} for k, v in by_proc.items()],
        "drivers": Counter((c["audit"] or {}).get("call_driver") or "Unknown" for c in calls).most_common(8),
    }


@app.get("/api/advisors")
def advisors(process_id: Optional[int] = None, date_from: str = "", date_to: str = ""):
    calls = _audited(process_id, date_from, date_to)
    pass_mark = float(db.get_settings().get("pass_mark") or 85)
    g = defaultdict(list)
    for c in calls:
        g[c["advisor"] or "Unknown"].append(c)
    out = []
    for adv, cs in g.items():
        fails = Counter()
        for c in cs:
            snap = {p["id"]: p["parameter"] for p in (c["audit"] or {}).get("scorecard_snapshot") or []}
            for r in (c["audit"] or {}).get("parameters") or []:
                if _final_res(c, r) in ("not_met", "partial"):
                    fails[snap.get(r["param_id"], r["param_id"])] += 1
        out.append({
            "advisor": adv, "calls": len(cs), "team_lead": next((c["team_lead"] for c in cs if c["team_lead"]), ""),
            "avg_ai": _avg([c["ai_score"] for c in cs]), "avg_final": _avg([c["final_score"] for c in cs]),
            "avg_sop": _avg([c["sop_compliance"] for c in cs]), "fatal": sum(1 for c in cs if c["fatal"]),
            "pass_rate": round(sum(1 for c in cs if (c["final_score"] or 0) >= pass_mark) / len(cs) * 100, 1),
            "top_gaps": fails.most_common(3),
            "last_call": max((c["call_datetime"] or "") for c in cs),
        })
    return sorted(out, key=lambda x: (x["avg_final"] or 0))


@app.get("/api/rca")
def rca(process_id: Optional[int] = None, date_from: str = "", date_to: str = ""):
    calls = _audited(process_id, date_from, date_to)
    a = lambda c, k: (c["audit"] or {}).get(k) or "Unknown"
    drivers = Counter(a(c, "call_driver") for c in calls)
    sub = Counter(f"{a(c, 'call_driver')} › {a(c, 'sub_driver')}" for c in calls)
    roots = Counter(a(c, "root_cause_category") for c in calls)
    res = Counter(a(c, "resolution_status") for c in calls)
    risk = Counter(a(c, "repeat_call_risk") for c in calls)
    sent = Counter(f"{a(c, 'customer_sentiment_start')} → {a(c, 'customer_sentiment_end')}" for c in calls)
    flags = []
    for c in calls:
        for f in (c["audit"] or {}).get("compliance_flags") or []:
            flags.append({"call": c["call_id"], "id": c["id"], "advisor": c["advisor"], "flag": f})
    details = defaultdict(list)
    for c in calls:
        details[a(c, "root_cause_category")].append({"id": c["id"], "call": c["call_id"], "detail": a(c, "root_cause_detail")})
    return {"total": len(calls), "drivers": drivers.most_common(), "sub_drivers": sub.most_common(15),
            "root_causes": roots.most_common(), "resolution": res.most_common(), "repeat_risk": risk.most_common(),
            "sentiment": sent.most_common(), "flags": flags[-50:], "root_details": {k: v[-8:] for k, v in details.items()}}


@app.get("/api/coaching")
def coaching(process_id: Optional[int] = None, date_from: str = "", date_to: str = ""):
    calls = _audited(process_id, date_from, date_to)
    g = defaultdict(lambda: {"calls": [], "gaps": [], "tips": [], "fails": Counter()})
    for c in sorted(calls, key=lambda x: x["id"], reverse=True):
        d = g[c["advisor"] or "Unknown"]
        d["calls"].append({"id": c["id"], "call": c["call_id"], "score": c["final_score"], "fatal": c["fatal"]})
        a = c["audit"] or {}
        d["gaps"] += a.get("advisor_gaps") or []
        d["tips"] += a.get("coaching_tips") or []
        snap = {p["id"]: p["parameter"] for p in a.get("scorecard_snapshot") or []}
        for r in a.get("parameters") or []:
            if _final_res(c, r) in ("not_met", "partial"):
                d["fails"][snap.get(r["param_id"], r["param_id"])] += 1
    out = []
    for adv, d in g.items():
        out.append({"advisor": adv, "calls": d["calls"][:10], "count": len(d["calls"]),
                    "avg": _avg([x["score"] for x in d["calls"]]), "focus": d["fails"].most_common(5),
                    "gaps": d["gaps"][:8], "tips": list(dict.fromkeys(d["tips"]))[:8]})
    return sorted(out, key=lambda x: x["avg"] or 0)


@app.get("/api/calibration")
def calibration(process_id: Optional[int] = None):
    calls = [c for c in _audited(process_id) if c["status"] in ("Reviewed", "Disputed")]
    per_param = defaultdict(lambda: {"agree": 0, "total": 0})
    rows = []
    agree = total = 0
    for c in calls:
        snap = {p["id"]: p["parameter"] for p in (c["audit"] or {}).get("scorecard_snapshot") or []}
        changed = 0
        for r in (c["audit"] or {}).get("parameters") or []:
            k = snap.get(r["param_id"], r["param_id"])
            same = _final_res(c, r) == r["result"]
            per_param[k]["total"] += 1
            per_param[k]["agree"] += same
            agree += same
            total += 1
            changed += not same
        rows.append({"id": c["id"], "call": c["call_id"], "advisor": c["advisor"], "ai": c["ai_score"],
                     "final": c["final_score"], "delta": round((c["final_score"] or 0) - (c["ai_score"] or 0), 1),
                     "changed": changed, "reviewer": c["reviewer"]})
    return {
        "reviewed": len(calls),
        "agreement": round(agree / total * 100, 1) if total else None,
        "avg_delta": _avg([abs(r["delta"]) for r in rows]),
        "params": sorted(({"parameter": k, "agreement": round(v["agree"] / v["total"] * 100, 1), "total": v["total"]}
                          for k, v in per_param.items()), key=lambda x: x["agreement"]),
        "calls": sorted(rows, key=lambda x: -abs(x["delta"]))[:50],
    }


@app.get("/api/export.xlsx")
def export(status: str = "", process_id: Optional[int] = None, advisor: str = "", date_from: str = "", date_to: str = ""):
    sql, args = "SELECT * FROM calls WHERE status IN ('Pending','Reviewed','Disputed')", []
    if status:
        sql += " AND status=?"; args.append(status)
    if process_id:
        sql += " AND process_id=?"; args.append(process_id)
    if advisor:
        sql += " AND advisor=?"; args.append(advisor)
    if date_from:
        sql += " AND substr(call_datetime,1,10)>=?"; args.append(date_from)
    if date_to:
        sql += " AND substr(call_datetime,1,10)<=?"; args.append(date_to)
    calls = [_decorate(c, full=True) for c in db.query(sql + " ORDER BY id DESC", args)]
    data = reports.export_xlsx(calls, db.query("SELECT id, name FROM processes"))
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename=QA_Audit_Report_{db.now()[:10]}.xlsx"})


@app.post("/api/demo")
def demo():
    from . import seed
    return seed.load()


# ---------------- frontend ----------------
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"), headers={"Cache-Control": "no-cache"})
