# 🏥 MediTranslate Real-Time Medical Translation

> **Breaking language barriers between doctors and patients  live, in the clinic.**

MediTranslate is a full stack web application that enables real-time, bidirectional voice translation between a doctor and patient speaking different languages. It uses AI-powered speech recognition, translation, and text-to-speech (with optional talking-avatar video)  all in a clean, responsive interface.

---

## 🎬 Demo

### Live Session
https://github.com/Samra-younas/MediBridge/blob/main/demo_live.mp4

### Screenshots

![MediTranslate Screenshot 1](2.jpg)

![MediTranslate Screenshot 2](3.jpg)
---

## ✨ Features

| Feature | Description |
|---|---|
| 🎙️ **Live Voice Input** | Record speech from Doctor or Patient side |
| 🔍 **Auto Speaker Detection** | Whisper detects which language was spoken and assigns the speaker automatically |
| 🌐 **AI Translation** | Claude (Anthropic) translates between any two languages |
| 🔊 **Text-to-Speech** | Audio playback of translated text via gTTS |
| 🤖 **Talking Avatar** *(optional)* | AvatarTalk API generates a lip-synced video of the translation |
| 📋 **SOAP Note Generator** | One-click medical report generation from the full conversation transcript |
| 🔁 **Real-Time Sync** | WebSocket rooms keep both sides of a consultation in sync |
| 🌍 **Multi-Language** | English, Urdu, Arabic, Hindi, French, German, Spanish, and 15+ more |

---

## 🛠️ Tech Stack

### Frontend
- ⚛️ React + TypeScript
- 💨 Tailwind CSS
- ⚡ Vite

### Backend
- 🐍 FastAPI (Python)
- 🎤 OpenAI Whisper : Speech-to-Text
- 🧠 Anthropic Claude (`claude-haiku-4-5`)  Translation + SOAP Notes
- 🔊 gTTS :Text-to-Speech fallback
- 🤖 AvatarTalk API : Talking avatar video *(optional)*
- 🔌 WebSockets : Real-time room sync

---

## 📁 Project Structure

```
working_meditranslator/
├── meditranslate/
│   ├── backend/
│   │   ├── app.py              # FastAPI app — all routes & logic
│   │   ├── requirements.txt    # Python dependencies
│   │   └── test.py
│   ├── src/                    # React source
│   ├── public/
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── .env.example                # Environment variable template
├── demo_live.mp4               # Demo recording
├── avatar_test.mp4             # Avatar feature demo
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Node.js `v18+`
- Python `3.10+`
- API keys for OpenAI, Anthropic *(required)*, AvatarTalk *(optional)*

---

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/working_meditranslator.git
cd working_meditranslator
```

---

### 2. Backend Setup

```bash
cd meditranslate/backend

# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### Configure Environment Variables

Copy the example and fill in your keys:

```bash
cp .env.example .env
```

```env
ANTHROPIC_API_KEY=your_anthropic_key_here
OPENAI_API_KEY=your_openai_key_here
AVATARTALK_API_KEY=your_avatartalk_key_here   # optional
```

#### Start the Backend

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

Backend will be live at: `http://localhost:8000`

---

### 3. Frontend Setup

```bash
# From project root
cd working_meditranslator

npm install
npm run dev
```

Frontend will be live at: `http://localhost:5173`

---

## 🔌 API Reference

### `POST /translate`
Transcribes audio, detects speaker, translates, and returns audio/video.

**Request Body:**
```json
{
  "audio_base64": "<base64-encoded audio>",
  "source_lang_code": "en",
  "source_lang_name": "English",
  "target_lang_code": "ur",
  "target_lang_name": "Urdu",
  "room_id": "room_abc123",
  "speaker": "Doctor"
}
```

**Response:**
```json
{
  "transcript": "Original spoken text",
  "translation": "Translated text",
  "audio_base64": "<base64 mp3>",
  "video_url": "https://...",
  "detected_speaker": "Doctor"
}
```

---

### `POST /generate-report`
Generates a SOAP medical note from the full session transcript.

**Request Body:**
```json
{
  "transcript": "Full conversation...",
  "doctor_language": "English",
  "patient_language": "Urdu"
}
```

**Response:**
```json
{
  "html": "<h2>SOAP Note</h2>..."
}
```

---

### `WebSocket /ws/{room_id}`
Connects a client to a real-time translation room.

---

## 🌍 Supported Languages

| Language | Code | AvatarTalk |
|---|---|---|
| English | `en` | ✅ |
| Arabic | `ar` | ✅ |
| French | `fr` | ✅ |
| German | `de` | ✅ |
| Spanish | `es` | ✅ |
| Hindi | `hi` | ✅ |
| Urdu | `ur` | ❌ (gTTS) |
| Chinese | `zh` | ✅ |
| Japanese | `ja` | ✅ |
| Korean | `ko` | ✅ |
| Turkish | `tr` | ✅ |
| Russian | `ru` | ✅ |
| Portuguese | `pt` | ✅ |
| Italian | `it` | ✅ |
| Dutch | `nl` | ✅ |

---

## 📋 SOAP Note Generator

At the end of a consultation, click **Generate Report** to produce a structured clinical note with:

- **Subjective** — Patient's reported symptoms
- **Objective** — Examination findings
- **Assessment** — Working diagnosis
- **Plan** — Medications, investigations, follow-up

The note is generated entirely from the conversation transcript — no hallucination, no invented values.

---

## 🤝 Contributing

Pull requests are welcome! For major changes, please open an issue first.

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-feature`
3. Commit: `git commit -m "Add your feature"`
4. Push: `git push origin feature/your-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the terms of the [LICENSE](./LICENSE) file.

---

## 👤 Author

Built with ❤️ for better healthcare communication.

---

> ⚠️ **Disclaimer:** MediTranslate is an AI-assisted tool and is not a substitute for a certified medical interpreter. Always verify critical medical information with a qualified human interpreter when lives are at stake.
