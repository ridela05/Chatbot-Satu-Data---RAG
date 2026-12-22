import json
import os
import numpy as np
from sentence_transformers import SentenceTransformer

CHUNKS_PATH = "data/chunks_24_2022.json"
EMB_PATH = "data/embeddings_e5small.npy"
MODEL = "intfloat/multilingual-e5-small"
TOP_K = 3

with open(CHUNKS_PATH, encoding="utf-8") as f:
    chunks = json.load(f)


def teks_untuk_embedding(c):
    # Label di depan supaya setiap chunk membawa konteksnya (pasal, bab).
    # Awalan "passage: " wajib untuk model e5.
    return f"passage: {c['dokumen']}, {c['bab']}, {c['pasal']}: {c['teks']}"


print("Memuat model (pertama kali akan mengunduh sekitar 470 MB, mohon sabar)...")
model = SentenceTransformer(MODEL)

if os.path.exists(EMB_PATH) and np.load(EMB_PATH).shape[0] == len(chunks):
    emb = np.load(EMB_PATH)
    print(f"Embedding dimuat dari file: {emb.shape}")
else:
    print("Membuat embedding untuk semua chunk...")
    emb = model.encode(
        [teks_untuk_embedding(c) for c in chunks],
        normalize_embeddings=True,
        batch_size=8,
        show_progress_bar=True,
    )
    np.save(EMB_PATH, emb)
    print(f"Embedding disimpan: {emb.shape}")

print("\nSiap. Ketik pertanyaan, atau 'keluar' untuk berhenti.")
while True:
    tanya = input("\nPertanyaan: ").strip()
    if tanya.lower() == "keluar":
        break
    if not tanya:
        continue
    # Awalan "query: " wajib untuk pertanyaan pada model e5
    q = model.encode([f"query: {tanya}"], normalize_embeddings=True)[0]
    skor = emb @ q
    for rank, i in enumerate(np.argsort(-skor)[:TOP_K], start=1):
        c = chunks[i]
        print(f"\n#{rank} | skor {skor[i]:.3f} | {c['pasal']} | hal {c['hal_mulai']}-{c['hal_akhir']}")
        print(c["teks"][:250] + "...")