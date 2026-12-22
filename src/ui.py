"""Tampilan (tema) Chatbot Pergub Satu Data Aceh.

Gaya: langit biru lembut, judul besar di tengah, kolom input kaca.
Berisi tema/CSS, bagian atas halaman, gelembung chat gaya WhatsApp, dan tombol suara
(jawaban dibacakan lewat suara bawaan browser), salin, dan umpan balik. Logika RAG ada di app.py.
"""
import html
import json
import re
from pathlib import Path

import streamlit as st

_ASSETS = Path(__file__).parent.parent / "assets"

AVATAR_BOT = str(_ASSETS / "logo.png")
AVATAR_USER = ":material/person:"

LABEL_DOKUMEN = "Pergub Aceh No. 24/2022 dan perubahannya (No. 22/2025)"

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

/* ---------- Panel Riwayat dan Pengaturan ---------- */
[data-testid="stPopoverBody"] {
    width: 330px !important; min-width: 0 !important; max-width: 92vw !important;
    background: #FFFFFF; border: 1px solid #DCE6F5; border-radius: 14px;
    padding: 8px !important; box-shadow: 0 14px 36px rgba(20, 50, 110, .18);
}
/* Pengaturan (berisi slider): lebih ramping dan renggang */
[data-testid="stPopoverBody"]:has([data-testid="stSlider"]) { width: 280px !important; padding: 16px !important; }
/* Riwayat: daftar rapat tanpa jarak antar baris */
[data-testid="stPopoverBody"]:not(:has([data-testid="stSlider"])) [data-testid="stVerticalBlock"] { gap: 0 !important; }
/* ruang cukup supaya menu terakhir tidak terpotong */
[data-testid="stPopoverBody"]:has(.st-key-menu_obrolan) { min-height: 270px; }

/* baris obrolan: rata, tanpa kotak */
[class*="st-key-baris_"] { position: relative; border-radius: 8px; padding: 0; gap: 0 !important; }
[class*="st-key-baris_"]:hover { background: rgba(15, 40, 90, .06); }
[class*="st-key-baris_"]:has(.st-key-menu_obrolan) { background: rgba(15, 40, 90, .09); }

/* judul obrolan */
[class*="st-key-buka_"] button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    border-radius: 8px !important; min-height: 0 !important;
    padding: 9px 36px 9px 10px !important;
    justify-content: flex-start !important; text-align: left;
    font-size: 14px; font-weight: 500; color: #0B2A5B !important;
}
[class*="st-key-buka_"] button > div { justify-content: flex-start; min-width: 0; }
[class*="st-key-buka_"] p {
    overflow: hidden; white-space: nowrap; text-overflow: ellipsis; text-align: left;
    font-size: 14px; margin: 0;
}

/* titik tiga: muncul hanya saat baris disorot atau menunya terbuka */
[class*="st-key-more_"] {
    position: absolute; right: 4px; top: 50%; transform: translateY(-50%);
    width: auto !important; z-index: 5; opacity: 0; transition: opacity .12s;
}
[class*="st-key-baris_"]:hover [class*="st-key-more_"],
[class*="st-key-baris_"]:has(.st-key-menu_obrolan) [class*="st-key-more_"] { opacity: 1; }
@media (hover: none) { [class*="st-key-more_"] { opacity: 1; } }
[class*="st-key-more_"] button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    border-radius: 8px !important; min-height: 0 !important; width: 28px; height: 28px;
    padding: 0 !important; color: #3F587F !important;
}
[class*="st-key-more_"] button:hover { background: rgba(15, 40, 90, .12) !important; }
[class*="st-key-baris_"]:has(.st-key-menu_obrolan) [class*="st-key-more_"] button {
    background: rgba(15, 40, 90, .12) !important;
}

