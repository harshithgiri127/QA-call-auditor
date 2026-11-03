"""Reading SOP documents and Excel scorecards."""
import io
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages).strip()
    if name.endswith(".docx"):
        import docx
        d = docx.Document(io.BytesIO(data))
        parts = [p.text for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                parts.append(" | ".join(c.text.strip() for c in row.cells))
        return "\n".join(parts).strip()
    if name.endswith((".xlsx", ".xlsm")):
        wb = load_workbook(io.BytesIO(data), data_only=True)
        out = []
        for ws in wb.worksheets:
            out.append(f"## Sheet: {ws.title}")
            for row in ws.iter_rows(values_only=True):
                vals = [str(v) for v in row if v not in (None, "")]
                if vals:
                    out.append(" | ".join(vals))
        return "\n".join(out)
    if name.endswith((".txt", ".md", ".csv")):
        for enc in ("utf-8", "utf-16", "latin-1"):
            try:
                return data.decode(enc).strip()
            except UnicodeDecodeError:
                continue
    raise ValueError("Unsupported SOP file type. Use PDF, DOCX, XLSX, TXT or MD.")


HEADER_ALIASES = {
    "section": ["section", "category", "group", "bucket", "head"],
    "parameter": ["parameter", "parameters", "attribute", "question", "checkpoint", "sub parameter", "sub-parameter"],
    "description": ["description", "definition", "guideline", "guidelines", "what to check", "criteria", "markdown"],
    "max_score": ["weightage", "weight", "max score", "score", "marks", "points", "max"],
    "fatal": ["fatal", "critical", "is fatal", "zero tolerance"],
    "na_allowed": ["na allowed", "na", "n/a allowed", "allow na"],
}


def _match(header: str):
    h = re.sub(r"\s+", " ", str(header or "").strip().lower())
    for key, aliases in HEADER_ALIASES.items():
        if h in aliases:
            return key
    for key, aliases in HEADER_ALIASES.items():
        if any(a in h for a in aliases if len(a) > 3):
            return key
    return None


def _yes(v):
    return str(v or "").strip().lower() in ("y", "yes", "true", "1", "fatal", "critical")


def parse_scorecard(data: bytes):
    """Return list of parameter dicts from an Excel scorecard."""
    wb = load_workbook(io.BytesIO(data), data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    header_idx, mapping = None, {}
    for i, row in enumerate(rows[:15]):
        m = {}
        for j, cell in enumerate(row):
            k = _match(cell)
            if k and k not in m:
                m[k] = j
        if "parameter" in m:
            header_idx, mapping = i, m
            break
    if header_idx is None:
        raise ValueError("Could not find a 'Parameter' column in the scorecard. Download the template to see the format.")

    params, last_section = [], "General"
    for row in rows[header_idx + 1:]:
        get = lambda k: row[mapping[k]] if k in mapping and mapping[k] < len(row) else None
        p = str(get("parameter") or "").strip()
        if not p:
            continue
        sec = str(get("section") or "").strip() or last_section
        last_section = sec
        try:
            mx = float(get("max_score")) if get("max_score") not in (None, "") else 5.0
        except (TypeError, ValueError):
            mx = 5.0
        na_raw = get("na_allowed")
        params.append({
            "id": f"p{len(params) + 1}",
            "section": sec,
            "parameter": p,
            "description": str(get("description") or "").strip(),
            "max_score": mx,
            "fatal": _yes(get("fatal")),
            "na_allowed": True if na_raw in (None, "") else _yes(na_raw),
        })
    if not params:
        raise ValueError("No parameters found under the header row.")
    return params


TEMPLATE_ROWS = [
    ("Opening", "Standard Greeting & Self Introduction", "Greets with brand name and own name within first 5 seconds", 5, "N", "N"),
    ("Opening", "Order / Customer Verification", "Verifies order ID / registered mobile / name before sharing order details", 8, "Y", "Y"),
    ("Process Compliance", "Probing & Issue Identification", "Asks relevant questions to understand the exact issue", 8, "N", "N"),
    ("Process Compliance", "Correct Resolution as per SOP", "Gives resolution exactly as per SOP for the issue category", 15, "Y", "N"),
    ("Process Compliance", "Correct Escalation / Disposition", "Raises the right ticket/escalation and tags correct disposition", 7, "N", "Y"),
    ("Process Compliance", "TAT Communication", "Communicates correct refund/replacement/resolution TAT", 8, "N", "Y"),
    ("Soft Skills", "Empathy & Apology", "Acknowledges inconvenience and apologizes where needed", 6, "N", "N"),
    ("Soft Skills", "Active Listening / No Interruption", "Does not interrupt or make the customer repeat information", 5, "N", "N"),
    ("Soft Skills", "Hold & Mute Etiquette", "Seeks permission before hold, thanks after hold, hold under 2 minutes", 5, "N", "Y"),
    ("Soft Skills", "Tone, Language & Professionalism", "Polite, confident, matches customer language, no jargon", 6, "N", "N"),
    ("Closing", "Summarisation & Further Assistance", "Summarises resolution and offers further help", 5, "N", "N"),
    ("Closing", "Standard Closing", "Closes with brand closing script and thanks the customer", 5, "N", "N"),
    ("Critical", "Rude / Unprofessional Behaviour", "Any rude, sarcastic or abusive behaviour = fail", 0, "Y", "N"),
    ("Critical", "Wrong / Misleading Information", "Shares incorrect information or false commitment = fail", 0, "Y", "N"),
]


def scorecard_template() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Scorecard"
    headers = ["Section", "Parameter", "Description", "Weightage", "Fatal (Y/N)", "NA Allowed (Y/N)"]
    ws.append(headers)
    fill = PatternFill("solid", fgColor="2563EB")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = fill
        c.alignment = Alignment(vertical="center")
    for r in TEMPLATE_ROWS:
        ws.append(list(r))
    for col, w in zip("ABCDEF", (20, 38, 60, 12, 12, 16)):
        ws.column_dimensions[col].width = w
    dv = DataValidation(type="list", formula1='"Y,N"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("E2:F200")
    ws.freeze_panes = "A2"
    notes = wb.create_sheet("How to use")
    for line in [
        "One row per audit parameter. Section groups parameters in the audit view.",
        "Weightage = max marks for the parameter. Score % = marks earned / marks applicable.",
        "Fatal = Y: if the advisor fails this parameter, the call is marked Fatal (and scored 0 if that setting is on).",
        "Fatal parameters with Weightage 0 act as pure pass/fail checks.",
        "NA Allowed = Y: the AI may mark it N/A when the parameter does not apply to the call.",
        "Description tells the AI exactly what to check - be specific, it improves accuracy.",
    ]:
        notes.append([line])
    notes.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
