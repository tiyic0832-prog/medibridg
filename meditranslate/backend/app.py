from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from anthropic import Anthropic
from gtts import gTTS
from openai import OpenAI
from dotenv import load_dotenv
from typing import Dict, List, Optional
import os, tempfile, base64, requests
from datetime import date as dt_date

load_dotenv()

# ── API Clients ──────────────────────────────────────────
_anthropic_key    = os.getenv("ANTHROPIC_API_KEY")
_openai_key       = os.getenv("OPENAI_API_KEY")
_avatartalk_key   = os.getenv("AVATARTALK_API_KEY")

anthropic_client = Anthropic(api_key=_anthropic_key) if _anthropic_key else None
openai_client    = OpenAI(api_key=_openai_key)        if _openai_key    else None

if not _anthropic_key:  print("[WARN] ❌ ANTHROPIC_API_KEY missing!")
else:                   print("[INFO] ✅ Anthropic client ready")
if not _openai_key:     print("[WARN] ❌ OPENAI_API_KEY missing!")
else:                   print("[INFO] ✅ OpenAI client ready")
if not _avatartalk_key: print("[WARN] ❌ AVATARTALK_API_KEY missing — will fallback to gTTS!")
else:                   print("[INFO] ✅ AvatarTalk client ready")

# ── App Setup ────────────────────────────────────────────
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

rooms: Dict[str, List[WebSocket]] = {}

# ── AvatarTalk supported languages ──────────────────────
AVATARTALK_LANGS = {'en','es','ar','hi','fr','de','zh','ja','ko','tr','ru','pt','it','nl','pl','cs','hu'}

# ── Pydantic Models ──────────────────────────────────────
class TranslateRequest(BaseModel):
    audio_base64: str
    source_lang_code: str
    source_lang_name: str
    target_lang_code: str
    target_lang_name: str
    room_id: str
    speaker: str = "Doctor"

class ReportRequest(BaseModel):
    transcript: str
    doctor_language: str
    patient_language: str

# ── STT ──────────────────────────────────────────────────
def transcribe_with_lang(file_path, language):
    if not openai_client:
        return None, -999
    try:
        with open(file_path, "rb") as f:
            result = openai_client.audio.transcriptions.create(
                model="whisper-1", file=f, language=language,
                response_format="verbose_json"
            )
        text = result.text.strip()
        segments = getattr(result, 'segments', [])
        logprob = segments[0].avg_logprob if segments else -1.0
        print(f"[STT] lang={language} | logprob={logprob:.3f} | text='{text}'")
        return (text if text else None), logprob
    except Exception as e:
        print(f"[STT] ❌ lang={language} error: {e}")
        return None, -999

def transcribe_audio(file_path, doctor_lang, patient_lang):
    NEEDS_DOUBLE = {'ur', 'hi'}
    doc = doctor_lang.lower()
    pat = patient_lang.lower()

    if doc in NEEDS_DOUBLE or pat in NEEDS_DOUBLE:
        print(f"[STT] Double call: doctor={doc} vs patient={pat}")
        doc_text, doc_score = transcribe_with_lang(file_path, doc)
        pat_text, pat_score = transcribe_with_lang(file_path, pat)
        if doc_score >= pat_score:
            return doc_text, "Doctor"
        else:
            return pat_text, "Patient"
    else:
        try:
            with open(file_path, "rb") as f:
                result = openai_client.audio.transcriptions.create(
                    model="whisper-1", file=f, response_format="verbose_json"
                )
            text     = result.text.strip()
            detected = (getattr(result, 'language', '') or '').lower()
            LANG_MAP = {
                "english":"en","urdu":"ur","arabic":"ar","french":"fr",
                "german":"de","spanish":"es","chinese":"zh","korean":"ko",
                "japanese":"ja","hindi":"hi","turkish":"tr","russian":"ru",
                "portuguese":"pt","italian":"it","dutch":"nl",
            }
            detected_iso = LANG_MAP.get(detected, detected)
            speaker = "Patient" if detected_iso == pat else "Doctor"
            print(f"[STT] ✅ detected={detected_iso} text='{text}' → {speaker}")
            return (text if text else None), speaker
        except Exception as e:
            print(f"[STT] ❌ Error: {e}")
            return None, "Doctor"

