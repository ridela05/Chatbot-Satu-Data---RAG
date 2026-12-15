import numpy as np
from sentence_transformers import SentenceTransformer

emb = np.load("data/embeddings_e5small.npy")
model = SentenceTransformer("intfloat/multilingual-e5-small")

ADA = [
    "Apa tugas Walidata?",
    "Apa tugas Produsen Data?",
    "Apa tugas Pembina Data?",
    "Apa tugas Walidata Pendukung?",
    "Siapa saja penyelenggara Satu Data Pemerintah Aceh?",
]
TIDAK = [
    "Siapa Gubernur Aceh sekarang?",
    "Berapa gaji Walidata?",
    "Apa ibu kota Aceh?",
    "Bagaimana cara membuat nasi goreng?",
    "Berapa anggaran Satu Data Aceh tahun 2023?",
]

def skor(q):
    v = model.encode([f"query: {q}"], normalize_embeddings=True)[0]
    s = np.sort(emb @ v)[::-1]
    return s[0], s[0] - s[3]

for nama, daftar in (("ADA di dokumen", ADA), ("TIDAK ADA", TIDAK)):
    print(f"\n{nama}")
    for q in daftar:
        t, g = skor(q)
        print(f"  top={t:.3f}  selisih-ke-ke4={g:.3f}  {q}")