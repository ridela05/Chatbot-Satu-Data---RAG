# Chatbot RAG: cari potongan peraturan yang relevan, lalu Gemini menjawab berdasarkan potongan itu
import html
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer

# Modul buatan sendiri: riwayat obrolan, pengolahan dokumen, tampilan, dan suara
from src import chat_history, corpus, retrieval, ui, voice

# set_page_config harus jadi perintah Streamlit pertama
st.set_page_config(page_title="Chatbot Satu Data Aceh", page_icon="assets/favicon.png",
                   layout="wide", initial_sidebar_state="collapsed")
ui.terapkan_tema()
voice.pasang()

# Baca GEMINI_API_KEY dari file .env
load_dotenv()

# Model embedding (untuk pencarian) dan model LLM (untuk menjawab)
EMB_MODEL = "intfloat/multilingual-e5-small"
LLM_MODEL = "gemini-3.5-flash-lite"

# Prompt untuk pertanyaan umum: aturan menjawab + konteks + saran lanjutan
PROMPT = """Kamu adalah asisten yang menjawab pertanyaan tentang {dokumen}.

ATURAN:
1. Jawab HANYA berdasarkan KONTEKS di bawah. Jangan memakai pengetahuan lain.
2. Kalau jawabannya tidak ada di KONTEKS, jawab persis: "Informasi tersebut tidak ditemukan di dokumen."
3. Sebutkan dasar jawaban selengkap mungkin: pasal, lalu ayat, huruf, atau angka yang tertulis di KONTEKS, beserta dokumennya, misalnya "(Pasal 1 angka 22 Pergub 24/2022)" atau "(Pasal 12C ayat (2) Pergub 22/2025)". Untuk definisi di Pasal 1, sebutkan angkanya. Kalau tidak ada ayat atau angkanya, cukup pasalnya. Jangan mengarang nomor.
4. Teks berasal dari hasil OCR dan bisa mengandung salah ketik kecil. Pahami maksudnya.
5. Jawab dalam bahasa Indonesia yang jelas dan ringkas.
6. Kalau jawabannya berupa beberapa butir (misalnya daftar tugas), tulis satu butir per baris diawali huruf "a.", "b.", "c." dan seterusnya, mengikuti huruf asli di KONTEKS kalau ada. Kalau di dalam huruf ada angka 1., 2., pertahankan angkanya. Jangan pakai tanda "-" atau bulatan. Urutan dan huruf tiap butir WAJIB sama persis dengan KONTEKS (a, b, c, d, e), jangan diacak, dilompati, atau ditukar. Tulis sitasinya di baris tersendiri setelah daftar.
7. KONTEKS berasal dari dua dokumen: Pergub 24/2022 (aturan dasar) dan Pergub 22/2025 (peraturan perubahan). Setiap potongan memuat nama dokumen dan statusnya. Pasal yang berstatus DIHAPUS atau telah DIUBAH oleh Pergub 22/2025 tidak berlaku menurut versi lamanya: jawab dengan versi Pergub 22/2025, dan sebutkan bahwa pasal lamanya sudah dihapus atau diubah. Jangan menyajikan isi pasal yang DIHAPUS sebagai aturan yang berlaku.
8. Kalau jawaban mengenai hal yang sama berasal dari kedua dokumen dan tidak ada yang dinyatakan dihapus atau diubah, jelaskan berurutan dalam dua paragraf: paragraf pertama diawali "Berdasarkan Pergub 24/2022, ...", paragraf kedua diawali "Kemudian, Pergub 22/2025 menambahkan bahwa ...". Di tiap paragraf, sebutkan untuk tugas atau keperluan apa ketentuan itu berlaku sesuai KONTEKS (kalau pasalnya merujuk ke ayat lain, sebutkan isi ayat yang dirujuk), lalu sitasinya. Jangan memilih sendiri mana yang berlaku, dan jangan menyebut salah satunya sebagai aturan lama. Paragraf pertama sekaligus menjadi kalimat pembuka (menggantikan aturan 9): jangan menulis kalimat lain sebelumnya.
9. SELALU awali jawaban dengan kalimat pembuka yang sesuai pertanyaan, misalnya "Berdasarkan dokumen, Standar Data meliputi:" atau "Berdasarkan dokumen, metadata adalah ...". Jangan langsung memulai dengan daftar. Pengecualian hanya untuk jawaban di aturan 2.
10. Ikuti format peraturan: kalau jawaban berasal dari ayat, tulis penanda ayatnya, misalnya "(2)", sesuai KONTEKS, dan pakai penanda huruf atau angka yang sama dengan aslinya. Tiap ayat dan butir di baris tersendiri.

SARAN LANJUTAN: kalau kamu menjawab dari KONTEKS, setelah jawaban selesai tulis satu baris "###SARAN",
lalu tepat 3 pertanyaan lanjutan singkat (maksimal 10 kata) yang jawabannya ada di dokumen,
satu per baris diawali "- ". Jangan tulis bagian ini kalau jawabanmu "Informasi tersebut tidak ditemukan di dokumen."

KONTEKS:
{konteks}

PERTANYAAN: {tanya}

JAWABAN:"""

