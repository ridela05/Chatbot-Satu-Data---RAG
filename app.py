import json
import os
import time

import numpy as np
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer

import riwayat
import ui

# set_page_config harus jadi perintah Streamlit pertama
st.set_page_config(page_title="Chatbot Satu Data Aceh", page_icon="assets/favicon.png",
                   layout="wide", initial_sidebar_state="collapsed")
ui.terapkan_tema()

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
6. Kalau jawabannya berupa beberapa butir (misalnya daftar tugas), tulis sebagai daftar poin: satu butir per baris, diawali tanda "-".

KONTEKS:
{konteks}

PERTANYAAN: {tanya}

JAWABAN:"""

PROMPT_TRANSKRIPSI = """Transkripsikan rekaman suara ini apa adanya dalam bahasa Indonesia.
Pembicara menanyakan sesuatu tentang peraturan Satu Data. Istilah yang mungkin muncul:
Walidata, Walidata Pendukung, Pembina Data, Produsen Data, Satu Data, SKPA, Bappeda,
Diskominsa, metadata, interoperabilitas, kode referensi, data induk, data prioritas, Pasal.
Keluarkan HANYA teks transkripsinya, tanpa tambahan apa pun.
Kalau tidak ada ucapan yang jelas, keluarkan persis: KOSONG"""

TIDAK_ADA = "Informasi tersebut tidak ditemukan di dokumen."


@st.cache_resource
def muat_sumber():
    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)
    emb = np.load(EMB_PATH)
    model = SentenceTransformer(EMB_MODEL)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return chunks, emb, model, client


# Pesan yang jelas kalau API key belum diatur
if not os.environ.get("GEMINI_API_KEY"):
    st.error("GEMINI_API_KEY belum diatur. Buat file .env di folder proyek berisi "
             "GEMINI_API_KEY=isi_kunci_kamu, lalu jalankan ulang aplikasi.")
    st.stop()

chunks, emb, model, client = muat_sumber()


def cari(tanya, top_k):
    q = model.encode([f"query: {tanya}"], normalize_embeddings=True)[0]
    skor = emb @ q
    urut = np.argsort(-skor)[:top_k]
    return [(chunks[i], float(skor[i])) for i in urut]


def panggil_llm(isi):
    """isi: teks prompt, atau daftar [teks, bagian audio]. Mengembalikan teks."""
    for percobaan in range(3):
        try:
            respons = client.models.generate_content(model=LLM_MODEL, contents=isi)
            return respons.text or ""
        except Exception as e:
            if "429" in str(e) and percobaan < 2:
                time.sleep(20)
            else:
                raise


def jawab(tanya, top_k, ambang):
    hasil = cari(tanya, top_k)
    skor_tertinggi = hasil[0][1]
    if skor_tertinggi < ambang:
        return TIDAK_ADA, hasil
    konteks = "\n\n".join(
        f"[{c['pasal']}, halaman {c['hal_mulai']}-{c['hal_akhir']}]\n{c['teks']}"
        for c, _ in hasil
    )
    prompt = PROMPT.format(dokumen=hasil[0][0]["dokumen"], konteks=konteks, tanya=tanya)
    teks = panggil_llm(prompt).strip()
    return (teks or "Jawaban kosong. Coba ulangi pertanyaannya."), hasil


def transkripsi(audio_bytes):
    """Ubah rekaman suara (WAV) jadi teks lewat Gemini. Kosong kalau tidak jelas."""
    bagian_audio = types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
    teks = panggil_llm([PROMPT_TRANSKRIPSI, bagian_audio]).strip().strip('"').strip()
    return "" if teks.upper().startswith("KOSONG") else teks


# ---------- Tampilan ----------
if "riwayat" not in st.session_state:
    st.session_state.riwayat = []
if "antri" not in st.session_state:
    st.session_state.antri = None  # pertanyaan yang menunggu diproses


def tampilkan_sumber(hasil):
    with st.expander("Sumber yang dibaca"):
        for c, s in hasil:
            st.markdown(f"**{c['pasal']}**, halaman {c['hal_mulai']}-{c['hal_akhir']} (kemiripan {s:.3f})")
            st.caption(c["teks"][:400] + ("..." if len(c["teks"]) > 400 else ""))


def tampilkan_pesan_user(isi, dari_suara=False):
    with st.chat_message("user", avatar=ui.AVATAR_USER):
        ui.teks_user(isi)
        if dari_suara:
            st.caption("Ditranskripsi dari suara")


def isi_gelembung_bot(isi, hasil, bisa_suara):
    st.markdown(isi)
    if hasil and TIDAK_ADA not in isi:
        tampilkan_sumber(hasil)
    if bisa_suara:
        ui.tombol_dengar(isi)


def kolom_input(kunci):
    """Kolom tanya dengan ikon mikrofon. Mengembalikan {"teks","audio"} atau None."""
    teks_bantu = "Ketik atau rekam pertanyaanmu..."
    try:
        nilai = st.chat_input(teks_bantu, key=kunci, accept_audio=True)
    except TypeError:  # Streamlit lama tanpa input suara
        nilai = st.chat_input(teks_bantu, key=kunci)
    if not nilai:
        return None
    if isinstance(nilai, str):
        return {"teks": nilai, "audio": None}
    get = (lambda k: nilai.get(k)) if isinstance(nilai, dict) else (lambda k: getattr(nilai, k, None))
    audio = get("audio")
    return {"teks": (get("text") or "").strip(), "audio": audio.getvalue() if audio else None}


def antrikan(item):
    st.session_state.antri = item
    st.rerun()


def proses(item):
    """Ubah suara jadi teks (kalau perlu), tampilkan gelembung, lalu jawab."""
    st.session_state.antri = None
    tanya, dari_suara = item["teks"], False
    if not tanya and item["audio"]:
        with st.spinner("Mengubah suara menjadi teks..."):
            try:
                tanya = transkripsi(item["audio"])
                dari_suara = True
            except Exception as e:
                st.error(f"Gagal mengubah suara menjadi teks: {e}")
                return
        if not tanya:
            st.warning("Suara tidak terdengar jelas. Coba rekam lagi dengan lebih dekat ke mikrofon.")
            return
    if not tanya:
        return
    st.session_state.riwayat.append({"peran": "user", "isi": tanya, "dari_suara": dari_suara})
    tampilkan_pesan_user(tanya, dari_suara)
    with st.chat_message("assistant", avatar=ui.AVATAR_BOT):
        with st.spinner("Mencari dan menyusun jawaban..."):
            try:
                jawaban, hasil = jawab(tanya, st.session_state.get("top_k", 5),
                                       st.session_state.get("ambang", 0.72))
            except Exception as e:
                jawaban, hasil = f"Terjadi kesalahan: {e}", None
        bisa_suara = hasil is not None
        isi_gelembung_bot(jawaban, hasil, bisa_suara)
    st.session_state.riwayat.append(
        {"peran": "assistant", "isi": jawaban, "hasil": hasil, "bisa_suara": bisa_suara}
    )
    riwayat.simpan(st.session_state.riwayat)
    st.rerun()  # supaya daftar Riwayat langsung terbarui


# ---------- Bilah atas ----------
with st.container(key="topbar", horizontal=True, horizontal_alignment="distribute"):
    st.markdown(ui.merek_html(), unsafe_allow_html=True)
    with st.container(horizontal=True, horizontal_alignment="right", width="content"):
        riwayat.tombol_riwayat()
        with st.popover("Pengaturan", icon=":material/tune:"):
            st.slider("Ambang kemiripan penolakan", 0.50, 0.90, 0.72, 0.01, key="ambang")
            st.slider("Jumlah potongan yang dibaca", 2, 6, 5, key="top_k")
            st.caption("Kemiripan di bawah ambang langsung ditolak tanpa memanggil LLM. "
                       "Angka kemiripan bukan tingkat akurasi.")
        if st.button("Percakapan baru", type="primary", icon=":material/add:"):
            st.session_state.riwayat = []
            st.session_state.antri = None
            riwayat.obrolan_baru()
            st.rerun()

# ---------- Halaman awal ----------
if not st.session_state.riwayat and st.session_state.antri is None:
    ui.hero()
    with st.container(key="tengah"):
        item = kolom_input("input_hero")
    if item:
        antrikan(item)
    with st.container(key="saran", horizontal=True, horizontal_alignment="center"):
        for i, s in enumerate(ui.SARAN):
            if st.button(s, key=f"saran_{i}"):
                antrikan({"teks": s, "audio": None})
    ui.catatan_kaki()
    st.stop()

# ---------- Percakapan ----------
with st.container(key="riwayat"):
    for pesan in st.session_state.riwayat:
        if pesan["peran"] == "user":
            tampilkan_pesan_user(pesan["isi"], pesan.get("dari_suara", False))
        else:
            with st.chat_message("assistant", avatar=ui.AVATAR_BOT):
                isi_gelembung_bot(pesan["isi"], pesan.get("hasil"), pesan.get("bisa_suara", False))
    if st.session_state.antri is not None:
        proses(st.session_state.antri)

item = kolom_input("input_bawah")
if item:
    antrikan(item)