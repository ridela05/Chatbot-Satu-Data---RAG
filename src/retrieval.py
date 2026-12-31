"""Hybrid ranking for document chunks using dense similarity and BM25."""
import math
import re
from collections import Counter


_TOKEN_PATTERN = re.compile(r"\w+", flags=re.UNICODE)
_RRF_CONSTANT = 60
_STOP_WORDS = frozenset(
    "apa apakah bagaimana berapa siapa yang saja di ke dari dan atau untuk "
    "pada dalam dengan ini itu tentang adalah".split()
)
_PREFIXES = (
    "menge", "penge", "meng", "meny", "men", "mem", "peng", "peny",
    "pen", "pem", "ber", "bel", "ter", "me", "pe", "be", "te", "di",
    "ke", "se",
)
_SUFFIXES = ("kan", "an", "i")


def _normalize_token(token):
    for prefix in _PREFIXES:
        if token.startswith(prefix) and len(token) - len(prefix) >= 3:
            token = token[len(prefix):]
            break
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            token = token[:-len(suffix)]
            break
    return token


def _tokenize(teks):
    tokens = _TOKEN_PATTERN.findall(teks.casefold())
    return [
        normalized
        for token in tokens
        if token not in _STOP_WORDS
        for normalized in (_normalize_token(token),)
        if normalized not in _STOP_WORDS
    ]


def hybrid_rank(pertanyaan, chunks, dense_scores):
    """Return chunk indexes ranked by reciprocal rank fusion."""
    if len(chunks) != len(dense_scores):
        raise ValueError("Jumlah chunks dan dense_scores harus sama.")

    dokumen = [
        _tokenize(" ".join((c.get("bab", ""), c.get("pasal", ""), c.get("teks", ""))))
        for c in chunks
    ]
    jumlah_dokumen = len(dokumen)
    if not jumlah_dokumen:
        return []

    panjang_rata = sum(map(len, dokumen)) / jumlah_dokumen or 1
    frekuensi_dokumen = Counter(
        token for daftar in dokumen for token in set(daftar)
    )
    query = set(_tokenize(pertanyaan))
    skor_bm25 = []

    for daftar in dokumen:
        frekuensi = Counter(daftar)
        skor = 0.0
        for token in sorted(query):
            tf = frekuensi[token]
            if not tf:
                continue
            df = frekuensi_dokumen[token]
            idf = math.log(1 + (jumlah_dokumen - df + 0.5) / (df + 0.5))
            normalisasi = tf + 1.5 * (1 - 0.75 + 0.75 * len(daftar) / panjang_rata)
            skor += idf * tf * 2.5 / normalisasi
        skor_bm25.append(skor)

    dense_order = sorted(
        range(jumlah_dokumen), key=lambda i: (-dense_scores[i], i)
    )
    dense_rank = {index: rank for rank, index in enumerate(dense_order, start=1)}
    lexical_order = sorted(
        (i for i, score in enumerate(skor_bm25) if score > 0),
        key=lambda i: (-skor_bm25[i], i),
    )
    lexical_rank = {
        index: rank for rank, index in enumerate(lexical_order, start=1)
    }

    def fusion_score(index):
        score = 1 / (_RRF_CONSTANT + dense_rank[index])
        if index in lexical_rank:
            score += 1 / (_RRF_CONSTANT + lexical_rank[index])
        return score

    return sorted(
        range(jumlah_dokumen),
        key=lambda i: (-fusion_score(i), -dense_scores[i], i),
    )