# Prompt khusus kalau pengguna menyebut nomor pasal: tampilkan isi pasal lengkap
PROMPT_PASAL = """Kamu adalah asisten yang menjelaskan isi {dokumen}.

Pengguna menanyakan isi pasal tertentu. KONTEKS di bawah adalah seluruh potongan pasal itu, berurutan.

ATURAN:
1. Jawab HANYA berdasarkan KONTEKS. Jangan memakai pengetahuan lain.
2. SELALU buka dengan satu kalimat pembuka yang sesuai pertanyaan, misalnya "Berdasarkan dokumen, Pasal 2 Pergub 24/2022 menjelaskan tentang ...".
3. Kalau pertanyaan menyebut ayat, huruf, atau butir tertentu, jawab hanya bagian itu. Selain itu, tulis isi pasalnya lengkap sesuai urutan asli, tanpa ada yang dilewati atau digabung.
4. Ikuti bentuk asli teks di KONTEKS: kalau pasalnya hanya paragraf, tulis sebagai paragraf tanpa nomor. Kalau punya ayat (1), (2) atau huruf a, b, pakai penanda yang sama persis, jangan diganti angka 1., 2. atau tanda "-". Salin kalimatnya, jangan diringkas, hanya salah ketik OCR yang boleh diperbaiki.
5. Kalau ada lebih dari satu pasal, pisahkan dengan judul "Pasal N" masing-masing. Kalau pasal yang sama ada di dua dokumen, tulis terpisah ("Pasal N menurut Pergub 24/2022" lalu "Pasal N menurut Pergub 22/2025") dan jelaskan statusnya.
6. Teks berasal dari OCR dan bisa mengandung salah ketik kecil. Pahami maksudnya.
7. Jangan menulis "antara lain" dan jangan memotong daftar di tengah.
8. Jawab dalam bahasa Indonesia.
9. Pasal yang berstatus DIHAPUS atau DIUBAH oleh Pergub 22/2025: sebutkan statusnya. Jangan menyajikan isi pasal yang DIHAPUS sebagai aturan yang berlaku.

SARAN LANJUTAN: kalau kamu menjawab dari KONTEKS, setelah jawaban selesai tulis satu baris "###SARAN",
lalu tepat 3 pertanyaan lanjutan singkat (maksimal 10 kata) yang jawabannya ada di dokumen,
satu per baris diawali "- ". Jangan tulis bagian ini kalau jawabanmu "Informasi tersebut tidak ditemukan di dokumen."

KONTEKS:
{konteks}

PERTANYAAN: {tanya}

JAWABAN:"""

# Prompt untuk mengubah rekaman suara menjadi teks
PROMPT_TRANSKRIPSI = """Transkripsikan rekaman suara ini apa adanya dalam bahasa Indonesia.
Pembicara menanyakan sesuatu tentang peraturan Satu Data. Istilah yang mungkin muncul:
Walidata, Walidata Pendukung, Pembina Data, Produsen Data, Satu Data, SKPA, Bappeda,
Diskominsa, metadata, interoperabilitas, kode referensi, data induk, data prioritas, Pasal.
Keluarkan HANYA teks transkripsinya, tanpa tambahan apa pun.
Kalau tidak ada ucapan yang jelas, keluarkan persis: KOSONG"""

# Jawaban baku kalau informasi tidak ada (dipakai juga untuk menyembunyikan sumber dan saran)
TIDAK_ADA = "Informasi tersebut tidak ditemukan di dokumen."


