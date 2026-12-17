"""Tampilan (tema) Chatbot Pergub Satu Data Aceh.

Gaya: langit biru lembut, judul besar di tengah, kolom input kaca.
Berisi tema/CSS, bagian atas halaman, gelembung chat gaya WhatsApp, dan tombol suara
(jawaban dibacakan lewat suara bawaan browser). Logika RAG ada di app.py.
"""
import html
import json
import re
from pathlib import Path

import streamlit as st

_ASSETS = Path(__file__).parent / "assets"

AVATAR_BOT = str(_ASSETS / "logo.png")
AVATAR_USER = ":material/person:"

LABEL_DOKUMEN = "Pergub Aceh No. 24 Tahun 2022"

# Pertanyaan contoh di halaman awal (jawabannya ada di dokumen)
SARAN = [
    "Apa tugas Walidata?",
    "Siapa koordinator Forum Satu Data?",
    "Apa saja prinsip Satu Data?",
    "Apa itu metadata?",
]

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp li {
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
}

/* ---------- Latar langit ---------- */
.stApp {
    background:
        radial-gradient(ellipse 520px 190px at 12% 8%,  rgba(255,255,255,.95), transparent 70%),
        radial-gradient(ellipse 620px 220px at 88% 14%, rgba(255,255,255,.85), transparent 70%),
        radial-gradient(ellipse 800px 260px at 50% 100%, rgba(255,255,255,.9), transparent 72%),
        radial-gradient(ellipse 420px 160px at 4% 78%,  rgba(255,255,255,.7), transparent 70%),
        linear-gradient(180deg, #BFDBFA 0%, #D8E9FC 45%, #EEF5FE 100%);
    background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], .stAppDeployButton { display: none; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
.block-container { max-width: 1040px; padding-top: 1.2rem; padding-bottom: 7rem; }

/* ---------- Bilah atas ---------- */
.st-key-topbar {
    background: rgba(255,255,255,.62); backdrop-filter: blur(14px);
    border: 1px solid rgba(255,255,255,.9); border-radius: 999px;
    padding: 8px 12px 8px 20px; box-shadow: 0 6px 24px rgba(40, 90, 170, .10);
    align-items: center;
}
.brand { display: flex; align-items: center; gap: 10px; }
.brand img { width: 36px; height: 36px; }
.brand b { display: block; font-size: 15px; font-weight: 800; color: #0B2A5B; line-height: 1.15; }
.brand span { font-size: 11.5px; color: #4A6590; }

/* tombol umum */
.stApp .stButton button, .stApp [data-testid="stPopover"] button {
    border-radius: 999px; font-weight: 700; font-size: 14px; padding: 8px 20px;
    border: 1px solid rgba(255,255,255,.95); background: rgba(255,255,255,.8); color: #0B2A5B;
}
.stApp .stButton button:hover, .stApp [data-testid="stPopover"] button:hover {
    border-color: #2F7BF0; color: #1E63C9;
}
.stApp .stButton button[kind="primary"] {
    background: linear-gradient(180deg, #2F7BF0, #1E63C9); color: #fff; border: none;
    box-shadow: 0 6px 16px rgba(30, 99, 201, .35);
}
.stApp .stButton button[kind="primary"]:hover { color: #fff; filter: brightness(1.07); }

/* ---------- Halaman awal ---------- */
.hero { text-align: center; padding: 5.2vh 0 0; }
.hero .tag {
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(255,255,255,.75); border: 1px solid #fff; border-radius: 999px;
    padding: 6px 16px; font-size: 13px; font-weight: 600; color: #2A4A80;
    box-shadow: 0 4px 14px rgba(40, 90, 170, .08);
}
.hero .tag i { width: 8px; height: 8px; border-radius: 50%; background: #2F7BF0; display: inline-block; }
.hero h1 {
    font-size: clamp(38px, 5.4vw, 68px); font-weight: 800; color: #0B2A5B;
    line-height: 1.08; letter-spacing: -0.03em; margin: 22px auto 16px; max-width: 880px; padding: 0;
}
.hero h1 em { font-style: normal; color: #1E63C9; white-space: nowrap; }
.hero p { font-size: 16px; color: #3F587F; max-width: 560px; margin: 0 auto 8px; line-height: 1.6; }

/* kolom input kaca */
.st-key-tengah { max-width: 760px; margin: 26px auto 0; }
[data-testid="stChatInput"] {
    background: rgba(255,255,255,.82); backdrop-filter: blur(16px);
    border: 1px solid #fff; border-radius: 24px;
    box-shadow: 0 14px 44px rgba(40, 100, 190, .18);
}
[data-testid="stChatInput"]:focus-within { box-shadow: 0 14px 44px rgba(40,100,190,.25), 0 0 0 3px rgba(47,123,240,.25); }
[data-testid="stChatInput"] textarea { font-size: 16px; color: #0B2A5B; }
[data-testid="stChatInput"] button[data-testid="stChatInputSubmitButton"] {
    background: linear-gradient(180deg, #2F7BF0, #1E63C9); color: #fff; border-radius: 50%;
}

/* chip saran */
.st-key-saran { max-width: 820px; margin: 14px auto 0; justify-content: center; }
.st-key-saran .stButton button {
    background: rgba(255,255,255,.65); font-weight: 600; font-size: 13.5px; padding: 7px 16px;
}
.catatan { text-align: center; font-size: 12.5px; color: #5A7299; margin-top: 18px; }

/* ---------- Gelembung chat gaya WhatsApp ---------- */
.st-key-riwayat { max-width: 860px; margin: 0 auto; }
[data-testid="stChatMessage"] {
    background: rgba(255,255,255,.88); border: 1px solid #fff;
    border-radius: 6px 20px 20px 20px; padding: 14px 20px;
    box-shadow: 0 6px 22px rgba(40, 90, 170, .10);
    max-width: 92%; margin-right: auto;
}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 15px; line-height: 1.7; color: #0B2A5B; }
[data-testid="stChatMessage"] ul { margin: .2rem 0 .2rem 1.1rem; padding-left: .6rem; }

.msg-user { display: none; }
[data-testid="stChatMessage"]:has(.msg-user) {
    background: linear-gradient(180deg, #2F7BF0, #1E63C9); border-color: #1E63C9;
    margin-left: auto; margin-right: 0; width: fit-content; max-width: 78%;
    border-radius: 20px 20px 6px 20px; box-shadow: 0 8px 20px rgba(30, 99, 201, .28);
}
[data-testid="stChatMessage"]:has(.msg-user) p { color: #fff; font-weight: 500; }
[data-testid="stChatMessage"]:has(.msg-user) [data-testid="stCaptionContainer"] { color: #D6E4FA; }
[data-testid="stChatMessage"]:has(.msg-user) [data-testid^="stChatMessageAvatar"] { display: none; }

[data-testid="stExpander"] {
    background: rgba(238,245,254,.8); border: 1px solid #D3E2F7; border-radius: 14px;
}
[data-testid="stExpander"] summary { font-weight: 600; color: #0B2A5B; }

/* input yang menempel di bawah saat percakapan berjalan */
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent; }
[data-testid="stBottom"] [data-testid="stChatInput"] { max-width: 860px; margin: 0 auto; }

/* panel Riwayat dan Pengaturan: ramping */
[data-testid="stPopoverBody"] { width: 330px !important; min-width: 0 !important; max-width: 92vw !important; }
[data-testid="stPopoverBody"]:has([data-testid="stSlider"]) { width: 280px !important; }
[class*="st-key-more_"] button {
    background: transparent; border: none; box-shadow: none;
    padding: 4px; min-height: 0; color: #4A6590;
}
[class*="st-key-more_"] button:hover { background: rgba(0,0,0,.07); }
[class*="st-key-buka_"] button { justify-content: flex-start; }
[class*="st-key-buka_"] button > div { justify-content: flex-start; min-width: 0; }
[class*="st-key-buka_"] p { overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
[class*="st-key-baris_"] { border-radius: 10px; padding: 2px 6px; }
[class*="st-key-baris_"]:hover { background: #DCE8FA; }
.st-key-menu_obrolan { background: #fff; border-radius: 12px; width: 190px; margin-left: auto; }
.st-key-menu_obrolan .stButton button { justify-content: flex-start; }
.st-key-aksi_hapus button { color: #C0392B; }
</style>
"""

_HTML_DENGAR = """
<meta charset="utf-8">
<style>
  body { margin: 0; font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif; display: flex; align-items: center; gap: 8px; }
  button {
    display: inline-flex; align-items: center; gap: 6px;
    background: #EAF1FC; color: #0B2A5B; border: 1px solid #C5D6F0; border-radius: 999px;
    padding: 6px 14px; font-size: 13px; font-weight: 700; cursor: pointer; font-family: inherit;
  }
  button:hover { background: #DCE8FA; border-color: #2F7BF0; }
  svg { width: 14px; height: 14px; fill: currentColor; }
  #info { font-size: 12px; color: #4A6590; }
</style>
<button id="putar"><svg viewBox="0 0 24 24"><path d="M3 10v4h4l5 4V6L7 10H3zm13.5 2A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z"/></svg>Dengarkan</button>
<button id="henti"><svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>Berhenti</button>
<span id="info"></span>
<script>
const potongan = __DATA__;
const synth = window.speechSynthesis;
const info = document.getElementById("info");
if (synth) { synth.getVoices(); }

function suaraIndonesia() {
  const daftar = synth.getVoices();
  return daftar.find(v => v.lang && v.lang.toLowerCase().replace("_", "-").startsWith("id")) || null;
}

function putar() {
  if (!synth) { info.textContent = "Browser ini tidak mendukung suara."; return; }
  synth.cancel();
  const suara = suaraIndonesia();
  info.textContent = suara ? "Sedang membaca..." :
    "Suara bahasa Indonesia tidak ditemukan; memakai suara bawaan.";
  potongan.forEach((kalimat, i) => {
    const u = new SpeechSynthesisUtterance(kalimat);
    u.lang = "id-ID";
    if (suara) { u.voice = suara; }
    u.onerror = () => { info.textContent = "Suara gagal diputar."; };
    if (i === potongan.length - 1 && suara) { u.onend = () => { info.textContent = ""; }; }
    synth.speak(u);
  });
}

document.getElementById("putar").onclick = putar;
document.getElementById("henti").onclick = () => { if (synth) { synth.cancel(); } info.textContent = ""; };
</script>
"""


def terapkan_tema() -> None:
    """Panggil sekali, tepat setelah st.set_page_config()."""
    st.markdown(_CSS, unsafe_allow_html=True)


def merek_html() -> str:
    import base64

    logo = base64.b64encode((_ASSETS / "logo.png").read_bytes()).decode()
    return (
        f'<div class="brand"><img src="data:image/png;base64,{logo}" alt="Logo">'
        '<div><b>Satu Data Aceh</b><span>Diskominfo Aceh</span></div></div>'
    )


def hero() -> None:
    """Judul besar di tengah, tampil selama belum ada percakapan."""
    st.markdown(
        f'<div class="hero"><span class="tag"><i></i>{LABEL_DOKUMEN}</span>'
        '<h1>Tanya Apa Saja tentang <em>Satu Data Aceh</em></h1>'
        '<p>Asisten yang menjawab hanya dari isi peraturan, lengkap dengan pasal dan halaman '
        'sumbernya. Ketik atau tanyakan lewat suara.</p></div>',
        unsafe_allow_html=True,
    )


def catatan_kaki() -> None:
    st.markdown(
        '<div class="catatan">Jawaban dibuat AI dari dokumen. Untuk keperluan resmi, '
        'periksa naskah asli di JDIH Aceh.</div>',
        unsafe_allow_html=True,
    )


def teks_user(isi: str) -> None:
    """Isi gelembung pengguna; penanda .msg-user membuatnya rata kanan."""
    aman = html.escape(isi, quote=False)
    st.markdown(f'<div class="msg-user"></div>\n\n{aman}', unsafe_allow_html=True)


# ---------- Suara: jawaban dibacakan ----------
def _bersihkan_untuk_suara(teks: str) -> str:
    teks = re.sub(r"[*_`#>]", "", teks)
    teks = re.sub(r"^[ \t]*[-\u2022][ \t]+", "", teks, flags=re.MULTILINE)
    teks = re.sub(r"(?<![A-Za-z])[a-z]\.[ \t]+", "", teks)
    teks = teks.replace("/", " ")
    return teks.strip()


def _pecah_untuk_suara(teks: str, maks: int = 200) -> list[str]:
    hasil: list[str] = []
    for bagian in re.split(r"(?<=[.!?;:])\s+|\n+", teks):
        bagian = bagian.strip()
        while len(bagian) > maks:
            titik = bagian.rfind(" ", 0, maks)
            titik = titik if titik > 0 else maks
            hasil.append(bagian[:titik].strip())
            bagian = bagian[titik:].strip()
        if bagian:
            hasil.append(bagian)
    return hasil


def _tampilkan_html_js(isi_html: str, tinggi: int) -> None:
    if hasattr(st, "iframe"):
        st.iframe(isi_html, height=tinggi)
    else:
        import streamlit.components.v1 as components

        components.html(isi_html, height=tinggi)


def tombol_dengar(teks: str) -> None:
    kalimat = _pecah_untuk_suara(_bersihkan_untuk_suara(teks))
    if not kalimat:
        return
    data = json.dumps(kalimat, ensure_ascii=False).replace("</", "<\\/")
    _tampilkan_html_js(_HTML_DENGAR.replace("__DATA__", data), 46)