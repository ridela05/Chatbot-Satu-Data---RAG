"""Periksa data potongan (chunks): apakah semua pasal ada dan labelnya wajar.
Jalankan:  python scripts/check_articles.py
"""
import json
import re
from collections import defaultdict

with open("data/chunks_24_2022.json", encoding="utf-8") as f:
    chunks = json.load(f)

per_pasal = defaultdict(list)
tanpa_label = []
campur = []  # potongan yang teksnya memuat judul pasal lain

for i, c in enumerate(chunks):
    m = re.match(r"\s*pasal\s*(\d+)", str(c["pasal"]), flags=re.IGNORECASE)
    if not m:
        tanpa_label.append((i, c))
        continue
    no = int(m.group(1))
    per_pasal[no].append(c)
    judul_lain = {int(x) for x in re.findall(r"(?mi)^\s*pasal\s+(\d+)\s*$", c["teks"])} - {no}
    if judul_lain:
        campur.append((no, c["hal_mulai"], sorted(judul_lain)))

print(f"Total potongan: {len(chunks)}\n")
print("Pasal | potongan | halaman | karakter")
for no in sorted(per_pasal):
    cs = per_pasal[no]
    h1 = min(c["hal_mulai"] for c in cs)
    h2 = max(c["hal_akhir"] for c in cs)
    print(f"{no:>5} | {len(cs):>8} | {h1:>3}-{h2:<3} | {sum(len(c['teks']) for c in cs)}")

if per_pasal:
    hilang = [n for n in range(1, max(per_pasal) + 1) if n not in per_pasal]
    print("\nNomor pasal yang TIDAK ADA di data:", hilang or "tidak ada (lengkap)")

print(f"\nPotongan tanpa label pasal: {len(tanpa_label)}")
for i, c in tanpa_label[:10]:
    print(f"  potongan #{i}, label={c['pasal']!r}, halaman {c['hal_mulai']}-{c['hal_akhir']}")

print(f"\nPotongan yang memuat judul pasal lain: {len(campur)}")
for no, hal, lain in campur[:15]:
    print(f"  berlabel Pasal {no} (hal {hal}) tapi juga memuat Pasal {lain}")