# Muat model, potongan dokumen, embedding, dan klien Gemini. Di-cache supaya cukup sekali
@st.cache_resource
def muat_sumber():
    model = SentenceTransformer(corpus.EMB_MODEL)
    chunks, emb = corpus.muat_korpus(model)  # kedua dokumen; embedding dibuat otomatis kalau belum ada
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return chunks, emb, model, client


# Pesan yang jelas kalau API key belum diatur
if not os.environ.get("GEMINI_API_KEY"):
    st.error("GEMINI_API_KEY belum diatur. Buat file .env di folder proyek berisi "
             "GEMINI_API_KEY=isi_kunci_kamu, lalu jalankan ulang aplikasi.")
    st.stop()

chunks, emb, model, client = muat_sumber()


# pasal yang dihapus Pergub 22/2025 -> pasal pengganti yang mengatur hal yang sama
PENGGANTI = {"14": "12C", "15": "12D", "16": "12E"}


# pertanyaan definisi ("apa itu ...") selalu ikut membaca Pasal 1 (Ketentuan Umum)
POLA_DEFINISI = r"\b(apa itu|yang dimaksud|pengertian|definisi|itu apa)\b"


# Pencarian hybrid: gabungkan kemiripan embedding dan pencarian kata kunci
def cari(tanya, top_k):
    # ubah pertanyaan jadi vektor (awalan 'query:' wajib untuk model E5)
    q = model.encode([f"query: {tanya}"], normalize_embeddings=True)[0]
    skor = emb @ q
    urut_dense = np.argsort(-skor)
    aktif = []
    for i, c in enumerate(chunks):
        if c.get("diubah_oleh") == "dihapus" or c.get("status") == "dihapus":
            continue
        if c.get("diubah_oleh") == "diubah":
            continue
        aktif.append(i)

    # Pertahankan pasal pengganti yang terkait dengan pasal terhapus dan relevan secara semantik.
    ambil_pengganti = set()
    jumlah_aktif = 0
    for i in urut_dense:
        c = chunks[i]
        pid = corpus.id_pasal(c["pasal"])
        if c.get("diubah_oleh") == "dihapus" or c.get("status") == "dihapus":
            if pid in PENGGANTI:
                ambil_pengganti.add(PENGGANTI[pid])
            continue
        if c.get("diubah_oleh") == "diubah":
            continue
        jumlah_aktif += 1
        if jumlah_aktif == top_k:
            break

    urut_hybrid = retrieval.hybrid_rank(
        tanya, [chunks[i] for i in aktif], [float(skor[i]) for i in aktif]
    )
    urut_indeks = [aktif[i] for i in urut_hybrid]
    dipilih = set(urut_indeks[:top_k])
    if aktif and top_k > 0:
        # Pertahankan kandidat terbaik secara semantik untuk pemeriksaan ambang penolakan.
        terbaik_dense = max(aktif, key=lambda i: float(skor[i]))
        if terbaik_dense not in dipilih:
            if len(dipilih) >= top_k:
                dipilih.discard(urut_indeks[top_k - 1])
            dipilih.add(terbaik_dense)

    # Tambahkan pasal pengganti dari Pergub 22/2025 yang terdeteksi.
    for pid in ambil_pengganti:
        for i, c in enumerate(chunks):
            if c["dok_id"] == "22_2025" and corpus.id_pasal(c["pasal"]) == pid:
                dipilih.add(i)

    # Pertanyaan definisi selalu membaca Pasal 1 Pergub 24/2022.
    if re.search(POLA_DEFINISI, tanya, flags=re.IGNORECASE):
        for i, c in enumerate(chunks):
            if c["dok_id"] == "24_2022" and corpus.id_pasal(c["pasal"]) == "1":
                dipilih.add(i)

    posisi = {i: urutan for urutan, i in enumerate(urut_indeks)}
    return [
        (chunks[i], float(skor[i]))
        for i in sorted(dipilih, key=lambda index: posisi.get(index, len(posisi)))
    ]


# Panggil Gemini tanpa streaming; coba ulang (maks. 3x) kalau kena limit 429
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


PENANDA_SARAN = "###SARAN"


