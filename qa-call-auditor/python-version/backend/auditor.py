"""AI call audit with Google Gemini + scoring logic."""
import json
import os
from typing import List, Literal

from pydantic import BaseModel, Field


class AuditError(Exception):
    pass


# ---------------- response schemas ----------------
class ParamResult(BaseModel):
    param_id: str = Field(description="The id of the scorecard parameter, e.g. p3")
    result: Literal["met", "partial", "not_met", "na"]
    score: float = Field(description="Marks awarded, between 0 and the parameter max score")
    observation: str = Field(description="1-3 sentences: what the advisor did or missed, specific to this call")
    evidence_quote: str = Field(description="Short exact quote from the transcript supporting the decision, empty if none")
    evidence_time: str = Field(description="mm:ss timestamp of the evidence, empty if none")
    sop_reference: str = Field(description="SOP section / rule this is judged against, empty if not SOP based")


class SopStep(BaseModel):
    step: str = Field(description="A required action from the SOP for this scenario")
    status: Literal["followed", "not_followed", "na"]
    note: str


class Audit(BaseModel):
    advisor_speaker_id: str = Field(description="Which speaker id in the transcript is the company advisor/agent")
    call_summary: str = Field(description="3-5 sentence neutral summary of the call in English")
    customer_intent: str
    call_driver: str = Field(description="Primary reason for call, e.g. Wrong Product Received, Refund Status, Delivery Delay")
    sub_driver: str
    customer_behaviour: str = Field(description="Comma separated observations about the customer")
    advisor_behaviour: str = Field(description="Comma separated observations of what the advisor did")
    advisor_strengths: List[str]
    advisor_gaps: List[str]
    coaching_tips: List[str] = Field(description="Specific, actionable coaching points for the advisor")
    customer_sentiment_start: Literal["positive", "neutral", "negative"]
    customer_sentiment_end: Literal["positive", "neutral", "negative"]
    resolution_status: Literal["resolved", "partially_resolved", "unresolved", "escalated"]
    root_cause_category: Literal["Advisor", "Process", "Seller/Product", "Logistics", "Customer", "Technology", "Policy"]
    root_cause_detail: str
    repeat_call_risk: Literal["low", "medium", "high"]
    compliance_flags: List[str] = Field(description="Any policy/compliance concerns: false commitments, data privacy, rude behaviour. Empty if none")
    parameters: List[ParamResult]
    sop_steps: List[SopStep]


class GenParam(BaseModel):
    section: str
    parameter: str
    description: str
    max_score: float
    fatal: bool
    na_allowed: bool


class GenScorecard(BaseModel):
    parameters: List[GenParam]


# ---------------- gemini ----------------
def _client():
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise AuditError("GEMINI_API_KEY is not set. Add it in Replit Secrets.")
    from google import genai
    return genai.Client(api_key=key)


def _generate(model, prompt, schema, system):
    from google.genai import types
    client = _client()
    last = None
    for _ in range(2):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                    max_output_tokens=16000,
                ),
            )
            if resp.parsed is not None:
                return resp.parsed
            if resp.text:
                return schema.model_validate(json.loads(resp.text))
            last = "Empty response from Gemini"
        except Exception as e:  # retry once
            last = str(e)
    raise AuditError(f"Gemini error: {last}")


def fmt_time(sec):
    sec = int(sec or 0)
    return f"{sec // 60:02d}:{sec % 60:02d}"


SYSTEM = """You are a senior call-quality auditor for an Indian e-commerce customer support centre.
You audit recorded calls between a company advisor and a customer strictly against the given scorecard and SOP.
Rules:
- Judge only from the transcript. Never assume something happened if it is not in the transcript.
- The transcript may be in Hindi, Hinglish or English and comes from speech-to-text, so allow for small transcription errors.
- Every parameter in the scorecard must appear exactly once in `parameters`, using its param_id.
- result: met = fully done (score = max), partial = partly done (score between 0 and max), not_met = not done (score 0),
  na = parameter does not apply to this call (only if NA is allowed for it).
- For fatal parameters be strict: mark not_met only with clear evidence.
- Evidence quotes must be copied from the transcript (keep original language) with their mm:ss time.
- sop_steps: list the actions the SOP requires for THIS call's scenario (5-12 steps) and whether the advisor followed each.
- Write all observations, summaries and coaching in clear, simple English. Be specific and fair."""


