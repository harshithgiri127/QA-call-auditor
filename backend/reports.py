"""Excel exports and printable audit report."""
import html
import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .auditor import fmt_time

RESULT_LABEL = {"met": "Met", "partial": "Partial", "not_met": "Not Met", "na": "NA"}


def _final_result(param, call):
    ov = (call.get("overrides") or {}).get(param["param_id"])
    if ov:
        return ov.get("result", param["result"]), ov.get("score", param["score"]), ov.get("comment", "")
    return param["result"], param["score"], ""


def _style_header(ws):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E40AF")
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"


def export_xlsx(calls, processes):
    pname = {p["id"]: p["name"] for p in processes}
    wb = Workbook()
    ws = wb.active
    ws.title = "Audit Summary"
    ws.append(["Call ID", "Process", "Advisor", "Team Lead", "Case", "Suborder", "Call Date", "Duration (mm:ss)",
               "Status", "AI Score", "Final Score", "SOP Compliance %", "Fatal", "Fatal Parameters", "Call Driver",
               "Sub Driver", "Root Cause", "Root Cause Detail", "Resolution", "Sentiment Start", "Sentiment End",
               "Repeat Call Risk", "Summary", "Advisor Gaps", "Coaching Tips", "Compliance Flags", "Reviewer",
               "Review Comments", "Audited At", "Reviewed At"])
    for c in calls:
        a = c.get("audit") or {}
        ws.append([
            c["call_id"], pname.get(c["process_id"], ""), c["advisor"], c.get("team_lead", ""), c["case_id"],
            c["suborder"], c["call_datetime"], fmt_time(c["duration"]), c["status"], c["ai_score"], c["final_score"],
            c["sop_compliance"], "Yes" if c["fatal"] else "No", ", ".join(c.get("fatal_params") or []),
            a.get("call_driver", ""), a.get("sub_driver", ""), a.get("root_cause_category", ""),
            a.get("root_cause_detail", ""), a.get("resolution_status", ""), a.get("customer_sentiment_start", ""),
            a.get("customer_sentiment_end", ""), a.get("repeat_call_risk", ""), a.get("call_summary", ""),
            "; ".join(a.get("advisor_gaps") or []), "; ".join(a.get("coaching_tips") or []),
            "; ".join(a.get("compliance_flags") or []), c["reviewer"], c["review_comments"], c["audited_at"],
            c["reviewed_at"],
        ])
    _style_header(ws)
    for col, w in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [16, 18, 16, 14, 12, 12, 18, 10, 11, 9, 10, 10, 7, 24, 22, 20, 14, 30, 14, 10, 10, 10, 60, 50, 50, 30]):
        ws.column_dimensions[col].width = w

    ws2 = wb.create_sheet("Parameter Level")
    ws2.append(["Call ID", "Process", "Advisor", "Section", "Parameter", "Max", "Fatal", "AI Result", "AI Score",
                "Final Result", "Final Score", "Changed by QA", "QA Comment", "Observation", "Evidence", "Time", "SOP Ref"])
    for c in calls:
        a = c.get("audit") or {}
        snap = {p["id"]: p for p in a.get("scorecard_snapshot") or []}
        for r in a.get("parameters") or []:
            p = snap.get(r["param_id"], {})
            fr, fs, com = _final_result(r, c)
            ws2.append([c["call_id"], pname.get(c["process_id"], ""), c["advisor"], p.get("section"), p.get("parameter"),
                        p.get("max_score"), "Y" if p.get("fatal") else "N", RESULT_LABEL.get(r["result"]), r["score"],
                        RESULT_LABEL.get(fr), fs, "Yes" if fr != r["result"] or fs != r["score"] else "No", com,
                        r.get("observation"), r.get("evidence_quote"), r.get("evidence_time"), r.get("sop_reference")])
    _style_header(ws2)
    for col, w in zip("ABCDEFGHIJKLMNOPQ", [16, 18, 16, 18, 34, 6, 6, 10, 8, 10, 8, 10, 30, 60, 50, 7, 30]):
        ws2.column_dimensions[col].width = w
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def report_html(call, process, advisor_label="Advisor"):
    e = lambda s: html.escape(str(s if s is not None else ""))
    a = call.get("audit") or {}
    snap = {p["id"]: p for p in a.get("scorecard_snapshot") or []}
    adv_spk = str(a.get("advisor_speaker_id", "0"))
    rows, section = [], None
    for r in a.get("parameters") or []:
        p = snap.get(r["param_id"], {})
        if p.get("section") != section:
            section = p.get("section")
            rows.append(f"<tr class='sec'><td colspan='4'>{e(section)}</td></tr>")
        fr, fs, com = _final_result(r, call)
        cls = {"met": "ok", "partial": "warn", "not_met": "bad"}.get(fr, "na")
        rows.append(
            f"<tr><td><b>{e(p.get('parameter'))}</b>{' <span class=fat>FATAL</span>' if p.get('fatal') else ''}"
            f"<div class=obs>{e(r.get('observation'))}</div>"
            + (f"<div class=ev>“{e(r.get('evidence_quote'))}” {e(r.get('evidence_time'))}</div>" if r.get("evidence_quote") else "")
            + (f"<div class=ev>QA note: {e(com)}</div>" if com else "")
            + f"</td><td class='{cls}'>{e(RESULT_LABEL.get(fr))}</td><td>{e(fs)} / {e(p.get('max_score'))}</td>"
            f"<td>{e(r.get('sop_reference'))}</td></tr>"
        )
    steps = "".join(
        f"<tr><td>{e(s['step'])}</td><td class='{ {'followed': 'ok', 'not_followed': 'bad'}.get(s['status'], 'na') }'>"
        f"{e(s['status'].replace('_', ' ').title())}</td><td>{e(s.get('note'))}</td></tr>"
        for s in a.get("sop_steps") or [])
    trans = "".join(
        f"<p><span class='{'adv' if str(t['speaker']) == adv_spk else 'cus'}'>"
        f"{'ADVISOR' if str(t['speaker']) == adv_spk else 'CUSTOMER'} {fmt_time(t['start'])}</span> {e(t['text'])}</p>"
        for t in call.get("transcript") or [])
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs or []) or "<li>-</li>"
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Audit Report {e(call['call_id'])}</title>
<style>
body{{font-family:Inter,Segoe UI,Arial,sans-serif;color:#0f172a;margin:32px;font-size:13px}}
h1{{font-size:20px;margin:0}} h2{{font-size:15px;margin:22px 0 8px;border-bottom:2px solid #e2e8f0;padding-bottom:4px}}
.meta{{color:#64748b;margin:4px 0 14px}} .kpis{{display:flex;gap:12px;margin:12px 0}}
.kpi{{border:1px solid #e2e8f0;border-radius:8px;padding:10px 16px;min-width:110px}}
.kpi b{{display:block;font-size:22px;color:#b45309}} .kpi span{{font-size:11px;color:#64748b;text-transform:uppercase}}
table{{width:100%;border-collapse:collapse}} td,th{{border:1px solid #e2e8f0;padding:6px 8px;vertical-align:top;text-align:left}}
th{{background:#f1f5f9}} tr.sec td{{background:#eff6ff;font-weight:700;color:#1e40af}}
.ok{{color:#15803d;font-weight:600}} .warn{{color:#b45309;font-weight:600}} .bad{{color:#b91c1c;font-weight:600}} .na{{color:#64748b}}
.obs{{color:#334155;margin-top:3px}} .ev{{color:#64748b;font-style:italic;margin-top:3px}}
.fat{{background:#fee2e2;color:#b91c1c;font-size:10px;padding:1px 5px;border-radius:4px}}
.box{{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px 14px}}
.adv{{color:#2563eb;font-weight:700;font-size:11px}} .cus{{color:#64748b;font-weight:700;font-size:11px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
@media print{{body{{margin:12px}} .noprint{{display:none}}}}
</style></head><body>
<button class="noprint" onclick="window.print()" style="float:right;padding:8px 14px;background:#2563eb;color:#fff;border:0;border-radius:6px;cursor:pointer">Save as PDF / Print</button>
<h1>Call Audit Report · {e(call['call_id'])}</h1>
<div class="meta">{e(process.get('name') if process else '')} · Advisor {e(call['advisor'] or '-')} · Case {e(call['case_id'] or '-')} · Suborder {e(call['suborder'] or '-')} · {e(call['call_datetime'])} · Duration {fmt_time(call['duration'])} · Status {e(call['status'])}</div>
<div class="kpis"><div class="kpi"><span>AI Score</span><b>{e(call['ai_score'])}</b></div>
<div class="kpi"><span>Final Score</span><b>{e(call['final_score'])}</b></div>
<div class="kpi"><span>SOP Compliance</span><b>{e(call['sop_compliance'] if call['sop_compliance'] is not None else '-')}%</b></div>
<div class="kpi"><span>Fatal</span><b style="color:{'#b91c1c' if call['fatal'] else '#15803d'}">{'Yes' if call['fatal'] else 'No'}</b></div></div>
<div class="box">{e(a.get('call_summary'))}</div>
<div class="grid"><div><h2>Call Insights</h2><table>
<tr><th>Call driver</th><td>{e(a.get('call_driver'))} › {e(a.get('sub_driver'))}</td></tr>
<tr><th>Root cause</th><td>{e(a.get('root_cause_category'))}: {e(a.get('root_cause_detail'))}</td></tr>
<tr><th>Resolution</th><td>{e((a.get('resolution_status') or '').replace('_', ' '))}</td></tr>
<tr><th>Sentiment</th><td>{e(a.get('customer_sentiment_start'))} → {e(a.get('customer_sentiment_end'))}</td></tr>
<tr><th>Repeat call risk</th><td>{e(a.get('repeat_call_risk'))}</td></tr></table></div>
<div><h2>Coaching</h2><b>Strengths</b><ul>{li(a.get('advisor_strengths'))}</ul><b>Gaps</b><ul>{li(a.get('advisor_gaps'))}</ul>
<b>Coaching tips</b><ul>{li(a.get('coaching_tips'))}</ul></div></div>
{('<h2>Compliance Flags</h2><ul>' + li(a.get('compliance_flags')) + '</ul>') if a.get('compliance_flags') else ''}
<h2>Parameter Scores</h2><table><tr><th>Parameter</th><th>Result</th><th>Score</th><th>SOP Ref</th></tr>{''.join(rows)}</table>
<h2>SOP Compliance Checklist</h2><table><tr><th>SOP step</th><th>Status</th><th>Note</th></tr>{steps}</table>
{('<h2>QA Review</h2><div class=box>Reviewed by ' + e(call['reviewer']) + ' on ' + e(call['reviewed_at']) + '<br>' + e(call['review_comments']) + '</div>') if call['reviewed_at'] else ''}
<h2>Transcript</h2>{trans}
</body></html>"""
