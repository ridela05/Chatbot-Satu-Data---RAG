import json
import os
import time
import numpy as np
from dotenv import load_dotenv
from google import genai
from sentence_transformers import SentenceTransformer

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

CHUNKS_PATH = "data/chunks_24_2022.json"
EMB_PATH = "data/embeddings_e5small.npy"
EMB_MODEL = "intfloat/multilingual-e5-small"
LLM_MODEL = "gemini-3.5-flash-lite"
TOP_K = 4
AMBANG = 0.78  # skor tertinggi di bawah ini dianggap tidak relevan

with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = json.load(f)
emb = np.load(EMB_PATH)
print("Memuat model pencarian...")
model = SentenceTransformer(EMB_MODEL)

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


def cari(tanya):
    q = model.encode([f"query: {tanya}"], normalize_embeddings=True)[0]
    skor = emb @ q
    urut = np.argsort(-skor)[:TOP_K]
    return [(chunks[i], float(skor[i])) for i in urut]


def panggil_llm(prompt):
    for percobaan in range(3):
        try:
            r = client.models.generate_content(model=LLM_MODEL, contents=prompt)
            return r.text
        except Exception as e:
            if "429" in str(e) and percobaan < 2:
                print("  (kuota sementara habis, menunggu 20 detik...)")
                time.sleep(20)
            else:
                raise


def jawab(tanya):
    hasil = cari(tanya)
    skor_tertinggi = hasil[0][1]
    if skor_tertinggi < AMBANG:
        return "Informasi tersebut tidak ditemukan di dokumen.", hasil, skor_tertinggi
    konteks = "\n\n".join(
        f"[{c['pasal']}, halaman {c['hal_mulai']}-{c['hal_akhir']}]\n{c['teks']}"
        for c, _ in hasil
    )
    prompt = PROMPT.format(dokumen=hasil[0][0]["dokumen"], konteks=konteks, tanya=tanya)
    return panggil_llm(prompt), hasil, skor_tertinggi


print("\nSiap. Ketik pertanyaan, atau 'keluar' untuk berhenti.")
while True:
    tanya = input("\nPertanyaan: ").strip()
    if tanya.lower() == "keluar":
        break
    if not tanya:
        continue
    jawaban, hasil, skor_tertinggi = jawab(tanya)
    print(f"\n{jawaban}")
    print(f"\n[Skor tertinggi: {skor_tertinggi:.3f}]")
    print("Potongan yang dibaca:")
    for c, s in hasil:
        print(f"  - {c['pasal']}, hal {c['hal_mulai']}-{c['hal_akhir']} (skor {s:.3f})")