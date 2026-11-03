"""Background processing: transcribe -> audit -> score."""
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import auditor, db, stt

_pool = ThreadPoolExecutor(max_workers=3)


def submit(call_id, transcribe=True):
    _pool.submit(_run, call_id, transcribe)


def _run(call_id, transcribe):
    call = db.one("SELECT * FROM calls WHERE id=?", (call_id,))
    if not call:
        return
    settings = db.get_settings()
    try:
        process = db.one("SELECT * FROM processes WHERE id=?", (call["process_id"],))
        if not process:
            raise auditor.AuditError("The process for this call was deleted.")
        transcript = call["transcript"] or []
        if transcribe and call["audio_path"]:
            db.update("calls", call_id, {"status": "Transcribing", "error": ""})
            terms = [t for t in (process.get("keyterms") or "").split(",") if t.strip()]
            transcript, lang, duration = stt.transcribe(call["audio_path"], settings, terms)
            db.update("calls", call_id, {"transcript": transcript, "language": lang, "duration": duration})
        if not transcript:
            raise auditor.AuditError("Transcript is empty - nothing to audit.")
        db.update("calls", call_id, {"status": "Auditing", "error": ""})
        result = auditor.audit_call(transcript, process, settings, call)
        apply_audit(call_id, process, result, settings)
    except (stt.TranscriptionError, auditor.AuditError) as e:
        db.update("calls", call_id, {"status": "Failed", "error": str(e)})
    except Exception as e:
        traceback.print_exc()
        db.update("calls", call_id, {"status": "Failed", "error": f"Unexpected error: {e}"})


def apply_audit(call_id, process, result, settings=None):
    settings = settings or db.get_settings()
    params = process["scorecard"]
    result["parameters"] = auditor.normalise(params, result.get("parameters"))
    result["scorecard_snapshot"] = params
    result["process_version"] = process.get("version", 1)
    fatal_zero = settings.get("fatal_zeroes_score", "true") == "true"
    s = auditor.score(params, result["parameters"], None, fatal_zero)
    db.update("calls", call_id, {
        "audit": result,
        "overrides": {},
        "ai_score": s["score"],
        "final_score": s["score"],
        "fatal": 1 if s["fatal"] else 0,
        "sop_compliance": auditor.sop_compliance(result.get("sop_steps")),
        "status": "Pending",
        "error": "",
        "audited_at": db.now(),
        "reviewed_at": None,
        "reviewer": "",
        "review_comments": "",
    })


def recompute(call):
    """Re-score with QA overrides; returns score dict."""
    audit = call.get("audit") or {}
    params = audit.get("scorecard_snapshot") or []
    fatal_zero = db.get_settings().get("fatal_zeroes_score", "true") == "true"
    return auditor.score(params, audit.get("parameters") or [], call.get("overrides") or {}, fatal_zero)


def resume_stuck():
    """On startup, requeue calls left mid-processing by a restart."""
    for c in db.query("SELECT id, audio_path, transcript FROM calls WHERE status IN ('Queued','Transcribing','Auditing')"):
        submit(c["id"], transcribe=bool(c["audio_path"]) and not c["transcript"])