/* menu melayang di atas daftar (seperti Claude) */
.st-key-menu_obrolan {
    position: absolute; top: calc(100% - 4px); right: 4px; z-index: 100;
    width: 210px; padding: 6px; gap: 0 !important;
    background: #FFFFFF; border: 1px solid #DCE6F5; border-radius: 14px;
    box-shadow: 0 12px 32px rgba(20, 50, 110, .22);
}
.st-key-menu_obrolan button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    border-radius: 8px !important; min-height: 0 !important; padding: 9px 12px !important;
    justify-content: flex-start !important; text-align: left;
    font-size: 14px; font-weight: 500; color: #0B2A5B !important;
}
.st-key-menu_obrolan button > div { justify-content: flex-start; }
.st-key-menu_obrolan button p { font-size: 14px; margin: 0; }
.st-key-menu_obrolan button:hover { background: rgba(15, 40, 90, .07) !important; }
.st-key-aksi_hapus { border-top: 1px solid #E3EAF6; margin-top: 4px; padding-top: 4px; }
.st-key-aksi_hapus button, .st-key-aksi_hapus button p { color: #D64545 !important; }
.st-key-aksi_hapus button:hover { background: rgba(214, 69, 69, .08) !important; }

/* mode ganti nama */
[class*="st-key-ok_"] button, [class*="st-key-batal_"] button {
    padding: 4px 10px !important; min-height: 0 !important; font-size: 13px !important;
}

/* ---------- Saran lanjutan dan ikon aksi ---------- */
[class*="st-key-saranlanjut_"] { margin-top: 10px; gap: 8px; }
[class*="st-key-saranlanjut_"] .stButton button {
    background: rgba(255,255,255,.7); font-weight: 600; font-size: 13px;
    padding: 6px 14px; text-align: left;
}
[class*="st-key-aksi_"] { margin-top: 2px; gap: 2px !important; align-items: center; }
[class*="st-key-fbsuka_"] button, [class*="st-key-fbtidak_"] button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    border-radius: 8px !important; min-height: 0 !important; width: 32px; height: 32px;
    padding: 0 !important; color: #5A7299 !important;
}
[class*="st-key-fbsuka_"] button:hover, [class*="st-key-fbtidak_"] button:hover {
    background: rgba(15, 40, 90, .08) !important; color: #0B2A5B !important;
}
/* jempol yang terpilih: biru, latar tipis, ikon penuh */
[class*="st-key-fbsuka_on_"] button, [class*="st-key-fbtidak_on_"] button {
    color: #1E63C9 !important; background: rgba(30, 99, 201, .14) !important;
}
[class*="st-key-fbsuka_on_"] button span, [class*="st-key-fbtidak_on_"] button span {
    font-variation-settings: "FILL" 1 !important;
}

/* ---------- Tampilan HP / layar kecil ---------- */
@media (max-width: 640px) {
    .block-container { padding-left: .8rem !important; padding-right: .8rem !important; padding-top: .8rem !important; }

    /* bilah atas: satu baris, tombol hanya ikon */
    .st-key-topbar {
        border-radius: 22px; padding: 6px 8px 6px 12px;
        flex-wrap: nowrap !important; gap: 6px !important;
    }
    .st-key-topbar_aksi { flex-wrap: nowrap !important; gap: 6px !important; }
    .st-key-topbar_aksi button { padding: 8px 12px !important; }
    .st-key-topbar_aksi button p { display: none; }
    .brand img { width: 32px; height: 32px; }
    .brand b { font-size: 14px; }
    .brand span { display: none; }

    /* halaman awal */
    .hero { padding-top: 2vh; }
    .hero .tag { font-size: 12px; padding: 5px 12px; }
    .hero h1 { font-size: clamp(30px, 9vw, 44px); margin: 16px auto 12px; }
    .hero p { font-size: 14.5px; }
    .st-key-tengah { margin-top: 18px; }
    [data-testid="stChatInput"] textarea { font-size: 15px; }
    .st-key-saran { gap: 8px; }
    .st-key-saran .stButton button { font-size: 13px; padding: 6px 14px; }
    .catatan { font-size: 11.5px; }

    /* percakapan */
    [data-testid="stChatMessage"] { padding: 10px 14px; max-width: 100%; gap: .6rem; }
    [data-testid="stChatMessage"]:has(.msg-user) { max-width: 88%; }
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 14.5px; line-height: 1.65; }
    [data-testid="stChatMessage"] ul { margin-left: .2rem; padding-left: 1rem; }
    [class*="st-key-saranlanjut_"] .stButton button { font-size: 12.5px; padding: 5px 12px; }

    /* panel Riwayat dan Pengaturan tidak boleh melebihi layar */
    [data-testid="stPopoverBody"] { width: min(330px, 92vw) !important; }
    [data-testid="stPopoverBody"]:has([data-testid="stSlider"]) { width: min(290px, 92vw) !important; }
}
/* layar sangat sempit: tinggal logo supaya ikon tombol muat */
@media (max-width: 420px) {
    .brand > div { display: none; }
}
</style>
"""

_HTML_AKSI = """
<meta charset="utf-8">
<style>
  body { margin: 0; display: flex; align-items: center; gap: 2px; font-family: system-ui, sans-serif; }
  button {
    width: 32px; height: 32px; display: inline-flex; align-items: center; justify-content: center;
    background: transparent; border: none; border-radius: 8px; cursor: pointer; color: #5A7299; padding: 0;
  }
  button:hover { background: rgba(15, 40, 90, .08); color: #0B2A5B; }
  svg { width: 17px; height: 17px; fill: currentColor; }
  .sembunyi { display: none; }
</style>
<button id="salin" title="Salin jawaban">
  <svg id="i-salin" viewBox="0 0 24 24"><path d="M16 1H4a2 2 0 0 0-2 2v14h2V3h12V1zm3 4H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2zm0 16H8V7h11v14z"/></svg>
  <svg id="i-ok" class="sembunyi" viewBox="0 0 24 24"><path d="M9 16.2 4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4z"/></svg>
</button>
<button id="suara" title="Dengarkan jawaban">
  <svg id="i-putar" viewBox="0 0 24 24"><path d="M3 10v4h4l5 4V6L7 10H3zm13.5 2A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z"/></svg>
  <svg id="i-henti" class="sembunyi" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>
</button>
<script>
const potongan = __DATA__;
const teksSalin = __TEKS__;
const synth = window.speechSynthesis;
const tombolSuara = document.getElementById("suara");
let sesi = 0, bicara = false;
if (synth) { synth.getVoices(); }

function tampil(id, ya) { document.getElementById(id).classList.toggle("sembunyi", !ya); }
function ikonSuara(sedangBicara) {
  bicara = sedangBicara;
  tampil("i-putar", !sedangBicara); tampil("i-henti", sedangBicara);
  tombolSuara.title = sedangBicara ? "Berhenti" : "Dengarkan jawaban";
}
function suaraIndonesia() {
  const daftar = synth.getVoices();
  return daftar.find(v => v.lang && v.lang.toLowerCase().replace("_", "-").startsWith("id")) || null;
}

tombolSuara.onclick = () => {
  if (!synth) { tombolSuara.title = "Browser ini tidak mendukung suara."; return; }
  if (bicara) { sesi++; synth.cancel(); ikonSuara(false); return; }
  sesi++; const saya = sesi;
  synth.cancel();
  const suara = suaraIndonesia();
  ikonSuara(true);
  potongan.forEach((kalimat, i) => {
    const u = new SpeechSynthesisUtterance(kalimat);
    u.lang = "id-ID";
    if (suara) { u.voice = suara; }
    u.onerror = () => { if (saya === sesi) { ikonSuara(false); } };
    if (i === potongan.length - 1) { u.onend = () => { if (saya === sesi) { ikonSuara(false); } }; }
    synth.speak(u);
  });
};

document.getElementById("salin").onclick = async () => {
  let ok = false;
  try { await navigator.clipboard.writeText(teksSalin); ok = true; } catch (e) {}
  if (!ok) {
    const ta = document.createElement("textarea");
    ta.value = teksSalin; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { ok = document.execCommand("copy"); } catch (e) {}
    ta.remove();
  }
  if (ok) {
    tampil("i-salin", false); tampil("i-ok", true);
    setTimeout(() => { tampil("i-salin", true); tampil("i-ok", false); }, 1500);
  }
};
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


def _tampilkan_html_js(isi_html: str, tinggi: int, lebar: int | None = None) -> None:
    if hasattr(st, "iframe"):
        st.iframe(isi_html, width=lebar or "stretch", height=tinggi)
    else:
        import streamlit.components.v1 as components

        components.html(isi_html, width=lebar, height=tinggi)


def baris_aksi(kunci, teks: str, saat_ubah, nilai_awal=None) -> None:
    """Baris ikon di bawah jawaban: salin, dengarkan/berhenti, suka, tidak suka."""
    kalimat = _pecah_untuk_suara(_bersihkan_untuk_suara(teks))
    data = json.dumps(kalimat, ensure_ascii=False).replace("</", "<\\/")
    salinan = json.dumps(teks, ensure_ascii=False).replace("</", "<\\/")
    isi = _HTML_AKSI.replace("__DATA__", data).replace("__TEKS__", salinan)
    with st.container(key=f"aksi_{kunci}", horizontal=True, vertical_alignment="center", gap="xsmall"):
        _tampilkan_html_js(isi, 36, 72)
        for nilai, nama, ikon, bantuan in ((1, "suka", ":material/thumb_up:", "Jawaban bagus"),
                                           (0, "tidak", ":material/thumb_down:", "Jawaban kurang tepat")):
            aktif = nilai_awal == nilai
            st.button("", icon=ikon, help=bantuan,
                      key=f"fb{nama}_{'on' if aktif else 'off'}_{kunci}",
                      on_click=saat_ubah, args=(kunci, None if aktif else nilai))