def _stream_mentah(prompt, wadah):
    """Generator jawaban bertahap untuk st.write_stream.
    Bagian setelah ###SARAN tidak ditampilkan; pertanyaan lanjutannya disimpan di wadah["saran"]."""
    buf, sisa, ketemu, ada_keluaran = "", "", False, False
    # streaming jawaban; buf = teks yang belum ditampilkan, sisa = bagian saran
    for percobaan in range(3):
        try:
            for potongan in client.models.generate_content_stream(model=LLM_MODEL, contents=prompt):
                t = potongan.text or ""
                if not t:
                    continue
                if ketemu:
                    sisa += t
                    continue
                buf += t
                i = buf.find(PENANDA_SARAN)
                if i >= 0:
                    ketemu = True
                    sisa = buf[i + len(PENANDA_SARAN):]
                    if buf[:i]:
                        ada_keluaran = True
                        yield buf[:i]
                    buf = ""
                else:  # tahan ekor sepanjang penanda, siapa tahu penanda terpotong antar potongan
                    aman = len(buf) - (len(PENANDA_SARAN) - 1)
                    if aman > 0:
                        ada_keluaran = True
                        yield buf[:aman]
                        buf = buf[aman:]
            break
        except Exception as e:
            if "429" in str(e) and percobaan < 2 and not ada_keluaran:
                buf, sisa, ketemu = "", "", False
                time.sleep(20)
            else:
                raise
    if buf and not ketemu:
        yield buf
    # bersihkan baris saran, ambil maksimal 3
    saran = []
    for baris in sisa.splitlines():
        baris = baris.strip().lstrip("-\u2022*0123456789. ").strip()
        if len(baris) > 5 and any(ch.isalpha() for ch in baris):
            saran.append(baris)
    wadah["saran"] = saran[:3]


JEDA_KATA = 0.012  # detik per kata; naikkan kalau ingin mengetik lebih lambat


def stream_llm(prompt, wadah):
    """Seperti _stream_mentah, tapi dipecah per kata dengan jeda kecil supaya efek mengetik
    selalu terlihat, walau Gemini mengirim potongan besar sekaligus."""
    for potongan in _stream_mentah(prompt, wadah):
        for kata in re.findall(r"\S+\s*|\s+", potongan):
            yield kata
            time.sleep(JEDA_KATA)


# Deteksi nomor pasal di pertanyaan, termasuk daftar dan rentang (rentang dibatasi)
def nomor_pasal(tanya):
    """Ambil nomor pasal di pertanyaan: 'pasal 5', 'pasal 12C', 'pasal 5 dan 6', 'pasal 5-7'. Hasil: ['5', '12C', ...]."""
    m = re.search(r"pasal\s*((?:\d+[A-Za-z]?(?![A-Za-z])(?:\s*(?:,|dan|&|-|sampai|hingga|s\.d\.)\s*)?)+)",
                  tanya, flags=re.IGNORECASE)
    if not m:
        return []
    bagian = m.group(1)
    pola_rentang = r"(\d+)\s*(?:-|sampai|hingga|s\.d\.)\s*(\d+)"
    nomor = set()
    # rentang pasal berhuruf: "12C sampai 12E" -> 12C, 12D, 12E
    pola_huruf = r"(\d+)([A-Za-z])\s*(?:-|sampai|hingga|s\.d\.)\s*\1([A-Za-z])"
    for angka, awal, akhir in re.findall(pola_huruf, bagian, flags=re.IGNORECASE):
        nomor.update(f"{angka}{chr(h)}" for h in range(ord(awal.upper()), ord(akhir.upper()) + 1))
    for a, b in re.findall(pola_rentang, bagian):
        nomor.update(str(n) for n in range(int(a), min(int(b), int(a) + 20) + 1))
    nomor.update(x.upper() for x in re.findall(r"\d+[A-Za-z]?", re.sub(pola_rentang, " ", bagian)))
    return sorted(nomor, key=corpus.kunci_urut)


# Ambil semua potongan milik pasal yang diminta (tanpa pencarian makna)
def cari_pasal(nomor):
    """Semua potongan dari pasal yang diminta, di kedua dokumen. Urut: nomor pasal, dokumen, halaman."""
    diminta = set(nomor)
    hasil = []
    for urutan, c in enumerate(chunks):
        pid = corpus.id_pasal(c["pasal"])
        if pid in diminta:
            hasil.append((corpus.kunci_urut(pid), c["dok_urutan"], c["hal_mulai"], urutan, c))
    hasil.sort(key=lambda x: x[:4])
    return [(c, 1.0) for *_, c in hasil]


