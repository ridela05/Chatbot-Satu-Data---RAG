"""Tampilan (tema) Chatbot Pergub Satu Data Aceh.

Hanya mengurus tampilan; logika RAG di app.py tidak disentuh.
"""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

_ASSETS = Path(__file__).parent / "assets"

# Dipakai di st.chat_message(..., avatar=...)
AVATAR_BOT = str(_ASSETS / "logo.png")
AVATAR_USER = ":material/person:"

NAMA_APP = "Chatbot Pergub Satu Data Aceh"
SUBJUDUL = (
    "Menjawab hanya berdasarkan Pergub Aceh No. 24 Tahun 2022 "
    "tentang Penyelenggaraan Satu Data."
)

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button {
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
}
.stApp { background: #F3F7FC; }
[data-testid="stHeader"] { background: transparent; }
.stAppDeployButton { display: none; }
.block-container { max-width: 980px; padding-top: 1.6rem; }

/* ---------- Kop judul ---------- */
.kop {
    background: #fff; border: 1px solid #DCE6F4; border-radius: 16px;
    padding: 22px 28px; margin-bottom: 18px;
}
.kop h1 { margin: 0; padding: 0; font-size: 28px; font-weight: 800; color: #0B2A5B; line-height: 1.25; }
.kop p  { margin: 6px 0 0; font-size: 14px; color: #4A5B75; }

/* ---------- Gelembung chat ---------- */
[data-testid="stChatMessage"] {
    background: #fff; border: 1px solid #DCE6F4;
    border-radius: 4px 18px 18px 18px; padding: 18px 22px;
    box-shadow: 0 1px 3px rgba(11, 42, 91, .05);
}
[data-testid="stChatMessage"] p { font-size: 15px; line-height: 1.7; }

/* pesan pengguna: biru, rata kanan */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: #1E63C9; border-color: #1E63C9;
    margin-left: auto; width: fit-content; max-width: 80%;
    flex-direction: row-reverse; border-radius: 18px 18px 4px 18px;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p { color: #fff; font-weight: 500; }
[data-testid="stChatMessageAvatarUser"] { display: none; }

/* ---------- "Sumber yang dibaca" (expander, tertutup dulu) ---------- */
[data-testid="stExpander"] {
    background: #F7FAFE; border: 1px solid #DCE6F4; border-radius: 12px;
}
[data-testid="stExpander"] summary { font-weight: 600; color: #0B2A5B; }
[data-testid="stExpander"] summary:hover { color: #1E63C9; }

/* ---------- Kolom input ---------- */
[data-testid="stBottom"] > div { background: #F3F7FC; }
[data-testid="stChatInput"] {
    background: #fff; border: 1.5px solid #BCD0EE; border-radius: 16px;
}
[data-testid="stChatInput"]:focus-within { border-color: #1E63C9; box-shadow: 0 0 0 3px rgba(30, 99, 201, .15); }

/* ---------- Sidebar ---------- */
.brand { display: flex; align-items: center; gap: 12px; margin-bottom: 1.4rem; }
.brand img { width: 46px; height: 46px; flex: none; }
.brand b { display: block; font-size: 16px; font-weight: 800; color: #fff; }
.brand span { font-size: 12px; color: #B9CBEA; }
[data-testid="stSidebar"] .stButton button {
    width: 100%; background: transparent; color: #fff;
    border: 1px solid #6E8CC4; border-radius: 12px; font-weight: 600;
}
[data-testid="stSidebar"] .stButton button:hover { border-color: #F2B632; color: #F2B632; }
</style>
"""


@lru_cache(maxsize=None)
def _b64(nama_file: str) -> str:
    return base64.b64encode((_ASSETS / nama_file).read_bytes()).decode()


def terapkan_tema() -> None:
    """Panggil sekali, tepat setelah st.set_page_config()."""
    st.markdown(_CSS, unsafe_allow_html=True)


def sidebar_brand() -> None:
    """Logo + nama instansi; panggil di dalam `with st.sidebar:` paling atas."""
    st.markdown(
        f'<div class="brand"><img src="data:image/png;base64,{_b64("logo.png")}" alt="Logo Satu Data Aceh">'
        '<div><b>Satu Data Aceh</b><span>Diskominfo Aceh</span></div></div>',
        unsafe_allow_html=True,
    )


def header() -> None:
    """Pengganti st.title() + subjudul."""
    st.markdown(
        f'<div class="kop"><h1>{NAMA_APP}</h1><p>{SUBJUDUL}</p></div>',
        unsafe_allow_html=True,
    )