# ── Translation ──────────────────────────────────────────
def translate_text(text, source_lang, target_lang):
    if not anthropic_client:
        return None
    try:
        message = anthropic_client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=500,
            messages=[{"role": "user", "content":
            f"Translate this text from {source_lang} to {target_lang}. Return ONLY the translation. No explanations, no notes, no comments.\nText: {text}"
}]
        )
        translation = message.content[0].text.strip()
        print(f"[TRANSLATE] ✅ '{translation}'")
        return translation
    except Exception as e:
        print(f"[TRANSLATE] ❌ {e}")
        return None

# ── AvatarTalk Video ─────────────────────────────────────
def generate_avatar_video(text: str, lang_code: str) -> Optional[str]:
    if not _avatartalk_key:
        return None
    if lang_code.lower() not in AVATARTALK_LANGS:
        print(f"[AVATAR] Language '{lang_code}' not supported — fallback to gTTS")
        return None

    print(f"[AVATAR] Generating video | lang={lang_code}")
    try:
        res = requests.post(
            "https://api.avatartalk.ai/inference",
            headers={
                "Authorization": f"Bearer {_avatartalk_key}",
                "Content-Type": "application/json"
            },
            json={
                "text": text,
                "avatar": "european_woman",
                "emotion": "neutral",
                "language": lang_code.lower()
            },
            timeout=30
        )
        data = res.json()
        mp4_url = data.get("mp4_url")
        if mp4_url:
            print(f"[AVATAR] ✅ Video ready: {mp4_url}")
            return mp4_url
        else:
            print(f"[AVATAR] ❌ No mp4_url: {data}")
            return None
    except Exception as e:
        print(f"[AVATAR] ❌ Error: {e}")
        return None

# ── gTTS fallback ────────────────────────────────────────
def text_to_speech(text, language):
    print(f"[TTS] gTTS fallback | lang={language}")
    try:
        tts = gTTS(text=text, lang=language, slow=False)
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tmp.close()
        tts.save(tmp.name)
        with open(tmp.name, "rb") as f:
            audio_b64 = base64.b64encode(f.read()).decode("utf-8")
        try: os.unlink(tmp.name)
        except: pass
        print(f"[TTS] ✅ Done: {len(audio_b64)} chars")
        return audio_b64
    except Exception as e:
        print(f"[TTS] ❌ Error: {e}")
        return None

# ── Routes ───────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "status": "MediTranslate Running",
        "openai": bool(_openai_key),
        "anthropic": bool(_anthropic_key),
        "avatartalk": bool(_avatartalk_key)
    }

