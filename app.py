import json
import os
import time

import numpy as np
import streamlit as st
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

import ui

# set_page_config harus jadi perintah Streamlit pertama
st.set_page_config(page_title="Chatbot Satu Data Aceh", page_icon="assets/favicon.png")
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

KONTEKS:
{konteks}

PERTANYAAN: {tanya}

JAWABAN:"""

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


def panggil_llm(prompt):
    for percobaan in range(3):
        try:
            return client.models.generate_content(model=LLM_MODEL, contents=prompt).text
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
    return panggil_llm(prompt), hasil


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


def avatar_untuk(peran):
    return ui.AVATAR_USER if peran == "user" else ui.AVATAR_BOT


for pesan in st.session_state.riwayat:
    with st.chat_message(pesan["peran"], avatar=avatar_untuk(pesan["peran"])):
        st.markdown(pesan["isi"])
        if pesan.get("hasil") and TIDAK_ADA not in pesan["isi"]:
            tampilkan_sumber(pesan["hasil"])

tanya = st.chat_input("Tulis pertanyaan tentang Pergub Satu Data Aceh...")
if tanya:
    st.session_state.riwayat.append({"peran": "user", "isi": tanya})
    with st.chat_message("user", avatar=ui.AVATAR_USER):
        st.markdown(tanya)
    with st.chat_message("assistant", avatar=ui.AVATAR_BOT):
        with st.spinner("Mencari dan menyusun jawaban..."):
            try:
                jawaban, hasil = jawab(tanya, top_k, ambang)
            except Exception as e:
                jawaban, hasil = f"Terjadi kesalahan: {e}", None
        st.markdown(jawaban)
        if hasil and TIDAK_ADA not in jawaban:
            tampilkan_sumber(hasil)
    st.session_state.riwayat.append({"peran": "assistant", "isi": jawaban, "hasil": hasil})