# QA Call Auditor

AI call quality audit tool for e-commerce customer support.

![Audit detail](screenshots/audit-detail.png)

> Two ways to run it: the full web app in this folder (Sarvam speech-to-text + Gemini), or the no-setup version in `claude-hosted/` that runs inside Claude and audits transcripts on your Claude plan.

Upload a process SOP + scorecard, upload call recordings, and the tool will:

1. **Transcribe** the call with **Sarvam AI** (Hindi / Hinglish / English + 10 Indian languages, advisor/customer speaker separation, calls up to 2 hours)
2. **Audit** it with **Google Gemini** against your scorecard and SOP — every parameter gets Met / Partial / Not Met / NA, marks, an observation, an evidence quote with timestamp, and the SOP rule it was judged on
3. **Score** it — AI score, fatal check, SOP compliance %, call summary, call driver, customer & advisor behaviour, advisor gaps, coaching tips, RCA, sentiment, repeat-call risk
4. Let a **QA reviewer** override any parameter → Final score (AI score is kept for calibration)

Pages: Dashboard · Calls (upload & queue) · AI Audits · Advisors · SOP Knowledge Base · QA Scorecards · RCA · Coaching · Reports (Excel + PDF) · AI Calibration · Settings

---

## Setup on Replit (10 minutes)

1. **Create the Repl** — Replit → *Create App* → *Import* → upload this folder as a zip (or create a Python Repl and drag all files in).
2. **Add secrets** — *Tools → Secrets*:
   | Key | Where to get it |
   |---|---|
   | `SARVAM_API_KEY` | dashboard.sarvam.ai → API keys |
   | `GEMINI_API_KEY` | aistudio.google.com → Get API key |
   | `APP_PASSWORD` *(optional)* | Any password — your team must enter it to open the tool |
3. **Press Run.** First run installs packages; the app opens in the Webview. Open it in a new tab for full width.
4. **Try it without keys:** Settings → *Load demo data* shows 18 sample audits.

### Deploy for your team (always-on URL)
Click **Deploy → Reserved VM** (the `.replit` file is already set up). Use Reserved VM, not Autoscale — audits run in the background.

> **Data storage:** audits, SOPs and recordings are saved in the `data/` folder (SQLite). Data in the workspace persists. On a *Deployment*, the disk is reset when you redeploy, so export Reports → Excel before redeploying.

---

## How to use

1. **SOP Knowledge Base → New process** (one per call type/LOB, e.g. "Wrong Product Received – IB Vernac").
   - Upload SOP files (PDF, DOCX, XLSX, TXT). Scanned-image PDFs have no text — export them as DOCX first.
   - Add **key terms** (Snapdeal, suborder, invoice…) — helps Sarvam spell brand words correctly.
2. **Scorecard** — upload your Excel (download the *Template* to see the format), or click *Generate from SOP*. Edit anything in **QA Scorecards**.
   | Column | Meaning |
   |---|---|
   | Section | Groups parameters (Opening, Process Compliance, Soft Skills…) |
   | Parameter | Name shown in the audit |
   | Description | Exactly what the AI should check — **the more specific, the more accurate** |
   | Weightage | Marks. Score % = marks earned ÷ marks applicable |
   | Fatal (Y/N) | If failed → call is Fatal (score 0 if that setting is on) |
   | NA Allowed (Y/N) | AI may mark it N/A when it doesn't apply |
3. **Calls → Upload** — pick the process, add advisor/TL/case/suborder, drop one or many recordings (mp3, wav, m4a, ogg, aac, flac, webm). File name becomes the Call ID. A `.txt` transcript also works (`Advisor: …` / `Customer: …` lines).
4. Status goes **Queued → Transcribing → Auditing → Pending**. A 5-minute call usually takes 1–3 minutes.
5. Open the audit → **Review** → change any parameter, add comments → **Submit review**. Use *Swap speakers* if advisor/customer labels are reversed. Click a timestamp to play that moment.
6. **Reports** → Excel export (call summary sheet + parameter-level sheet with AI vs QA). **Export Report** on any audit → printable PDF.
7. **AI Calibration** shows where QA disagrees with the AI — rewrite those parameter descriptions to improve accuracy.

## Settings
- Sarvam output: original script (Devanagari), code-mixed Hinglish, Roman script, or English translation
- Gemini model: `gemini-flash-latest` (fast, cheap) or a Pro model (stricter)
- Pass mark and whether a fatal error zeroes the score

## Project structure
```
main.py                 start server
backend/app.py          REST API
backend/stt.py          Sarvam batch speech-to-text + diarization
backend/auditor.py      Gemini audit prompt, response schema, scoring
backend/pipeline.py     background queue (transcribe → audit → score)
backend/documents.py    SOP text extraction, Excel scorecard parsing/template
backend/reports.py      Excel export + printable report
backend/db.py           SQLite storage
static/                 frontend (index.html, app.js, styles.css)
samples/                sample SOP, transcript, scorecard template
```

Run locally: `pip install -r requirements.txt && python main.py` → http://localhost:8000

## Claude-hosted version
`claude-hosted/index.html` is the same tool built as a Claude artifact. It needs no server or API keys: storage uses the artifact database, audits run on the viewer's Claude plan, and exports use the artifact downloads capability. It audits call transcripts (paste or upload); it cannot transcribe audio. It only runs when opened inside claude.ai.

## Screenshots
| Dashboard | Scorecard editor |
|---|---|
| ![](screenshots/dashboard.png) | ![](screenshots/scorecard-editor.png) |
| SOP knowledge base | Claude-hosted calls page |
| ![](screenshots/sop-knowledge-base.png) | ![](screenshots/claude-hosted-calls.png) |
