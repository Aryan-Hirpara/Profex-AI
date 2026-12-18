# Profex AI — Personal AI Tutor

Profex AI is a local AI-powered slide tutor built with **Streamlit**, **Ollama (`llama3`)**, **FastAPI**, **OpenAI Whisper**, and **edge-tts**. Upload a PowerPoint or PDF presentation, generate slide-by-slide lecture breakdowns, listen paragraph-by-paragraph with real-time TTS, and interrupt at any moment to ask text or voice doubts.

## Features

- **Slide Extraction**: Extracts text slide-by-slide / page-by-page from `.pptx`, `.ppt`, and `.pdf` files (`core/extractor.py`).
- **Local LLM Explanations**: Streams slide breakdowns and doubt answers via local Ollama `llama3` (`core/tutor.py`).
- **Paragraph-by-Paragraph Voice Lecture**: Streams TTS audio (`en-US-AriaNeural` via `edge-tts`) through a FastAPI command bus (`realtime_voice_system/server.py` + `realtime_voice_system/index.html`) so only one audio stream plays at a time.
- **Doubt Interruption & Resume**: Asking a doubt immediately halts playback, answers using the interrupted paragraph as context, speaks the answer, and resumes from the same paragraph.
- **Voice Assistant Orb**: Browser speech recognition and Whisper (`base`) transcription for voice commands and voice doubts (`realtime_voice_system/voice_assistant.html`).
- **Session History**: Logs sessions and interactions locally in SQLite (`core/database.py`).

## Project Structure

```text
.
├── app.py                              # Streamlit frontend & lecture/doubt orchestration
├── core/
│   ├── database.py                     # SQLite session & interaction persistence
│   ├── extractor.py                    # PDF / PPTX text extraction
│   ├── resources.py                    # Topic-based learning resource links
│   ├── tutor.py                        # Ollama llama3 prompt builders & streaming client
│   └── voice_server.py                 # Legacy HTTP audio stream helper
├── realtime_voice_system/
│   ├── server.py                       # FastAPI TTS, Whisper transcription & command bus
│   ├── index.html                      # Audio engine UI & polling loop
│   └── voice_assistant.html            # Siri-style voice command orb
└── requirements.txt
```

## Prerequisites

- **Python 3.10+**
- **Ollama** installed and running with the `llama3` model pulled:
  ```bash
  ollama pull llama3
  ```
- **ffmpeg** installed on your system (required by `openai-whisper` for audio decoding).

## Setup & Running Locally

1. Create and activate a virtual environment, then install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Start the FastAPI voice server (port `8000`):
   ```bash
   cd realtime_voice_system
   uvicorn server:app --host 0.0.0.0 --port 8000
   ```

3. In another terminal, start the Streamlit app (port `8501`):
   ```bash
   streamlit run app.py
   ```

4. Open http://localhost:8501 in your browser.
