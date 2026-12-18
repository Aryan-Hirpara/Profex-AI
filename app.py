"""
app.py – Profex AI: Personal AI Tutor
Powered by Ollama (100% LOCAL, FREE, No API key needed)
Paragraph-based lecture + reliable doubt interruption system.
"""

import os
import time
import json
import requests
import streamlit as st

from core.extractor import extract_text
from core.database import init_db, create_session, log_interaction
from core.tutor import (
    build_full_lecture_prompt, stream_response,
    is_ollama_running, SYSTEM_PROMPT
)
from core.resources import build_resources
import streamlit.components.v1 as components

# ──────────────────────────────────────────────────────────────
# Page Config
# ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Profex AI – Personal AI Tutor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────
# Load voice engine (sidebar — always present, persists across reruns)
# ──────────────────────────────────────────────────────────────
with st.sidebar:
    components.html(open("realtime_voice_system/index.html").read(), height=350)
    # Load the Siri-like voice assistant
    components.html(open("realtime_voice_system/voice_assistant.html").read(), height=120)

# ──────────────────────────────────────────────────────────────
# CSS
# ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --bg-primary:   #0d0f1a;
    --bg-secondary: #12162b;
    --bg-card:      #1a1f38;
    --bg-input:     #1e2340;
    --accent:       #6c63ff;
    --accent-glow:  rgba(108,99,255,0.25);
    --accent2:      #00d4aa;
    --amber:        #f59e0b;
    --text-primary: #f0f2ff;
    --text-muted:   #8b91b8;
    --border:       #2a3060;
    --chat-ai-bg:   #1a2040;
    --radius:       14px;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
    color: var(--text-primary) !important;
    background-color: var(--bg-primary) !important;
}
.block-container { padding: 1.5rem 2rem 3rem; max-width: 1400px; }

[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text-primary) !important; }

