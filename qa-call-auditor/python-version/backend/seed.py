"""Demo data so the tool can be explored before API keys are added."""
import random

from . import db, documents, pipeline

SOP = """POST DELIVERY - WRONG PRODUCT RECEIVED (v1.0)
1. Greet: "Namaskar, Snapdeal se <name> baat kar rahe hain". Confirm you are speaking to the registered customer.
2. Verify the order: confirm order ID / suborder, product name and registered mobile number before sharing any details.
3. Probe: ask what product was received vs what was ordered. Ask if the package seal was intact.
4. Apologise for the inconvenience.
5. Return/Replacement: explain the customer must share images of the product, packaging, invoice, filled form and an ID proof by replying to the email sent from Snapdeal.
6. Confirm the customer's registered email ID and tell them to check spam if the mail is not received.
7. TAT: refund is processed within 5-7 working days after documents are verified; replacement ships within 7 working days.
8. Payment mode: for prepaid orders refund goes to the source account; for COD orders ask for refund preference (bank / Snapdeal credit).
9. Raise the ticket with disposition "Post Delivery > Wrong Product > Documents Pending".
10. Summarise and offer further assistance. Close with the standard closing: "Snapdeal ko call karne ke liye dhanyavaad".
Do not promise instant refunds. Do not share personal details of the seller."""

TRANSCRIPT = [
    ("0", 2, "नमस्कार स्नैपडील से ईशा बात कर रही हूँ। राजेश जी से बात हो रही है?"),
    ("1", 7, "हाँ बात हो रही है।"),
    ("0", 9, "सर आपने स्नैपडील से ऑर्डर प्लेस किया था, रिटर्न रिक्वेस्ट आपने रेज़ की है। आपको डिफरेंट प्रोडक्ट रिसीव हुआ है?"),
    ("1", 18, "हाँ, मैंने कुछ और मंगवाया था और कुछ और आ गया। पैकेट खोला तो दूसरा आइटम था।"),
    ("0", 27, "सॉरी सर आपको इस वजह से परेशानी हुई। इसके लिए आपको प्रोडक्ट की इमेज, पैकेजिंग, इनवॉइस, एक फॉर्म और आईडी प्रूफ शेयर करना होगा।"),
    ("1", 40, "ये सब कहाँ भेजना है?"),
    ("0", 43, "सर हम आपको एक ईमेल भेजेंगे, उसी पर रिप्लाई करके आपको ये डॉक्युमेंट्स भेजने हैं। आपकी ईमेल आईडी बता दीजिए।"),
    ("1", 52, "एक मिनट, दोस्त से पूछ के बताता हूँ... rajesh.k84@gmail.com"),
    ("0", 66, "जी सर नोट कर लिया। डॉक्युमेंट्स मिलने के बाद आपकी रिक्वेस्ट आगे प्रोसेस कर दी जाएगी।"),
    ("1", 74, "रिफंड कब तक आएगा?"),
    ("0", 77, "सर डॉक्युमेंट्स शेयर होने के बाद टीम अपडेट कर देगी।"),
    ("1", 82, "ठीक है।"),
]


def _fake_audit(params, quality):
    res = []
    for p in params:
        r = random.random()
        if p["fatal"]:
            result = "met" if r < 0.96 else "not_met"
        elif r < quality:
            result = "met"
        elif r < quality + 0.15:
            result = "partial"
        elif p["na_allowed"] and r > 0.93:
            result = "na"
        else:
            result = "not_met"
        res.append({
            "param_id": p["id"], "result": result, "score": p["max_score"] / 2,
            "observation": {
                "met": f"Advisor handled '{p['parameter']}' as expected.",
                "partial": f"Advisor partly covered '{p['parameter']}' but missed some required points.",
                "not_met": f"Advisor did not do '{p['parameter']}' as required by the SOP.",
                "na": "Not applicable for this call.",
            }[result],
            "evidence_quote": TRANSCRIPT[min(len(TRANSCRIPT) - 1, int(r * 12))][2][:70] if result != "na" else "",
            "evidence_time": f"00:{TRANSCRIPT[min(len(TRANSCRIPT) - 1, int(r * 12))][1]:02d}" if result != "na" else "",
            "sop_reference": "SOP: Post Delivery > Wrong Product > Expected Actions (v1.0)",
        })
    return res


