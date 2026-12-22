"""Memuat semua dokumen sumber menjadi satu korpus pencarian.

Dokumen: Pergub 24/2022 (aturan dasar) dan Pergub 22/2025 (peraturan perubahan).
Setiap potongan membawa nama dokumen dan statusnya, supaya jawaban bisa menyebut
sumber dan tidak memakai pasal yang sudah dihapus atau diubah.
"""
import hashlib
import json
import re
from pathlib import Path

import numpy as np

EMB_MODEL = "intfloat/multilingual-e5-small"

DOKUMEN = [
    {"id": "24_2022", "singkat": "Pergub 24/2022",
     "chunks": "data/chunks_24_2022.json", "emb": "data/embeddings_e5small.npy"},
    {"id": "22_2025", "singkat": "Pergub 22/2025",
     "chunks": "data/chunks_22_2025.json", "emb": "data/embeddings_22_2025.npy"},
]

NAMA_KORPUS = ("Pergub Aceh No. 24 Tahun 2022 tentang Penyelenggaraan Satu Data "
               "dan perubahannya, yaitu Pergub Aceh No. 22 Tahun 2025")


def teks_untuk_embedding(c):
    # Label di depan supaya setiap potongan membawa konteksnya. Awalan "passage: " wajib untuk model e5.
    return f"passage: {c['dokumen']}, {c['bab']}, {c['pasal']}: {c['teks']}"


def id_pasal(label):
    """'Pasal 12C' -> '12C', 'Pasal 14' -> '14'. Label non-pasal (Pembukaan, Ringkasan) -> None."""
    m = re.match(r"\s*pasal\s*(\d+[A-Za-z]?)(?![A-Za-z0-9])", str(label), flags=re.IGNORECASE)
    return m.group(1).upper() if m else None


def kunci_urut(pid):
    m = re.match(r"(\d+)([A-Z]?)", pid)
    return int(m.group(1)), m.group(2)


def _embedding_untuk(model, daftar, path):
    """Muat embedding dari file kalau teksnya masih sama; kalau tidak, buat ulang."""
    teks = [teks_untuk_embedding(c) for c in daftar]
    sidik = hashlib.sha1("\n".join(teks).encode("utf-8")).hexdigest()
    p, sidecar = Path(path), Path(str(path) + ".sha1")
    if p.exists() and sidecar.exists() and sidecar.read_text().strip() == sidik:
        emb = np.load(p)
        if emb.shape[0] == len(daftar):
            return emb
    emb = model.encode(teks, normalize_embeddings=True, batch_size=8)
    np.save(p, emb)
    sidecar.write_text(sidik)
    return emb


def tandai_perubahan(chunks):
    """Beri tanda pada potongan Pergub 24/2022 yang pasalnya diubah atau dihapus Pergub 22/2025."""
    nasib = {}
    for c in chunks:
        if c["dok_id"] == "22_2025" and c.get("status") in ("diubah", "dihapus"):
            nasib[id_pasal(c["pasal"])] = c["status"]
    for c in chunks:
        if c["dok_id"] == "24_2022":
            c["diubah_oleh"] = nasib.get(id_pasal(c["pasal"]), "")


def muat_korpus(model):
    """Mengembalikan (daftar potongan, matriks embedding) gabungan semua dokumen yang ada."""
    semua, embs = [], []
    for urutan, d in enumerate(DOKUMEN):
        if not Path(d["chunks"]).exists():
            continue
        with open(d["chunks"], encoding="utf-8") as f:
            daftar = json.load(f)
        for c in daftar:
            c["dok_id"], c["dok_singkat"], c["dok_urutan"] = d["id"], d["singkat"], urutan
            c.setdefault("status", "")
        embs.append(_embedding_untuk(model, daftar, d["emb"]))
        semua.extend(daftar)
    tandai_perubahan(semua)
    return semua, np.vstack(embs)


def catatan_status(c):
    """Keterangan status untuk model (di konteks) dan untuk pengguna (di daftar sumber)."""
    if c.get("diubah_oleh") == "dihapus":
        return "DIHAPUS oleh Pergub 22/2025, tidak berlaku lagi"
    if c.get("diubah_oleh") == "diubah":
        return "telah DIUBAH oleh Pergub 22/2025, utamakan versi 2025"
    if c.get("status") == "disisipkan":
        return "pasal baru yang disisipkan Pergub 22/2025"
    if c.get("status") == "diubah":
        return "versi perubahan menurut Pergub 22/2025"
    if c.get("status") == "dihapus":
        return "pasal ini dihapus"
    return ""
