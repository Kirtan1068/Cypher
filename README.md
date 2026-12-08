<div align="center">

#  Cypher

### A real-time, voice-controlled AI assistant for your desktop

Talk to your computer in **English, Hindi or Hinglish**. Cypher understands you, takes action, remembers context, and talks back. Interrupt it mid-sentence and it stops and listens.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-2.5_Flash-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![Qt](https://img.shields.io/badge/PySide6-Qt-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![Status](https://img.shields.io/badge/Status-In_Development-f0883e?style=for-the-badge)

</div>

---

## 📑 Table of Contents

- [About](#-about)
- [Features](#-features)
- [How It Works](#-how-it-works)
- [Tech Stack](#-tech-stack)
- [Getting Started](#-getting-started)
- [Configuration](#-configuration)
- [Project Structure](#-project-structure)
- [Privacy](#-privacy)
- [Troubleshooting](#-troubleshooting)
- [Known Limitations](#-known-limitations)
- [Roadmap](#-roadmap)
- [Author](#-author)

---

## 💡 About

Cypher is a voice-first desktop assistant in the spirit of Jarvis or Alexa, built in Python. It listens through your microphone, works out what you want, runs the action on your computer (open an app, search the web, play music, manage files), and speaks the answer back.

It is built around an **event-driven conversation engine** rather than a simple record-then-respond loop, which is what makes natural behaviour like interruption possible.

---

## ✨ Features

- 🗣️ **Multilingual voice:** English, Hindi and Hinglish
- ⚡ **Interruption handling:** speak while Cypher is talking and it stops and listens
- 🧭 **5-state conversation engine:** `IDLE → ATTENTION → LISTENING → THINKING → SPEAKING`
- 👂 **Wake word:** say "cypher" to start; the session stays active for 30 seconds so you don't need to repeat it
- 🧠 **3-layer brain:** rule-based intent classification, then local reasoning, then Gemini only when needed
- 💾 **Long-term memory:** remembers facts across sessions using Mem0 and a local Qdrant vector store
- 🖱️ **System automation:** open apps, manage files, run web searches, control media and system settings
- 🔒 **Action sandboxing:** safer execution of system commands
- 🐾 **Mascot UI:** a lightweight PySide6 window that reflects Cypher's current state

---

## 🔄 How It Works

```mermaid
flowchart LR
    A[🎤 Mic<br/>16kHz mono] --> B[Silero VAD]
    B --> C[Speech-to-Text]
    C --> D{Wake word<br/>or active session?}
    D -- no --> X[Ignore]
    D -- yes --> E[🧠 Brain]
    E --> F[⚙️ Action Handler]
    F --> G[🔊 Edge TTS]
    G --> H[Speaker]
    H -. user interrupts .-> B
```

1. **Capture:** `sounddevice` streams 16 kHz mono audio into the conversation engine.
2. **Detect speech:** Silero VAD marks when you start and stop talking.
3. **Transcribe:** the audio is converted to text and a language is detected.
4. **Wake word check:** transcripts without "cypher" are ignored unless a session is already active.
5. **Think:** the brain decides how to respond (see below).
6. **Act:** the brain returns structured output (`reply`, `emotion`, `action`, `params`) and the action handler runs it.
7. **Speak:** Edge TTS says the reply while VAD keeps watching for interruptions.

### The 3-layer brain

| Layer | What it does | Speed |
| --- | --- | --- |
| **L1: Intent classifier** | Rule-based matching for common commands | Instant |
| **L2: Local reasoning** | Context handling, pronouns, cached answers | Fast |
| **L3: Gemini 2.5 Flash** | Open-ended understanding and conversation | Network call |

Gemini is only called when the first two layers can't handle a request. Calls are **rate-limited to 10 per hour** and **cached by hash**, which keeps API usage low.

---

## 🧰 Tech Stack

| Layer | Technology |
| --- | --- |
| Language & UI | Python 3.11, PySide6, qasync |
| Audio I/O | sounddevice (PortAudio), 16 kHz mono int16 PCM |
| Voice activity detection | Silero VAD (ONNX), energy-based fallback |
| Speech-to-Text | Google STT via SpeechRecognition (Faster-Whisper available as an option) |
| Text-to-Speech | Edge TTS (Chatterbox TTS optional) |
| LLM | Google Gemini 2.5 Flash |
| Memory | Mem0 + Qdrant (local mode) |
| Wake word | Custom keyword detection |
| Architecture | Event-driven, async, modular action handlers |

---

## 🚀 Getting Started

### Prerequisites

- **Windows** with a working microphone and speakers
- **Python 3.11**
- A **Google Gemini API key** ([get one from Google AI Studio](https://aistudio.google.com/app/apikey))
- An internet connection (used for speech recognition, Edge TTS and Gemini)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Kirtan1068/Cypher.git
cd Cypher

# 2. Create and activate a virtual environment
python -m venv cypher_env
cypher_env\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

### Set your API key

Create a file named `.env` in the project root:

```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

> ⚠️ Never commit your `.env` file. It is listed in `.gitignore`.

### Run

```bash
python src\main.py
```

The Cypher mascot window opens. Say **"Cypher"** followed by your request.

---

## ⚙️ Configuration

### Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `GOOGLE_API_KEY` | ✅ Yes | Gemini API key |
| `GEMINI_API_KEY` | No | Alternative name for the Gemini key |
| `HF_TOKEN` | No | HuggingFace token, only needed for Chatterbox TTS |

### Tuning speech detection

If Cypher cuts you off too early or waits too long, adjust `SPEECH_THRESHOLD` and `SILENCE_THRESHOLD` in `src/core/conversation_engine.py`.

### Optional components

- **Faster-Whisper:** a local alternative to Google STT (`src/senses/faster_whisper_stt.py`).
- **Chatterbox TTS:** higher-quality voice. Run `huggingface-cli login` and provide a token. Cypher falls back to Edge TTS automatically if it's unavailable.

---

## 📁 Project Structure

```text
Cypher/
├── src/
│   ├── main.py                  # Entry point (Qt + asyncio event loop)
│   ├── agent.py                 # Core agent and event handlers
│   ├── core/
│   │   └── conversation_engine.py   # State machine + audio loop
│   ├── brain/
│   │   ├── llm.py               # Gemini brain (3-layer pipeline)
│   │   ├── local.py             # Local reasoning layer
│   │   ├── memory.py            # Mem0 + Qdrant (singleton)
│   │   ├── action_mapper.py     # Action optimisation
│   │   └── response_templates.py
│   ├── senses/
│   │   ├── local_audio.py       # Mic / speaker I/O
│   │   ├── silero_vad.py        # Voice activity detection
│   │   ├── simple_vad.py        # Energy-based VAD fallback
│   │   ├── faster_whisper_stt.py
│   │   ├── chatterbox_tts.py
│   │   └── wake_word.py         # Keyword detection
│   ├── plugins/
│   │   └── free_plugins.py      # Google STT + Edge TTS
│   ├── tools/
│   │   ├── actions.py           # Action dispatcher
│   │   ├── web_actions.py       # Browser and search
│   │   ├── file_actions.py      # File operations
│   │   ├── media_actions.py     # Music and video control
│   │   ├── app_automation.py    # Application control
│   │   └── system_actions.py    # System commands
│   ├── policy/
│   │   └── intent.py            # Rule-based intent classifier
│   ├── intelligence/            # Context engine, knowledge base, file analysis
│   ├── security/                # Action sandboxing
│   └── ui/
│       ├── window.py            # PySide6 mascot window
│       └── styles_light.qss
├── requirements.txt
└── .env                         # Your API keys (not committed)
```

---

## 🔐 Privacy

- Audio capture and voice activity detection run **on your machine**.
- **Speech recognition uses Google's free STT API**, so your voice audio is sent to Google for transcription.
- **Gemini receives your text** when a request reaches the third layer.
- Memory is stored **locally** in a Qdrant database in your home directory (`~/.cypher/`).

---

## 🛠️ Troubleshooting

| Problem | Fix |
| --- | --- |
| **"No speech recognized" or empty transcripts** | The free Google STT API often misses short or quiet phrases. Speak clearly at normal volume, or tune the VAD thresholds. |
| **Qdrant "database locked" error** | Only one Cypher instance can use the local memory store at a time. Close any other running copy. |
| **`cublas64_12.dll` missing** | Faster-Whisper is trying to use the GPU. Cypher is set to CPU by default; the default Google STT doesn't need it. |
| **Chatterbox TTS fails to load** | It needs a HuggingFace login. Cypher falls back to Edge TTS automatically. |
| **`FutureWarning` about `google.generativeai`** | Cosmetic only. A migration to `google.genai` is planned. |
| **Embedding model not found** | Make sure Mem0 is configured with `models/text-embedding-005`. The older `text-embedding-004` has been removed from the Gemini API. |

---

## ⚠️ Known Limitations

- **Vision is currently disabled.** MediaPipe's vision features don't work on Python 3.11+, so they need Python 3.10 or lower.
- **Free STT is imperfect.** Accuracy depends on speaking clearly and on microphone quality.
- **Gemini calls are capped at 10 per hour** by design, to control usage.
- **Windows only** at the moment.

---

## 🗺️ Roadmap

- [x] Event-driven conversation engine with interruption detection
- [x] 3-layer brain with caching and rate limiting
- [x] Long-term memory (Mem0 + Qdrant)
- [x] System automation (apps, files, web, media)
- [ ] Migrate from `google.generativeai` to the `google.genai` SDK
- [ ] Re-enable vision support
- [ ] Improve speech recognition accuracy

---

## 👤 Author

**Kirtan Shah**

[![GitHub](https://img.shields.io/badge/GitHub-Kirtan1068-181717?style=flat-square&logo=github)](https://github.com/Kirtan1068)

---

<div align="center">

⭐ If you find Cypher interesting, consider giving the repo a star.

</div>
