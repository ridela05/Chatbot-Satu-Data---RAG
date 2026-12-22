"""Buat embedding semua dokumen lalu uji pencarian di terminal.

Jalankan dari folder utama:  python scripts/build_index.py
(app.py juga membuat embedding otomatis kalau belum ada, jadi skrip ini opsional.)
"""
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import corpus  # noqa: E402

TOP_K = 3

print("Memuat model (pertama kali akan mengunduh sekitar 470 MB, mohon sabar)...")
model = SentenceTransformer(corpus.EMB_MODEL)
chunks, emb = corpus.muat_korpus(model)
print(f"Korpus siap: {len(chunks)} potongan dari {len({c['dok_id'] for c in chunks})} dokumen, embedding {emb.shape}")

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
        catatan = corpus.catatan_status(c)
        print(f"\n#{rank} | skor {skor[i]:.3f} | {c['dok_singkat']} {c['pasal']} | hal {c['hal_mulai']}-{c['hal_akhir']}"
              + (f" | {catatan}" if catatan else ""))
        print(c["teks"][:250] + "...")
