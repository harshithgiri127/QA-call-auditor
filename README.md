# QA Call Auditor

AI call-quality audit tool for e-commerce customer support. Store process SOPs and Excel scorecards, add call transcripts, and get a full audit: every parameter scored with evidence and timestamps, AI score, final score after QA review, SOP compliance, fatal flags, call summary, call driver, RCA, sentiment and coaching tips.

## Versions

| Folder | Runs on | AI | Audio |
|---|---|---|---|
| `claude-hosted/` | Inside Claude as a published artifact (no server, no keys) | Claude, on the viewer's Claude plan | Transcripts only |
| `python-version/` | Any Python host (Replit, laptop, VM) | Google Gemini API | Sarvam AI speech-to-text from recordings |

### claude-hosted
`index.html` is the page published as a Claude artifact. It uses the artifact runtime (`db` for storage, `sample` for Claude audits, `downloads` for Excel/report export). It only works when opened inside claude.ai.

### python-version
FastAPI + SQLite backend with a vanilla JS frontend. Needs `SARVAM_API_KEY` and `GEMINI_API_KEY`. See `python-version/README.md`.

## Pages
Dashboard · Calls · AI Audits · Advisors · SOP Knowledge Base · QA Scorecards · RCA · Coaching · Reports · AI Calibration · Settings
