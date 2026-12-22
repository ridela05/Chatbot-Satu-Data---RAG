"""Potong Pergub Aceh No. 22 Tahun 2025 (peraturan perubahan) per pasal.

Dokumen ini hanya memuat pasal yang diubah, disisipkan, atau dihapus dari
Pergub 24/2022. Setiap potongan diberi status supaya chatbot tahu mana yang berlaku.
Jalankan dari folder utama:  python scripts/chunk_amendment.py
"""
import json
import re

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

PDF_PATH = "data/pergub_22_2025.pdf"
OUT_PATH = "data/chunks_22_2025.json"
NAMA_DOKUMEN = "Pergub Aceh No. 22 Tahun 2025"
MAKS_KARAKTER = 1500
TUMPANG = 150
SISA_MINIMAL = 400

# Salah baca OCR yang ditemukan dengan membandingkan teks dengan gambar halaman.
KOREKSI = {
    "Infonnasi": "Informasi", "lnformasi": "Informasi", "lnformasi": "Informasi",
    "Pemerin tah": "Pemerintah", "Pemerin tahan": "Pemerintahan",
    "Kabupaten/ Kata": "Kabupaten/Kota", "Kabupaten/ Kota": "Kabupaten/Kota",
    "Dalarn": "Dalam", "rnenjadi": "menjadi", "rnelaksanakan": "melaksanakan",
    "rnempunyai": "mempunyai", "Gu bernur": "Gubernur", "Gubemur": "Gubernur",
    "Guberur": "Gubernur", "Cubernur": "Gubernur", "Kepu tusan": "Keputusan",
    "W alidata": "Walidata", "Daku Metadata": "baku Metadata",
    "Pasal SA": "Pasal 5A", "Pasal 5 A": "Pasal 5A",
    "gar setiap orang": "Agar setiap orang",
    "Peratu.ran": "Peraturan", "tentartg": "tentang", "Ke,tentuan": "Ketentuan",
    "Ke'tentuan": "Ketentuan", "mengindentifikasi clan": "mengidentifikasi dan",
    "clan": "dan", "sebagaimana dimaksud pada ayat ( 1)": "sebagaimana dimaksud pada ayat (1)",
    "datajangka": "data jangka", "rencane aksi- SautData": "rencana aksi Satu Data",
    "mengoordinasikan penyusunan rencane aksi- SautData": "mengoordinasikan penyusunan rencana aksi Satu Data",
    "Gubemur": "Gubernur", "dergan": "dengan", "Datanya": "Datanya",
    "hasil pembahasan pembatasan akses data": "hasil pembahasan mengenai pembatasan akses data",
    "Dalarn Negeri": "Dalam Negeri", "dalam huruf c": "dalam huruf c",
    "sehingga Pasal 5 berbunyi sebagai berikut :": "sehingga Pasal 5 berbunyi sebagai berikut:",
    "huruf el, e2, e3 dan e4": "huruf e1, e2, e3 dan e4",
    "e 1.": "e1.", "al. Koordinator": "a1. Koordinator", "huruf al ": "huruf a1 ",
    "ditambahkan 1 (satu) huruf, yakni huruf 1,": "ditambahkan 1 (satu) huruf, yakni huruf l,",
    "C. Walidata": "c. Walidata", "Pasal II": "Pasal II", "Pasal Il": "Pasal II",
    "Penyelenggaraan SatuData": "Penyelenggaraan Satu Data",
    "Pasal8": "Pasal 8", "Pasal30": "Pasal 30",
    "rencane aksi- Sa t ut Data": "rencana aksi Satu Data", "terse but": "tersebut",
    "se bagai beriku t :": "sebagai berikut:", "dikurnpulkan": "dikumpulkan",
    "harnbatan": "hambatan", "pernbatasan": "pembatasan", "Pernerintah": "Pemerintah",
    "pernerintah": "pemerintah", "N egeri": "Negeri", "Kem en terian": "Kementerian",
    "pada tangsa,": "pada tanggal,", "dan 1. membuat": "dan l. membuat",
    "; 1. memberikan masukan": "; i. memberikan masukan",
    "(l)": "(1)", "( 1)": "(1)",
}

POLA_FOOTER = re.compile(r"^.*BOBBY.*$", re.MULTILINE)
POLA_NOMOR_HAL = re.compile(r"^[ \t]*-[ \t]*\d*[ \t]*-?[ \t]*$", re.MULTILINE)
POLA_LANJUT = re.compile(r"^[^\n]*(?:\.[ \t]*){3,}[ \t]*/[ \t]*\d[\d \t]*$", re.MULTILINE)
POLA_LABEL = re.compile(r"^[ \t]*(?:Mneimbang|Menimbang|Mengingat|Menetapkan)[ \t]*$", re.MULTILINE)

