"""Speech-to-text using Sarvam AI batch API (handles long calls, speaker diarization)."""
import glob
import json
import os
import shutil
import tempfile


class TranscriptionError(Exception):
    pass


def transcribe(audio_path: str, settings: dict, keyterms=None):
    """Return (turns, language_code, duration_seconds).

    turns = [{"speaker": "0", "start": 0.0, "end": 2.5, "text": "..."}]
    """
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise TranscriptionError("SARVAM_API_KEY is not set. Add it in Replit Secrets.")
    from sarvamai import SarvamAI

    client = SarvamAI(api_subscription_key=key)
    model = settings.get("sarvam_model", "saaras:v4")
    kwargs = dict(
        model=model,
        mode=settings.get("sarvam_mode", "transcribe"),
        language_code=settings.get("sarvam_language", "hi-IN"),
        with_diarization=True,
        num_speakers=2,
    )
    terms = [t.strip()[:64] for t in (keyterms or []) if t.strip()][:50]
    if terms and model == "saaras:v4":
        kwargs["keyterms"] = terms

    try:
        job = client.speech_to_text_job.create_job(**kwargs)
        job.upload_files(file_paths=[audio_path])
        job.start()
        job.wait_until_complete(poll_interval=5, timeout=1800)
        results = job.get_file_results()
        if results.get("failed"):
            msg = results["failed"][0].get("error_message") or "unknown error"
            raise TranscriptionError(f"Sarvam could not transcribe the file: {msg}")
        out_dir = tempfile.mkdtemp(prefix="sarvam_")
        try:
            job.download_outputs(output_dir=out_dir)
            files = glob.glob(os.path.join(out_dir, "*.json"))
            if not files:
                raise TranscriptionError("Sarvam returned no transcript output.")
            with open(files[0], encoding="utf-8") as f:
                data = json.load(f)
        finally:
            shutil.rmtree(out_dir, ignore_errors=True)
    except TranscriptionError:
        raise
    except Exception as e:  # SDK / network errors
        raise TranscriptionError(f"Sarvam API error: {e}") from e

    return parse_sarvam_output(data)


def parse_sarvam_output(data: dict):
    turns = []
    entries = ((data.get("diarized_transcript") or {}).get("entries")) or []
    for e in entries:
        text = (e.get("transcript") or "").strip()
        if not text:
            continue
        spk = str(e.get("speaker_id", "0"))
        st, en = float(e.get("start_time_seconds") or 0), float(e.get("end_time_seconds") or 0)
        # merge consecutive chunks from the same speaker
        if turns and turns[-1]["speaker"] == spk and st - turns[-1]["end"] < 1.5:
            turns[-1]["text"] += " " + text
            turns[-1]["end"] = en
        else:
            turns.append({"speaker": spk, "start": st, "end": en, "text": text})
    if not turns:
        ts = data.get("timestamps") or {}
        chunks = ts.get("chunks") or []
        starts = ts.get("start_time_seconds") or []
        ends = ts.get("end_time_seconds") or []
        for i, ch in enumerate(chunks):
            turns.append({"speaker": "0", "start": float(starts[i]) if i < len(starts) else 0,
                          "end": float(ends[i]) if i < len(ends) else 0, "text": ch})
    if not turns and data.get("transcript"):
        turns = [{"speaker": "0", "start": 0, "end": 0, "text": data["transcript"]}]
    duration = max((t["end"] for t in turns), default=0)
    return turns, data.get("language_code") or "", duration


def parse_text_transcript(text: str):
    """Parse an uploaded transcript.

    Supports lines like 'Agent: hello', 'Advisor [00:12]: ...', 'Customer - ...'.
    Unlabelled lines alternate speakers.
    """
    import re
    turns = []
    pat = re.compile(r"^\s*(?:\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s*)?([A-Za-z ]{2,20}?)\s*(?:\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?)?\s*[:\-]\s+(.*)$")
    names = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = pat.match(line)
        if m and m.group(2).strip().lower() in (
            "agent", "advisor", "adviser", "executive", "csr", "customer", "caller", "client", "user",
            "speaker 0", "speaker 1", "speaker 00", "speaker 01", "a", "c",
        ):
            label = m.group(2).strip().lower()
            spk = names.setdefault(label, str(len(names)))
            stamp = m.group(1) or m.group(3)
            start = 0.0
            if stamp:
                parts = [int(x) for x in stamp.split(":")]
                start = parts[-1] + parts[-2] * 60 + (parts[0] * 3600 if len(parts) == 3 else 0)
            turns.append({"speaker": spk, "start": float(start), "end": float(start), "text": m.group(4).strip(), "label": label})
        elif turns:
            turns[-1]["text"] += " " + line
        else:
            turns.append({"speaker": "0", "start": 0.0, "end": 0.0, "text": line})
    return turns
