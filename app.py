import json
import os
import re
import time

import numpy as np
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer

import ui

# set_page_config harus jadi perintah Streamlit pertama
st.set_page_config(page_title="Chatbot Satu Data Aceh", page_icon="assets/favicon.png")
ui.terapkan_tema()

# Gelembung chat: pengguna di kanan, AI di kiri
st.markdown("""
<style>
div[data-testid="stChatMessage"] {
    width: fit-content !important;
    max-width: 85% !important;
    margin-left: 0 !important;
    margin-right: auto !important;
    border: 1px solid rgba(128,128,128,.25);
    border-radius: 16px 16px 16px 4px;
    padding: .75rem 1rem;
}
div[data-testid="stChatMessage"]:has(.penanda-user) {
    flex-direction: row-reverse;
    margin-left: auto !important;
    margin-right: 0 !important;
    background: #dcebfa !important;
    border-radius: 16px 16px 4px 16px;
}
div[data-testid="stChatMessage"]:has(.penanda-user) p {
    color: #10243e !important;
}
/* jawaban AI dibuat lebar penuh 85% supaya sumber dan tombol muat */
div[data-testid="stChatMessage"]:not(:has(.penanda-user)) {
    width: 85% !important;
}
div[data-testid="stElementContainer"]:has(.penanda-user) {
    display: none;
}
</style>
""", unsafe_allow_html=True)

load_dotenv()

CHUNKS_PATH = "data/chunks_24_2022.json"
EMB_PATH = "data/embeddings_e5small.npy"
EMB_MODEL = "intfloat/multilingual-e5-small"
LLM_MODEL = "gemini-3.5-flash-lite"

PROMPT = """Kamu adalah asisten yang menjawab pertanyaan tentang {dokumen}.

ATURAN:
1. Jawab HANYA berdasarkan KONTEKS di bawah. Jangan memakai pengetahuan lain.
2. Kalau jawabannya tidak ada di KONTEKS, jawab persis: "Informasi tersebut tidak ditemukan di dokumen."
3. Sebutkan pasal yang menjadi dasar jawaban, misalnya "(Pasal 14)".
4. Teks berasal dari hasil OCR dan bisa mengandung salah ketik kecil. Pahami maksudnya.
5. Jawab dalam bahasa Indonesia yang jelas dan ringkas.
6. Kalau jawabannya berupa daftar, tulis sebagai poin-poin, satu poin per baris.

KONTEKS:
{konteks}

PERTANYAAN: {tanya}

JAWABAN:"""

PROMPT_TRANSKRIP = """Tulis ulang ucapan dalam rekaman ini sebagai teks bahasa Indonesia.
Istilah yang mungkin muncul: Satu Data, Walidata, Produsen Data, Pembina Data, Pergub, SKPA, metadata.
Balas HANYA dengan teks ucapannya, jangan menjawab pertanyaannya.
Kalau tidak ada ucapan yang jelas, balas persis: KOSONG"""

TIDAK_ADA = "Informasi tersebut tidak ditemukan di dokumen."


@st.cache_resource
def muat_sumber():
    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)
    emb = np.load(EMB_PATH)
    model = SentenceTransformer(EMB_MODEL)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return chunks, emb, model, client


if not os.environ.get("GEMINI_API_KEY"):
    st.error("GEMINI_API_KEY belum diatur. Buat file .env di folder proyek berisi "
             "GEMINI_API_KEY=isi_kunci_kamu, lalu jalankan ulang aplikasi.")
    st.stop()

chunks, emb, model, client = muat_sumber()


def cari(tanya, top_k):
    q = model.encode([f"query: {tanya}"], normalize_embeddings=True)[0]
    skor = emb @ q
    # pasal yang disebut di pertanyaan diambil langsung berdasarkan nomornya
    disebut = {f"Pasal {n}" for n in re.findall(r"pasal\s*(\d+)", tanya.lower())}
    langsung = [i for i, c in enumerate(chunks) if c["pasal"] in disebut]
    sisa = max(top_k - len(langsung), 0)
    lain = [i for i in np.argsort(-skor) if i not in langsung][:sisa]
    return [(chunks[i], float(skor[i])) for i in langsung + lain]


def panggil_llm(isi):
    for percobaan in range(3):
        try:
            return client.models.generate_content(model=LLM_MODEL, contents=isi).text
        except Exception as e:
            if "429" in str(e) and percobaan < 2:
                time.sleep(20)
            else:
                raise


def transkrip(audio):
    bagian = types.Part.from_bytes(data=audio.getvalue(), mime_type="audio/wav")
    teks = (panggil_llm([PROMPT_TRANSKRIP, bagian]) or "").strip()
    return "" if teks == "KOSONG" else teks