# Buang sisa teks halaman dari PDF (kaki halaman, kata sambung "(3) Walidata . . /9") sebelum dibaca model
def bersihkan(teks):
    teks = re.sub(r"(?m)^.*(?:PND\S*AZIZ|SUBBAG PA).*$", "", teks)
    teks = re.sub(r"(?:(?:\(\d+\)|\b[a-z]\.)[ \t]*)?\b(?:Pasal[ \t]*\w+|[A-Za-z-]+)[ \t]*(?:\.[ \t]*){2,}/[ \t]*\d+", "", teks)
    teks = re.sub(r"(?<=[;.])\s*4G(?=\s|$)", "", teks)  # paraf kaki halaman Pasal 4
    # di kedua Pergub, "dan/" selalu diikuti "atau"; kata lain berarti salah tulis model
    teks = re.sub(r"\bdan/(?!\s*a[ \t]*tau\b)\s*[A-Za-z]+", "dan/atau", teks)
    teks = re.sub(r"\bdan/\s+(?=a[ \t]*tau\b)", "dan/", teks)
    return re.sub(r"\ba[ \t]+tau\b", "atau", teks)


# Pengaman: model kadang menukar atau mengganti butir, jadi daftarnya diambil ulang dari teks sumber
def _kata(butir):
    """Butir tanpa tanda baca dan "dan/atau" di ujung, untuk dibandingkan."""
    butir = re.sub(r"[;.,]?\s*(?:dan/\s*atau|dan|atau)?\s*$", "", butir.strip().lower())
    return re.sub(r"\W", "", butir)


def daftar_sumber(teks):
    """Ambil daftar a, b, c yang utuh dari teks peraturan, lengkap dengan tanda bacanya."""
    teks = " ".join(teks.split())
    pola = r"([a-z])\.\s*((?:(?![;:]|\.(?:\s|$)).)+(?:[;.](?:\s*(?:dan/\s*atau|dan|atau)(?=\s*[a-z]\.))?|:|$))"
    semua, daftar, ujung = [], [], 0
    for m in re.finditer(r"(?<![\w/])" + pola, teks):
        huruf, isi = m.group(1), m.group(2).strip()
        lanjut = daftar and ord(huruf) == ord("a") + len(daftar) and not teks[ujung:m.start()].strip()
        if lanjut:
            daftar.append(isi)
        else:
            semua.append(daftar)
            daftar = [isi] if huruf == "a" else []
        ujung = m.end()
    semua.append(daftar)
    # hanya daftar utuh: butir terakhir diakhiri titik, dan tidak ada yang bercabang (":")
    return [d for d in semua if len(d) > 1 and d[-1].endswith(".") and not any(x.endswith(":") for x in d)]


def samakan_dengan_sumber(jawaban, hasil):
    """Kalau daftar di jawaban sebagian besar cocok dengan satu daftar di sumber, pakai teks sumbernya."""
    sumber = [d for c, _ in (hasil or []) for d in daftar_sumber(bersihkan(c["teks"]))]
    baris = jawaban.split("\n")
    pola = r"\s*(?:[-*\u2022]\s+)?[a-z]\.\s+(.*)"
    i = 0
    while i < len(baris):
        j = i
        while j < len(baris) and re.match(pola, baris[j]):
            j += 1
        if j - i > 1 and sumber:
            butir = {_kata(re.match(pola, b).group(1)) for b in baris[i:j]}
            cocok = lambda d: len(butir & {_kata(x) for x in d})
            terbaik = max(sumber, key=cocok)
            if len(terbaik) == j - i and cocok(terbaik) >= max(2, 0.6 * len(terbaik)):
                baris[i:j] = [f"{chr(97 + n)}. " + re.sub(r";(?=\w)", "; ", isi) for n, isi in enumerate(terbaik)]
        i = max(j, i + 1)
    return "\n".join(baris)


