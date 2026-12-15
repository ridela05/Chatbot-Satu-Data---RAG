try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

PDF_PATH = "data/pergup_24_2022.pdf"

doc = pymupdf.open(PDF_PATH)
print(f"Jumlah halaman: {len(doc)}\n")

total_karakter = 0
for nomor, halaman in enumerate(doc, start=1):
    teks = halaman.get_text()
    total_karakter += len(teks)
    print(f"--- Halaman {nomor} ({len(teks)} karakter) ---")
    print(teks[:300])
    print()

print(f"Total karakter: {total_karakter}")