import json
import os
import re
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Student Helper",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Streamlit Cloud secrets ko environment variables mein le aao (local .env bhi chalta rahega).
_SECRET_KEYS = (
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "MODEL_NAME",
    "LANGSMITH_API_KEY",
    "LANGSMITH_TRACING",
    "LANGSMITH_PROJECT",
    "LANGSMITH_ENDPOINT",
)


def _load_secrets_into_env() -> None:
    try:
        secrets = st.secrets
    except Exception:
        return

    try:
        items = list(secrets.items())
    except Exception:
        return

    for secret_key, secret_value in items:
        upper = str(secret_key).upper()
        if upper in _SECRET_KEYS and not os.getenv(upper):
            os.environ[upper] = str(secret_value)

    if not os.getenv("GOOGLE_API_KEY") and os.getenv("GEMINI_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

    # Nested formats bhi support kar lo: [google] api_key = "..." ya api_key = "..."
    if not os.getenv("GOOGLE_API_KEY"):
        try:
            nested = secrets["google"]["api_key"] if "google" in secrets else None
        except Exception:
            nested = None
        if not nested:
            try:
                nested = secrets["api_key"] if "api_key" in secrets else None
            except Exception:
                nested = None
        if nested:
            os.environ["GOOGLE_API_KEY"] = str(nested)


_load_secrets_into_env()

if not os.getenv("GOOGLE_API_KEY"):
    st.error(
        "GOOGLE_API_KEY missing hai. Streamlit Cloud par **Manage app → Settings → Secrets** "
        'mein ye line add karein:\n\n```toml\nGOOGLE_API_KEY = "aapki-google-api-key"\n```'
    )
    st.stop()

from agent import agent

DATA_DIR = Path(__file__).resolve().parent / ".data"
HISTORY_FILE = DATA_DIR / "chat_history.json"


def load_history() -> dict:
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def save_history(thread_id: str, messages: list) -> None:
    try:
        DATA_DIR.mkdir(exist_ok=True)
        history = load_history()
        history[thread_id] = messages
        HISTORY_FILE.write_text(
            json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError:
        pass


def is_valid_thread_id(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value) is not None


if "thread_id" not in st.session_state:
    requested = st.query_params.get("thread")
    st.session_state.thread_id = requested if is_valid_thread_id(requested) else str(uuid.uuid4())
st.query_params["thread"] = st.session_state.thread_id

if "messages" not in st.session_state:
    st.session_state.messages = load_history().get(st.session_state.thread_id, [])
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

config = {"configurable": {"thread_id": st.session_state.thread_id}}


def token_stream(text: str):
    got_any = False
    for token, metadata in agent.stream(
        {"messages": [{"role": "user", "content": text}]},
        config,
        stream_mode="messages",
    ):
        if metadata.get("langgraph_node") == "model" and token.text:
            got_any = True
            yield token.text

    if not got_any:
        # streaming se kuch nahi aaya, saved state se last jawab lo
        state = agent.get_state(config)
        messages = state.values.get("messages") or []
        last = messages[-1] if messages else None
        fallback = getattr(last, "text", "") if last is not None else ""
        yield fallback or "Sorry, I couldn't generate a response."


st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@700;800&display=swap');

    html, body, [class*="css"] {
        font-family: "DM Sans", sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 92% 8%, rgba(92, 70, 230, 0.10), transparent 22rem),
            linear-gradient(135deg, #f8f9ff 0%, #f5f7fb 100%);
    }

    [data-testid="stSidebar"] {
        background: #10182b;
        border-right: 1px solid rgba(255, 255, 255, 0.06);
    }

    [data-testid="stSidebar"] * {
        color: #e9ecf5;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    #MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stToolbarActions"] {
        visibility: hidden;
    }

    .block-container {
        max-width: 792px;
        padding-top: 4.2rem;
        padding-bottom: 8rem;
    }

    .topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 1.8rem;
    }

    .brand {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .brand-mark {
        width: 46px;
        height: 46px;
        display: grid;
        place-items: center;
        border-radius: 14px;
        background: linear-gradient(135deg, #6657dc, #8b7cf7);
        box-shadow: 0 10px 24px rgba(102, 87, 220, 0.24);
        font-size: 23px;
    }

    .brand-name {
        font-family: "Manrope", sans-serif;
        font-size: 20px;
        font-weight: 800;
        color: #172033;
        line-height: 1.1;
    }

    .brand-subtitle {
        margin-top: 5px;
        color: #8b93a7;
        font-size: 13px;
    }

    .status-pill {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px 12px;
        border: 1px solid #e5e8f2;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.82);
        color: #687189;
        font-size: 12px;
        font-weight: 600;
    }

    .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #42b883;
        box-shadow: 0 0 0 4px rgba(66, 184, 131, 0.12);
    }

    .welcome {
        max-width: 680px;
        margin: 3.5rem auto 2.2rem;
        text-align: center;
    }

    .welcome-icon {
        width: 64px;
        height: 64px;
        display: grid;
        place-items: center;
        margin: 0 auto 18px;
        border-radius: 20px;
        background: #ebe9ff;
        font-size: 31px;
    }

    .welcome h1 {
        margin: 0;
        color: #192038;
        font-family: "Manrope", sans-serif;
        font-size: clamp(30px, 5vw, 44px);
        line-height: 1.15;
        letter-spacing: -1.5px;
    }

    .welcome p {
        max-width: 530px;
        margin: 14px auto 0;
        color: #7a8296;
        font-size: 16px;
        line-height: 1.65;
    }

    [data-testid="stChatMessage"] {
        max-width: 760px;
        margin: 0 auto 12px;
        border: none;
        background: transparent;
        padding: 12px 8px;
    }

    [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarAssistant"] {
        border-radius: 12px;
    }

    [data-testid="stChatMessageContent"] {
        color: #30384d;
        line-height: 1.65;
    }

    [data-testid="stChatInput"] {
        max-width: 760px;
        margin: 0 auto;
    }

    [data-testid="stChatInput"] > div {
        background: rgba(255, 255, 255, 0.96);
        border: 1px solid #dde1ec;
        border-radius: 18px;
        box-shadow: 0 12px 34px rgba(34, 43, 73, 0.09);
        transition: border-color 160ms ease, box-shadow 160ms ease;
    }

    [data-testid="stChatInput"] > div:focus-within {
        border-color: #7567df;
        box-shadow: 0 12px 34px rgba(34, 43, 73, 0.09), 0 0 0 3px rgba(117, 103, 223, 0.10);
    }

    [data-testid="stChatInputTextArea"] {
        background: transparent;
        color: #252d43;
        font-family: "DM Sans", sans-serif;
        font-size: 15px;
    }

    [data-testid="stChatInputTextArea"]::placeholder {
        color: #9aa1b3;
    }

    [data-testid="stChatInputSubmitButton"] {
        border-radius: 12px;
        background: linear-gradient(135deg, #6657dc, #8b7cf7);
        color: #fff;
    }

    [data-testid="stChatInputSubmitButton"]:disabled {
        background: #e9ebf3;
        color: #a5acbe;
    }

    .stButton > button {
        width: 100%;
        border: 1px solid #e4e7ef;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.82);
        color: #596176;
        font-size: 13px;
        font-weight: 600;
        padding: 0.65rem 0.8rem;
        transition: all 160ms ease;
    }

    .stButton > button:hover {
        border-color: #bdb5f2;
        background: #f7f6ff;
        color: #5d50c5;
        transform: translateY(-1px);
    }

    [data-testid="stSidebar"] .stButton > button {
        border: 1px solid rgba(255, 255, 255, 0.10);
        background: rgba(255, 255, 255, 0.05);
        color: #e9ecf5;
        text-align: left;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        border-color: rgba(139, 124, 247, 0.55);
        background: rgba(139, 124, 247, 0.12);
        color: #fff;
    }

    .sidebar-title {
        margin: 1rem 0 0.7rem;
        color: #aab2c5;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.2px;
        text-transform: uppercase;
    }

    .sidebar-footer {
        margin-top: 1.6rem;
        padding-top: 1rem;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        color: #7f879a;
        font-size: 12px;
        text-align: center;
    }

    @media (max-width: 768px) {
        .block-container {
            padding: 3.8rem 0.8rem 7rem;
        }
        .brand-subtitle, .status-pill {
            display: none;
        }
        .welcome {
            margin-top: 2.2rem;
        }
        .welcome h1 {
            letter-spacing: -1px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


with st.sidebar:
    st.markdown(
        """
        <div style="display:flex;align-items:center;gap:11px;padding:8px 4px 18px;">
          <div style="width:40px;height:40px;display:grid;place-items:center;border-radius:12px;
                      background:linear-gradient(135deg,#6657dc,#9183f7);font-size:20px;">🎓</div>
          <div>
            <div style="font-family:Manrope,sans-serif;font-size:16px;font-weight:800;">Student Helper</div>
            <div style="margin-top:3px;color:#929bb0;font-size:12px;">Learning companion</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sidebar-title">Quick actions</div>', unsafe_allow_html=True)

    if st.button("📅  View class schedule", width="stretch"):
        st.session_state.pending_prompt = "What is today's class schedule?"
        st.rerun()
    if st.button("📚  Define an AI term", width="stretch"):
        st.session_state.pending_prompt = "Define machine learning"
        st.rerun()
    if st.button("⏱  Plan study hours", width="stretch"):
        st.session_state.pending_prompt = "How many hours should I study AI?"
        st.rerun()
    if st.button("📝  Start a quiz", width="stretch"):
        st.session_state.pending_prompt = "Give me a quiz question on AI"
        st.rerun()

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    if st.button("＋  New conversation", width="stretch"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.query_params["thread"] = st.session_state.thread_id
        st.rerun()

    st.markdown(
        '<div class="sidebar-footer">Powered by your AI study assistant</div>',
        unsafe_allow_html=True,
    )


st.markdown(
    """
    <div class="topbar">
      <div class="brand">
        <div class="brand-mark">🎓</div>
        <div>
          <div class="brand-name">Student Helper</div>
          <div class="brand-subtitle">Your personal learning assistant</div>
        </div>
      </div>
      <div class="status-pill"><span class="status-dot"></span> Assistant online</div>
    </div>
    """,
    unsafe_allow_html=True,
)


chat_prompt = st.chat_input("Ask a question...")
prompt = st.session_state.pending_prompt or chat_prompt
st.session_state.pending_prompt = None

if not st.session_state.messages and not prompt:
    st.markdown(
        """
        <div class="welcome">
          <div class="welcome-icon">✨</div>
          <h1>What can I help you learn?</h1>
          <p>Ask about class timings, AI concepts, study planning, or take a quick quiz.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📅  Class timings", width="stretch"):
            st.session_state.pending_prompt = "What are my class timings?"
            st.rerun()
    with c2:
        if st.button("📖  AI glossary", width="stretch"):
            st.session_state.pending_prompt = "Define artificial intelligence"
            st.rerun()
    with c3:
        if st.button("🧠  Quick quiz", width="stretch"):
            st.session_state.pending_prompt = "Give me a quiz on machine learning"
            st.rerun()


for m in st.session_state.messages:
    with st.chat_message(m["role"], avatar="🧑‍🎓" if m["role"] == "user" else "🎓"):
        st.markdown(m["content"])


if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_history(st.session_state.thread_id, st.session_state.messages)
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🎓"):
        try:
            reply = st.write_stream(token_stream(prompt))
        except Exception as exc:
            st.error(f"Sorry, something went wrong while getting the answer: {exc}")
            reply = None

    if reply:
        st.session_state.messages.append({"role": "assistant", "content": reply})
        save_history(st.session_state.thread_id, st.session_state.messages)