# Inti RAG: pilih cara mencari, lalu susun prompt atau beri jawaban langsung
def siapkan(tanya, top_k, ambang):
    """Cari bagian dokumen yang relevan. Mengembalikan (prompt, hasil, jawaban_langsung)."""
    nomor = nomor_pasal(tanya)
    pasal_utuh = bool(nomor)
    if pasal_utuh:
        hasil = cari_pasal(nomor)      # pasal disebut langsung: lewati ambang kemiripan
        if not hasil:
            return None, [], TIDAK_ADA  # nomor pasal tidak ada di dokumen
        dihapus = {corpus.id_pasal(c["pasal"]) for c, _ in hasil if c.get("status") == "dihapus"}
        if set(nomor) <= dihapus:  # semua pasal yang ditanya sudah dihapus: jawab langsung
            daftar = ", ".join(nomor)
            return None, hasil, (f"Pasal {daftar} Pergub 24/2022 sudah **dihapus** oleh Pergub 22/2025 "
                                 "dan **tidak berlaku lagi**. Isi lamanya bisa dibaca di \"Sumber yang dibaca\".")
    else:
        hasil = cari(tanya, top_k)
        # Ambang tetap memakai kemiripan embedding, bukan skor gabungan hybrid.
        if not hasil or max(sk for _, sk in hasil) < ambang:
            return None, hasil, TIDAK_ADA
    # gabungkan potongan jadi konteks, lengkap dengan label dokumen, pasal, dan halaman
    konteks = "\n\n".join(
        f"[{c['dok_singkat']}, {c['pasal']}, halaman {c['hal_mulai']}-{c['hal_akhir']}"
        + (f" | {corpus.catatan_status(c)}" if corpus.catatan_status(c) else "") + f"]\n{bersihkan(c['teks'])}"
        for c, _ in hasil
    )
    templat = PROMPT_PASAL if pasal_utuh else PROMPT
    prompt = templat.format(dokumen=corpus.NAMA_KORPUS, konteks=konteks, tanya=tanya)
    return prompt, hasil, None

# ---------- Suara diubah jadi teks oleh Gemini ----------
def transkripsi(audio_bytes):
    """Ubah rekaman suara (WAV) jadi teks lewat Gemini. Kosong kalau tidak jelas."""
    bagian_audio = types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
    teks = panggil_llm([PROMPT_TRANSKRIPSI, bagian_audio]).strip().strip('"').strip()
    return "" if teks.upper().startswith("KOSONG") else teks


# ---------- Tampilan ----------
# State sesi: isi percakapan dan antrean pertanyaan
if "riwayat" not in st.session_state:
    st.session_state.riwayat = []
if "antri" not in st.session_state:
    st.session_state.antri = None  # pertanyaan yang menunggu diproses


# Daftar potongan dokumen yang dipakai untuk menjawab
def tampilkan_sumber(hasil):
    with st.expander("Sumber yang dibaca"):
        for c, sk in hasil:
            # skor 1.0 berarti pasal diambil langsung (bukan hasil pencarian makna): sembunyikan angkanya
            info = f" (kemiripan {sk:.3f})" if sk < 1.0 else ""
            catatan = f" [{corpus.catatan_status(c)}]" if corpus.catatan_status(c) else ""
            st.markdown(f"**{c.get('dok_singkat', 'Pergub 24/2022')} · {c['pasal']}**, halaman {c['hal_mulai']}-{c['hal_akhir']}{info}{catatan}")
            if c.get("diubah_oleh") == "dihapus":
                st.caption(gantung(rapikan(c["teks"])), unsafe_allow_html=True)  # pasal terhapus: tampilkan isi lamanya lengkap
            else:
                st.caption(c["teks"][:400] + ("..." if len(c["teks"]) > 400 else ""))


# Gelembung pesan pengguna
def tampilkan_pesan_user(isi, dari_suara=False):
    with st.chat_message("user", avatar=ui.AVATAR_USER):
        ui.teks_user(isi)
        if dari_suara:
            st.caption("Ditranskripsi dari suara")