.profex-header {
    background: linear-gradient(135deg, #1a1f3d 0%, #0f1228 60%, #1a0f3d 100%);
    border: 1px solid var(--border); border-radius: var(--radius);
    padding: 2rem 2.5rem; margin-bottom: 1.5rem;
    position: relative; overflow: hidden;
}
.profex-header::before {
    content: ""; position: absolute; top: -60%; right: -10%;
    width: 400px; height: 400px;
    background: radial-gradient(circle, rgba(108,99,255,0.18) 0%, transparent 70%);
    pointer-events: none;
}
.profex-title {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 2.6rem !important; font-weight: 700 !important;
    background: linear-gradient(90deg, #6c63ff, #00d4aa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin: 0 !important; line-height: 1.2;
}
.profex-subtitle { color: var(--text-muted) !important; font-size: 1rem; margin-top: 0.4rem; }

.card {
    background: var(--bg-card); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 1.4rem 1.6rem;
    margin-bottom: 1rem; transition: box-shadow .25s;
}
.card:hover { box-shadow: 0 0 20px var(--accent-glow); }

.doubt-panel {
    background: linear-gradient(135deg, #1e1a08 0%, #221f0a 100%);
    border: 1px solid #92400e; border-left: 4px solid var(--amber);
    border-radius: 12px; padding: 1.4rem 1.6rem;
    margin-bottom: 1rem; animation: slideIn .25s ease;
}

.slide-content-box {
    background: var(--bg-input); border: 1px solid var(--border);
    border-left: 4px solid var(--accent2); border-radius: 8px;
    padding: 1.5rem; font-size: 1.05rem; line-height: 1.6;
    margin-bottom: 1.5rem; white-space: pre-wrap;
}

.section-label {
    font-size: .75rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: .1em; color: var(--text-muted); margin-bottom: .5rem;
}

.chat-bubble {
    padding: .85rem 1.1rem; border-radius: 12px; line-height: 1.65;
    font-size: .95rem; animation: slideIn .25s ease;
}
@keyframes slideIn {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}
.chat-bubble.ai { background: var(--chat-ai-bg); border: 1px solid var(--border); }
.bubble-role { font-size: .72rem; font-weight: 600; text-transform: uppercase; letter-spacing: .08em; margin-bottom: .35rem; }
.bubble-role.ai    { color: var(--accent2); }
.bubble-role.doubt { color: var(--amber); }

.stButton > button {
    background: linear-gradient(135deg, #6c63ff, #5046e0) !important;
    color: #fff !important; border: none !important;
    border-radius: 10px !important; font-weight: 600 !important;
    padding: .55rem 1.4rem !important; transition: all .2s !important;
    font-size: .92rem !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #7d75ff, #6355ef) !important;
    box-shadow: 0 4px 16px var(--accent-glow) !important;
    transform: translateY(-1px);
}
.btn-secondary > button {
    background: var(--bg-input) !important; border: 1px solid var(--border) !important;
}
.btn-secondary > button:hover {
    background: var(--chat-ai-bg) !important; border-color: var(--accent) !important;
    box-shadow: none !important;
}
.btn-danger > button {
    background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
    color: #fff !important; border: none !important;
}
.btn-amber > button {
    background: linear-gradient(135deg, #d97706, #b45309) !important;
    color: #fff !important; border: none !important;
}

[data-testid="stFileUploaderDropzone"] {
    background: var(--bg-input) !important;
    border: 2px dashed var(--border) !important; border-radius: var(--radius) !important;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--accent) !important; }

.badge { display: inline-block; padding: .2rem .65rem; border-radius: 999px; font-size: .72rem; font-weight: 600; }
.badge-purple { background: rgba(108,99,255,.2); color: #a49dff; border:1px solid #4a44b0; }
.badge-green  { background: rgba(0,212,170,.15); color: #00d4aa; border:1px solid #007d63; }
.badge-orange { background: rgba(255,169,64,.15); color: #ffa940; border:1px solid #a0692a; }
.badge-amber  { background: rgba(245,158,11,.15); color: #f59e0b; border:1px solid #92400e; }

.divider { border: none; border-top: 1px solid var(--border); margin: 1rem 0; }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }
label { color: var(--text-muted) !important; font-size:.85rem !important; }
p { color: var(--text-primary) !important; }
h1,h2,h3,h4 { color: var(--text-primary) !important; }
.stSpinner p { color: var(--accent2) !important; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────
# Init DB + Session State
# ──────────────────────────────────────────────────────────────
init_db()

def _init_state():
    defaults = {
        "session_id":         None,
        "file_name":          None,
        "slides":             [],
        "current_slide_idx":  0,
        "slide_explanations": {},   # idx -> str  (NEVER modified by doubt system)
        # ── Doubt system ──────────────────────────────────────
        "mode":               "lecture",  # "lecture" | "doubt"
        "paragraphs":         [],         # pre-split chunks of current explanation
        "current_para_idx":   0,          # best-effort display; engine tracks truth
        "doubt_text":         "",
        "doubt_answer":       "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

VOICE_SERVER = "http://localhost:8000"


# ──────────────────────────────────────────────────────────────
# Voice command bus — Python → FastAPI → voice iframe (via polling)
# ──────────────────────────────────────────────────────────────
def _voice_cmd(command: dict) -> bool:
    """
    Write a command to the server's command bus.
    The voice iframe polls /command/poll every 300 ms and picks this up.
    This is SYNCHRONOUS from Python's perspective — guaranteed to complete
    before st.rerun() is called, so it's race-condition-free.
    """
    try:
        requests.post(f"{VOICE_SERVER}/command", json=command, timeout=2)
        return True
    except Exception as e:
        st.toast(f"⚠️ Voice command failed: {e}", icon="🔇")
        return False


def _hard_stop() -> None:
    """Hard-stop: kill server TTS generator AND queue STOP_AUDIO for the browser."""
    try:
        requests.post(f"{VOICE_SERVER}/stop", timeout=1)
    except Exception:
        pass
    _voice_cmd({"type": "STOP_AUDIO"})


# ──────────────────────────────────────────────────────────────
# Paragraph helpers
# ──────────────────────────────────────────────────────────────
def split_paragraphs(text: str) -> list[str]:
    """
    Split explanation into clean, TTS-friendly paragraphs.
    Primary split: blank lines (\n\n).
    Short fragments (<50 chars) are merged with the next paragraph.
    """
    raw = [p.strip() for p in text.split("\n\n") if p.strip()]
    merged = []
    i = 0
    while i < len(raw):
        if len(raw[i]) < 50 and i + 1 < len(raw):
            merged.append(raw[i] + " " + raw[i + 1])
            i += 2
        else:
            merged.append(raw[i])
            i += 1
    return merged if merged else [text.strip()]


def _build_doubt_prompt(current_para: str, doubt: str) -> str:
    """
    Context uses ONLY the paragraph that was playing when interrupted.
    This is what 'the professor was just explaining' — more accurate than
    dumping the full slide.
    """
    return f"""You are Professor AI — a helpful, patient AI tutor.

The professor was just explaining this:
\"\"\"{current_para[:700]}\"\"\"

Student's question: {doubt}

Answer in 2-4 clear sentences, spoken naturally.
Do NOT use markdown, bullet points, or headers.
This will be read aloud immediately after you answer."""


# ──────────────────────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:1rem 0 1.5rem;">
      <div style="font-size:3rem;">🎓</div>
      <div style="font-family:'Space Grotesk',sans-serif;font-size:1.35rem;font-weight:700;
                  background:linear-gradient(90deg,#6c63ff,#00d4aa);
                  -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        Profex AI
      </div>
      <div style="font-size:.8rem;color:#8b91b8;margin-top:.2rem;">Personal AI Tutor · Local AI</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    ollama_ok = is_ollama_running()
    if ollama_ok:
        st.markdown('<span class="badge badge-green">✓ Ollama llama3 Ready</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge badge-orange">⚠ llama3 Not Ready</span>', unsafe_allow_html=True)
        st.caption("Make sure Ollama is running:")
        st.code("brew services start ollama\nollama pull llama3", language="bash")

    st.markdown("---")
    if st.session_state.file_name:
        st.markdown('<div class="section-label">Current Session</div>', unsafe_allow_html=True)
        st.markdown(f'📄 **{st.session_state.file_name}**')
        st.markdown(f'<span class="badge badge-purple">Session #{st.session_state.session_id}</span>',
                    unsafe_allow_html=True)
        st.caption(f"{len(st.session_state.slides)} slides loaded")
        if st.button("🔄 Start New Lesson", use_container_width=True):
            _hard_stop()
            for k in ["session_id", "file_name"]:
                st.session_state[k] = None
            st.session_state.slides = []
            st.session_state.current_slide_idx = 0
            st.session_state.slide_explanations = {}
            st.session_state.paragraphs = []
            st.session_state.current_para_idx = 0
            st.session_state.mode = "lecture"
            st.session_state.doubt_text = ""
            st.session_state.doubt_answer = ""
            st.rerun()

    st.markdown("---")
    st.markdown('<div class="section-label">How To Use</div>', unsafe_allow_html=True)
    st.caption("1️⃣ Upload a PowerPoint or PDF")
    st.caption("2️⃣ Click **Generate Content Breakdown**")
    st.caption("3️⃣ **🎤 Start Voice Lecture** — speaks paragraph by paragraph")
    st.caption("4️⃣ **💬 Ask Doubt** — lecture stops INSTANTLY")
    st.caption("5️⃣ Type doubt → Submit → AI answers → lecture resumes from same paragraph")

    st.markdown("---")
    with st.expander("📊 Session History"):
        from core.database import get_all_sessions
        sessions = get_all_sessions()
        if sessions:
            for s in sessions[:10]:
                st.caption(f"#{s['id']} – {s['filename']} · {s['created_at'][:10]}")
        else:
            st.caption("No sessions yet.")

# ──────────────────────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────────────────────
st.markdown("""
<div class="profex-header">
  <div class="profex-title">🎓 Profex AI</div>
  <div class="profex-subtitle">Your Personal AI Professor — Slide by Slide, 100% Local &amp; Free</div>
</div>
""", unsafe_allow_html=True)

if not is_ollama_running():
    st.warning(
        "⚠️ **Ollama / llama3 not detected.** The AI features will not work.\n\n"
        "```bash\nbrew services start ollama\nollama pull llama3\n```\n"
        "Then refresh this page.", icon="🦙"
    )

# ──────────────────────────────────────────────────────────────
# Main layout
# ──────────────────────────────────────────────────────────────
left_col, right_col = st.columns([2, 1], gap="large")

# ════════════════════════════════════
# LEFT COLUMN
# ════════════════════════════════════
with left_col:

    if not st.session_state.slides:
        st.markdown('<div class="section-label">Step 1 — Upload Your Presentation</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        uploaded = st.file_uploader("Drop a PPTX or PDF", type=["pdf", "pptx", "ppt"],
                                    label_visibility="collapsed")
        if uploaded:
            with st.spinner("📖 Extracting slides…"):
                try:
                    raw_bytes = uploaded.read()
                    extracted = extract_text(uploaded.name, raw_bytes)
                    if not extracted:
                        st.error("No text could be extracted.")
                    else:
                        st.session_state.slides = extracted
                        st.session_state.file_name = uploaded.name
                        st.session_state.session_id = create_session(uploaded.name)
                        st.session_state.current_slide_idx = 0
                        st.session_state.slide_explanations = {}
                        st.success(f"✅ **{uploaded.name}** loaded! ({len(extracted)} slides)")
                        time.sleep(0.4)
                        st.rerun()
                except Exception as ex:
                    st.error(f"❌ Could not read file: {ex}")
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align:center;padding:3rem 1rem;color:#8b91b8;">
          <div style="font-size:4rem;margin-bottom:1rem;">📽️</div>
          <div style="font-size:1.1rem;font-weight:500;color:#a0a6c0;">Upload a presentation to start</div>
          <div style="font-size:.85rem;margin-top:.5rem;">Supports .pptx and .pdf</div>
        </div>
        """, unsafe_allow_html=True)

    else:
        idx   = st.session_state.current_slide_idx
        total = len(st.session_state.slides)
        current_slide_text = st.session_state.slides[idx]

        st.markdown(f'<div class="section-label">Slide {idx + 1} of {total}</div>',
                    unsafe_allow_html=True)
        st.markdown(f'<div class="slide-content-box">{current_slide_text}</div>',
                    unsafe_allow_html=True)

        # ── Action Buttons ──
        col1, col2, col3 = st.columns([1, 1.5, 1])

        with col1:
            st.markdown('<div class="btn-secondary">', unsafe_allow_html=True)
            if st.button("⬅️ Previous Slide", disabled=(idx == 0), use_container_width=True):
                _hard_stop()                          # stop audio first
                st.session_state.current_slide_idx -= 1
                st.session_state.mode = "lecture"
                st.session_state.doubt_text = ""
                st.session_state.doubt_answer = ""
                st.session_state.paragraphs = []
                st.session_state.current_para_idx = 0
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        with col2:
            explanation = st.session_state.slide_explanations.get(idx, "")

            if not explanation:
                st.warning("⚠️ Click **Generate Content Breakdown** first.")
            else:
                if st.session_state.mode == "lecture":

                    # ── Voice Lecture Controls ──────────────────────────
                    # Sends paragraphs to the voice engine via command bus.
                    # No JS injection needed — fully server-side.
                    lc1, lc2, lc3 = st.columns(3)
                    with lc1:
                        if st.button("🎤 Start", use_container_width=True, key="start_lecture_btn"):
                            paras = split_paragraphs(explanation)
                            st.session_state.paragraphs = paras
                            st.session_state.current_para_idx = 0
                            st.session_state.doubt_answer = ""
                            _voice_cmd({
                                "type":       "START_LECTURE",
                                "paragraphs": paras,
                                "startIndex": 0,
                            })
                            st.rerun()
                    with lc2:
                        # Sends STOP to audio engine (pauses it)
                        if st.button("⏸ Pause", use_container_width=True, key="pause_btn"):
                            _voice_cmd({"type": "VOICE_CMD", "sub": "stop"})
                            st.rerun()
                    with lc3:
                        # Sends RESUME to audio engine (continues from interrupted paragraph)
                        if st.button("▶️ Resume", use_container_width=True, key="resm_btn"):
                            _voice_cmd({"type": "VOICE_CMD", "sub": "resume"})
                            st.rerun()

                    # ── 💬 Ask Doubt ──────────────────────────────
                    st.markdown('<div class="btn-amber">', unsafe_allow_html=True)
                    if st.button("💬 Ask Doubt", use_container_width=True, key="ask_doubt_btn"):
                        # Kill server TTS stream immediately
                        try:
                            requests.post(f"{VOICE_SERVER}/stop", timeout=1)
                        except Exception:
                            pass
                        # Gracefully halt the iframe lecture loop
                        _voice_cmd({"type": "VOICE_CMD", "sub": "stop"})
                        st.session_state.mode = "doubt"
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)

                else:
                    # In doubt mode — offer manual resume
                    if st.button("▶️ Resume Lecture", use_container_width=True, key="resume_btn"):
                        paras = st.session_state.paragraphs
                        para_idx = st.session_state.current_para_idx
                        _voice_cmd({
                            "type":       "START_LECTURE",
                            "paragraphs": paras,
                            "startIndex": para_idx,
                        })
                        st.session_state.mode = "lecture"
                        st.rerun()

            # ── Generate Content Breakdown ──────────────────────────
            if st.button("📝 Generate Content Breakdown", use_container_width=True):
                _hard_stop()   # stop any playing audio before generating
                log_interaction(st.session_state.session_id, "student", f"Explain slide {idx + 1}")
                ph = st.empty()
                messages = build_full_lecture_prompt(current_slide_text)
                full_text = ""
                try:
                    with st.spinner("🎙️ Professor AI is thinking..."):
                        for token in stream_response(messages):
                            full_text += token
                            ph.markdown(
                                f'<div class="chat-bubble ai"><div class="bubble-role ai">🎓 Professor AI</div>'
                                f'{full_text}▌</div>',
                                unsafe_allow_html=True
                            )
                except Exception as e:
                    ph.error(f"❌ AI error: {e}")

                if full_text:
                    ph.empty()
                    st.session_state.slide_explanations[idx] = full_text
                    st.session_state.paragraphs = split_paragraphs(full_text)
                    st.session_state.current_para_idx = 0
                    log_interaction(st.session_state.session_id, "professor", full_text)
                    st.rerun()

        with col3:
            st.markdown('<div class="btn-secondary">', unsafe_allow_html=True)
            if st.button("➡️ Next Slide", disabled=(idx == total - 1), use_container_width=True):
                _hard_stop()
                st.session_state.current_slide_idx += 1
                st.session_state.mode = "lecture"
                st.session_state.doubt_text = ""
                st.session_state.doubt_answer = ""
                st.session_state.paragraphs = []
                st.session_state.current_para_idx = 0
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ══════════════════════════════════════════════
        # DOUBT PANEL — shown when mode == "doubt"
        # ══════════════════════════════════════════════
        if st.session_state.mode == "doubt":
            paras    = st.session_state.paragraphs
            para_idx = st.session_state.current_para_idx

            # The current paragraph is what the professor was explaining
            if paras and para_idx < len(paras):
                current_para = paras[para_idx]
            else:
                current_para = st.session_state.slide_explanations.get(idx, "")[:600]

            st.markdown('<div class="doubt-panel">', unsafe_allow_html=True)
            st.markdown(f"""
            <div style="font-size:.75rem;font-weight:700;text-transform:uppercase;
                        letter-spacing:.1em;color:#f59e0b;margin-bottom:.8rem;">
                💬 Doubt Mode — Lecture Stopped
                &nbsp;<span style="font-weight:400;color:#92400e;font-size:.68rem;">
                (resumes from paragraph {para_idx + 1})
                </span>
            </div>
            """, unsafe_allow_html=True)

            doubt_input = st.text_area(
                "What's your doubt?",
                value=st.session_state.doubt_text,
                height=90,
                key="doubt_input_area",
                placeholder="Type your question here… press Submit when ready.",
            )

            sub_col, cancel_col = st.columns([2, 1])

            with sub_col:
                if st.button("✅ Submit Doubt", use_container_width=True, key="submit_doubt"):
                    if doubt_input.strip():
                        st.session_state.doubt_text = doubt_input.strip()

                        # Build context prompt using ONLY the current paragraph
                        prompt = _build_doubt_prompt(current_para, doubt_input.strip())
                        messages = [
                            {"role": "system", "content": "You are Professor AI, a helpful AI tutor."},
                            {"role": "user",   "content": prompt},
                        ]

                        ans_ph = st.empty()
                        full_answer = ""
                        try:
                            with st.spinner("🤔 Professor AI is thinking..."):
                                for token in stream_response(messages):
                                    full_answer += token
                                    ans_ph.markdown(
                                        f'<div class="chat-bubble ai">'
                                        f'<div class="bubble-role doubt">💬 Answer (generating...)</div>'
                                        f'{full_answer}▌</div>',
                                        unsafe_allow_html=True
                                    )
                        except Exception as e:
                            ans_ph.error(f"❌ AI error: {e}")

                        if full_answer:
                            ans_ph.empty()
                            st.session_state.doubt_answer = full_answer
                            log_interaction(st.session_state.session_id, "student",
                                            f"[DOUBT] {doubt_input.strip()}")
                            log_interaction(st.session_state.session_id, "professor",
                                            f"[DOUBT ANSWER] {full_answer}")

                            # SPEAK_DOUBT_ANSWER — iframe speaks answer,
                            # Send to iframe: speak answer → auto-resume from same para
                            # Include paragraphs + paraIndex so the iframe can resume
                            # correctly even if it was recreated by Streamlit's rerun.
                            _voice_cmd({
                                "type":       "SPEAK_DOUBT_ANSWER",
                                "answer":     full_answer,
                                # Include paragraphs so a fresh iframe can still resume.
                                # Do NOT send paraIndex — Python doesn't track live playback
                                # position. The iframe's S.paraIndex is always accurate
                                # (set in askDoubt when the lecture was interrupted).
                                "paragraphs": st.session_state.paragraphs,
                            })

                            st.session_state.mode = "lecture"
                            st.rerun()
                    else:
                        st.warning("Please type your doubt first.")

            with cancel_col:
                st.markdown('<div class="btn-danger">', unsafe_allow_html=True)
                if st.button("❌ Cancel", use_container_width=True, key="cancel_doubt"):
                    # Resume lecture from same paragraph
                    paras    = st.session_state.paragraphs
                    para_idx = st.session_state.current_para_idx
                    _voice_cmd({
                        "type":       "START_LECTURE",
                        "paragraphs": paras,
                        "startIndex": para_idx,
                    })
                    st.session_state.mode = "lecture"
                    st.session_state.doubt_text = ""
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('</div>', unsafe_allow_html=True)

        # ── Last Doubt Answer ──
        if st.session_state.doubt_answer and st.session_state.mode == "lecture":
            st.markdown('<div class="section-label">💬 Last Doubt — Answer</div>',
                        unsafe_allow_html=True)
            st.markdown(
                f'<div class="chat-bubble ai" style="border-left:3px solid #f59e0b;">'
                f'<div class="bubble-role doubt">🎓 Professor AI (Doubt Answer)</div>'
                f'{st.session_state.doubt_answer}</div>',
                unsafe_allow_html=True
            )

        # ── Explanation Display ──
        if idx in st.session_state.slide_explanations:
            expl = st.session_state.slide_explanations[idx]
            st.markdown('<div class="section-label">Professor\'s Explanation</div>',
                        unsafe_allow_html=True)
            st.markdown(
                f'<div class="chat-bubble ai"><div class="bubble-role ai">🎓 Professor AI</div>'
                f'{expl}</div>',
                unsafe_allow_html=True
            )

# ════════════════════════════════════
# RIGHT COLUMN
# ════════════════════════════════════
with right_col:

    st.markdown('<div class="section-label">Lecture Progress</div>', unsafe_allow_html=True)
    st.markdown('<div class="card">', unsafe_allow_html=True)
    if st.session_state.slides:
        progress = (st.session_state.current_slide_idx + 1) / len(st.session_state.slides)
        st.progress(progress)
        st.caption(f"{int(progress * 100)}% Completed")
        st.metric("Total Slides", len(st.session_state.slides))
        st.metric("Slides Explained", len(st.session_state.slide_explanations))

        paras = st.session_state.paragraphs
        if paras:
            st.caption(f"Paragraphs: {len(paras)} in this slide")

        mode_badge = {
            "lecture": '<span class="badge badge-green">▶ Lecture Mode</span>',
            "doubt":   '<span class="badge badge-amber">💬 Doubt Mode</span>',
        }.get(st.session_state.mode, "")
        st.markdown(mode_badge, unsafe_allow_html=True)
    else:
        st.caption("⭕ No File Uploaded")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-label">💡 How It Works</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="card" style="font-size:.85rem;color:#8b91b8;line-height:1.9;">
      <b style="color:#a0a6c0;">Lecture Flow:</b><br>
      • Generate breakdown → Start Voice Lecture<br>
      • AI speaks paragraph by paragraph<br>
      • Click <b>💬 Ask Doubt</b> at any time<br>
      <hr class="divider">
      <b style="color:#f59e0b;">Doubt System (Strict Audio Control):</b><br>
      • Lecture STOPS instantly — no overlap ever<br>
      • AI says "Yes, what is your doubt?"<br>
      • You type → AI answers using paragraph context<br>
      • Voice plays the answer<br>
      • Lecture resumes from the same paragraph (from start)<br>
      <hr class="divider">
      <b style="color:#a0a6c0;">Audio Rule:</b><br>
      Only ONE audio stream at a time. Always.
    </div>
    """, unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────────────────────
st.markdown("""
<hr style="border-color:#2a3060;margin-top:3rem;">
<div style="text-align:center;color:#8b91b8;font-size:.78rem;padding:.5rem 0 1rem;">
  Profex AI &nbsp;·&nbsp; Ollama + edge-tts (Local) &nbsp;·&nbsp; 100% Free · No API Key
</div>
""", unsafe_allow_html=True)
