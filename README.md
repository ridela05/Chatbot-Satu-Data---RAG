# Chatbot Satu Data Aceh (RAG)

Chatbot tanya jawab yang menjawab pertanyaan **hanya berdasarkan isi dokumen** Peraturan Gubernur Aceh Nomor 24 Tahun 2022 tentang Penyelenggaraan Satu Data. Pertanyaan yang jawabannya tidak ada di dokumen dijawab dengan "Informasi tersebut tidak ditemukan di dokumen."

Proyek ini dibuat untuk Kerja Praktik (KP) di UPTD Telematika, Dinas Komunikasi, Informatika dan Persandian (Diskominfo) Aceh.

Penulis: Syakira Ridela

## Cara kerja

Sistem memakai pendekatan **RAG (Retrieval-Augmented Generation)**: model bahasa tidak dilatih ulang. Ia diberi potongan teks yang relevan dari dokumen setiap kali ada pertanyaan.

```
Persiapan (dilakukan sekali)
  PDF -> ekstrak teks per halaman -> pembersihan dan pemecahan per pasal (chunk)
      -> embedding (multilingual-e5-small) -> disimpan sebagai file .npy

Saat ada pertanyaan
  Pertanyaan -> embedding -> cari chunk paling mirip (cosine similarity, top-k)
            -> susun prompt dengan konteks -> Gemini -> jawaban + pasal sumber
```

Embedding dijalankan secara lokal di komputer. Hanya langkah penyusunan jawaban yang memanggil API Gemini.

## Struktur proyek

| Berkas | Fungsi |
|---|---|
| `app.py` | Aplikasi web (Streamlit): antarmuka chat, pencarian, pemanggilan Gemini |
| `src/ui.py`, `assets/`, `.streamlit/config.toml` | Tampilan: tema, logo, ikon |
| `scripts/extract_pdf.py` | Membaca teks per halaman dari PDF dan mencetak ringkasan untuk pengecekan |
| `scripts/chunk_document.py` | Membersihkan teks, memecah per pasal, menyimpan `data/chunks_24_2022.json` |
| `scripts/build_index.py` | Membuat embedding (`data/embeddings_e5small.npy`) dan menguji pencarian lewat terminal |
| `scripts/check_gemini.py` | Uji sambungan ke Gemini |
| `scripts/ask_cli.py` | Uji alur tanya jawab lengkap lewat terminal |
| `scripts/calibrate_threshold.py` | Percobaan ambang skor kemiripan |
| `data/pergup_24_2022.pdf` | Dokumen sumber |
| `data/chunks_24_2022.json` | Hasil pemecahan dokumen (41 chunk) |
| `requirements.txt` | Daftar library |

## Prasyarat

- Python 3.10 atau lebih baru (dikembangkan dengan Python 3.14)
- Git
- Kunci API Gemini dari [Google AI Studio](https://aistudio.google.com/)

## Instalasi

```powershell
git clone https://github.com/ridela05/Chatbot-Satu-Data---RAG.git
cd Chatbot-Satu-Data---RAG

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
```

Jika PowerShell menolak mengaktifkan `venv` (soal *execution policy*), jalankan dulu:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Buat file `.env` di folder utama proyek, berisi:

```
GEMINI_API_KEY=isi_kunci_api_kamu
```

File `.env` bersifat rahasia dan sudah dikecualikan lewat `.gitignore`. Jangan pernah mengunggahnya ke GitHub.

## Menjalankan

File embedding **tidak disertakan** di repositori, jadi buat dulu sekali:

1. (Opsional) `python scripts/chunk_document.py` untuk membuat ulang `data/chunks_24_2022.json`. Hasilnya sudah ada di repositori. Jalankan hanya jika kamu mengubah aturan pemecahan.
2. `python scripts/build_index.py` untuk membuat `data/embeddings_e5small.npy`. Pertama kali, model embedding (sekitar 470 MB) akan diunduh otomatis. Setelah muncul tulisan "Siap", ketik `keluar` untuk menutup.
3. `streamlit run app.py` untuk membuka aplikasi di browser.

Jika file chunk atau embedding diubah saat aplikasi sedang berjalan, pilih **Clear cache** di menu Streamlit lalu **Rerun**.

## Pengaturan di aplikasi

| Pengaturan | Bawaan | Arti |
|---|---|---|
| Ambang kemiripan penolakan | 0.72 | Pencarian dengan kemiripan di bawah ambang ditolak tanpa memanggil Gemini |
| Jumlah potongan yang dibaca | 5 | Banyaknya chunk yang dikirim ke Gemini sebagai konteks |

## Catatan dan keterbatasan

- **Kualitas teks sumber.** PDF punya lapisan teks hasil OCR bawaan yang mengandung salah baca (misalnya "Kade Referensi" yang seharusnya "Kode Referensi"). Kesalahan yang ditemukan dikoreksi manual lewat daftar `KOREKSI` di `scripts/chunk_document.py`, dan mungkin masih ada yang belum terdeteksi.
- **Skor kemiripan bukan tingkat akurasi.** Skor model embedding menumpuk di rentang sempit (sekitar 0.70 sampai 0.90), jadi hanya berguna untuk mengurutkan. Keputusan "tidak ditemukan" diambil Gemini berdasarkan aturan di prompt, dengan ambang skor sebagai penyaring kasar.
- **Satu dokumen.** Chatbot hanya memuat Pergub Aceh No. 24 Tahun 2022. Peraturan ini telah diubah dengan Pergub Aceh No. 22 Tahun 2025, yang belum dimasukkan. Jawaban untuk pasal yang diubah (misalnya Pasal 5) bisa belum mutakhir.
- **Kuota API.** Panggilan ke Gemini dibatasi per menit dan per hari. Jika kuota habis, aplikasi menampilkan pesan kesalahan.
- **Bukan rujukan hukum resmi.** Selalu cocokkan jawaban dengan dokumen aslinya di [JDIH Aceh](https://jdih.acehprov.go.id/dih/view/12b9dd3c-739d-48ef-8467-13dd15eeae65).

## Rencana pengembangan

- Evaluasi dengan 30 sampai 50 pertanyaan uji berlabel sumber, termasuk pertanyaan yang jawabannya tidak ada, untuk mengukur ketepatan jawaban, ketepatan sumber, dan penolakan yang tepat.
- Menambahkan Pergub Aceh No. 22 Tahun 2025 sebagai dokumen kedua.
- Pemecahan Pasal 1 per butir definisi dan pencarian hybrid (kata kunci dan vektor).

## Sumber dokumen

Jaringan Dokumentasi dan Informasi Hukum (JDIH) Aceh: <https://jdih.acehprov.go.id/dih>