# Simpan jempol suka/tidak suka ke riwayat dan data/umpan_balik.json
def simpan_umpan_balik(i, nilai):
    """Dipanggil saat jempol ditekan. nilai: 1 = suka, 0 = tidak suka, None = dicabut."""
    pesan = st.session_state.riwayat[i]
    if nilai is not None:
        st.toast("Terima kasih atas masukanmu!", icon=":material/check_circle:")
    pesan["nilai"] = nilai
    chat_history.simpan(st.session_state.riwayat)
    berkas = Path("data/umpan_balik.json")
    try:
        catatan = json.loads(berkas.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        catatan = {}
    kunci = f"{st.session_state.get('id_obrolan', '-')}:{i}"
    if nilai is None:
        catatan.pop(kunci, None)
    else:
        tanya = st.session_state.riwayat[i - 1]["isi"] if i > 0 else ""
        catatan[kunci] = {"waktu": datetime.now().isoformat(timespec="seconds"),
                          "pertanyaan": tanya, "jawaban": pesan["isi"], "nilai": nilai}
    berkas.parent.mkdir(exist_ok=True)
    berkas.write_text(json.dumps(catatan, ensure_ascii=False, indent=2), encoding="utf-8")


# Tombol pertanyaan lanjutan di bawah jawaban
def tampilkan_saran(i, saran):
    with st.container(key=f"saranlanjut_{i}", horizontal=True):
        for j, teks in enumerate(saran):
            if st.button(teks, key=f"sl_{i}_{j}"):
                antrikan({"teks": teks, "audio": None})

# Seragamkan semua daftar di jawaban menjadi a, b, c
def hurufkan(teks):
    """Seragamkan daftar: butir bulat (-, *) jadi a, b, c; tiap butir di barisnya sendiri."""
    hasil, urut, dalam_daftar = [], 0, False
    for baris in teks.split("\n"):
        bulat = re.match(r"\s*[-*\u2022]\s+(.*)", baris)
        isi = bulat.group(1) if bulat else baris.strip()
        # model kadang menulis "b. huruf b. definisi": sisakan satu penanda saja
        isi = re.sub(r"^(?:[a-z]\.\s+)?huruf\s+(?=[a-z]\.\s)", "", isi)
        huruf = re.match(r"([a-z]{1,2}\d?\.)\s+(.*)", isi)
        angka = None if bulat else re.match(r"(\d{1,2})([.)])\s+(.*)", isi)
        if angka:
            # angka asli dipertahankan; di-escape supaya markdown tidak menomori ulang
            if hasil and hasil[-1].strip() and not hasil[-1].endswith("  "):
                hasil.append("")
            menjorok = "\u2003" * (4 if dalam_daftar else 2)
            hasil.append(f"{menjorok}{angka[1]}\\{angka[2]} {angka[3].rstrip()}  ")
            continue
        if bulat or huruf:
            if huruf:
                tanda, isi = huruf.group(1), huruf.group(2)
            else:
                tanda = (chr(97 + urut) if urut < 26 else "a" + chr(97 + urut - 26)) + "."
            urut += 1
            if not dalam_daftar and hasil and hasil[-1].strip():
                hasil.append("")
            while dalam_daftar and hasil and not hasil[-1].strip():
                hasil.pop()
            hasil.append(f"\u2003\u2003{tanda} {isi.rstrip()}  ")
            dalam_daftar = True
        elif not isi:
            hasil.append("")
        else:
            if dalam_daftar and hasil[-1].strip():
                hasil.append("")
            urut, dalam_daftar = 0, False
            hasil.append(baris)
    return "\n".join(hasil)


# Rapikan format ayat dan huruf agar mudah dibaca
def rapikan(teks):
    """Ayat (1), (2) di paragraf sendiri; huruf a, b, c menjorok seperti di PDF."""
    teks = re.sub(r"(^|[.:;])\s*(\(\d{1,2}\))\s+", r"\1\n\n\2 ", teks)
    teks = re.sub(r"([:;](?:\s*(?:dan|atau))?)\s+([a-z]\d?\.)\s+", "\\1  \n\u2003\u2003\\2 ", teks)
    # strip() biasa ikut membuang spasi lebar (\u2003) di baris pertama, jadi butir "a." tidak sejajar
    return hurufkan(teks).strip(" \n")

# Ubah butir a, b, c (dan 1, 2) jadi HTML supaya baris lanjutannya lurus dengan awal teks
def gantung(teks):
    """Hasil rapikan() -> inden gantung. Tampilkan dengan unsafe_allow_html=True."""
    hasil, dalam_daftar = [], False
    for baris in teks.split("\n"):
        m = re.match(r"(\u2003*)([a-z]{1,2}\d?\.|\d{1,2}\\[.)])\s+(.*)", baris)
        if m:
            jarak = 4 if len(m[1]) >= 4 else 2  # angka di bawah huruf lebih menjorok
            tanda = m[2].replace("\\", "")
            isi = html.escape(m[3].rstrip(), quote=False)
            isi = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", isi)
            if not dalam_daftar:
                hasil.append("")
            hasil.append(f'<div style="display:flex; margin-left:{jarak}em; margin-bottom:0.25em">'
                         f'<span style="flex:0 0 1.8em">{tanda}</span><span style="flex:1">{isi}</span></div>')
            dalam_daftar = True
        else:
            if dalam_daftar:
                hasil.append("")
            dalam_daftar = False
            hasil.append(baris.replace("<", "&lt;"))  # teks lain tidak boleh jadi tag HTML
    return "\n".join(hasil)


# Isi gelembung bot: jawaban, sumber, ikon aksi, dan saran
def isi_gelembung_bot(i, pesan, tampil_saran):
    isi, hasil = pesan["isi"], pesan.get("hasil")
    st.markdown(gantung(rapikan(isi)), unsafe_allow_html=True)
    if hasil and TIDAK_ADA not in isi:
        tampilkan_sumber(hasil)
    if pesan.get("bisa_suara"):
        ui.baris_aksi(i, isi, simpan_umpan_balik, pesan.get("nilai"))
    if tampil_saran and pesan.get("saran") and TIDAK_ADA not in isi:
        tampilkan_saran(i, pesan["saran"])


# Kolom input teks + suara
def kolom_input(kunci):
    """Kolom tanya dengan ikon mikrofon. Mengembalikan {"teks","audio"} atau None."""
    teks_bantu = "Ketik atau rekam suara..."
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


# Simpan pertanyaan ke antrean, lalu muat ulang halaman
def antrikan(item):
    st.session_state.antri = item
    st.rerun()


# Alur utama: suara ke teks -> cari konteks -> jawab -> simpan riwayat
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
        wadah = {"saran": []}
        try:
            with st.spinner("Mencari bagian dokumen yang relevan..."):
                prompt, hasil, langsung = siapkan(tanya, st.session_state.get("top_k", 5),
                                                  st.session_state.get("ambang", 0.72))
            if langsung:
                jawaban = langsung
                st.markdown(jawaban)
            else:
                jawaban = st.write_stream(stream_llm(prompt, wadah)).strip()
                jawaban = jawaban or "Jawaban kosong. Coba ulangi pertanyaannya."
                jawaban = samakan_dengan_sumber(bersihkan(jawaban), hasil)
        except Exception as e:
            jawaban, hasil, wadah = f"Terjadi kesalahan: {e}", None, {"saran": []}
    st.session_state.riwayat.append(
        {"peran": "assistant", "isi": jawaban, "hasil": hasil, "bisa_suara": hasil is not None,
         "saran": wadah["saran"]}
    )
    chat_history.simpan(st.session_state.riwayat)
    st.rerun()  # tampilkan sumber, ikon aksi, dan saran; sekaligus perbarui daftar Riwayat


# ---------- Bilah atas ----------
# Judul aplikasi, tombol riwayat, pengaturan, dan percakapan baru
with st.container(key="topbar", horizontal=True, horizontal_alignment="distribute"):
    st.markdown(ui.merek_html(), unsafe_allow_html=True)
    with st.container(key="topbar_aksi", horizontal=True, horizontal_alignment="right", width="content"):
        chat_history.tombol_riwayat()
        with st.popover("Pengaturan", icon=":material/tune:"):
            st.slider("Ambang kemiripan penolakan", 0.50, 0.90, 0.72, 0.01, key="ambang")
            st.slider("Jumlah potongan yang dibaca", 2, 6, 5, key="top_k")
            st.caption("Kemiripan di bawah ambang langsung ditolak tanpa memanggil LLM. "
                       "Angka kemiripan bukan tingkat akurasi.")
        if st.button("Percakapan baru", type="primary", icon=":material/add:"):
            st.session_state.riwayat = []
            st.session_state.antri = None
            chat_history.obrolan_baru()
            st.rerun()

# ---------- Halaman awal ----------
# Kalau belum ada obrolan: tampilkan hero dan contoh pertanyaan, lalu berhenti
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
# Tampilkan ulang riwayat, lalu proses pertanyaan yang mengantre
with st.container(key="riwayat"):
    for i, pesan in enumerate(st.session_state.riwayat):
        if pesan["peran"] == "user":
            tampilkan_pesan_user(pesan["isi"], pesan.get("dari_suara", False))
        else:
            terakhir = i == len(st.session_state.riwayat) - 1
            with st.chat_message("assistant", avatar=ui.AVATAR_BOT):
                isi_gelembung_bot(i, pesan, terakhir and st.session_state.antri is None)
    if st.session_state.antri is not None:
        proses(st.session_state.antri)

# Kolom input di bawah percakapan
item = kolom_input("input_bawah")
if item:
    antrikan(item)