@app.websocket("/ws/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str):
    await websocket.accept()
    rooms.setdefault(room_id, []).append(websocket)
    print(f"[WS] ✅ Connected: room={room_id}")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        rooms[room_id].remove(websocket)

# ── Main Translate Route ─────────────────────────────────
@app.post("/translate")
async def translate(req: TranslateRequest):
    print(f"\n{'='*50}")
    print(f"[REQUEST] {req.source_lang_name}({req.source_lang_code}) ↔ {req.target_lang_name}({req.target_lang_code})")

    try:
        audio_data = base64.b64decode(req.audio_base64)
        print(f"[REQUEST] Audio size: {len(audio_data)} bytes")
    except:
        return {"error": "Invalid audio data"}

    tmp = tempfile.NamedTemporaryFile(suffix=".webm", delete=False)
    tmp.write(audio_data)
    tmp.close()

    transcript, speaker = transcribe_audio(tmp.name, req.source_lang_code, req.target_lang_code)
    os.unlink(tmp.name)

    if not transcript:
        return {"error": "No speech detected"}

    # Block hallucinations
    bad = ['thank you for watching', 'thanks for watching', '시청', 'ご視聴', '谢谢', 'subscribe']
    if any(b in transcript.lower() for b in bad):
        print(f"[BLOCK] Hallucination: '{transcript}'")
        return {"error": "No speech detected"}

    # Block wrong language
    doc = req.source_lang_code.lower()
    pat = req.target_lang_code.lower()
    NEEDS_DOUBLE = {'ur', 'hi'}
    if doc not in NEEDS_DOUBLE and pat not in NEEDS_DOUBLE:
        allowed = [doc, pat]
        # Get detected lang from transcript text
        try:
            from langdetect import detect
            detected_iso = detect(transcript)
            if detected_iso and detected_iso not in allowed:
                print(f"[BLOCK] Wrong lang '{detected_iso}' not in {allowed}")
                return {"error": "No speech detected"}
        except:
            pass

    if speaker == "Patient":
        source_name = req.target_lang_name
        target_name = req.source_lang_name
        target_code = req.source_lang_code
    else:
        source_name = req.source_lang_name
        target_name = req.target_lang_name
        target_code = req.target_lang_code

    translation = translate_text(transcript, source_name, target_name)
    if not translation:
        return {"error": "Translation failed"}

    # Try AvatarTalk first — fallback to gTTS
    video_url = generate_avatar_video(translation, target_code)
    audio_b64 = None
    if not video_url:
        audio_b64 = text_to_speech(translation, target_code)

    print(f"[RESULT] {speaker}: '{transcript}' → '{translation}'")
    print(f"{'='*50}\n")

    return {
        "transcript": transcript,
        "translation": translation,
        "audio_base64": audio_b64,      # used if no video
        "video_url": video_url,          # used if AvatarTalk worked
        "detected_speaker": speaker
    }

# ── SOAP Report ──────────────────────────────────────────
SOAP_NOTE_PROMPT = """
You are an expert medical scribe. Generate a professional SOAP Note from the provided doctor-patient conversation transcript.

## RULES
1. Extract ONLY information explicitly stated in the conversation — no assumptions, no inference
2. Return clean HTML only — no markdown, no preamble, no explanation
3. Use standard clinical abbreviations (c/o, h/o, Hx, Rx, Dx, etc.)
4. Use NARRATIVE PARAGRAPH format — not bullet points
5. If a section has no information from the transcript, write: <p><em>Not documented.</em></p>
6. Do not invent vital signs, lab values, or diagnoses not mentioned
7. Date = today's date unless stated otherwise in transcript

## OUTPUT FORMAT

<h2>SOAP Note</h2>
<p><strong>Date:</strong> {date}<br>
<strong>Chief Complaint:</strong> [Primary reason for visit]</p>

<h3>Subjective</h3>
<p>[Patient history in narrative]</p>

<h3>Objective</h3>
<p>[Physical exam findings]</p>
<p><strong>Investigations:</strong> [Labs, imaging, or tests]</p>

<h3>Assessment</h3>
<p>[Primary diagnosis or working diagnosis]</p>

<h3>Plan</h3>
<p><strong>Medications:</strong> [Medications prescribed]</p>
<p><strong>Investigations Ordered:</strong> [Tests ordered]</p>
<p><strong>Referrals:</strong> [Specialist referrals]</p>
<p><strong>Lifestyle & Instructions:</strong> [Patient instructions]</p>
<p><strong>Follow-up:</strong> [When to return]</p>
<p><strong>Education:</strong> Diagnosis and treatment explained to patient.</p>
<p><strong>Disposition:</strong> [Discharged / admitted / referred]</p>

---
Transcript:
{transcript_text}
"""

@app.post("/generate-report")
async def generate_report(req: ReportRequest):
    print(f"\n[REPORT] Generating SOAP note...")
    if not anthropic_client:
        return {"error": "Anthropic API not configured"}
    if not req.transcript.strip():
        return {"error": "Empty transcript"}

    today  = dt_date.today().strftime("%B %d, %Y")
    prompt = SOAP_NOTE_PROMPT.replace("{date}", today).replace("{transcript_text}", req.transcript)

    try:
        message = anthropic_client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )
        html = message.content[0].text.strip()
        print(f"[REPORT] ✅ Generated ({len(html)} chars)")
        return {"html": html}
    except Exception as e:
        print(f"[REPORT] ❌ Error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)