def load():
    random.seed(7)
    if db.one("SELECT id FROM processes WHERE name='Wrong Product Received (Demo)'"):
        return {"ok": True, "message": "Demo data already loaded"}
    pid = db.insert("processes", {
        "name": "Wrong Product Received (Demo)", "lob": "IB Vernac", "description": "Post delivery wrong product complaints",
        "sop_text": SOP, "sop_files": [{"name": "Wrong_Product_SOP_v1.txt", "chars": len(SOP), "uploaded_at": db.now()}],
        "scorecard": [dict(r) for r in []], "keyterms": "Snapdeal, invoice, suborder, refund",
        "created_at": db.now(), "updated_at": db.now(),
    })
    params = documents.parse_scorecard(documents.scorecard_template())
    db.update("processes", pid, {"scorecard": params})
    process = db.one("SELECT * FROM processes WHERE id=?", (pid,))
    advisors = [("Isha", "Neha TL"), ("Rahul", "Neha TL"), ("Pooja", "Amit TL"), ("Sameer", "Amit TL"), ("Kavya", "Neha TL")]
    drivers = [("Wrong Product Received", "Different item delivered", "Seller/Product"),
               ("Wrong Product Received", "Wrong size/colour", "Seller/Product"),
               ("Refund Status", "Refund TAT breached", "Process"),
               ("Return Pickup", "Pickup not attempted", "Logistics")]
    for i in range(18):
        adv, tl = advisors[i % len(advisors)]
        day = 1 + (i % 9)
        cid = db.insert("calls", {
            "call_id": str(788202835000 + i * 37), "process_id": pid, "advisor": adv, "team_lead": tl,
            "case_id": f"CS{4410 + i}", "suborder": f"{6624000 + i * 11}", "call_datetime": f"2026-10-{day:02d} {10 + i % 8}:{(i * 7) % 60:02d}",
            "call_type": "Voice", "audio_name": "", "language": "hi-IN", "duration": 84,
            "transcript": [{"speaker": s, "start": float(t), "end": float(t + 4), "text": x} for s, t, x in TRANSCRIPT],
            "status": "Auditing", "created_at": db.now(),
        })
        d = drivers[i % len(drivers)]
        quality = [0.82, 0.6, 0.72, 0.5, 0.9][i % 5]
        result = {
            "advisor_speaker_id": "0",
            "call_summary": "The customer received the wrong product and raised a return request. The advisor explained that the customer must share product images, packaging, invoice, a filled form and ID proof by replying to the email that will be sent. The customer shared their email address and the advisor said the request will be processed once documents are received.",
            "customer_intent": "Get a refund for a wrongly delivered product",
            "call_driver": d[0], "sub_driver": d[1],
            "customer_behaviour": "Calm, cooperative, confirmed receiving a different product, checked with a friend for email, asked about refund timeline",
            "advisor_behaviour": "Repeated order and issue details, apologised, explained required documents, collected email ID, explained email process",
            "advisor_strengths": ["Clear explanation of documents required", "Polite tone throughout"],
            "advisor_gaps": ["Did not share refund TAT (5-7 working days) when asked", "No verification of order ID / registered mobile",
                             "Missed standard closing script"][: 1 + i % 3],
            "coaching_tips": ["When the customer asks about refund timeline, always quote the SOP TAT: 5-7 working days after verification.",
                              "Verify suborder ID and registered mobile before discussing order details.",
                              "End every call with the standard Snapdeal closing line."],
            "customer_sentiment_start": "neutral", "customer_sentiment_end": ["neutral", "positive", "negative"][i % 3],
            "resolution_status": ["partially_resolved", "resolved", "unresolved"][i % 3],
            "root_cause_category": d[2], "root_cause_detail": "Seller shipped a different SKU than ordered" if d[2] == "Seller/Product" else "Customer not informed of correct TAT",
            "repeat_call_risk": ["high", "medium", "low"][i % 3],
            "compliance_flags": ["Refund timeline not communicated - likely repeat call"] if i % 4 == 0 else [],
            "parameters": _fake_audit(params, quality),
            "sop_steps": [
                {"step": "Greet with brand and own name", "status": "followed", "note": "Done at 00:02"},
                {"step": "Verify order ID and registered mobile", "status": "not_followed" if i % 2 else "followed", "note": "Only name confirmed"},
                {"step": "Probe what was received vs ordered", "status": "followed", "note": ""},
                {"step": "Apologise for inconvenience", "status": "followed", "note": "00:27"},
                {"step": "Explain documents to be shared on email", "status": "followed", "note": "00:27"},
                {"step": "Confirm email ID", "status": "followed", "note": "00:52"},
                {"step": "Share refund/replacement TAT", "status": "not_followed", "note": "Said team will update"},
                {"step": "Check payment mode for refund", "status": "na", "note": "Prepaid order"},
                {"step": "Standard closing", "status": "not_followed" if i % 3 else "followed", "note": ""},
            ],
        }
        pipeline.apply_audit(cid, process, result)
        if i % 3 == 0:
            c = db.one("SELECT * FROM calls WHERE id=?", (cid,))
            first = c["audit"]["parameters"][1]
            flip = "not_met" if first["result"] == "met" else "met"
            ov = {first["param_id"]: {"result": flip, "score": 0, "comment": "QA calibration: AI decision corrected after listening to the call"}} if i % 2 == 0 else {}
            c["overrides"] = ov
            s = pipeline.recompute(c)
            db.update("calls", cid, {"overrides": ov, "final_score": s["score"], "fatal": int(s["fatal"]),
                                      "status": "Reviewed", "reviewer": "Harshith", "reviewed_at": db.now(),
                                      "review_comments": "Calibrated with AI audit."})
    return {"ok": True, "message": "Demo data loaded: 1 process, 18 audited calls"}
