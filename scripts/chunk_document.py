import re
import json

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

PDF_PATH = "data/pergup_24_2022.pdf"
OUT_PATH = "data/chunks_24_2022.json"
NAMA_DOKUMEN = "Pergub Aceh No. 24 Tahun 2022"
MAKS_KARAKTER = 1500
TUMPANG = 150

# Koreksi manual untuk kesalahan yang sudah kita temukan
KOREKSI = {
    "TENT ANG": "TENTANG",
    "lnformasi": "Informasi",
    "inforrnasi": "informasi",
    "Kade Referensi": "Kode Referensi",
    "Peme:rintah": "Pemerintah",
    "Sa tu Data": "Satu Data",
    "W alidata": "Walidata",
    "Ka bu paten/ Ko ta": "Kabupaten/Kota",
    "Ko ta": "Kota",
    "um um": "umum",
    "Geosµasial": "Geospasial",
    "pos1smya": "posisinya",
    "pengelo!aan": "pengelolaan",
    "sebag&i": "sebagai",
    "Dokumen tasi": "Dokumentasi",
    "ten.tang": "tentang",
    "Oaerah": "Daerah",
    # urutan kata tertukar di Pasal 19 ayat (1) huruf b
    "terkait timbul dalam pertemuan koordinasi Pemerintah Aceh, khususnya pada kesepakatan; permasalahan yang Forum Satu Data saat pengambilan":
    "terkait permasalahan yang timbul dalam pertemuan koordinasi Forum Satu Data Pemerintah Aceh, khususnya pada saat pengambilan kesepakatan;",
}

POLA_FOOTER = re.compile(r"^.*AZIZ.*$", re.MULTILINE)  # jalur file di kaki halaman
POLA_LANJUT = re.compile(r"^[^\n]*(?:\.[ \t]*){3,}/[ \t]*\d[\d \t]*$", re.MULTILINE)  # "10. Pemerintah .... /4"
POLA_NOMOR_HAL = re.compile(r"^[ \t]*-[ \t]*\d*[ \t]*-?[ \t]*$", re.MULTILINE)  # "- 4 -"


def potong(teks, maks=MAKS_KARAKTER, tumpang=TUMPANG, sisa_minimal=400):
    """Potong teks panjang jadi beberapa bagian di batas kata.
    Kalau sisa setelah titik potong sedikit, gabung ke chunk terakhir."""
    if len(teks) <= maks:
        return [teks]
    hasil, mulai = [], 0
    while mulai < len(teks):
        akhir = min(mulai + maks, len(teks))
        if len(teks) - akhir < sisa_minimal:   # sisa sedikit: ambil semuanya
            akhir = len(teks)
        elif akhir < len(teks):
            spasi = teks.rfind(" ", mulai, akhir)
            if spasi > mulai:
                akhir = spasi
        hasil.append(teks[mulai:akhir].strip())
        if akhir >= len(teks):
            break
        mulai = max(akhir - tumpang, mulai + 1)
        spasi = teks.find(" ", mulai)
        if spasi != -1 and spasi < akhir:
            mulai = spasi + 1
    return hasil


# 1. Baca semua halaman, buang sampah, beri penanda halaman
doc = pymupdf.open(PDF_PATH)
bagian = []
for no, hal in enumerate(doc, start=1):
    teks = hal.get_text()
    teks = POLA_FOOTER.sub("", teks)
    teks = POLA_LANJUT.sub("", teks)
    teks = POLA_NOMOR_HAL.sub("", teks)
    bagian.append(f"\n[[HAL {no}]]\n{teks}")
penuh = "".join(bagian)

# 2. Cari semua judul: BAB, Bagian, Pasal (spasi boleh tidak ada: "Pasal3", "BABV")
pola_judul = re.compile(
    r"^[ \t]*(?:(BAB)[ \t]*([IVXL]+)|(Bagian)[ \t]+\w+|(Pasal)[ \t]*(\d+[A-Z]?))[ \t]*$",
    re.MULTILINE,
)
pola_hal = re.compile(r"\[\[HAL (\d+)\]\]")
judul = list(pola_judul.finditer(penuh))


def halaman_di(posisi):
    nomor = 1
    for m in pola_hal.finditer(penuh, 0, posisi):
        nomor = int(m.group(1))
    return nomor


def bersihkan(teks):
    teks = pola_hal.sub(" ", teks)
    teks = re.sub(r"\s+", " ", teks).strip()
    for salah, benar in KOREKSI.items():
        teks = teks.replace(salah, benar)
    return teks


# 3. Susun chunk per pasal
chunks = []
bab_sekarang = ""

if judul:
    pembuka = bersihkan(penuh[: judul[0].start()])
    for bagian_teks in potong(pembuka):
        chunks.append({"pasal": "Pembukaan", "bab": "", "teks": bagian_teks,
                       "hal_mulai": 1, "hal_akhir": halaman_di(judul[0].start())})

for i, m in enumerate(judul):
    akhir = judul[i + 1].start() if i + 1 < len(judul) else len(penuh)
    if m.group(1):  # judul BAB: catat saja
        sisa = penuh[m.end():].lstrip()
        nama_bab = bersihkan(sisa.split("\n", 1)[0])
        bab_sekarang = f"BAB {m.group(2)} {nama_bab}"
        continue
    if m.group(3):  # judul Bagian: lewati
        continue
    nomor_pasal = m.group(5)
    isi = bersihkan(penuh[m.end():akhir])
    if not isi:
        continue
    h_mulai, h_akhir = halaman_di(m.start()), halaman_di(akhir)
    for bagian_teks in potong(isi):
        chunks.append({"pasal": f"Pasal {nomor_pasal}", "bab": bab_sekarang,
                       "teks": bagian_teks, "hal_mulai": h_mulai, "hal_akhir": h_akhir})

# 4. Beri id dan simpan
for no, c in enumerate(chunks, start=1):
    c["id"] = no
    c["dokumen"] = NAMA_DOKUMEN
with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(chunks, f, ensure_ascii=False, indent=2)

# 5. Laporan untuk dicek
panjang = [len(c["teks"]) for c in chunks]
print(f"Jumlah chunk: {len(chunks)}")
print(f"Panjang chunk: min {min(panjang)}, maks {max(panjang)}, rata-rata {sum(panjang)//len(panjang)}")
urutan = [m.group(5) for m in judul if m.group(4)]
print(f"Pasal terdeteksi ({len(urutan)}): {urutan}")
print(f"BAB terdeteksi: {sum(1 for m in judul if m.group(1))}")
angka = [int(re.sub(r'\D', '', p)) for p in urutan]
print(f"Nomor pasal yang bolong: {[n for n in range(1, max(angka)+1) if n not in angka]}")
print("\n=== Contoh: chunk untuk Pasal 19 ===")
for c in chunks:
    if c["pasal"] == "Pasal 19":
        print(f"[{c['dokumen']} | {c['bab']} | {c['pasal']} | hal {c['hal_mulai']}-{c['hal_akhir']}]")
        print(c["teks"], "\n")