POLA_HAL = re.compile(r"\[\[HAL (\d+)\]\]")
# judul pasal berdiri sendiri di satu baris: "Pasal 12C", "Pasal8A", "Pasal SA" (OCR untuk 5A), "Pasal Il" (II)
POLA_PASAL = re.compile(r"^[ \t]*Pasal[ \t]*(\d{1,2}[A-Z]?|S[AB]|I{1,2}|Il)[ \t]*$", re.MULTILINE)
POLA_DIHAPUS = re.compile(r"^[ \t]*Pasal[ \t]*(\d{1,2})[ \t]+dihapus\.?[ \t]*$", re.MULTILINE)
# butir perubahan: "3. Ketentuan Pasal 7 ...", "2. Di antara Pasal 5 ...", "5. Diantara Bagian ..."
POLA_BUTIR = re.compile(r"^[ \t]*(\d{1,2})\.[ \t]+(?:Ke\W?tentuan|Di[ \t]?antara)\b", re.MULTILINE)
POLA_BAGIAN = re.compile(r"^[ \t]*Bagian[ \t]+[A-Za-z ]{2,20}$", re.MULTILINE)
POLA_AKHIR = re.compile(r"BERITA DAERAH ACEH TAHUN 2025 NOMOR 23")


def potong(teks, maks=MAKS_KARAKTER, tumpang=TUMPANG, sisa_minimal=SISA_MINIMAL):
    """Potong teks panjang di batas kata. Sisa pendek digabung ke potongan terakhir."""
    if len(teks) <= maks:
        return [teks]
    hasil, mulai = [], 0
    while mulai < len(teks):
        akhir = min(mulai + maks, len(teks))
        if len(teks) - akhir < sisa_minimal:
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


def bersihkan(teks):
    teks = POLA_HAL.sub(" ", teks)
    teks = re.sub(r"\s+", " ", teks).strip()
    for salah, benar in KOREKSI.items():
        teks = teks.replace(salah, benar)
    return teks


def id_pasal(mentah):
    if mentah in ("SA", "SB"):          # OCR: 5 terbaca S
        return "5" + mentah[1]
    return mentah


def baca_pdf():
    doc = pymupdf.open(PDF_PATH)
    bagian = []
    for no, hal in enumerate(doc, start=1):
        teks = hal.get_text()
        teks = POLA_FOOTER.sub("", teks)
        teks = POLA_LANJUT.sub("", teks)
        teks = POLA_NOMOR_HAL.sub("", teks)
        teks = POLA_LABEL.sub("", teks)
        if no == 12:   # kata "mengenai" tergeser ke akhir halaman 12 oleh OCR
            teks = re.sub(r"\n[ \t]*mengenai[ \t]*\s*$", "\n", teks)
        bagian.append(f"\n[[HAL {no}]]\n{teks}")
    return doc, "".join(bagian)


