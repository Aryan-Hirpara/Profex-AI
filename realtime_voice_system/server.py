import asyncio
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import edge_tts
import whisper
import tempfile
import os
from fastapi import UploadFile, File, Form

import ssl

print("Loading Whisper model...")
ssl._create_default_https_context = ssl._create_unverified_context
whisper_model = whisper.load_model("base")
print("Whisper ready.")
app = FastAPI(title="Professor AI Real-Time Voice Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────────────────────
# TOKEN-BASED STREAM CONTROL
# Every new /speak or /speak_doubt call bumps the token.
# The TTS generator checks the token on each chunk — mismatch
# means the generator silently aborts (hard stop).
# ──────────────────────────────────────────────────────────────
_current_stream_token: int = 0


def _next_token() -> int:
    global _current_stream_token
    _current_stream_token += 1
    return _current_stream_token


async def tts_chunk_generator(text: str, token: int):
    """Pure text → speech. No AI calls. Stops immediately on token mismatch."""
    if not text.strip():
        return
    try:
        communicate = edge_tts.Communicate(text, voice="en-US-AriaNeural")
        async for event in communicate.stream():
            if _current_stream_token != token:
                return          # Hard stop — a newer stream was requested
            if event["type"] == "audio":
                yield event["data"]
    except Exception as e:
        print(f"❌ TTS error (token={token}):", e)


# ──────────────────────────────────────────────────────────────
# COMMAND BUS
# Streamlit writes commands here (POST /command).
# The voice iframe polls (GET /command/poll) every 300 ms.
# The command is cleared after it is read — one-shot delivery.
# ──────────────────────────────────────────────────────────────
_pending_command: dict = {"type": None}


@app.post("/command")
async def set_command(body: dict):
    """Streamlit → voice iframe: queue one command."""
    global _pending_command
    _pending_command = body
    return JSONResponse({"status": "ok"})


@app.get("/command/poll")
async def poll_command():
    """Voice iframe polls this. Returns the pending command then clears it."""
    global _pending_command
    cmd = _pending_command.copy()
    _pending_command = {"type": None}   # clear after delivery
    return JSONResponse(cmd)


# ──────────────────────────────────────────────────────────────
# TTS ENDPOINTS
# ──────────────────────────────────────────────────────────────
@app.get("/speak")
async def speak(prompt: str):
    """Lecture paragraph TTS stream. Calling /speak auto-cancels any previous stream."""
    token = _next_token()
    return StreamingResponse(tts_chunk_generator(prompt, token), media_type="audio/mpeg")


@app.get("/speak_doubt")
async def speak_doubt(prompt: str):
    """Doubt-answer TTS stream. Same behaviour — auto-cancels lecture stream."""
    token = _next_token()
    return StreamingResponse(tts_chunk_generator(prompt, token), media_type="audio/mpeg")


# ──────────────────────────────────────────────────────────────
# HARD STOP ENDPOINT
# Bumps the token so the active TTS generator stops yielding.
# The browser must also call audio.pause() + src="" (done in
# index.html's hardStop() function, triggered by the command bus).
# ──────────────────────────────────────────────────────────────
@app.post("/stop")
async def stop_audio():
    _next_token()
    return JSONResponse({"status": "stopped", "token": _current_stream_token})


@app.get("/status")
async def status():
    return JSONResponse({"status": "ok", "token": _current_stream_token})


@app.post("/process_voice_doubt")
async def process_voice_doubt(
    audio: UploadFile = File(...),
    context_paragraph: str = Form("")
):
    import httpx, json as _json

    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = whisper_model.transcribe(tmp_path)
    finally:
        os.remove(tmp_path)
        
    transcript = result["text"].strip()
    if not transcript:
        return JSONResponse({"transcript": "", "answer": "I didn't hear anything. Let's continue."})

    prompt = f"""You are Professor AI — a helpful, patient AI tutor.

The professor was just explaining this:
\"\"\"{context_paragraph[:700]}\"\"\"

Student's question: {transcript}

Answer in 2-4 clear sentences, spoken naturally.
Do NOT use markdown, bullet points, or headers.
This will be read aloud immediately after you answer."""

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": "llama3",
                    "messages": [{"role": "system", "content": "You are Professor AI, a helpful AI tutor."}, 
                                 {"role": "user", "content": prompt}],
                    "stream": False,
                    "options": {"temperature": 0.5, "num_predict": 150},
                },
            )
            answer = resp.json()["message"]["content"].strip()
            return JSONResponse({"transcript": transcript, "answer": answer})
    except Exception as e:
        print(f"❌ process_voice_doubt error: {e}")
        return JSONResponse({"transcript": transcript, "answer": "I'm having trouble thinking right now. Let's continue."})


# ──────────────────────────────────────────────────────────────
# VOICE COMMAND PARSER
# Receives a voice transcript, calls Ollama to parse intent,
# returns a structured action JSON to the voice assistant browser.
# NO AI calls happen in TTS server context — this is intent-only.
# ──────────────────────────────────────────────────────────────
@app.post("/parse_command")
async def parse_command(body: dict):
    import httpx, re, json as _json

    transcript = body.get("transcript", "").strip()
    if not transcript:
        return JSONResponse({"action": "speak", "text": "I didn't hear anything."})

    prompt = f"""You are a voice command parser for Profex AI, an AI lecture system.

The student just said: "{transcript}"

Return ONLY a single valid JSON object matching one of these actions:

{{"action": "go_paragraph", "index": <integer 1-based>}}
{{"action": "repeat"}}
{{"action": "start"}}
{{"action": "stop"}}
{{"action": "resume"}}
{{"action": "next_slide"}}
{{"action": "prev_slide"}}
{{"action": "start_lecture"}}
{{"action": "doubt"}}
{{"action": "speak", "text": "<helpful 1-2 sentence answer>"}}

Rules:
- "repeat paragraph 3" or "go to paragraph 3" or "play paragraph 3" → go_paragraph index 3
- "repeat" / "say again" / "repeat this" → repeat
- "start from beginning" / "restart" → start
- "stop" / "pause" / "quiet" → stop
- "continue" / "resume" / "carry on" → resume
- "next slide" / "go forward" / "move ahead" → next_slide
- "previous slide" / "go back" / "last slide" → prev_slide
- "start lecture" / "begin lecture" / "play lecture" → start_lecture
- "i have a doubt" / "i have a question" / "ask doubt" → doubt
- any other question or statement → speak with a short helpful answer

Return ONLY the JSON. No explanation."""

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": "llama3",
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 120},
                },
            )
            content = resp.json()["message"]["content"].strip()
            match = re.search(r"\{[^{}]+\}", content, re.DOTALL)
            if match:
                return JSONResponse(_json.loads(match.group()))
    except Exception as e:
        print(f"❌ parse_command error: {e}")

    return JSONResponse({"action": "speak", "text": "Sorry, I didn't understand. Please try again."})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)