def audit_call(transcript, process, settings, call_meta=None):
    params = process.get("scorecard") or []
    if not params:
        raise AuditError("This process has no scorecard parameters. Upload a scorecard or generate one from the SOP.")
    sc_lines = []
    for p in params:
        sc_lines.append(
            f"- {p['id']} | Section: {p['section']} | Parameter: {p['parameter']} | Max: {p['max_score']} | "
            f"Fatal: {'YES' if p.get('fatal') else 'no'} | NA allowed: {'yes' if p.get('na_allowed') else 'no'}"
            + (f"\n    Check: {p['description']}" if p.get("description") else "")
        )
    tr_lines = [f"[{fmt_time(t['start'])}] SPEAKER {t['speaker']}: {t['text']}" for t in transcript]
    sop = (process.get("sop_text") or "").strip() or "(No SOP document uploaded - judge using the scorecard and general best practice.)"
    meta = call_meta or {}
    prompt = f"""PROCESS: {process.get('name')} {('(' + process['lob'] + ')') if process.get('lob') else ''}
{process.get('description') or ''}

CALL DETAILS: advisor name: {meta.get('advisor') or 'unknown'}; case: {meta.get('case_id') or '-'}; suborder: {meta.get('suborder') or '-'}

=== SOP / PROCESS DOCUMENT ===
{sop[:400000]}

=== SCORECARD ({len(params)} parameters) ===
{chr(10).join(sc_lines)}

=== CALL TRANSCRIPT ({len(transcript)} turns) ===
{chr(10).join(tr_lines)}

Audit this call now."""
    result = _generate(settings.get("gemini_model", "gemini-flash-latest"), prompt, Audit, SYSTEM)
    return result.model_dump()


def generate_scorecard(process, settings):
    prompt = f"""Create a call-quality audit scorecard for the process "{process.get('name')}".
Base it on the SOP below. Include 10-16 parameters across sections such as Opening, Verification,
Process Compliance (the SOP-specific steps), Soft Skills, Closing, and Critical (fatal) checks.
Weightages should add up to roughly 100 (fatal-only checks may have 0). Descriptions must say exactly what to check.

=== SOP ===
{(process.get('sop_text') or '')[:300000]}"""
    res = _generate(settings.get("gemini_model", "gemini-flash-latest"), prompt, GenScorecard,
                    "You design QA scorecards for e-commerce contact centres.")
    out = []
    for i, p in enumerate(res.parameters):
        d = p.model_dump()
        d["id"] = f"p{i + 1}"
        out.append(d)
    return out


# ---------------- scoring ----------------
def normalise(params, audit_params):
    """Map AI results onto the scorecard; fill any missing parameter."""
    by_id = {a["param_id"]: a for a in audit_params or []}
    out = []
    for p in params:
        a = dict(by_id.get(p["id"]) or {
            "param_id": p["id"], "result": "na", "score": 0, "missing": True,
            "observation": "Not evaluated by AI - please review this parameter manually.",
            "evidence_quote": "", "evidence_time": "", "sop_reference": "",
        })
        mx = float(p.get("max_score") or 0)
        r = a.get("result")
        if r == "na" and not p.get("na_allowed") and not a.get("missing"):
            r = "met"
            a["observation"] = (a.get("observation") or "") + " (Marked N/A by AI but N/A not allowed - treated as met.)"
        if r == "met":
            s = mx
        elif r == "not_met":
            s = 0.0
        elif r == "partial":
            s = max(0.0, min(mx, float(a.get("score") or mx / 2)))
        else:
            s = 0.0
        a["result"], a["score"] = r, round(s, 2)
        out.append(a)
    return out


def score(params, results, overrides=None, fatal_zero=True):
    """Return dict with score %, fatal flag, per-section totals."""
    overrides = overrides or {}
    earned = possible = 0.0
    fatal_hits, sections = [], {}
    for p, r in zip(params, results):
        res, sc = r["result"], r["score"]
        ov = overrides.get(p["id"])
        if ov:
            res = ov.get("result", res)
            mx = float(p.get("max_score") or 0)
            sc = {"met": mx, "not_met": 0.0, "na": 0.0}.get(res, max(0.0, min(mx, float(ov.get("score", sc) or 0))))
        mx = float(p.get("max_score") or 0)
        sec = sections.setdefault(p["section"], {"earned": 0.0, "possible": 0.0, "na": 0})
        if res == "na":
            sec["na"] += 1
            continue
        earned += sc
        possible += mx
        sec["earned"] += sc
        sec["possible"] += mx
        if p.get("fatal") and res == "not_met":
            fatal_hits.append(p["parameter"])
    pct = round(earned / possible * 100, 1) if possible else 100.0
    if fatal_hits and fatal_zero:
        pct = 0.0
    return {"score": pct, "fatal": bool(fatal_hits), "fatal_params": fatal_hits,
            "earned": round(earned, 2), "possible": round(possible, 2), "sections": sections}


def sop_compliance(steps):
    app = [s for s in steps or [] if s.get("status") != "na"]
    if not app:
        return None
    return round(sum(1 for s in app if s["status"] == "followed") / len(app) * 100, 1)