def main():
    doc, penuh = baca_pdf()

    def halaman_di(pos):
        nomor = 1
        for m in POLA_HAL.finditer(penuh, 0, pos):
            nomor = int(m.group(1))
        return nomor

    # peristiwa: butir perubahan, judul pasal, bagian, kalimat "dihapus", akhir isi
    peristiwa = []
    for m in POLA_BUTIR.finditer(penuh):
        peristiwa.append((m.start(), "butir", m))
    for m in POLA_PASAL.finditer(penuh):
        peristiwa.append((m.start(), "pasal", m))
    for m in POLA_BAGIAN.finditer(penuh):
        peristiwa.append((m.start(), "bagian", m))
    for m in POLA_DIHAPUS.finditer(penuh):
        peristiwa.append((m.start(), "hapus", m))
    akhir_isi = POLA_AKHIR.search(penuh)
    peristiwa.append((akhir_isi.end() if akhir_isi else len(penuh), "selesai", None))
    peristiwa.sort(key=lambda x: x[0])

    chunks = []

    def tambah(pasal, bab, teks, h1, h2, status, butir):
        for bagian_teks in potong(teks):
            chunks.append({"pasal": pasal, "bab": bab, "teks": bagian_teks,
                           "hal_mulai": h1, "hal_akhir": h2,
                           "status": status, "butir_perubahan": butir})

    # 1. Pembukaan (menimbang dan mengingat), sebelum "Pasal I"
    pasal_I = next(p for p in peristiwa if p[1] == "pasal")
    pembuka = re.sub(r"\[\[HAL \d+\]\]\s*$", "", penuh[:pasal_I[0]])
    tambah("Pembukaan", "", bersihkan(pembuka), 1, halaman_di(len(pembuka)), "pembukaan", None)

    # 2. Telusuri peristiwa berurutan
    butir_sekarang, bagian_sekarang, daftar_butir = None, "", {}
    for i, (pos, jenis, m) in enumerate(peristiwa):
        if jenis == "selesai":
            break
        ujung = peristiwa[i + 1][0]
        isi_mentah = penuh[m.end():ujung] if m else ""
        if jenis == "butir":
            butir_sekarang = int(m.group(1))
            daftar_butir[butir_sekarang] = re.sub(r"^\d+\.\s*", "", bersihkan(penuh[pos:ujung]))
            bagian_sekarang = ""
        elif jenis == "bagian":
            baris = [b.strip() for b in penuh[m.start():ujung].split("\n") if b.strip()]
            bagian_sekarang = bersihkan(" - ".join(baris[:2]))
            bagian_sekarang = bagian_sekarang.replace("Ked ua", "Kedua")
        elif jenis == "hapus":
            nomor = m.group(1)
            tambah(f"Pasal {nomor}", "Dihapus oleh Pergub 22/2025",
                   f"Pasal {nomor} Pergub 24/2022 dihapus oleh Pergub Aceh No. 22 Tahun 2025 "
                   f"(butir perubahan {butir_sekarang}). Pasal ini tidak berlaku lagi.",
                   halaman_di(pos), halaman_di(ujung), "dihapus", butir_sekarang)
        elif jenis == "pasal":
            ide = id_pasal(m.group(1))
            if butir_sekarang is None:
                # "Pasal I" milik peraturan perubahan ini sendiri
                tambah("Pasal I (peraturan perubahan)", "Peraturan perubahan",
                       bersihkan(isi_mentah), halaman_di(pos), halaman_di(ujung), "pengantar", None)
                continue
            if ide in ("II", "Il"):
                akhir_teks = POLA_AKHIR.search(penuh, pos)
                batas = akhir_teks.end() if akhir_teks else ujung
                tambah("Pasal II (mulai berlaku)", "Peraturan perubahan",
                       bersihkan(penuh[m.end():batas]), halaman_di(pos), halaman_di(batas), "penutup", None)
                continue
            status = "disisipkan" if re.search(r"[A-Z]$", ide) else "diubah"
            bab = f"{status.capitalize()} oleh Pergub 22/2025"
            if bagian_sekarang:
                bab += f" ({bagian_sekarang})"
            teks = bersihkan(isi_mentah)
            if teks:
                tambah(f"Pasal {ide}", bab, teks, halaman_di(pos), halaman_di(ujung), status, butir_sekarang)

    # 3. Ringkasan semua perubahan (untuk pertanyaan "apa yang diubah Pergub 22/2025?")
    ringkas = " ".join(f"({n}) {t}" for n, t in sorted(daftar_butir.items()))
    tambah("Ringkasan perubahan", "Peraturan perubahan",
           "Pergub Aceh No. 22 Tahun 2025 mengubah Pergub Aceh No. 24 Tahun 2022 tentang Penyelenggaraan "
           "Satu Data. Daftar butir perubahannya: " + ringkas, 4, 12, "ringkasan", None)

    # 4. Lampiran: bagan di halaman 14 berupa gambar, jadi ditulis manual dari bagan itu
    tambah("Lampiran (bagan penyelenggara)", "Lampiran, disusun dari gambar bagan halaman 14",
           "Lampiran Pergub 22/2025: Penyelenggara Satu Data Pemerintahan Aceh. Bagan ini disusun ulang "
           "dari gambar (bukan teks asli): Pembina Penyelenggara Satu Data Pemerintahan Aceh (Gubernur Aceh); "
           "di bawahnya Koordinator Penyelenggara Satu Data Pemerintahan Aceh (Sekretaris Daerah Aceh); "
           "di bawahnya Walidata Pemerintah Aceh dan Walidata Pendukung Pemerintah Aceh, yang juga melayani "
           "Pengguna Data; di bawahnya Produsen Data (SKPA).",
           14, 14, "lampiran", None)

    for no, c in enumerate(chunks, start=1):
        c["id"] = no
        c["dokumen"] = NAMA_DOKUMEN
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    panjang = [len(c["teks"]) for c in chunks]
    print(f"Jumlah chunk: {len(chunks)}  (min {min(panjang)}, maks {max(panjang)}, rata-rata {sum(panjang)//len(panjang)})")
    for c in chunks:
        print(f"  {c['id']:>2} | {c['pasal']:<32} | {c['status']:<10} | hal {c['hal_mulai']}-{c['hal_akhir']} | {len(c['teks'])} kar.")
    ada = {c["pasal"] for c in chunks}
    harapan = ["Pasal 5", "Pasal 5A", "Pasal 5B", "Pasal 7", "Pasal 8", "Pasal 8A", "Pasal 8B", "Pasal 8C", "Pasal 8D",
               "Pasal 12", "Pasal 12A", "Pasal 12B", "Pasal 12C", "Pasal 12D", "Pasal 12E", "Pasal 13",
               "Pasal 14", "Pasal 15", "Pasal 16", "Pasal 18", "Pasal 19", "Pasal 28", "Pasal 30"]
    print("Pasal yang seharusnya ada tapi belum terdeteksi:", [p for p in harapan if p not in ada])
    print("Butir perubahan terdeteksi:", sorted(daftar_butir))


if __name__ == "__main__":
    main()