def jawab(tanya, top_k, ambang):
    hasil = cari(tanya, top_k)
    if not re.search(r"pasal\s*\d+", tanya.lower()) and hasil[0][1] < ambang:
        return TIDAK_ADA, hasil
    konteks = "\n\n".join(
        f"[{c['pasal']}, halaman {c['hal_mulai']}-{c['hal_akhir']}]\n{c['teks']}"
        for c, _ in hasil
    )
    prompt = PROMPT.format(dokumen=hasil[0][0]["dokumen"], konteks=konteks, tanya=tanya)
    return panggil_llm(prompt), hasil


def tombol_suara(teks):
    """Tombol Dengarkan dan Berhenti, memakai suara bawaan browser (gratis)."""
    bersih = teks.replace("*", "").replace("#", "").replace("`", "")
    data = json.dumps(bersih).replace("<", "\\u003c")
    st.iframe("""
<style>
body { margin:0; font-family:sans-serif; font-size:13px; color:#666; }
button { padding:6px 12px; margin-right:6px; border:1px solid #999;
         border-radius:14px; background:#fff; color:#222; cursor:pointer; }
</style>
<button id="putar">🔊 Dengarkan</button><button id="stop">⏹ Berhenti</button>
<span id="info"></span>
<script>
const teks = __TEKS__;
const tts = window.speechSynthesis;
tts.getVoices();
document.getElementById("putar").onclick = () => {
  tts.cancel();
  const suara = tts.getVoices().find(v => v.lang.toLowerCase().startsWith("id"));
  if (!suara) document.getElementById("info").textContent = "Suara Indonesia tidak ditemukan";
  // dibaca per kalimat supaya jawaban panjang tidak terputus
  teks.split(/(?<=[.;:?!])\\s+|\\n+/).filter(k => k.trim()).forEach(k => {
    const u = new SpeechSynthesisUtterance(k);
    u.lang = "id-ID";
    if (suara) u.voice = suara;
    tts.speak(u);
  });
};
document.getElementById("stop").onclick = () => tts.cancel();
</script>
""".replace("__TEKS__", data), height=45)


# ---------- Tampilan ----------
ui.header()

with st.sidebar:
    ui.sidebar_brand()
    st.header("Pengaturan")
    ambang = st.slider("Ambang kemiripan penolakan", 0.50, 0.90, 0.72, 0.01)
    top_k = st.slider("Jumlah potongan yang dibaca", 2, 6, 5)
    st.caption("Kemiripan pencarian di bawah ambang akan langsung ditolak tanpa memanggil LLM. "
               "Angka kemiripan bukan tingkat akurasi.")
    if st.button("Hapus percakapan"):
        st.session_state.riwayat = []
        st.rerun()

if "riwayat" not in st.session_state:
    st.session_state.riwayat = []


def tampilkan_sumber(hasil):
    with st.expander("Sumber yang dibaca"):
        for c, s in hasil:
            st.markdown(f"**{c['pasal']}**, halaman {c['hal_mulai']}-{c['hal_akhir']} (kemiripan {s:.3f})")
            st.caption(c["teks"][:400] + ("..." if len(c["teks"]) > 400 else ""))


def pesan_user(teks):
    with st.chat_message("user", avatar=ui.AVATAR_USER):
        st.markdown('<span class="penanda-user"></span>', unsafe_allow_html=True)
        st.markdown(teks)


def pesan_bot(isi, hasil):
    st.markdown(isi)
    if hasil:  # pesan error tidak punya hasil
        tombol_suara(isi)
        if TIDAK_ADA not in isi:
            tampilkan_sumber(hasil)


for pesan in st.session_state.riwayat:
    if pesan["peran"] == "user":
        pesan_user(pesan["isi"])
    else:
        with st.chat_message("assistant", avatar=ui.AVATAR_BOT):
            pesan_bot(pesan["isi"], pesan.get("hasil"))

masukan = st.chat_input("Ketik atau rekam pertanyaanmu...", accept_audio=True)
if masukan:
    tanya = (masukan.text or "").strip()
    if not tanya and masukan.audio:
        with st.spinner("Mengubah suara jadi teks..."):
            try:
                tanya = transkrip(masukan.audio)
                if not tanya:
                    st.warning("Suaranya tidak terdengar jelas. Coba rekam lagi.")
            except Exception as e:
                st.error(f"Gagal memproses rekaman: {e}")

    if tanya:
        st.session_state.riwayat.append({"peran": "user", "isi": tanya})
        pesan_user(tanya)
        with st.chat_message("assistant", avatar=ui.AVATAR_BOT):
            with st.spinner("Mencari dan menyusun jawaban..."):
                try:
                    jawaban, hasil = jawab(tanya, top_k, ambang)
                except Exception as e:
                    jawaban, hasil = f"Terjadi kesalahan: {e}", None
            pesan_bot(jawaban, hasil)
        st.session_state.riwayat.append({"peran": "assistant", "isi": jawaban, "hasil": hasil})